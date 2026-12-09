# EMPlify

The runnable Python application is in [`WorkforceManagement/`](WorkforceManagement/). Its terminal interface lives in `workforce/frontend/`, business logic and storage code in `workforce/backend/`, automated checks in `tests/`, and operational files in `data/`.

Project proposal material is in [`docs/proposals/`](docs/proposals/), with images in [`docs/assets/`](docs/assets/). The generator in [`scripts/`](scripts/) uses `docs/proposals/Revised_Employee_Workforce_Management_Proposal.md` to rebuild the editable document and PDF.

For the five-member viva preparation guide, see [`WorkforceManagement/TEAM_PRESENTATION.md`](WorkforceManagement/TEAM_PRESENTATION.md).

To run the app:

```bash
cd WorkforceManagement
python3 main.py
```

For a populated presentation database, run `python3 scripts/seed_demo.py` from `WorkforceManagement/`, then open `python3 main.py --database data/demo/emplify.db`. Demo credentials and rebuild instructions are in the [application README](WorkforceManagement/README.md#presentation-demo).

To run the tests:

```bash
cd WorkforceManagement
python3 -m unittest discover -s tests -v
```
