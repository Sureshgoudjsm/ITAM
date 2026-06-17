import tempfile
import unittest
import sqlite3
from pathlib import Path

from itam.store import ITAMError, ITAMStore


class StoreWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = ITAMStore(Path(self.tmp.name) / "itam.db")

    def tearDown(self):
        self.tmp.cleanup()

    def test_bulk_assignment_and_offboarding(self):
        user_id = self.store.add_user("Asha Rao", "E1001", "2026-06-16")
        asset_ids = self.store.bulk_add_assets("Laptop", 2, "LAP-001", serial_number_prefix="SN-")

        self.store.assign_assets_to_user(user_id, asset_ids[:1])
        assigned = self.store.get_user_assets(user_id)
        self.assertEqual(len(assigned), 1)
        self.assertEqual(assigned[0]["status"], "Assigned")
        self.assertEqual(assigned[0]["location"], "Floor")

        self.store.offboard_user(user_id)
        user = self.store.get_user(user_id=user_id)
        asset = self.store.get_asset(asset_id=asset_ids[0])
        self.assertEqual(user["status"], "Exited")
        self.assertEqual(asset["status"], "In Store")
        self.assertEqual(asset["location"], "Store Room")
        self.assertIsNone(asset["assigned_to_user_id"])

    def test_replacement_marks_old_pending_repair(self):
        user_id = self.store.add_user("Nikhil Sen", "E1002", "2026-06-16")
        old_id, new_id = self.store.bulk_add_assets("Headset", 2, "HDS-001")
        self.store.assign_assets_to_user(user_id, [old_id], location="Work From Home")

        self.store.handle_asset_issue(old_id, new_asset_id=new_id, action_type="replace")

        old_asset = self.store.get_asset(asset_id=old_id)
        new_asset = self.store.get_asset(asset_id=new_id)
        self.assertEqual(old_asset["status"], "Pending Repair")
        self.assertIsNone(old_asset["assigned_to_user_id"])
        self.assertEqual(new_asset["status"], "Assigned")
        self.assertEqual(new_asset["assigned_to_user_id"], user_id)
        self.assertEqual(new_asset["location"], "Work From Home")

    def test_invalid_bulk_tag_is_rejected(self):
        with self.assertRaises(ITAMError):
            self.store.bulk_add_assets("Monitor", 1, "MONITOR")

    def test_bulk_add_supports_monitor_dock_station_and_location(self):
        monitor_id = self.store.bulk_add_assets("Monitor", 1, "MON-001", location="Store Room")[0]
        dock_id = self.store.add_asset("DOC-001", "Dock Station", location="Floor")

        self.assertEqual(self.store.get_asset(asset_id=monitor_id)["location"], "Store Room")
        self.assertEqual(self.store.get_asset(asset_id=dock_id)["type"], "Dock Station")

    def test_existing_database_is_migrated_with_store_room_location(self):
        db_path = Path(self.tmp.name) / "legacy.db"
        conn = sqlite3.connect(db_path)
        conn.executescript(
            """
            CREATE TABLE Users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                employee_id TEXT UNIQUE NOT NULL,
                status TEXT NOT NULL DEFAULT 'Active',
                onboarding_date DATE NOT NULL,
                offboarding_date DATE
            );
            CREATE TABLE Assets (
                asset_id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_tag TEXT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                model TEXT,
                serial_number TEXT UNIQUE,
                status TEXT NOT NULL DEFAULT 'In Store',
                assigned_to_user_id INTEGER,
                purchase_date DATE,
                warranty_end_date DATE,
                notes TEXT
            );
            CREATE TABLE Asset_History (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id INTEGER NOT NULL,
                user_id INTEGER,
                action TEXT NOT NULL,
                timestamp DATETIME NOT NULL,
                details TEXT
            );
            INSERT INTO Assets (asset_tag, type, status) VALUES ('LAP-900', 'Laptop', 'In Store');
            """
        )
        conn.commit()
        conn.close()

        migrated_store = ITAMStore(db_path)
        asset = migrated_store.get_asset(asset_tag="LAP-900")
        self.assertEqual(asset["location"], "Store Room")

    def test_delete_user_with_history(self):
        user_id = self.store.add_user("User With History", "E1005", "2026-06-16")
        asset_id = self.store.add_asset("LAP-101", "Laptop")
        self.store.assign_assets_to_user(user_id, [asset_id])
        self.store.offboard_user(user_id) # returns asset, logs Checked In history
        
        # User now has history records, let's delete them
        self.store.delete_user(user_id)
        
        # Verify user is deleted
        self.assertIsNone(self.store.get_user(user_id=user_id))
        
        # Verify history records still exist but have user_id = NULL
        history = self.store.get_asset_history(asset_id=asset_id)
        self.assertTrue(len(history) > 0)
        for row in history:
            self.assertIsNone(row["user_id"])

    def test_update_user_exited_with_assigned_assets_raises_error(self):
        user_id = self.store.add_user("Active User", "E1006", "2026-06-16")
        asset_id = self.store.add_asset("LAP-102", "Laptop")
        self.store.assign_assets_to_user(user_id, [asset_id])
        
        # Try to change status to Exited directly via update_user
        with self.assertRaises(ITAMError) as context:
            self.store.update_user(user_id, status="Exited")
        self.assertIn("Cannot set user status to Exited", str(context.exception))

    def test_date_format_validation(self):
        # Invalid onboarding date format
        with self.assertRaises(ITAMError) as context:
            self.store.add_user("Name", "E1007", onboarding_date="12/31/2026")
        self.assertIn("must be in YYYY-MM-DD format", str(context.exception))
        
        # Invalid warranty date format in update_asset
        asset_id = self.store.add_asset("LAP-103", "Laptop")
        with self.assertRaises(ITAMError) as context:
            self.store.update_asset(asset_id, warranty_end_date="yesterday")
        self.assertIn("must be in YYYY-MM-DD format", str(context.exception))

    def test_duplicate_key_validation(self):
        # Duplicate employee_id
        self.store.add_user("User 1", "E1008")
        with self.assertRaises(ITAMError) as context:
            self.store.add_user("User 2", "E1008")
        self.assertIn("Employee ID 'E1008' already exists", str(context.exception))
        
        # Duplicate asset_tag
        self.store.add_asset("LAP-104", "Laptop")
        with self.assertRaises(ITAMError) as context:
            self.store.add_asset("LAP-104", "Monitor")
        self.assertIn("Asset tag 'LAP-104' already exists", str(context.exception))

        # Duplicate serial number
        self.store.add_asset("LAP-105", "Laptop", serial_number="SN-105")
        with self.assertRaises(ITAMError) as context:
            self.store.add_asset("LAP-106", "Laptop", serial_number="SN-105")
        self.assertIn("Serial number 'SN-105' already exists", str(context.exception))

    def test_replacement_resets_old_asset_location_to_store_room(self):
        user_id = self.store.add_user("User Test", "E1009")
        old_id, new_id = self.store.bulk_add_assets("Monitor", 2, "MON-100")
        self.store.assign_assets_to_user(user_id, [old_id], location="Floor")
        
        # Swap monitor
        self.store.handle_asset_issue(old_id, new_asset_id=new_id, action_type="replace")
        
        old_asset = self.store.get_asset(asset_id=old_id)
        self.assertEqual(old_asset["status"], "Pending Repair")
        self.assertEqual(old_asset["location"], "Store Room")
        self.assertIsNone(old_asset["assigned_to_user_id"])


if __name__ == "__main__":
    unittest.main()
