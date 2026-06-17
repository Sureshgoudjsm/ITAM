from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, Iterator


ASSET_TYPES = ("Laptop", "Monitor", "Keyboard", "Mouse", "Headset", "Dock Station")
ASSET_STATUSES = ("In Store", "Assigned", "Issued", "Loaner", "Retired", "Pending Repair")
ASSET_LOCATIONS = ("Store Room", "Floor", "Work From Home")
USER_STATUSES = ("Active", "Exited")


class ITAMError(ValueError):
    """Raised when a workflow cannot be completed."""


@dataclass(frozen=True)
class ITAMStore:
    db_path: Path | str = "itam.db"

    def __post_init__(self) -> None:
        object.__setattr__(self, "db_path", Path(self.db_path).expanduser().resolve())
        self.create_database()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def create_database(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS Users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    employee_id TEXT UNIQUE NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Active',
                    onboarding_date DATE NOT NULL,
                    offboarding_date DATE
                );

                CREATE TABLE IF NOT EXISTS Assets (
                    asset_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asset_tag TEXT UNIQUE NOT NULL,
                    type TEXT NOT NULL,
                    model TEXT,
                    serial_number TEXT UNIQUE,
                    status TEXT NOT NULL DEFAULT 'In Store',
                    location TEXT NOT NULL DEFAULT 'Store Room',
                    assigned_to_user_id INTEGER,
                    purchase_date DATE,
                    warranty_end_date DATE,
                    notes TEXT,
                    FOREIGN KEY (assigned_to_user_id) REFERENCES Users(user_id)
                );

                CREATE TABLE IF NOT EXISTS Asset_History (
                    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asset_id INTEGER NOT NULL,
                    user_id INTEGER,
                    action TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    details TEXT,
                    FOREIGN KEY (asset_id) REFERENCES Assets(asset_id),
                    FOREIGN KEY (user_id) REFERENCES Users(user_id)
                );
                """
            )
            self._migrate_database(conn)

    def _migrate_database(self, conn: sqlite3.Connection) -> None:
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(Assets)").fetchall()
        }
        if "location" not in columns:
            conn.execute("ALTER TABLE Assets ADD COLUMN location TEXT NOT NULL DEFAULT 'Store Room'")

    def add_user(
        self,
        name: str,
        employee_id: str,
        onboarding_date: str | None = None,
        status: str = "Active",
    ) -> int:
        self._require(name, "User name")
        self._require(employee_id, "Employee ID")
        self._validate_choice(status, USER_STATUSES, "User status")
        onboarding_date = onboarding_date or date.today().isoformat()
        self._validate_date(onboarding_date, "Onboarding date")
        with self.connect() as conn:
            existing = conn.execute("SELECT user_id FROM Users WHERE employee_id = ?", (employee_id.strip(),)).fetchone()
            if existing:
                raise ITAMError(f"Employee ID '{employee_id.strip()}' already exists.")
            cur = conn.execute(
                """
                INSERT INTO Users (name, employee_id, status, onboarding_date)
                VALUES (?, ?, ?, ?)
                """,
                (name.strip(), employee_id.strip(), status, onboarding_date),
            )
            return int(cur.lastrowid)

    def list_users(self, search: str = "") -> list[sqlite3.Row]:
        with self.connect() as conn:
            like = f"%{search.strip()}%"
            return conn.execute(
                """
                SELECT u.*,
                       COUNT(a.asset_id) AS assigned_count
                FROM Users u
                LEFT JOIN Assets a ON a.assigned_to_user_id = u.user_id
                WHERE ? = '%%'
                   OR u.name LIKE ?
                   OR u.employee_id LIKE ?
                GROUP BY u.user_id
                ORDER BY u.status, u.name
                """,
                (like, like, like),
            ).fetchall()

    def get_user(self, user_id: int | None = None, employee_id: str | None = None) -> sqlite3.Row | None:
        if user_id is None and employee_id is None:
            raise ITAMError("Provide a user ID or employee ID.")
        with self.connect() as conn:
            if user_id is not None:
                return conn.execute("SELECT * FROM Users WHERE user_id = ?", (user_id,)).fetchone()
            return conn.execute("SELECT * FROM Users WHERE employee_id = ?", (employee_id,)).fetchone()

    def update_user(self, user_id: int, **fields: str | None) -> None:
        allowed = {"name", "employee_id", "status", "onboarding_date", "offboarding_date"}
        updates = {k: self._blank_to_none(v) for k, v in fields.items() if k in allowed}
        if "onboarding_date" in updates and updates["onboarding_date"] is not None:
            self._validate_date(str(updates["onboarding_date"]), "Onboarding date")
        if "offboarding_date" in updates and updates["offboarding_date"] is not None:
            self._validate_date(str(updates["offboarding_date"]), "Offboarding date")
        if "status" in updates and updates["status"] is not None:
            self._validate_choice(str(updates["status"]), USER_STATUSES, "User status")
            if updates["status"] == "Exited":
                with self.connect() as conn:
                    assigned = conn.execute(
                        "SELECT COUNT(*) FROM Assets WHERE assigned_to_user_id = ?", (user_id,)
                    ).fetchone()[0]
                    if assigned:
                        raise ITAMError("Cannot set user status to Exited while they have assigned assets. Use the Offboard workflow.")
        if "employee_id" in updates and updates["employee_id"] is not None:
            with self.connect() as conn:
                existing = conn.execute(
                    "SELECT user_id FROM Users WHERE employee_id = ? AND user_id != ?",
                    (str(updates["employee_id"]).strip(), user_id)
                ).fetchone()
                if existing:
                    raise ITAMError(f"Employee ID '{str(updates['employee_id']).strip()}' already exists.")
        self._update("Users", "user_id", user_id, updates)

    def delete_user(self, user_id: int) -> None:
        with self.connect() as conn:
            assigned = conn.execute(
                "SELECT COUNT(*) FROM Assets WHERE assigned_to_user_id = ?", (user_id,)
            ).fetchone()[0]
            if assigned:
                raise ITAMError("Cannot delete a user with assigned assets. Offboard or return assets first.")
            conn.execute("UPDATE Asset_History SET user_id = NULL WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM Users WHERE user_id = ?", (user_id,))

    def add_asset(
        self,
        asset_tag: str,
        asset_type: str,
        model: str | None = None,
        serial_number: str | None = None,
        status: str = "In Store",
        purchase_date: str | None = None,
        warranty_end_date: str | None = None,
        notes: str | None = None,
        location: str = "Store Room",
    ) -> int:
        self._require(asset_tag, "Asset tag")
        self._require(asset_type, "Asset type")
        self._validate_choice(asset_type, ASSET_TYPES, "Asset type")
        self._validate_choice(status, ASSET_STATUSES, "Asset status")
        self._validate_date(purchase_date, "Purchase date")
        self._validate_date(warranty_end_date, "Warranty end date")
        location = location or "Store Room"
        with self.connect() as conn:
            existing = conn.execute("SELECT asset_id FROM Assets WHERE asset_tag = ?", (asset_tag.strip(),)).fetchone()
            if existing:
                raise ITAMError(f"Asset tag '{asset_tag.strip()}' already exists.")
            if serial_number and serial_number.strip():
                existing_sn = conn.execute("SELECT asset_id FROM Assets WHERE serial_number = ?", (serial_number.strip(),)).fetchone()
                if existing_sn:
                    raise ITAMError(f"Serial number '{serial_number.strip()}' already exists.")
            cur = conn.execute(
                """
                INSERT INTO Assets
                    (asset_tag, type, model, serial_number, status, location, purchase_date, warranty_end_date, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    asset_tag.strip(),
                    asset_type.strip(),
                    self._blank_to_none(model),
                    self._blank_to_none(serial_number),
                    status,
                    location.strip(),
                    self._blank_to_none(purchase_date),
                    self._blank_to_none(warranty_end_date),
                    self._blank_to_none(notes),
                ),
            )
            asset_id = int(cur.lastrowid)
            self._log(conn, asset_id, "Created", details=f"Asset {asset_tag.strip()} added.")
            return asset_id

    def bulk_add_assets(
        self,
        asset_type: str,
        quantity: int,
        starting_asset_tag: str,
        model: str | None = None,
        serial_number_prefix: str | None = None,
        purchase_date: str | None = None,
        warranty_end_date: str | None = None,
        notes: str | None = None,
        location: str = "Store Room",
    ) -> list[int]:
        self._require(asset_type, "Asset type")
        self._validate_choice(asset_type, ASSET_TYPES, "Asset type")
        self._validate_date(purchase_date, "Purchase date")
        self._validate_date(warranty_end_date, "Warranty end date")
        if quantity < 1:
            raise ITAMError("Quantity must be at least 1.")
        location = location or "Store Room"
        prefix, start, width = self._parse_tag(starting_asset_tag)
        created: list[int] = []
        with self.connect() as conn:
            for offset in range(quantity):
                number = start + offset
                tag = f"{prefix}{number:0{width}d}"
                serial = f"{serial_number_prefix}{number:0{width}d}" if serial_number_prefix and serial_number_prefix.strip() else None
                existing = conn.execute("SELECT asset_id FROM Assets WHERE asset_tag = ?", (tag,)).fetchone()
                if existing:
                    raise ITAMError(f"Asset tag '{tag}' already exists. Bulk intake rolled back.")
                if serial:
                    existing_sn = conn.execute("SELECT asset_id FROM Assets WHERE serial_number = ?", (serial,)).fetchone()
                    if existing_sn:
                        raise ITAMError(f"Serial number '{serial}' already exists. Bulk intake rolled back.")
                cur = conn.execute(
                    """
                    INSERT INTO Assets
                        (asset_tag, type, model, serial_number, status, location, purchase_date, warranty_end_date, notes)
                    VALUES (?, ?, ?, ?, 'In Store', ?, ?, ?, ?)
                    """,
                    (
                        tag,
                        asset_type.strip(),
                        self._blank_to_none(model),
                        serial,
                        location.strip(),
                        self._blank_to_none(purchase_date),
                        self._blank_to_none(warranty_end_date),
                        self._blank_to_none(notes),
                    ),
                )
                asset_id = int(cur.lastrowid)
                created.append(asset_id)
                self._log(conn, asset_id, "Bulk Import", details=f"Created during bulk intake as {tag}.")
        return created

    def list_assets(self, search: str = "", status: str = "All") -> list[sqlite3.Row]:
        with self.connect() as conn:
            like = f"%{search.strip()}%"
            return conn.execute(
                """
                SELECT a.asset_id,
                       a.asset_tag,
                       a.type,
                       a.model,
                       a.serial_number,
                       a.status,
                       a.location,
                       u.name AS assigned_user,
                       a.notes
                FROM Assets a
                LEFT JOIN Users u ON u.user_id = a.assigned_to_user_id
                WHERE (? = '%%'
                       OR a.asset_tag LIKE ?
                       OR COALESCE(a.model, '') LIKE ?
                       OR COALESCE(a.serial_number, '') LIKE ?)
                  AND (? = 'All' OR a.status = ?)
                ORDER BY a.type, a.asset_tag
                """,
                (like, like, like, like, status, status),
            ).fetchall()

    def list_available_assets(self) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT * FROM Assets
                WHERE status IN ('In Store', 'Loaner')
                ORDER BY type, asset_tag
                """
            ).fetchall()

    def get_asset(self, asset_id: int | None = None, asset_tag: str | None = None) -> sqlite3.Row | None:
        if asset_id is None and asset_tag is None:
            raise ITAMError("Provide an asset ID or asset tag.")
        with self.connect() as conn:
            if asset_id is not None:
                return conn.execute("SELECT * FROM Assets WHERE asset_id = ?", (asset_id,)).fetchone()
            return conn.execute("SELECT * FROM Assets WHERE asset_tag = ?", (asset_tag,)).fetchone()

    def update_asset(self, asset_id: int, **fields: str | int | None) -> None:
        allowed = {
            "asset_tag",
            "type",
            "model",
            "serial_number",
            "status",
            "location",
            "assigned_to_user_id",
            "purchase_date",
            "warranty_end_date",
            "notes",
        }
        updates = {k: self._blank_to_none(v) for k, v in fields.items() if k in allowed}
        if "purchase_date" in updates and updates["purchase_date"] is not None:
            self._validate_date(str(updates["purchase_date"]), "Purchase date")
        if "warranty_end_date" in updates and updates["warranty_end_date"] is not None:
            self._validate_date(str(updates["warranty_end_date"]), "Warranty end date")
        if "type" in updates and updates["type"] is not None:
            self._validate_choice(str(updates["type"]), ASSET_TYPES, "Asset type")
        if "status" in updates and updates["status"] is not None:
            self._validate_choice(str(updates["status"]), ASSET_STATUSES, "Asset status")
            if updates["status"] == "In Store":
                updates["assigned_to_user_id"] = None
                updates.setdefault("location", "Store Room")
            elif updates["status"] == "Retired":
                updates["assigned_to_user_id"] = None
                updates.setdefault("location", "Store Room")
        if "asset_tag" in updates and updates["asset_tag"] is not None:
            with self.connect() as conn:
                existing = conn.execute(
                    "SELECT asset_id FROM Assets WHERE asset_tag = ? AND asset_id != ?",
                    (str(updates["asset_tag"]).strip(), asset_id)
                ).fetchone()
                if existing:
                    raise ITAMError(f"Asset tag '{str(updates['asset_tag']).strip()}' already exists.")
        if "serial_number" in updates and updates["serial_number"] is not None:
            with self.connect() as conn:
                existing = conn.execute(
                    "SELECT asset_id FROM Assets WHERE serial_number = ? AND asset_id != ?",
                    (str(updates["serial_number"]).strip(), asset_id)
                ).fetchone()
                if existing:
                    raise ITAMError(f"Serial number '{str(updates['serial_number']).strip()}' already exists.")
        self._update("Assets", "asset_id", asset_id, updates)
        with self.connect() as conn:
            self._log(conn, asset_id, "Updated", details="Asset details updated.")

    def delete_asset(self, asset_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM Asset_History WHERE asset_id = ?", (asset_id,))
            conn.execute("DELETE FROM Assets WHERE asset_id = ?", (asset_id,))

    def assign_assets_to_user(self, user_id: int, asset_ids: Iterable[int], location: str = "Floor") -> None:
        asset_ids = list(asset_ids)
        if not asset_ids:
            raise ITAMError("Select at least one asset to assign.")
        location = location or "Floor"
        with self.connect() as conn:
            user = conn.execute("SELECT * FROM Users WHERE user_id = ? AND status = 'Active'", (user_id,)).fetchone()
            if not user:
                raise ITAMError("User must exist and be active.")
            for asset_id in asset_ids:
                asset = conn.execute("SELECT * FROM Assets WHERE asset_id = ?", (asset_id,)).fetchone()
                if not asset or asset["status"] not in ("In Store", "Loaner"):
                    raise ITAMError("Only assets in store or loaner status can be assigned.")
                conn.execute(
                    """
                    UPDATE Assets
                    SET status = 'Assigned', assigned_to_user_id = ?, location = ?
                    WHERE asset_id = ?
                    """,
                    (user_id, location.strip(), asset_id),
                )
                self._log(conn, asset_id, "Assigned", user_id, f"Assigned to {user['name']} at {location.strip()}.")

    def handle_asset_issue(
        self,
        old_asset_id: int,
        new_asset_id: int | None = None,
        user_id: int | None = None,
        action_type: str = "repair",
    ) -> None:
        if action_type not in {"repair", "replace", "retire"}:
            raise ITAMError("Issue action must be repair, replace, or retire.")
        if action_type == "replace" and new_asset_id is None:
            raise ITAMError("A replacement asset must be selected for the replace action.")
        with self.connect() as conn:
            old_asset = conn.execute("SELECT * FROM Assets WHERE asset_id = ?", (old_asset_id,)).fetchone()
            if not old_asset:
                raise ITAMError("Asset with issue was not found.")
            target_user_id = user_id or old_asset["assigned_to_user_id"]
            old_status = "Retired" if action_type == "retire" else "Pending Repair"
            clear_old_user = new_asset_id is not None or action_type == "retire"
            conn.execute(
                """
                UPDATE Assets
                SET status = ?,
                    assigned_to_user_id = ?,
                    location = CASE WHEN ? THEN 'Store Room' ELSE location END
                WHERE asset_id = ?
                """,
                (
                    old_status,
                    None if clear_old_user else old_asset["assigned_to_user_id"],
                    clear_old_user,
                    old_asset_id,
                ),
            )
            self._log(conn, old_asset_id, old_status, target_user_id, f"Marked for {action_type}.")
            if new_asset_id is not None:
                if target_user_id is None:
                    raise ITAMError("A replacement requires a user.")
                new_asset = conn.execute("SELECT * FROM Assets WHERE asset_id = ?", (new_asset_id,)).fetchone()
                if not new_asset or new_asset["status"] not in ("In Store", "Loaner"):
                    raise ITAMError("Replacement asset must be in store or loaner status.")
                conn.execute(
                    "UPDATE Assets SET status = 'Assigned', assigned_to_user_id = ?, location = ? WHERE asset_id = ?",
                    (target_user_id, old_asset["location"], new_asset_id),
                )
                self._log(conn, new_asset_id, "Replaced", target_user_id, f"Replacement for asset #{old_asset_id}.")

    def offboard_user(self, user_id: int, return_asset_ids: Iterable[int] | None = None) -> None:
        with self.connect() as conn:
            user = conn.execute("SELECT * FROM Users WHERE user_id = ?", (user_id,)).fetchone()
            if not user:
                raise ITAMError("User was not found.")
            if return_asset_ids is None:
                rows = conn.execute(
                    "SELECT asset_id FROM Assets WHERE assigned_to_user_id = ?", (user_id,)
                ).fetchall()
                asset_ids = [row["asset_id"] for row in rows]
            else:
                asset_ids = list(return_asset_ids)
            conn.execute(
                """
                UPDATE Users
                SET status = 'Exited', offboarding_date = ?
                WHERE user_id = ?
                """,
                (date.today().isoformat(), user_id),
            )
            for asset_id in asset_ids:
                cur = conn.execute(
                    """
                    UPDATE Assets
                    SET status = 'In Store', location = 'Store Room', assigned_to_user_id = NULL
                    WHERE asset_id = ? AND assigned_to_user_id = ?
                    """,
                    (asset_id, user_id),
                )
                if cur.rowcount > 0:
                    self._log(conn, asset_id, "Checked In", user_id, f"Returned during offboarding for {user['name']}.")

    def get_user_assets(self, user_id: int) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM Assets WHERE assigned_to_user_id = ? ORDER BY type, asset_tag", (user_id,)
            ).fetchall()

    def get_asset_history(self, asset_id: int | None = None, user_id: int | None = None) -> list[sqlite3.Row]:
        where = []
        params: list[int] = []
        if asset_id is not None:
            where.append("h.asset_id = ?")
            params.append(asset_id)
        if user_id is not None:
            where.append("h.user_id = ?")
            params.append(user_id)
        clause = "WHERE " + " AND ".join(where) if where else ""
        with self.connect() as conn:
            return conn.execute(
                f"""
                SELECT h.*, a.asset_tag, a.type, u.name AS user_name
                FROM Asset_History h
                JOIN Assets a ON a.asset_id = h.asset_id
                LEFT JOIN Users u ON u.user_id = h.user_id
                {clause}
                ORDER BY h.timestamp DESC, h.history_id DESC
                """,
                params,
            ).fetchall()

    def dashboard_metrics(self) -> dict[str, int]:
        with self.connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM Assets").fetchone()[0]
            active_users = conn.execute("SELECT COUNT(*) FROM Users WHERE status = 'Active'").fetchone()[0]
            by_status = {
                row["status"]: row["count"]
                for row in conn.execute("SELECT status, COUNT(*) AS count FROM Assets GROUP BY status")
            }
        return {
            "Total Assets": total,
            "Assigned": by_status.get("Assigned", 0),
            "In Store": by_status.get("In Store", 0),
            "Pending Repair": by_status.get("Pending Repair", 0),
            "Active Users": active_users,
        }

    def inventory_by_type_status(self) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT type, status, location, COUNT(*) AS count
                FROM Assets
                GROUP BY type, status, location
                ORDER BY type, status, location
                """
            ).fetchall()

    def assigned_assets_report(self) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT a.asset_tag, a.type, a.model, a.serial_number, a.location, u.name, u.employee_id
                FROM Assets a
                JOIN Users u ON u.user_id = a.assigned_to_user_id
                ORDER BY u.name, a.type
                """
            ).fetchall()

    def assets_by_location_report(self) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT location, status, type, COUNT(*) AS count
                FROM Assets
                GROUP BY location, status, type
                ORDER BY location, status, type
                """
            ).fetchall()

    def _update(self, table: str, id_column: str, row_id: int, updates: dict[str, object]) -> None:
        if not updates:
            return
        assignments = ", ".join(f"{field} = ?" for field in updates)
        with self.connect() as conn:
            cur = conn.execute(
                f"UPDATE {table} SET {assignments} WHERE {id_column} = ?",
                (*updates.values(), row_id),
            )
            if cur.rowcount == 0:
                raise ITAMError(f"No {table[:-1].lower()} found for update.")

    def _log(
        self,
        conn: sqlite3.Connection,
        asset_id: int,
        action: str,
        user_id: int | None = None,
        details: str | None = None,
    ) -> None:
        conn.execute(
            """
            INSERT INTO Asset_History (asset_id, user_id, action, timestamp, details)
            VALUES (?, ?, ?, ?, ?)
            """,
            (asset_id, user_id, action, datetime.now().isoformat(timespec="seconds"), details),
        )

    @staticmethod
    def _blank_to_none(value: object) -> object | None:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @staticmethod
    def _parse_tag(tag: str) -> tuple[str, int, int]:
        match = re.match(r"^(.*?)(\d+)$", tag.strip())
        if not match:
            raise ITAMError("Starting asset tag must end with a number, such as LAP-001.")
        prefix, number = match.groups()
        return prefix, int(number), len(number)

    @staticmethod
    def _require(value: str | None, label: str) -> None:
        if not value or not value.strip():
            raise ITAMError(f"{label} is required.")

    @staticmethod
    def _validate_choice(value: str, choices: tuple[str, ...], label: str) -> None:
        if value not in choices:
            raise ITAMError(f"{label} must be one of: {', '.join(choices)}.")

    @staticmethod
    def _validate_date(value: str | None, label: str) -> None:
        if not value:
            return
        try:
            datetime.strptime(value.strip(), "%Y-%m-%d")
        except ValueError:
            raise ITAMError(f"{label} must be in YYYY-MM-DD format (e.g., 2026-06-17).")
