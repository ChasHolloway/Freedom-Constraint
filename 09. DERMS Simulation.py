"""FC DERMS feeder and device simulator."""
from __future__ import annotations

import csv
import heapq
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
R_MW = 100.0
DEVICE_MW = 0.002
DEVICE_COUNT = 10_000
STARTING_ON = 5_000
TARGET_F = 0.15
TARGET_LOAD_MW = 85.0


def read_environment(name: str) -> list[float]:
    path = ROOT / "environments" / f"{name}.csv"
    values: list[float] = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["time_seconds", "background_load_mw"]:
            raise ValueError(f"Unexpected CSV header in {path}")
        points = [(int(row["time_seconds"]), float(row["background_load_mw"])) for row in reader]
    if not points or points[0][0] != 0 or points[-1][0] != 86400:
        raise ValueError(f"{name} must span 0 through 86400 seconds")
    if any(b[0] <= a[0] for a, b in zip(points, points[1:])):
        raise ValueError(f"{name} timestamps must be strictly increasing")
    # Linear interpolation between supplied background-load points.
    cursor = 0
    for second in range(86401):
        while cursor + 1 < len(points) - 1 and points[cursor + 1][0] < second:
            cursor += 1
        t0, v0 = points[cursor]
        t1, v1 = points[cursor + 1] if cursor + 1 < len(points) else points[cursor]
        ratio = (second - t0) / (t1 - t0) if t1 != t0 else 0
        values.append(v0 + ratio * (v1 - v0))
    return values


@dataclass
class RunResult:
    environment: str
    max_off_minutes: int
    seconds: list[int]
    unmanaged_mw: list[float]
    managed_mw: list[float]
    managed_f: list[float]
    cycles: list[dict[str, Any]]
    switches: list[dict[str, Any]]
    reserve_misses: list[dict[str, Any]]
    overloads: list[dict[str, Any]]
    summary: dict[str, Any]


def simulate(environment: str, max_off_minutes: int) -> RunResult:
    if max_off_minutes not in (30, 60, 90, 120):
        raise ValueError("Maximum off time must be 30, 60, 90, or 120 minutes")
    background = read_environment(environment)
    max_off_seconds = max_off_minutes * 60
    # status: 1=running; 0=initially off or paused by RTC. Only rtc_paused
    # devices may be resumed. A parallel timestamp array starts the timer at pause.
    running = bytearray(DEVICE_COUNT)
    running[:STARTING_ON] = b"\x01" * STARTING_ON
    rtc_paused: dict[int, int] = {}
    expiry_queue: list[tuple[int, int]] = []
    rr_pointer = 0
    running_count = STARTING_ON
    seconds: list[int] = []
    unmanaged: list[float] = []
    managed: list[float] = []
    managed_f: list[float] = []
    cycles: list[dict[str, Any]] = []
    switches: list[dict[str, Any]] = []
    misses: list[dict[str, Any]] = []
    overloads: list[dict[str, Any]] = []
    forced_restarts = 0
    max_withheld_mw = 0.0

    for t, bg in enumerate(background):
        unmanaged_load = bg + STARTING_ON * DEVICE_MW
        before_load = bg + running_count * DEVICE_MW
        before_f = (R_MW - before_load) / R_MW
        withheld_before_mw = len(rtc_paused) * DEVICE_MW
        just_restarted: set[int] = set()

        # Mandatory expiries are applied first, including multiple devices at once.
        expired = []
        while expiry_queue and expiry_queue[0][0] <= t:
            due, i = heapq.heappop(expiry_queue)
            if rtc_paused.get(i) == due - max_off_seconds:
                expired.append((i, rtc_paused[i]))
        for i, paused_at in expired:
            del rtc_paused[i]
            running[i] = 1
            running_count += 1
            just_restarted.add(i)
            switches.append({"time_seconds": t, "device_id": i + 1, "action": "mandatory_restart", "reported_status": "on", "reason": "maximum_off_time_expired", "off_seconds": t - paused_at})
            forced_restarts += 1
        after_restart_load = bg + running_count * DEVICE_MW

        # One additional action at most. Search circularly from the remembered
        # device position; advance the pointer each time an index is inspected.
        action = None
        if (R_MW - after_restart_load) / R_MW < TARGET_F:
            for _ in range(DEVICE_COUNT):
                i = rr_pointer
                rr_pointer = (rr_pointer + 1) % DEVICE_COUNT
                if running[i] and i not in just_restarted:
                    running[i] = 0
                    running_count -= 1
                    rtc_paused[i] = t
                    heapq.heappush(expiry_queue, (t + max_off_seconds, i))
                    action = {"time_seconds": t, "device_id": i + 1, "action": "pause", "reported_status": "off", "reason": "reserve_below_15_percent", "off_seconds": None}
                    switches.append(action)
                    break
        else:
            # Resume only RTC-paused devices and only if the addition preserves
            # the 85 MW reserve target. Initially-off devices never enter this map.
            if rtc_paused and after_restart_load + DEVICE_MW <= TARGET_LOAD_MW + 1e-9:
                for _ in range(DEVICE_COUNT):
                    i = rr_pointer
                    rr_pointer = (rr_pointer + 1) % DEVICE_COUNT
                    if i in rtc_paused and i not in just_restarted:
                        paused_at = rtc_paused.pop(i)
                        running[i] = 1
                        running_count += 1
                        action = {"time_seconds": t, "device_id": i + 1, "action": "resume", "reported_status": "on", "reason": "reserve_headroom_available", "off_seconds": t - paused_at}
                        switches.append(action)
                        break

        after_load = bg + running_count * DEVICE_MW
        after_f = (R_MW - after_load) / R_MW
        withheld_after_mw = len(rtc_paused) * DEVICE_MW
        max_withheld_mw = max(max_withheld_mw, withheld_after_mw)
        seconds.append(t)
        unmanaged.append(unmanaged_load)
        managed.append(after_load)
        managed_f.append(after_f)
        cycles.append({
            "time_seconds": t,
            "background_load_mw": round(bg, 6),
            "load_before_control_mw": round(before_load, 6),
            "f_before_control": round(before_f, 6),
            "rtc_withheld_before_control_mw": round(withheld_before_mw, 6),
            "load_after_control_mw": round(after_load, 6),
            "f_after_control": round(after_f, 6),
            "rtc_paused_devices_after_control": len(rtc_paused),
            "rtc_withheld_after_control_mw": round(withheld_after_mw, 6),
            "switch": action["action"] if action else "none",
            "device_id": action["device_id"] if action else None,
            "forced_restarts": len(expired),
        })
        if after_load > TARGET_LOAD_MW + 1e-9:
            misses.append({"time_seconds": t, "load_mw": round(after_load, 6), "f": round(after_f, 6), "excess_mw": round(after_load - TARGET_LOAD_MW, 6)})
        if after_load > R_MW + 1e-9:
            overloads.append({"time_seconds": t, "load_mw": round(after_load, 6), "f": round(after_f, 6), "excess_mw": round(after_load - R_MW, 6)})

    summary = {
        "start_load_mw": round(managed[0], 6),
        "start_f": round(managed_f[0], 6),
        "unmanaged_crossed_85_mw": any(x > 85 for x in unmanaged),
        "unmanaged_peak_mw": round(max(unmanaged), 6),
        "managed_peak_mw": round(max(managed), 6),
        "peak_power_withheld_mw": round(max_withheld_mw, 6),
        "final_power_withheld_mw": round(len(rtc_paused) * DEVICE_MW, 6),
        "pause_count": sum(s["action"] == "pause" for s in switches),
        "resume_count": sum(s["action"] in ("resume", "mandatory_restart") for s in switches),
        "mandatory_restart_count": forced_restarts,
        "reserve_miss_seconds": len(misses),
        "reserve_miss_events": len(_runs(misses)),
        "overload_seconds": len(overloads),
        "overload_events": len(_runs(overloads)),
        "final_managed_load_mw": round(managed[-1], 6),
        "final_f": round(managed_f[-1], 6),
    }
    return RunResult(environment, max_off_minutes, seconds, unmanaged, managed, managed_f, cycles, switches, misses, overloads, summary)


def _runs(events: list[dict[str, Any]]) -> list[tuple[int, int]]:
    if not events:
        return []
    result = []
    start = previous = events[0]["time_seconds"]
    for item in events[1:]:
        t = item["time_seconds"]
        if t != previous + 1:
            result.append((start, previous))
            start = t
        previous = t
    result.append((start, previous))
    return result


if __name__ == "__main__":
    import json
    import sys
    env = sys.argv[1] if len(sys.argv) > 1 else "normal"
    off = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    result = simulate(env, off)
    print(json.dumps(result.summary, indent=2))
