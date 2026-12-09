# Contributing

## Local setup

Use Python 3.10 or newer. From `WorkforceManagement/`, create a virtual environment and install the package in editable mode:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

## Before sharing a change

1. Run `python -m unittest discover -s tests -v` from `WorkforceManagement/`.
2. Update the relevant README when a command, feature, limitation, or folder changes. Keep the root README as the project entry point and `WorkforceManagement/README.md` as the detailed application guide.
3. Keep generated databases, reports, backups, profile pictures, virtual environments, and Python build output out of Git. Application state belongs under `WorkforceManagement/data/`.
4. If editing the revised proposal, change its Markdown source under `docs/proposals/` before rebuilding the derived files. See [docs/README.md](docs/README.md).
