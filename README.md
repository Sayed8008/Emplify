# Employee Workforce Management project

The runnable Python application is in [`WorkforceManagement/`](WorkforceManagement/). Its terminal interface lives in `workforce/frontend/`, business logic and storage code in `workforce/backend/`, automated checks in `tests/`, and operational files in `data/`.

Project proposal material is in [`docs/proposals/`](docs/proposals/), with images in [`docs/assets/`](docs/assets/). The generator in [`scripts/`](scripts/) uses `docs/proposals/Revised_Employee_Workforce_Management_Proposal.md` to rebuild the editable document and PDF.

To run the app:

```bash
cd WorkforceManagement
python3 main.py
```

To run the tests:

```bash
cd WorkforceManagement
python3 -m unittest discover -s tests -v
```
