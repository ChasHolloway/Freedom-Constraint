# Freedom-Constraint
## The Freedom-Constraint Equation and Process — a fundamental law of system dynamics.

The Freedom-Constraint (FC) Equation and Process, discovered and developed by Chas Holloway, is a fundamental law of system dynamics. FC provides a universal mathematical and operational method for calibrating, optimizing, and controlling dynamic systems. It increases operational efficiency while radically simplifying control system design.

This public repository contains documents and source code introducing the scientific foundations, operational principles, and experimental applications of FC.

## Repository Contents

**Start with [The FC Process, Version 4](01.%20FC%20Process.md)** to see how the equation, sensors, Rules, and actuators work together in a calibration cycle. Open the [illustrated PDF](The%20FC%20Process%20v.4.pdf) for the original page layout.

| File | What to look for |
| --- | --- |
| [02. FC Operational Definitions](02.%20FC%20Operational%20Definitions.md) | Look up the terms and variables used in the paper. |
| [04. Published U.S. patent application](04.%20FC%20Patent%20%E2%80%94%20US%202026-0259773%20A1.pdf) | Read the description, drawings, and claims in US 2026/0259773 A1. |
| [05. BESS simulation results](05.%20BESS%20sim%20run%20notes.md) | Compare seven days of simulated operation of a 100 MWh battery energy storage system under FC V5.1 and the V1.3 emulator. |
| [05. BESS simulation source code](05.%20BESS%20sim%20v5.1.py) | Inspect the Python implementation. The results file includes the command for the reported run with a 2% hold band. |
| [06. Game of Life analysis instructions](06.%20FC%20GOL%20LLM%20Instructions.md) | Give these instructions and the C source file below to a language model to examine how FC controls the simulation. |
| [07. Game of Life source code](07.%20FC%20GOL%20sim.c) | Trace how the simulation uses F to select a birth rule. The graphical application uses raylib and raygui. |
| [08. DERMS simulation notes](08.%20DERMS%20Simulation%20Notes.md) | Compare all 20 runs and follow the Sustained Peak test on a 100 MW feeder. |
| [09. DERMS Python source](09.%20DERMS%20Simulation.py) | Inspect the FC equation, device switching rules and mandatory restarts. |
| [10. DERMS Simulation.zip](10.%20DERMS%20Simulation.zip) | Download and extract the entire ZIP before running the simulator. Keep the five CSV demand profiles in the `environments` folder alongside `simulator.py`. |
| [11. The Ethics Engine](11.%20The%20Ethics%20Engine.md) | Read the invitation to researchers and prospective development partners. |

## Additional Information

This repository provides an introduction to FC for engineers, scientists, researchers, and potential commercial partners. The FC BESS V5.1 source code is public. The seven-day input data and comparison emulator are outside this repository.

For additional technical information, research inquiries, or commercial discussions, contact:

Chas Holloway  
[chas@freeworldtheory.com](mailto:chas@freeworldtheory.com)
