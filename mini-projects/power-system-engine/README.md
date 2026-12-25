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
```

To inspect a specific JSON world:

```powershell
python main.py --world data/example_world.json
```

## Run the tests

From this directory:

```powershell
python -m unittest discover -s tests -v
```

The suite uses only Python's built-in `unittest` framework.

## Repository structure

```text
power-system-engine/
├── main.py          # Terminal entry point
├── data/            # JSON world loader and example world
├── engine/          # Analysis, inference, rules, and reporting
├── models/          # Domain data structures
└── tests/           # Unittest suite
```

## Known limitations

- The engine evaluates explicitly modelled rules and facts; it does not predict
  real-world outcomes or replace a domain-specific combat system.
- JSON world files must match the existing model and loader conventions.
- There is no graphical interface or external service integration.