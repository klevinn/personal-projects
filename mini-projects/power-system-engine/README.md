# Fictional Power System Engine

A terminal-based Python project for modelling fictional power systems and analysing their rules.

The engine focuses on consistency, traceable inference, explicit ability interactions, and conditional scenario exploration. It does **not** predict a definitive winner in a fight.

## Features

- **Structured character models** — combat, physical, and resource attributes; abilities; and transformations.
- **Rule evaluation** — conditional effects with staged validation and atomic application.
- **Transformations** — activation costs, snapshots, reversible effects, and explicit irreversible states.
- **Logical inference** — forward chaining over facts and inference rules, including provenance and alternative support paths.
- **Reasoning traces** — explanations connecting conclusions to supporting premises and rules.
- **Consistency analysis** — checks fact contradictions, invalid values, declared constraints, possible rule conflicts, and inference cycles.
- **Matchup analysis** — compares compatible attributes and reports explicitly modelled interactions and unresolved information.
- **Scenario simulation** — executes authored steps sequentially, tracks state snapshots, evaluates constraints, rolls back rejected steps, and keeps branches independent.
- **Consolidated reporting** — combines results from the analysis subsystems into one readable report and JSON-serialisable data.
- **Automated tests** — regression coverage using Python's built-in `unittest` framework.

## Requirements

- Python 3.10 or later.
- No third-party packages are required.

## Run the example

Open a terminal in the project root and run:

```powershell
python main.py