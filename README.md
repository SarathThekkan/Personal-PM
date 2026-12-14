# Personal PM

A small local-first app to manage personal and hobby projects: projects,
milestones, actions, weekly review, and a sticky note on every project
cockpit. Python, Streamlit, SQLite. No network needed.

Forked from EPMCS (see `docs/archive/`). Work plan: `docs/plans/PERSONAL_PLAN.md`.

## Install

Requires Python 3.12+.

```
python -m pip install -r requirements.txt
```

## Run

```
python -m streamlit run app/main.py
```

On Windows you can double-click `run_personal_pm.bat`.

More: [user manual](docs/USER_MANUAL.md), [specification](docs/SPEC.md).

## Your data

Real data lives **outside** this repository, in the sibling folder
`../PersonalPM_DATA`. Never commit it.
`python scripts/check_public_safety.py` checks the repository before every push.
