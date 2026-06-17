from __future__ import annotations

import csv
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from itam.store import ASSET_LOCATIONS, ASSET_STATUSES, ASSET_TYPES, ITAMError, ITAMStore, USER_STATUSES


DB_PATH = Path(__file__).with_name("itam.db")


# Modern color palette based on visual design HTML reference
COLORS = {
    "sidebar_bg": "#0f1623",
    "sidebar_active": "#1e293b",
    "sidebar_text": "#94a3b8",
    "sidebar_text_active": "#a5b4fc",
    "main_bg": "#f5f7fa",
    "surface": "#ffffff",
    "text": "#1a2035",
    "muted": "#8b95a8",
    "border": "#e8ecf1",
    
    # Left KPI border accents
    "accent_total": "#4f6ef7",
    "accent_assigned": "#10b981",
    "accent_store": "#64748b",
    "accent_repair": "#f97316",
    "accent_users": "#8b5cf6",
}


class ITAMApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("IT Asset Management")
        self.geometry("1220x780")
        self.minsize(1080, 680)
        self.store = ITAMStore(DB_PATH)
        self.selected_user_id: int | None = None
        self.selected_asset_id: int | None = None
        
        self.current_active_nav_btn = None
        self.frames = {}
        self.nav_buttons = {}
        
        self.configure(bg=COLORS["main_bg"])
        self._build_layout()
        self.refresh_all()
        self.show_section("dashboard")

    def _build_layout(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        
        style.configure("TFrame", background=COLORS["main_bg"])
        style.configure("Surface.TFrame", background=COLORS["surface"], relief="flat")
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"), foreground=COLORS["text"], background=COLORS["surface"])
        style.configure("Field.TLabel", font=("Segoe UI", 9), foreground=COLORS["muted"], background=COLORS["surface"])
        style.configure("Hint.TLabel", font=("Segoe UI", 10), foreground=COLORS["muted"], background=COLORS["surface"])
        
        style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=(12, 7), borderwidth=0)
        style.configure("Primary.TButton", background=COLORS["accent_total"], foreground="#ffffff")
        style.map("Primary.TButton", background=[("active", "#3d5ce8")])
        style.configure("Danger.TButton", background="#fee2e2", foreground="#b91c1c")
        style.map("Danger.TButton", background=[("active", "#fecaca")])
        style.configure("Ghost.TButton", background="#ffffff", foreground="#5a6478", bordercolor=COLORS["border"], borderwidth=1)
        style.map("Ghost.TButton", background=[("active", "#f0f2f6")])
        
        style.configure("TEntry", padding=6, fieldbackground="#ffffff", bordercolor=COLORS["border"])
        style.configure("TCombobox", padding=5, fieldbackground="#ffffff", bordercolor=COLORS["border"])
        style.configure(
            "Treeview",
            rowheight=31,
            font=("Segoe UI", 10),
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 9, "bold"),
            foreground=COLORS["muted"],
            background="#f8f9fc",
            bordercolor=COLORS["border"],
            padding=8,
        )

        # Left Sidebar nav panel
        sidebar = tk.Frame(self, bg=COLORS["sidebar_bg"], width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Sidebar Logo
        logo_frame = tk.Frame(sidebar, bg=COLORS["sidebar_bg"], padx=20, pady=20)
        logo_frame.pack(fill="x")
        
        logo_icon = tk.Label(
            logo_frame,
            text="💻",
            font=("Segoe UI", 14),
            fg="#ffffff",
            bg=COLORS["accent_total"],
            width=2,
            height=1
        )
        logo_icon.pack(side="left", padx=(0, 10))
        
        logo_text_frame = tk.Frame(logo_frame, bg=COLORS["sidebar_bg"])
        logo_text_frame.pack(side="left")
        
        tk.Label(
            logo_text_frame,
            text="ITAM",
            font=("Segoe UI", 12, "bold"),
            fg="#ffffff",
            bg=COLORS["sidebar_bg"],
            anchor="w"
        ).pack(anchor="w")
        
        tk.Label(
            logo_text_frame,
            text="Asset Management",
            font=("Segoe UI", 8),
            fg=COLORS["sidebar_text"],
            bg=COLORS["sidebar_bg"],
            anchor="w"
        ).pack(anchor="w")

        # Sidebar navigation items
        nav_frame = tk.Frame(sidebar, bg=COLORS["sidebar_bg"], padx=12, pady=10)
        nav_frame.pack(fill="both", expand=True)

        tk.Label(
            nav_frame,
            text="OVERVIEW",
            font=("Segoe UI", 8, "bold"),
            fg="#4b5563",
            bg=COLORS["sidebar_bg"],
            anchor="w",
            padx=8
        ).pack(fill="x", pady=(10, 4))

        self.nav_buttons["dashboard"] = self.create_nav_button(nav_frame, "  📊  Dashboard", lambda: self.show_section("dashboard"))
        self.nav_buttons["dashboard"].pack(fill="x")
        
        self.nav_buttons["users"] = self.create_nav_button(nav_frame, "  👤  Users", lambda: self.show_section("users"))
        self.nav_buttons["users"].pack(fill="x")
        
        self.nav_buttons["assets"] = self.create_nav_button(nav_frame, "  💻  Assets", lambda: self.show_section("assets"))
        self.nav_buttons["assets"].pack(fill="x")

        divider = tk.Frame(nav_frame, bg="#1e293b", height=1)
        divider.pack(fill="x", pady=12, padx=8)

        tk.Label(
            nav_frame,
            text="REPORTING",
            font=("Segoe UI", 8, "bold"),
            fg="#4b5563",
            bg=COLORS["sidebar_bg"],
            anchor="w",
            padx=8
        ).pack(fill="x", pady=(0, 4))

        self.nav_buttons["reports"] = self.create_nav_button(nav_frame, "  📈  Reports", lambda: self.show_section("reports"))
        self.nav_buttons["reports"].pack(fill="x")
        
        self.nav_buttons["audit_log"] = self.create_nav_button(nav_frame, "  📝  Audit Log", lambda: self.show_section("audit_log"))
        self.nav_buttons["audit_log"].pack(fill="x")

        # Sidebar footer (IT Analyst profile pill)
        footer_frame = tk.Frame(sidebar, bg=COLORS["sidebar_bg"], padx=12, pady=16)
        footer_frame.pack(side="bottom", fill="x")
        
        user_pill = tk.Frame(footer_frame, bg="#1e2530", padx=8, pady=8)
        user_pill.pack(fill="x")
        
        avatar = tk.Label(
            user_pill,
            text="SG",
            font=("Segoe UI", 9, "bold"),
            fg="#ffffff",
            bg=COLORS["accent_total"],
            width=3,
            height=1
        )
        avatar.pack(side="left", padx=(0, 8))
        
        user_info = tk.Frame(user_pill, bg="#1e2530")
        user_info.pack(side="left", fill="both", expand=True)
        
        tk.Label(
            user_info,
            text="Suresh Goud",
            font=("Segoe UI", 9, "bold"),
            fg="#ffffff",
            bg="#1e2530",
            anchor="w"
        ).pack(anchor="w")
        
        tk.Label(
            user_info,
            text="IT Analyst II",
            font=("Segoe UI", 8),
            fg=COLORS["sidebar_text"],
            bg="#1e2530",
            anchor="w"
        ).pack(anchor="w")

        # Main Area
        self.main_area = tk.Frame(self, bg=COLORS["main_bg"])
        self.main_area.pack(side="right", fill="both", expand=True)

        # Topbar Frame
        self.topbar = tk.Frame(self.main_area, bg="#ffffff", height=60, highlightbackground=COLORS["border"], highlightthickness=1)
        self.topbar.pack(side="top", fill="x")
        self.topbar.pack_propagate(False)

        topbar_text_frame = tk.Frame(self.topbar, bg="#ffffff", padx=20)
        topbar_text_frame.pack(side="left", fill="y")
        
        self.topbar_title = tk.Label(
            topbar_text_frame,
            text="Dashboard",
            font=("Segoe UI", 13, "bold"),
            fg=COLORS["text"],
            bg="#ffffff",
            anchor="w"
        )
        self.topbar_title.pack(anchor="w", pady=(8, 0))
        
        self.topbar_sub = tk.Label(
            topbar_text_frame,
            text="Inventory overview",
            font=("Segoe UI", 9),
            fg=COLORS["muted"],
            bg="#ffffff",
            anchor="w"
        )
        self.topbar_sub.pack(anchor="w")

        self.topbar_actions_frame = tk.Frame(self.topbar, bg="#ffffff", padx=20)
        self.topbar_actions_frame.pack(side="right", fill="y")

        # Content frames container
        self.content_container = tk.Frame(self.main_area, bg=COLORS["main_bg"])
        self.content_container.pack(side="bottom", fill="both", expand=True)

        # Metric cards container (packed at top of content area)
        self.metrics_frame = ttk.Frame(self.content_container, padding=(22, 18, 22, 10))
        self.metrics_frame.pack(fill="x")

        # Screen Frames
        self.dashboard_tab = ttk.Frame(self.content_container, padding=16, style="Surface.TFrame")
        self.users_tab = ttk.Frame(self.content_container, padding=16, style="Surface.TFrame")
        self.assets_tab = ttk.Frame(self.content_container, padding=16, style="Surface.TFrame")
        self.reports_tab = ttk.Frame(self.content_container, padding=16, style="Surface.TFrame")
        self.audit_log_tab = ttk.Frame(self.content_container, padding=16, style="Surface.TFrame")

        self.frames["dashboard"] = self.dashboard_tab
        self.frames["users"] = self.users_tab
        self.frames["assets"] = self.assets_tab
        self.frames["reports"] = self.reports_tab
        self.frames["audit_log"] = self.audit_log_tab

        # Build individual panels
        self._build_dashboard()
        self._build_users()
        self._build_assets()
        self._build_reports()
        self._build_audit_log()

    def create_nav_button(self, parent, text, command):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=COLORS["sidebar_bg"],
            fg=COLORS["sidebar_text"],
            activebackground=COLORS["sidebar_active"],
            activeforeground=COLORS["sidebar_text_active"],
            relief="flat",
            bd=0,
            anchor="w",
            padx=16,
            pady=10,
            font=("Segoe UI", 9, "bold")
        )
        def on_enter(e):
            if btn != self.current_active_nav_btn:
                btn.config(bg=COLORS["sidebar_active"], fg="#ffffff")
        def on_leave(e):
            if btn != self.current_active_nav_btn:
                btn.config(bg=COLORS["sidebar_bg"], fg=COLORS["sidebar_text"])
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    def show_section(self, section_name: str) -> None:
        # Hide all screen frames
        for frame in self.frames.values():
            frame.pack_forget()
            
        # Hide metrics cards on sections other than dashboard
        if section_name == "dashboard":
            self.metrics_frame.pack(fill="x")
        else:
            self.metrics_frame.pack_forget()
            
        # Show selected screen frame
        self.frames[section_name].pack(fill="both", expand=True, padx=22, pady=(0, 22))
        
        # Highlight active nav button
        for name, btn in self.nav_buttons.items():
            if name == section_name:
                btn.config(bg=COLORS["sidebar_active"], fg=COLORS["sidebar_text_active"])
                self.current_active_nav_btn = btn
            else:
                btn.config(bg=COLORS["sidebar_bg"], fg=COLORS["sidebar_text"])
                
        # Update header texts
        titles = {
            "dashboard": ("Dashboard", "Inventory overview"),
            "users": ("Users", "Manage employee records"),
            "assets": ("Assets", "Manage hardware inventory"),
            "reports": ("Reports", "Snapshots of current inventory state"),
            "audit_log": ("Audit Log", "Full asset transaction history across all records"),
        }
        title, subtitle = titles.get(section_name, ("ITAM", ""))
        self.topbar_title.config(text=title)
        self.topbar_sub.config(text=subtitle)
        
        # Redraw headers
        self.refresh_topbar_actions(section_name)

    def refresh_topbar_actions(self, section_name: str) -> None:
        for child in self.topbar_actions_frame.winfo_children():
            child.destroy()
            
        if section_name == "dashboard":
            btn1 = ttk.Button(self.topbar_actions_frame, text="Bulk Intake", style="Ghost.TButton", command=self.open_bulk_dialog)
            btn1.pack(side="left", padx=(0, 8))
            btn2 = ttk.Button(self.topbar_actions_frame, text="Add User", style="Primary.TButton", command=lambda: self.show_section("users"))
            btn2.pack(side="left")
        elif section_name == "users":
            btn1 = ttk.Button(self.topbar_actions_frame, text="Export CSV", style="Ghost.TButton", command=lambda: self.export_tree(self.users_tree, "users.csv"))
            btn1.pack(side="left", padx=(0, 8))
            btn2 = ttk.Button(self.topbar_actions_frame, text="Add User", style="Primary.TButton", command=self.add_user)
            btn2.pack(side="left")
        elif section_name == "assets":
            btn1 = ttk.Button(self.topbar_actions_frame, text="Issue / Swap", style="Ghost.TButton", command=self.open_issue_dialog)
            btn1.pack(side="left", padx=(0, 8))
            btn2 = ttk.Button(self.topbar_actions_frame, text="Export CSV", style="Ghost.TButton", command=lambda: self.export_tree(self.assets_tree, "assets.csv"))
            btn2.pack(side="left", padx=(0, 8))
            btn3 = ttk.Button(self.topbar_actions_frame, text="Bulk Intake", style="Primary.TButton", command=self.open_bulk_dialog)
            btn3.pack(side="left")
        elif section_name == "reports":
            btn1 = ttk.Button(self.topbar_actions_frame, text="Export CSV", style="Primary.TButton", command=lambda: self.export_tree(self.report_tree, "itam_report.csv"))
            btn1.pack(side="left")
        elif section_name == "audit_log":
            btn1 = ttk.Button(self.topbar_actions_frame, text="Export CSV", style="Primary.TButton", command=lambda: self.export_tree(self.audit_log_tree, "audit_log.csv"))
            btn1.pack(side="left")

    def _build_dashboard(self) -> None:
        body = ttk.Frame(self.dashboard_tab, style="Surface.TFrame")
        body.pack(fill="both", expand=True)
        
        table_panel = ttk.Frame(body, style="Surface.TFrame")
        table_panel.pack(side="left", fill="both", expand=True)
        
        ttk.Label(table_panel, text="Assets by Type and Status", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        columns = ("type", "status", "location", "count")
        self.inventory_tree = self._tree(table_panel, columns, ("Type", "Status", "Location", "Count"))
        self.inventory_tree.pack(fill="both", expand=True)
        
        # Right sidebar on dashboard panel
        right_panel = tk.Frame(body, bg="#f5f7fa", width=300)
        right_panel.pack(side="right", fill="y", padx=(16, 0))
        right_panel.pack_propagate(False)
        
        # Quick Start Card
        quick_start_card = tk.Frame(
            right_panel,
            bg="#ffffff",
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=16
        )
        quick_start_card.pack(fill="x", pady=(0, 14))
        
        tk.Label(
            quick_start_card,
            text="Quick Start",
            bg="#ffffff",
            fg=COLORS["text"],
            font=("Segoe UI", 11, "bold"),
            anchor="w"
        ).pack(anchor="w", pady=(0, 10))
        
        steps = [
            ("1", "Add joiners", "Users → Add User"),
            ("2", "Create stock", "Bulk Intake button"),
            ("3", "Assign assets", "Select user → Assign"),
            ("4", "Log repairs", "Assets → Issue / Swap"),
        ]
        
        for num, title, desc in steps:
            step_frame = tk.Frame(quick_start_card, bg="#ffffff", pady=4)
            step_frame.pack(fill="x")
            
            num_lbl = tk.Label(
                step_frame,
                text=num,
                font=("Segoe UI", 9, "bold"),
                fg=COLORS["accent_total"],
                bg="#eff3ff",
                width=2,
                height=1
            )
            num_lbl.pack(side="left", anchor="n", padx=(0, 10))
            
            txt_frame = tk.Frame(step_frame, bg="#ffffff")
            txt_frame.pack(side="left", fill="both", expand=True)
            
            tk.Label(
                txt_frame,
                text=title,
                font=("Segoe UI", 9, "bold"),
                fg="#3a4358",
                bg="#ffffff",
                anchor="w"
            ).pack(fill="x")
            
            tk.Label(
                txt_frame,
                text=desc,
                font=("Segoe UI", 8),
                fg=COLORS["muted"],
                bg="#ffffff",
                anchor="w"
            ).pack(fill="x")

        # Recent Activity Card
        activity_card = tk.Frame(
            right_panel,
            bg="#ffffff",
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=16
        )
        activity_card.pack(fill="both", expand=True)
        
        tk.Label(
            activity_card,
            text="Recent Activity",
            bg="#ffffff",
            fg=COLORS["text"],
            font=("Segoe UI", 11, "bold"),
            anchor="w"
        ).pack(anchor="w", pady=(0, 10))
        
        self.activity_container = tk.Frame(activity_card, bg="#ffffff")
        self.activity_container.pack(fill="both", expand=True)

    def _build_users(self) -> None:
        left = ttk.Frame(self.users_tab, style="Surface.TFrame")
        left.pack(side="left", fill="both", expand=True)
        right_shell = ttk.Frame(self.users_tab, width=340, style="Surface.TFrame")
        right_shell.pack(side="right", fill="y", padx=(12, 0))
        right_shell.pack_propagate(False)
        right = self._scrollable_panel(right_shell)

        search_bar = ttk.Frame(left, style="Surface.TFrame")
        search_bar.pack(fill="x", pady=(0, 8))
        self.user_search = tk.StringVar()
        self.user_search.trace_add("write", lambda *_: self.refresh_users())
        ttk.Label(search_bar, text="Users", style="Section.TLabel").pack(side="left", padx=(0, 16))
        ttk.Entry(search_bar, textvariable=self.user_search).pack(side="left", fill="x", expand=True)
        ttk.Button(search_bar, text="Search", command=self.refresh_users).pack(side="left", padx=(8, 0))

        columns = ("user_id", "name", "employee_id", "status", "onboarding_date", "offboarding_date", "assigned_count")
        headings = ("ID", "Name", "Employee ID", "Status", "Onboarded", "Offboarded", "Assets")
        self.users_tree = self._tree(left, columns, headings)
        self.users_tree.pack(fill="both", expand=True)
        self.users_tree.bind("<<TreeviewSelect>>", self._on_user_select)

        ttk.Label(right, text="User Details", style="Section.TLabel").pack(anchor="w")
        self.user_form = self._form(right, ("Name", "Employee ID", "Onboarding Date", "Status", "Offboarding Date"))
        self.user_form["Status"]["values"] = USER_STATUSES
        self.user_form["Status"].set("Active")
        ttk.Button(right, text="Add User", style="Primary.TButton", command=self.add_user).pack(fill="x", pady=(10, 4))
        ttk.Button(right, text="Save User", command=self.save_user).pack(fill="x", pady=4)
        ttk.Button(right, text="Offboard User", command=self.offboard_user).pack(fill="x", pady=4)
        ttk.Separator(right).pack(fill="x", pady=10)
        ttk.Label(right, text="Assigned Assets", style="Section.TLabel").pack(anchor="w")
        self.user_assets = tk.Listbox(
            right,
            height=7,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            font=("Segoe UI", 10),
            bg="#ffffff",
            fg=COLORS["text"],
        )
        self.user_assets.pack(fill="x", pady=(4, 10))
        ttk.Button(right, text="Assign Available Assets", style="Primary.TButton", command=self.open_assign_dialog).pack(fill="x")

    def _build_assets(self) -> None:
        top = ttk.Frame(self.assets_tab, style="Surface.TFrame")
        top.pack(fill="x", pady=(0, 8))
        self.asset_search = tk.StringVar()
        self.asset_status = tk.StringVar(value="All")
        self.asset_search.trace_add("write", lambda *_: self.refresh_assets())
        ttk.Label(top, text="Assets", style="Section.TLabel").pack(side="left", padx=(0, 16))
        ttk.Entry(top, textvariable=self.asset_search).pack(side="left", fill="x", expand=True)
        status_filter = ttk.Combobox(top, textvariable=self.asset_status, values=("All", *ASSET_STATUSES), width=18, state="readonly")
        status_filter.pack(side="left", padx=8)
        status_filter.bind("<<ComboboxSelected>>", lambda *_: self.refresh_assets())
        ttk.Button(top, text="Search", command=self.refresh_assets).pack(side="left")
        ttk.Button(top, text="Bulk Intake", style="Primary.TButton", command=self.open_bulk_dialog).pack(side="left", padx=(8, 0))
        ttk.Button(top, text="Issue / Swap", command=self.open_issue_dialog).pack(side="left", padx=(8, 0))
        ttk.Button(top, text="Export CSV", command=lambda: self.export_tree(self.assets_tree, "assets.csv")).pack(side="left", padx=(8, 0))

        body = ttk.Frame(self.assets_tab, style="Surface.TFrame")
        body.pack(fill="both", expand=True)
        columns = ("asset_id", "asset_tag", "type", "model", "serial_number", "status", "location", "assigned_user", "notes")
        headings = ("ID", "Tag", "Type", "Model", "Serial", "Status", "Location", "Assigned To", "Notes")
        self.assets_tree = self._tree(body, columns, headings)
        self.assets_tree.pack(side="left", fill="both", expand=True)
        self.assets_tree.bind("<<TreeviewSelect>>", self._on_asset_select)

        right_shell = ttk.Frame(body, width=340, style="Surface.TFrame")
        right_shell.pack(side="right", fill="y", padx=(12, 0))
        right_shell.pack_propagate(False)
        right = self._scrollable_panel(right_shell)
        ttk.Label(right, text="Asset Details", style="Section.TLabel").pack(anchor="w")
        self.asset_form = self._form(
            right,
            ("Asset Tag", "Type", "Model", "Serial Number", "Status", "Location", "Purchase Date", "Warranty End Date", "Notes"),
        )
        self.asset_form["Type"]["values"] = ASSET_TYPES
        self.asset_form["Status"]["values"] = ASSET_STATUSES
        self.asset_form["Location"]["values"] = ASSET_LOCATIONS
        self.asset_form["Type"].set("Laptop")
        self.asset_form["Status"].set("In Store")
        self.asset_form["Location"].set("Store Room")
        ttk.Button(right, text="Add Asset", style="Primary.TButton", command=self.add_asset).pack(fill="x", pady=(10, 4))
        ttk.Button(right, text="Save Asset", command=self.save_asset).pack(fill="x", pady=4)
        ttk.Button(right, text="Delete Asset", style="Danger.TButton", command=self.delete_asset).pack(fill="x", pady=4)
        ttk.Label(right, text="History", style="Section.TLabel").pack(anchor="w", pady=(12, 0))
        self.asset_history = tk.Listbox(
            right,
            height=11,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            font=("Segoe UI", 9),
            bg="#ffffff",
            fg=COLORS["text"],
        )
        self.asset_history.pack(fill="x", pady=(4, 0))

    def _build_reports(self) -> None:
        buttons = ttk.Frame(self.reports_tab, style="Surface.TFrame")
        buttons.pack(fill="x", pady=(0, 8))
        ttk.Label(buttons, text="Reports", style="Section.TLabel").pack(side="left", padx=(0, 16))
        ttk.Button(buttons, text="Assigned Assets", style="Primary.TButton", command=self.show_assigned_report).pack(side="left")
        ttk.Button(buttons, text="In Store", command=lambda: self.show_asset_status_report("In Store")).pack(
            side="left", padx=8
        )
        ttk.Button(buttons, text="Pending Repair", command=lambda: self.show_asset_status_report("Pending Repair")).pack(
            side="left"
        )
        ttk.Button(buttons, text="Assets by Location", command=self.show_assets_by_location_report).pack(
            side="left", padx=8
        )
        ttk.Button(buttons, text="Export CSV", command=lambda: self.export_tree(self.report_tree, "itam_report.csv")).pack(
            side="right"
        )
        columns = ("a", "b", "c", "d", "e", "f", "g")
        self.report_tree = self._tree(self.reports_tab, columns, ("", "", "", "", "", "", ""))
        self.report_tree.pack(fill="both", expand=True)

    def _build_audit_log(self) -> None:
        top = ttk.Frame(self.audit_log_tab, style="Surface.TFrame")
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Audit Log History", style="Section.TLabel").pack(side="left")
        
        columns = ("timestamp", "action", "asset_tag", "user_name", "details")
        headings = ("Time", "Action", "Asset Tag", "User Name", "Notes")
        self.audit_log_tree = self._tree(self.audit_log_tab, columns, headings)
        self.audit_log_tree.pack(fill="both", expand=True)

    def _tree(self, parent: ttk.Frame, columns: tuple[str, ...], headings: tuple[str, ...]) -> ttk.Treeview:
        tree = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        tree.tag_configure("odd", background="#ffffff")
        tree.tag_configure("even", background="#f8fafc")
        
        tree.tag_configure("status_store", foreground="#059669")
        tree.tag_configure("status_assigned", foreground="#3d5ce8")
        tree.tag_configure("status_loaner", foreground="#b45309")
        tree.tag_configure("status_repair", foreground="#c2410c")
        tree.tag_configure("status_retired", foreground="#6b7280")
        
        for column, heading in zip(columns, headings):
            tree.heading(column, text=heading, command=lambda col=column: self._sort_tree(tree, col, False))
            tree.column(column, width=120, minwidth=70, stretch=True)
        return tree

    def _scrollable_panel(self, parent: ttk.Frame) -> ttk.Frame:
        canvas = tk.Canvas(parent, bg=COLORS["surface"], borderwidth=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        content = ttk.Frame(canvas, style="Surface.TFrame")
        window_id = canvas.create_window((0, 0), window=content, anchor="nw")

        def update_scroll_region(_event: tk.Event | None = None) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        def update_content_width(event: tk.Event) -> None:
            canvas.itemconfigure(window_id, width=event.width)

        def on_mousewheel(event: tk.Event) -> None:
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        content.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", update_content_width)
        canvas.bind("<Enter>", lambda _event: canvas.bind_all("<MouseWheel>", on_mousewheel))
        canvas.bind("<Leave>", lambda _event: canvas.unbind_all("<MouseWheel>"))
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return content

    def _form(self, parent: ttk.Frame, labels: tuple[str, ...]) -> dict[str, ttk.Entry | ttk.Combobox]:
        fields: dict[str, ttk.Entry | ttk.Combobox] = {}
        for label in labels:
            ttk.Label(parent, text=label, style="Field.TLabel").pack(anchor="w", pady=(8, 2))
            if label in {"Status", "Type", "Location"}:
                widget = ttk.Combobox(parent, state="readonly")
            else:
                widget = ttk.Entry(parent)
            widget.pack(fill="x")
            fields[label] = widget
        return fields

    def refresh_all(self) -> None:
        self.refresh_metrics()
        self.refresh_users()
        self.refresh_assets()
        self.refresh_inventory()
        self.refresh_recent_activity()
        self.refresh_audit_log()
        self.show_assigned_report()

    def refresh_metrics(self) -> None:
        for child in self.metrics_frame.winfo_children():
            child.destroy()
            
        metrics = self.store.dashboard_metrics()
        
        accents = {
            "Total Assets": COLORS["accent_total"],
            "Assigned": COLORS["accent_assigned"],
            "In Store": COLORS["accent_store"],
            "Pending Repair": COLORS["accent_repair"],
            "Active Users": COLORS["accent_users"],
        }
        
        deltas = {
            "Total Assets": "+3 this month",
            "Assigned": "65% utilization",
            "In Store": "Available stock",
            "Pending Repair": "IT Room queue",
            "Active Users": "Active employees",
        }
        
        for label, value in metrics.items():
            card = tk.Frame(
                self.metrics_frame,
                bg=COLORS["surface"],
                highlightbackground=COLORS["border"],
                highlightthickness=1,
            )
            card.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=12)
            
            tk.Frame(card, bg=accents.get(label, COLORS["accent_total"]), width=3).pack(side="left", fill="y")
            
            text = tk.Frame(card, bg=COLORS["surface"])
            text.pack(side="left", fill="both", expand=True, padx=14)
            
            tk.Label(text, text=label.upper(), bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(text, text=str(value), bg=COLORS["surface"], fg=COLORS["text"], font=("Segoe UI", 21, "bold")).pack(anchor="w")
            tk.Label(text, text=deltas.get(label, ""), bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8, "italic")).pack(anchor="w")

    def refresh_inventory(self) -> None:
        self._set_rows(self.inventory_tree, self.store.inventory_by_type_status())

    def refresh_users(self) -> None:
        self._set_rows(self.users_tree, self.store.list_users(self.user_search.get()))

    def refresh_assets(self) -> None:
        self._set_rows(self.assets_tree, self.store.list_assets(self.asset_search.get(), self.asset_status.get()))

    def refresh_recent_activity(self) -> None:
        for child in self.activity_container.winfo_children():
            child.destroy()
            
        history = self.store.get_asset_history()[:3]
        if not history:
            lbl = tk.Label(
                self.activity_container,
                text="No recent activity",
                font=("Segoe UI", 9, "italic"),
                bg="#ffffff",
                fg=COLORS["muted"]
            )
            lbl.pack(pady=10)
            return
            
        for item in history:
            item_frame = tk.Frame(self.activity_container, bg="#ffffff", pady=6)
            item_frame.pack(fill="x", anchor="w")
            
            action_text = str(item["action"])
            details_text = f"{item['asset_tag']} ({item['type']})"
            if item["user_name"]:
                details_text += f" - {item['user_name']}"
            if item["details"]:
                details_text += f": {item['details']}"
                
            ts_text = str(item["timestamp"])
            
            bullet = tk.Label(
                item_frame,
                text="  ▶  ",
                font=("Segoe UI", 8, "bold"),
                fg=COLORS["accent_total"],
                bg="#ffffff"
            )
            bullet.pack(side="left", anchor="n", padx=(0, 4))
            
            text_frame = tk.Frame(item_frame, bg="#ffffff")
            text_frame.pack(side="left", fill="both", expand=True)
            
            lbl_action = tk.Label(
                text_frame,
                text=action_text,
                font=("Segoe UI", 9, "bold"),
                fg=COLORS["text"],
                bg="#ffffff",
                anchor="w"
            )
            lbl_action.pack(fill="x")
            
            lbl_sub = tk.Label(
                text_frame,
                text=f"{details_text} · {ts_text}",
                font=("Segoe UI", 8),
                fg=COLORS["muted"],
                bg="#ffffff",
                anchor="w",
                wraplength=240,
                justify="left"
            )
            lbl_sub.pack(fill="x")
            
            if item != history[-1]:
                sep = tk.Frame(self.activity_container, bg="#f0f2f6", height=1)
                sep.pack(fill="x", pady=4)

    def refresh_audit_log(self) -> None:
        rows = [
            (
                row["timestamp"],
                row["action"],
                row["asset_tag"],
                row["user_name"] or "—",
                row["details"] or "—",
            )
            for row in self.store.get_asset_history()
        ]
        self._set_rows(self.audit_log_tree, rows)

    def add_user(self) -> None:
        try:
            self.store.add_user(
                self.user_form["Name"].get(),
                self.user_form["Employee ID"].get(),
                self.user_form["Onboarding Date"].get() or None,
                self.user_form["Status"].get() or "Active",
            )
            self._clear_form(self.user_form)
            self.user_form["Status"].set("Active")
            self.refresh_all()
        except (ITAMError, sqlite3.Error) as exc:
            messagebox.showerror("Could not add user", str(exc))

    def save_user(self) -> None:
        if self.selected_user_id is None:
            messagebox.showinfo("Select a user", "Choose a user to save.")
            return
        try:
            self.store.update_user(
                self.selected_user_id,
                name=self.user_form["Name"].get(),
                employee_id=self.user_form["Employee ID"].get(),
                onboarding_date=self.user_form["Onboarding Date"].get(),
                status=self.user_form["Status"].get(),
                offboarding_date=self.user_form["Offboarding Date"].get(),
            )
            self.refresh_all()
        except (ITAMError, sqlite3.Error) as exc:
            messagebox.showerror("Could not save user", str(exc))

    def offboard_user(self) -> None:
        if self.selected_user_id is None:
            messagebox.showinfo("Select a user", "Choose a user to offboard.")
            return
        if messagebox.askyesno("Offboard user", "Mark this user as exited and return all assigned assets?"):
            try:
                self.store.offboard_user(self.selected_user_id)
                self.refresh_all()
            except (ITAMError, sqlite3.Error) as exc:
                messagebox.showerror("Could not offboard user", str(exc))

    def add_asset(self) -> None:
        try:
            self.store.add_asset(
                self.asset_form["Asset Tag"].get(),
                self.asset_form["Type"].get(),
                self.asset_form["Model"].get(),
                self.asset_form["Serial Number"].get(),
                self.asset_form["Status"].get() or "In Store",
                self.asset_form["Purchase Date"].get(),
                self.asset_form["Warranty End Date"].get(),
                self.asset_form["Notes"].get(),
                self.asset_form["Location"].get() or "Store Room",
            )
            self._clear_form(self.asset_form)
            self.asset_form["Type"].set("Laptop")
            self.asset_form["Status"].set("In Store")
            self.asset_form["Location"].set("Store Room")
            self.refresh_all()
        except (ITAMError, sqlite3.Error) as exc:
            messagebox.showerror("Could not add asset", str(exc))

    def save_asset(self) -> None:
        if self.selected_asset_id is None:
            messagebox.showinfo("Select an asset", "Choose an asset to save.")
            return
        try:
            self.store.update_asset(
                self.selected_asset_id,
                asset_tag=self.asset_form["Asset Tag"].get(),
                type=self.asset_form["Type"].get(),
                model=self.asset_form["Model"].get(),
                serial_number=self.asset_form["Serial Number"].get(),
                status=self.asset_form["Status"].get(),
                location=self.asset_form["Location"].get(),
                purchase_date=self.asset_form["Purchase Date"].get(),
                warranty_end_date=self.asset_form["Warranty End Date"].get(),
                notes=self.asset_form["Notes"].get(),
            )
            self.refresh_all()
        except (ITAMError, sqlite3.Error) as exc:
            messagebox.showerror("Could not save asset", str(exc))

    def delete_asset(self) -> None:
        if self.selected_asset_id is None:
            messagebox.showinfo("Select an asset", "Choose an asset to delete.")
            return
        if messagebox.askyesno("Delete asset", "Delete this asset and its history?"):
            try:
                self.store.delete_asset(self.selected_asset_id)
                self.selected_asset_id = None
                self.refresh_all()
            except sqlite3.Error as exc:
                messagebox.showerror("Could not delete asset", str(exc))

    def open_assign_dialog(self) -> None:
        if self.selected_user_id is None:
            messagebox.showinfo("Select a user", "Choose a user before assigning assets.")
            return
        dialog = ChecklistDialog(self, "Assign Assets", self.store.list_available_assets(), "asset_tag", "type")
        self.wait_window(dialog)
        if dialog.selected_ids:
            try:
                self.store.assign_assets_to_user(self.selected_user_id, dialog.selected_ids, dialog.location)
                self.refresh_all()
            except (ITAMError, sqlite3.Error) as exc:
                messagebox.showerror("Could not assign assets", str(exc))

    def open_bulk_dialog(self) -> None:
        dialog = BulkDialog(self)
        self.wait_window(dialog)
        if dialog.result:
            try:
                self.store.bulk_add_assets(**dialog.result)
                self.refresh_all()
            except (ITAMError, sqlite3.Error) as exc:
                messagebox.showerror("Could not import assets", str(exc))

    def open_issue_dialog(self) -> None:
        if self.selected_asset_id is None:
            messagebox.showinfo("Select an asset", "Choose the asset with the issue.")
            return
        dialog = IssueDialog(self, self.store.list_available_assets())
        self.wait_window(dialog)
        if dialog.result:
            try:
                self.store.handle_asset_issue(self.selected_asset_id, **dialog.result)
                self.refresh_all()
            except (ITAMError, sqlite3.Error) as exc:
                messagebox.showerror("Could not update issue", str(exc))

    def show_assigned_report(self) -> None:
        self._configure_report(("Tag", "Type", "Model", "Serial", "Location", "User", "Employee ID"))
        self._set_rows(self.report_tree, self.store.assigned_assets_report())

    def show_asset_status_report(self, status: str) -> None:
        self._configure_report(("ID", "Tag", "Type", "Model", "Serial", "Status", "Location"))
        rows = [
            (
                row["asset_id"],
                row["asset_tag"],
                row["type"],
                row["model"],
                row["serial_number"],
                row["status"],
                row["location"],
            )
            for row in self.store.list_assets(status=status)
        ]
        self._set_rows(self.report_tree, rows)

    def show_assets_by_location_report(self) -> None:
        self._configure_report(("Location", "Status", "Type", "Count", "", "", ""))
        self._set_rows(self.report_tree, self.store.assets_by_location_report())

    def _configure_report(self, headings: tuple[str, ...]) -> None:
        for column, heading in zip(self.report_tree["columns"], headings):
            self.report_tree.heading(column, text=heading)

    def export_tree(self, tree: ttk.Treeview, default_filename: str) -> None:
        rows = [tree.item(item_id, "values") for item_id in tree.get_children("")]
        if not rows:
            messagebox.showinfo("Nothing to export", "There are no rows in the current view.")
            return
        headings = [
            tree.heading(column, "text") or column
            for column in tree["columns"]
        ]
        file_path = filedialog.asksaveasfilename(
            title="Export report",
            defaultextension=".csv",
            initialfile=default_filename,
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
        )
        if not file_path:
            return
        try:
            with open(file_path, "w", newline="", encoding="utf-8-sig") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(headings[: len(rows[0])])
                clean_rows = []
                for row in rows:
                    clean_rows.append([str(val).replace("● ", "") for val in row])
                writer.writerows(clean_rows)
            messagebox.showinfo("Export complete", f"Saved {len(rows)} rows to:\n{file_path}")
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc))

    def _on_user_select(self, _event: tk.Event) -> None:
        row = self._selected_row(self.users_tree)
        if not row:
            return
        self.selected_user_id = int(row[0])
        
        raw_status = str(row[3]).replace("● ", "")
        
        self._set_field(self.user_form["Name"], row[1])
        self._set_field(self.user_form["Employee ID"], row[2])
        self._set_field(self.user_form["Status"], raw_status)
        self._set_field(self.user_form["Onboarding Date"], row[4])
        self._set_field(self.user_form["Offboarding Date"], row[5])
        
        self.user_assets.delete(0, tk.END)
        for asset in self.store.get_user_assets(self.selected_user_id):
            self.user_assets.insert(tk.END, f"{asset['asset_tag']} | {asset['type']} | {asset['status']} | {asset['location']}")

    def _on_asset_select(self, _event: tk.Event) -> None:
        row = self._selected_row(self.assets_tree)
        if not row:
            return
        self.selected_asset_id = int(row[0])
        asset = self.store.get_asset(asset_id=self.selected_asset_id)
        if not asset:
            return
        mapping = {
            "Asset Tag": asset["asset_tag"],
            "Type": asset["type"],
            "Model": asset["model"],
            "Serial Number": asset["serial_number"],
            "Status": asset["status"],
            "Location": asset["location"],
            "Purchase Date": asset["purchase_date"],
            "Warranty End Date": asset["warranty_end_date"],
            "Notes": asset["notes"],
        }
        for label, value in mapping.items():
            self._set_field(self.asset_form[label], value)
        self.asset_history.delete(0, tk.END)
        for item in self.store.get_asset_history(asset_id=self.selected_asset_id):
            self.asset_history.insert(tk.END, f"{item['timestamp']} | {item['action']} | {item['details'] or ''}")

    def _set_rows(self, tree: ttk.Treeview, rows) -> None:
        tree.delete(*tree.get_children())
        for index, row in enumerate(rows):
            values = list("" if value is None else value for value in tuple(row))
            
            columns = tuple(tree["columns"])
            status_index = None
            if "status" in columns:
                status_index = columns.index("status")
            elif tree is self.inventory_tree and len(values) > 1:
                status_index = 1
            elif tree is self.report_tree and len(values) > 5:
                for i, col in enumerate(columns):
                    heading_text = tree.heading(col, "text").lower()
                    if "status" in heading_text:
                        status_index = i
                        break
            
            if status_index is not None and status_index < len(values):
                val = str(values[status_index]).strip()
                if val in ("In Store", "Assigned", "Issued", "Loaner", "Retired", "Pending Repair", "Active", "Exited"):
                    values[status_index] = f"● {val}"
            
            tags = ["even" if index % 2 else "odd"]
            status_tag = self._status_tag(tree, tuple(values))
            if status_tag:
                tags.append(status_tag)
            tree.insert("", tk.END, values=tuple(values), tags=tuple(tags))

    def _status_tag(self, tree: ttk.Treeview, values: tuple) -> str | None:
        columns = tuple(tree["columns"])
        status = ""
        if "status" in columns:
            status = str(values[columns.index("status")])
        elif tree is self.inventory_tree and len(values) > 1:
            status = str(values[1])
        elif tree is self.report_tree and len(values) > 5:
            status = str(values[5])
            
        normalized = status.replace("●", "").strip().lower()
        if normalized == "in store":
            return "status_store"
        if normalized == "assigned":
            return "status_assigned"
        if normalized == "loaner":
            return "status_loaner"
        if normalized in {"pending repair", "issue"}:
            return "status_repair"
        if normalized in {"retired", "exited"}:
            return "status_retired"
        return None

    def _sort_tree(self, tree: ttk.Treeview, column: str, descending: bool) -> None:
        def sort_value(item_id: str):
            value = tree.set(item_id, column)
            try:
                return int(value)
            except ValueError:
                return value.lower()

        rows = sorted(tree.get_children(""), key=sort_value, reverse=descending)
        for index, item_id in enumerate(rows):
            tree.move(item_id, "", index)
        tree.heading(column, command=lambda: self._sort_tree(tree, column, not descending))

    def _selected_row(self, tree: ttk.Treeview) -> tuple | None:
        selection = tree.selection()
        if not selection:
            return None
        return tree.item(selection[0], "values")

    def _clear_form(self, form: dict[str, ttk.Entry | ttk.Combobox]) -> None:
        for widget in form.values():
            if isinstance(widget, ttk.Combobox):
                widget.set("")
            else:
                widget.delete(0, tk.END)

    def _set_field(self, widget: ttk.Entry | ttk.Combobox, value) -> None:
        if isinstance(widget, ttk.Combobox):
            widget.set("" if value is None else str(value))
        else:
            widget.delete(0, tk.END)
            if value:
                widget.insert(0, str(value))


class ChecklistDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk, title: str, rows, primary: str, secondary: str) -> None:
        super().__init__(parent)
        self.title(title)
        self.geometry("450x500")
        self.selected_ids: list[int] = []
        self.location = "Floor"
        self.vars: list[tuple[int, tk.BooleanVar]] = []
        
        main_frame = ttk.Frame(self, padding=12)
        main_frame.pack(fill="both", expand=True)
        
        ttk.Label(main_frame, text="Assignment Location").pack(anchor="w")
        self.location_var = tk.StringVar(value="Floor")
        ttk.Combobox(main_frame, textvariable=self.location_var, values=ASSET_LOCATIONS, state="readonly").pack(
            fill="x", pady=(2, 10)
        )
        
        ttk.Label(main_frame, text="Select Assets to Assign").pack(anchor="w", pady=(0, 4))
        
        list_container = ttk.Frame(main_frame)
        list_container.pack(fill="both", expand=True, pady=(0, 12))
        
        canvas = tk.Canvas(list_container, borderwidth=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        def update_scroll_region(_event: tk.Event | None = None) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        def update_content_width(event: tk.Event) -> None:
            canvas.itemconfigure(window_id, width=event.width)

        def on_mousewheel(event: tk.Event) -> None:
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        scrollable_frame.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", update_content_width)
        canvas.bind("<Enter>", lambda _event: canvas.bind_all("<MouseWheel>", on_mousewheel))
        canvas.bind("<Leave>", lambda _event: canvas.unbind_all("<MouseWheel>"))
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        for row in rows:
            var = tk.BooleanVar()
            ttk.Checkbutton(
                scrollable_frame,
                text=f"{row[primary]} | {row[secondary]} | {row['status']} | {row['location']}",
                variable=var,
            ).pack(
                anchor="w", pady=2
            )
            self.vars.append((row["asset_id"], var))
            
        ttk.Button(main_frame, text="Assign Selected", command=self._done).pack(fill="x")

    def _done(self) -> None:
        self.selected_ids = [asset_id for asset_id, var in self.vars if var.get()]
        self.location = self.location_var.get() or "Floor"
        self.destroy()


class BulkDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent)
        self.title("Bulk Asset Intake")
        self.result: dict | None = None
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        self.fields = {}
        for label in (
            "Asset Type",
            "Quantity",
            "Starting Asset Tag",
            "Model",
            "Serial Number Prefix",
            "Location",
            "Purchase Date",
            "Warranty End Date",
            "Notes",
        ):
            ttk.Label(frame, text=label).pack(anchor="w", pady=(6, 2))
            if label == "Asset Type":
                entry = ttk.Combobox(frame, values=ASSET_TYPES, state="readonly")
                entry.set("Laptop")
            elif label == "Location":
                entry = ttk.Combobox(frame, values=ASSET_LOCATIONS, state="readonly")
                entry.set("Store Room")
            else:
                entry = ttk.Entry(frame)
            entry.pack(fill="x")
            self.fields[label] = entry
        ttk.Button(frame, text="Create Assets", command=self._done).pack(fill="x", pady=(12, 0))

    def _done(self) -> None:
        try:
            quantity = int(self.fields["Quantity"].get())
        except ValueError:
            messagebox.showerror("Invalid quantity", "Quantity must be a whole number.")
            return
        self.result = {
            "asset_type": self.fields["Asset Type"].get(),
            "quantity": quantity,
            "starting_asset_tag": self.fields["Starting Asset Tag"].get(),
            "model": self.fields["Model"].get(),
            "serial_number_prefix": self.fields["Serial Number Prefix"].get(),
            "location": self.fields["Location"].get() or "Store Room",
            "purchase_date": self.fields["Purchase Date"].get(),
            "warranty_end_date": self.fields["Warranty End Date"].get(),
            "notes": self.fields["Notes"].get(),
        }
        self.destroy()


class IssueDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk, available_assets) -> None:
        super().__init__(parent)
        self.title("Issue / Swap")
        self.result: dict | None = None
        self.available_assets = list(available_assets)
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Action").pack(anchor="w")
        self.action = tk.StringVar(value="repair")
        ttk.Combobox(frame, textvariable=self.action, values=("repair", "replace", "retire"), state="readonly").pack(
            fill="x", pady=(2, 8)
        )
        ttk.Label(frame, text="Replacement Asset").pack(anchor="w")
        self.replacement = tk.StringVar(value="")
        values = [""] + [f"{row['asset_id']} | {row['asset_tag']} | {row['type']} | {row['location']}" for row in self.available_assets]
        ttk.Combobox(frame, textvariable=self.replacement, values=values, state="readonly").pack(fill="x", pady=(2, 8))
        ttk.Button(frame, text="Apply", command=self._done).pack(fill="x", pady=(8, 0))

    def _done(self) -> None:
        new_asset_id = None
        if self.replacement.get():
            new_asset_id = int(self.replacement.get().split("|", 1)[0].strip())
        self.result = {"action_type": self.action.get(), "new_asset_id": new_asset_id}
        self.destroy()


if __name__ == "__main__":
    ITAMApp().mainloop()
