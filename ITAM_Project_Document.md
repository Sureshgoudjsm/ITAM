# IT Asset Management Tool - Project Document

## 1. Project Overview

The IT Asset Management Tool is a local desktop application built to help IT support teams manage company hardware assets such as laptops, monitors, keyboards, mice, and headsets. The application is designed for a 1000-user organization where IT teams need a simple way to track assets, assign equipment to employees, manage returns during offboarding, and monitor faulty or repair-pending devices.

The tool is built using Python, Tkinter for the desktop user interface, and SQLite for local database storage. It runs on a local machine and does not require a separate server.

## 2. Purpose of the Project

The main purpose of this project is to replace manual asset tracking methods such as spreadsheets, emails, and paper records with a structured local application.

This tool helps IT teams:

- Maintain a central inventory of IT assets.
- Track which assets are available, assigned, retired, or under repair.
- Track where assets are physically located, such as Store Room, Floor, or Work From Home.
- Assign assets to employees during onboarding.
- Return assets during employee offboarding.
- Record asset history for audit and troubleshooting.
- Export reports for review or sharing.

## 3. Target Users

The tool is mainly intended for:

- IT Support Analysts
- IT Asset Management Teams
- Desktop Support Engineers
- IT Operations Teams
- Small and medium internal IT departments

## 4. Key Features

### 4.1 Dashboard

The dashboard provides a quick summary of the current IT asset environment.

It displays:

- Total assets
- Assigned assets
- Assets available in store
- Assets pending repair
- Active users
- Asset inventory grouped by type and status

The dashboard helps IT staff quickly understand the current asset position without opening multiple reports.

### 4.2 User Management

The Users tab allows the IT team to manage employee records.

Features include:

- Add new users
- Edit user details
- Search users by name or employee ID
- View assigned assets for each user
- Offboard users
- Mark users as active or exited

User details stored in the system include:

- Name
- Employee ID
- Status
- Onboarding date
- Offboarding date

### 4.3 Asset Management

The Assets tab is used to manage all hardware inventory.

Features include:

- Add individual assets
- Edit asset details
- Delete asset records
- Search assets by asset tag, serial number, or model
- Filter assets by status
- Track and edit asset location
- View asset history
- Export the filtered asset list to CSV

Asset details stored in the system include:

- Asset tag
- Asset type
- Model
- Serial number
- Status
- Location
- Assigned user
- Purchase date
- Warranty end date
- Notes

### 4.4 Bulk Asset Intake

Bulk Asset Intake allows IT teams to add many assets at once.

Example:

If 50 laptops are purchased, the IT analyst can enter:

- Asset type: Laptop
- Quantity: 50
- Starting asset tag: LAP-001
- Model: Lenovo ThinkPad
- Location: Store Room
- Serial number prefix if required

The system automatically creates assets such as:

- LAP-001
- LAP-002
- LAP-003

All bulk imported assets are added with the default status `In Store`.

Supported asset types include:

- Laptop
- Monitor
- Keyboard
- Mouse
- Headset
- Dock Station

### 4.5 Asset Assignment

The application supports assigning available assets to active users.

Workflow:

1. Select a user from the Users tab.
2. Click `Assign Available Assets`.
3. Select the assignment location, such as `Floor` or `Work From Home`.
4. Choose assets that are currently `In Store` or `Loaner`.
5. Confirm assignment.

After assignment:

- Asset status changes to `Assigned`.
- Asset location is updated to the selected assignment location.
- Asset is linked to the selected user.
- Assignment is recorded in asset history.

### 4.6 Offboarding Workflow

The offboarding workflow helps IT teams process employee exits.

Workflow:

1. Select the exiting user.
2. Click `Offboard User`.
3. Confirm the action.

After offboarding:

- User status changes to `Exited`.
- Offboarding date is recorded.
- Assigned assets are returned to `In Store`.
- Asset assignment is removed.
- Return activity is recorded in asset history.

### 4.7 Hardware Issue and Swap Workflow

The tool supports handling faulty assets and replacement devices.

Supported actions:

- Mark an asset as `Pending Repair`.
- Replace a faulty asset with another available asset.
- Retire an asset.

This is useful when a user reports an issue with a laptop, headset, or other hardware.

Example:

- Old laptop is marked as `Pending Repair`.
- Replacement laptop is assigned to the same user.
- Both actions are recorded in asset history.

### 4.8 Reports

The Reports tab provides useful operational reports.

Available reports include:

- Assigned assets
- Assets in store
- Assets pending repair
- Assets by location

Reports can be exported as CSV files for sharing, auditing, or further analysis in Excel.

### 4.9 Search and Filtering

The application supports real-time filtering.

Users tab:

- Search by user name
- Search by employee ID

Assets tab:

- Search by asset tag
- Search by model
- Search by serial number
- Filter by asset status

This helps IT teams quickly find records in a large 1000-user environment.

### 4.10 Visual Status Indicators

The tool uses color coding to make asset status easier to understand.

Status colors:

- Green: In Store
- Blue: Assigned
- Yellow/Orange: Loaner
- Red: Pending Repair or Issue
- Gray: Retired or Exited

This improves visibility and helps analysts identify critical items quickly.

## 5. Asset Status Definitions

| Status | Meaning |
| --- | --- |
| In Store | Asset is available and ready to assign |
| Assigned | Asset is currently assigned to a user |
| Issued | Asset has been issued but may not be linked through normal assignment flow |
| Loaner | Temporary replacement or loan device |
| Pending Repair | Asset has an issue and requires repair |
| Retired | Asset is no longer in active use |

## 6. Asset Location Definitions

| Location | Meaning |
| --- | --- |
| Store Room | Asset is physically available in IT storage |
| Floor | Asset is assigned or placed at an office floor/workstation |
| Work From Home | Asset is with a remote or hybrid employee |

## 7. System Architecture

The application uses a simple local architecture.

```text
User
  |
  v
Tkinter Desktop Interface
  |
  v
Python Business Logic
  |
  v
SQLite Database
```

### Components

| Component | Description |
| --- | --- |
| `itam_app.py` | Main Tkinter desktop application |
| `itam/store.py` | Database access, CRUD operations, workflows, and reporting logic |
| `itam.db` | Local SQLite database file created when the app runs |
| `run_app.ps1` | PowerShell script to launch the application |
| `run_tests.ps1` | PowerShell script to run automated tests |
| `tests/test_store.py` | Backend workflow test cases |

## 8. Database Design

The application uses three main tables.

### 7.1 Users Table

Stores employee/user details.

Fields:

- `user_id`
- `name`
- `employee_id`
- `status`
- `onboarding_date`
- `offboarding_date`

### 7.2 Assets Table

Stores asset inventory details.

Fields:

- `asset_id`
- `asset_tag`
- `type`
- `model`
- `serial_number`
- `status`
- `location`
- `assigned_to_user_id`
- `purchase_date`
- `warranty_end_date`
- `notes`

### 7.3 Asset_History Table

Stores asset activity history.

Fields:

- `history_id`
- `asset_id`
- `user_id`
- `action`
- `timestamp`
- `details`

This table is important for tracking asset lifecycle events such as assignment, return, repair, replacement, and bulk import.

## 9. Main Workflows

### 8.1 New Employee Onboarding

1. Add the employee in the Users tab.
2. Go to the user detail panel.
3. Click `Assign Available Assets`.
4. Select required assets.
5. Confirm assignment.

Result:

- Employee is active.
- Assets are assigned to the employee.
- Asset location is updated to Floor or Work From Home.
- Asset history is updated.

### 8.2 New Asset Purchase

1. Go to the Assets tab.
2. Click `Bulk Intake`.
3. Enter asset type, quantity, starting asset tag, model, and optional serial number prefix.
4. Create assets.

Result:

- Multiple assets are created.
- Assets are marked as `In Store`.
- Asset location defaults to `Store Room`.
- Bulk import history is recorded.

### 8.3 Asset Repair

1. Select the faulty asset in the Assets tab.
2. Click `Issue / Swap`.
3. Choose repair or replacement action.
4. Apply the update.

Result:

- Faulty asset is marked as `Pending Repair` or `Retired`.
- Replacement asset can be assigned if selected.
- Asset history is updated.

### 8.4 Employee Offboarding

1. Select the employee in the Users tab.
2. Click `Offboard User`.
3. Confirm the offboarding.

Result:

- User status changes to `Exited`.
- Assigned assets return to `In Store`.
- Returned asset location changes back to `Store Room`.
- Asset return history is recorded.

## 10. Benefits

This project provides the following benefits:

- Reduces dependency on spreadsheets.
- Improves asset visibility.
- Makes user onboarding and offboarding easier.
- Helps track faulty and replacement equipment.
- Helps track asset location for office and work-from-home users.
- Provides basic audit history.
- Allows reports to be exported for Excel.
- Works locally without server setup.
- Uses SQLite, so setup is lightweight and simple.

## 11. How to Run the Application

Open PowerShell and run:

```powershell
& "C:\Users\SURESH_GOUD_JSM\Documents\ITAM 2\run_app.ps1"
```

The application will open as a desktop window.

The database file `itam.db` is created automatically in the project folder.

## 12. How to Run Tests

Open PowerShell and run:

```powershell
& "C:\Users\SURESH_GOUD_JSM\Documents\ITAM 2\run_tests.ps1"
```

The tests verify important backend workflows such as:

- Bulk asset creation
- Asset assignment
- User offboarding
- Asset replacement
- Invalid asset tag validation

## 13. Current Limitations

The current version is suitable for local usage, but it has some limitations:

- No role-based login system.
- No multi-user network access.
- No cloud backup.
- No barcode or QR code scanning.
- No email notifications.
- No advanced analytics dashboard.
- CSV export is supported, but native `.xlsx` export is not yet implemented.

## 14. Future Enhancements

Recommended future improvements:

- Add login and user roles.
- Add import from Excel or CSV.
- Add barcode or QR code generation for asset tags.
- Add warranty expiry alerts.
- Add audit report by user or asset.
- Add backup and restore feature.
- Add full Excel `.xlsx` export.
- Add a web-based version using Flask or Django.
- Add department, location, and cost center tracking.
- Add custom location management instead of fixed location choices.
- Add asset images or invoice attachments.

## 15. Conclusion

The IT Asset Management Tool provides a practical local solution for managing company IT assets. It supports the most important day-to-day IT operations, including asset intake, assignment, repairs, offboarding, search, filtering, and reporting.

For a 1000-user company, this tool helps improve control, visibility, and accountability over IT hardware while keeping the system simple and easy to operate.
