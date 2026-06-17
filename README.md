# IT Asset Management Tool

A local Python desktop app for managing IT assets, users, assignment, offboarding, repair workflows, and basic reports.

## Run

```powershell
cd "C:\Users\SURESH_GOUD_JSM\Documents\ITAM 2"
.\run_app.ps1
```

The app creates `itam.db` in this folder on first launch.

## Test

```powershell
cd "C:\Users\SURESH_GOUD_JSM\Documents\ITAM 2"
.\run_tests.ps1
```

## Features

- SQLite database with `Users`, `Assets`, and `Asset_History`.
- User add/edit/offboarding workflow.
- Asset add/edit/delete, bulk intake, assignment, and issue/swap workflow.
- Dashboard metrics and reports for inventory, assigned assets, in-store assets, and pending repair.
