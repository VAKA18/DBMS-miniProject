"""
╔══════════════════════════════════════════════════════════════════╗
║         DISASTER RELIEF MANAGEMENT SYSTEM                        ║
║         DBMS Mini Project | Python + Tkinter + MySQL             ║
╚══════════════════════════════════════════════════════════════════╝

Features:
  - Dynamic table selection via ComboBox
  - Treeview-based data grid with sortable columns
  - Full CRUD: Insert, Update, Delete, View
  - Dynamic form that auto-adapts to any table schema
  - Search across all columns
  - Alternating row colors, status bar, record counter
  - Input validation with helpful error messages
  - Column-click sorting
"""

import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error

# ──────────────────────────────────────────────
#  THEME / COLOR PALETTE
# ──────────────────────────────────────────────
C = {
    "bg":            "#eef2f7",      # window background
    "card":          "#ffffff",      # card / panel background
    "border":        "#d1dbe8",      # subtle border

    "header_bg":     "#0f2d4a",      # top header bar
    "header_fg":     "#ffffff",

    "sidebar_bg":    "#1a4068",      # left accent stripe (unused but kept)

    "accent":        "#1a6fb5",      # primary blue
    "accent_dark":   "#155a94",
    "accent_light":  "#dbeafe",

    "success":       "#1a7a4a",      # green – insert
    "success_hover": "#156039",
    "danger":        "#b91c1c",      # red  – delete
    "danger_hover":  "#991b1b",
    "warning":       "#b45309",      # amber – clear/warn
    "warning_hover": "#92400e",

    "text":          "#1e2d3d",      # primary text
    "subtext":       "#64748b",      # secondary text
    "disabled_fg":   "#94a3b8",

    "tree_head":     "#1a6fb5",
    "tree_odd":      "#f8fafc",
    "tree_even":     "#ffffff",
    "tree_select":   "#bfdbfe",

    "status_ok":     "#4ade80",
    "status_err":    "#f87171",
}

# ──────────────────────────────────────────────
#  DATABASE CONFIG  –  edit to match your setup
# ──────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "Vaibhav1234@",
    "database": "DisasterRelief",
}


# ══════════════════════════════════════════════
#  DATABASE HELPER FUNCTIONS
# ══════════════════════════════════════════════

def get_connection():
    """Open and return a MySQL connection, or None on failure."""
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        messagebox.showerror("Connection Error",
                             f"Cannot connect to MySQL:\n\n{e}")
        return None


def db_get_tables():
    """Return a list of all table names in the configured database."""
    conn = get_connection()
    if not conn:
        return []
    try:
        cur = conn.cursor()
        cur.execute("SHOW TABLES")
        return [r[0] for r in cur.fetchall()]
    except Error as e:
        messagebox.showerror("Error", str(e))
        return []
    finally:
        conn.close()


def db_describe(table: str):
    """
    Return DESCRIBE output for *table*.
    Each tuple: (Field, Type, Null, Key, Default, Extra)
    """
    conn = get_connection()
    if not conn:
        return []
    try:
        cur = conn.cursor()
        cur.execute(f"DESCRIBE `{table}`")
        return cur.fetchall()
    except Error as e:
        messagebox.showerror("Describe Error", str(e))
        return []
    finally:
        conn.close()


def db_fetch(table: str, search: str = ""):
    """
    Fetch all rows from *table*.
    If *search* is given, filter rows where any column matches (CAST+LIKE).
    Returns (column_names_list, rows_list).
    """
    conn = get_connection()
    if not conn:
        return [], []
    try:
        cur = conn.cursor()
        if search.strip():
            # Get all column names first
            cur.execute(f"DESCRIBE `{table}`")
            cols = [r[0] for r in cur.fetchall()]
            conds = " OR ".join(f"CAST(`{c}` AS CHAR) LIKE %s" for c in cols)
            params = [f"%{search}%"] * len(cols)
            cur.execute(f"SELECT * FROM `{table}` WHERE {conds}", params)
        else:
            cur.execute(f"SELECT * FROM `{table}`")
        rows = cur.fetchall()
        col_names = [d[0] for d in cur.description]
        return col_names, rows
    except Error as e:
        messagebox.showerror("Fetch Error", str(e))
        return [], []
    finally:
        conn.close()


def db_insert(table: str, data: dict) -> bool:
    """INSERT a row. Returns True on success."""
    conn = get_connection()
    if not conn:
        return False
    try:
        cols = ", ".join(f"`{k}`" for k in data)
        ph   = ", ".join("%s" for _ in data)
        conn.cursor().execute(
            f"INSERT INTO `{table}` ({cols}) VALUES ({ph})",
            list(data.values())
        )
        conn.commit()
        return True
    except Error as e:
        messagebox.showerror("Insert Error", str(e))
        return False
    finally:
        conn.close()


def db_update(table: str, data: dict, pk_col: str, pk_val) -> bool:
    """UPDATE row where pk_col = pk_val. Returns True on success."""
    conn = get_connection()
    if not conn:
        return False
    try:
        set_clause = ", ".join(f"`{k}` = %s" for k in data)
        conn.cursor().execute(
            f"UPDATE `{table}` SET {set_clause} WHERE `{pk_col}` = %s",
            list(data.values()) + [pk_val]
        )
        conn.commit()
        return True
    except Error as e:
        messagebox.showerror("Update Error", str(e))
        return False
    finally:
        conn.close()


def db_delete(table: str, pk_col: str, pk_val) -> bool:
    """DELETE row where pk_col = pk_val. Returns True on success."""
    conn = get_connection()
    if not conn:
        return False
    try:
        conn.cursor().execute(
            f"DELETE FROM `{table}` WHERE `{pk_col}` = %s",
            [pk_val]
        )
        conn.commit()
        return True
    except Error as e:
        messagebox.showerror("Delete Error", str(e))
        return False
    finally:
        conn.close()


# ══════════════════════════════════════════════
#  MAIN APPLICATION CLASS
# ══════════════════════════════════════════════

class DisasterReliefApp:
    """Root application – builds and manages the entire GUI."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Disaster Relief Management System")
        self.root.geometry("1340x800")
        self.root.configure(bg=C["bg"])
        self.root.minsize(1000, 650)

        # ── State variables ──────────────────────
        self.current_table  = tk.StringVar()
        self.search_var     = tk.StringVar()
        self.columns_info   = []    # raw DESCRIBE rows
        self.pk_col         = None  # primary-key column name
        self.pk_auto        = False # is PK auto_increment?
        self.entry_widgets  = {}    # {col_name: Entry/Text/Combobox}
        self.selected_pk_val = None # PK of the currently selected row

        self._apply_styles()
        self._build_header()
        self._build_toolbar()
        self._build_workspace()
        self._build_statusbar()

        self._load_tables()

    # ─────────────────────────────────────────
    #  TTK STYLE CONFIGURATION
    # ─────────────────────────────────────────

    def _apply_styles(self):
        s = ttk.Style()
        s.theme_use("clam")

        # ── Treeview ──
        s.configure("Data.Treeview",
                    background=C["card"],
                    foreground=C["text"],
                    rowheight=30,
                    fieldbackground=C["card"],
                    borderwidth=0,
                    font=("Segoe UI", 10))
        s.configure("Data.Treeview.Heading",
                    background=C["tree_head"],
                    foreground="#ffffff",
                    font=("Segoe UI", 10, "bold"),
                    relief="flat",
                    padding=6)
        s.map("Data.Treeview",
              background=[("selected", C["tree_select"])],
              foreground=[("selected", C["text"])])
        s.map("Data.Treeview.Heading",
              background=[("active", C["accent_dark"])])

        # ── Entry / Combobox / Separator ──
        s.configure("TEntry",    padding=5, relief="flat")
        s.configure("TCombobox", padding=5)
        s.configure("TSeparator", background=C["border"])

    # ─────────────────────────────────────────
    #  HEADER BAR
    # ─────────────────────────────────────────

    def _build_header(self):
        hdr = tk.Frame(self.root, bg=C["header_bg"], height=62)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)

        # App title
        tk.Label(hdr,
                 text="🚨  Disaster Relief Management System",
                 font=("Segoe UI", 16, "bold"),
                 bg=C["header_bg"], fg=C["header_fg"]
                 ).pack(side=tk.LEFT, padx=20, pady=14)

        # Right info block
        rframe = tk.Frame(hdr, bg=C["header_bg"])
        rframe.pack(side=tk.RIGHT, padx=20, pady=10)

        tk.Label(rframe,
                 text=f"DB: {DB_CONFIG['database']}  |  Host: {DB_CONFIG['host']}",
                 font=("Segoe UI", 9),
                 bg=C["header_bg"], fg="#94a3b8"
                 ).pack(anchor="e")

        self.lbl_conn = tk.Label(rframe,
                                  text="● Connected",
                                  font=("Segoe UI", 10, "bold"),
                                  bg=C["header_bg"], fg=C["status_ok"])
        self.lbl_conn.pack(anchor="e")

    # ─────────────────────────────────────────
    #  TOOLBAR  (table selector + search)
    # ─────────────────────────────────────────

    def _build_toolbar(self):
        bar = tk.Frame(self.root, bg=C["card"],
                        highlightthickness=1,
                        highlightbackground=C["border"])
        bar.pack(fill=tk.X, padx=10, pady=(8, 0))

        inner = tk.Frame(bar, bg=C["card"])
        inner.pack(fill=tk.X, padx=14, pady=9)

        # ── Table selector ──
        self._label(inner, "📂  Table:").pack(side=tk.LEFT, padx=(0, 6))

        self.combo_table = ttk.Combobox(
            inner, textvariable=self.current_table,
            state="readonly", width=24, font=("Segoe UI", 11))
        self.combo_table.pack(side=tk.LEFT)
        self.combo_table.bind("<<ComboboxSelected>>", self._on_table_select)

        self._btn(inner, "⟳  Refresh", self._refresh, C["accent"]
                  ).pack(side=tk.LEFT, padx=(10, 0))

        # ── Divider ──
        ttk.Separator(inner, orient="vertical").pack(
            side=tk.LEFT, fill=tk.Y, padx=18, pady=2)

        # ── Search ──
        self._label(inner, "🔍  Search:").pack(side=tk.LEFT, padx=(0, 6))

        self.entry_search = ttk.Entry(
            inner, textvariable=self.search_var,
            width=30, font=("Segoe UI", 11))
        self.entry_search.pack(side=tk.LEFT)
        self.entry_search.bind("<Return>", lambda _: self._search())

        self._btn(inner, "Search",   self._search,       C["accent"]
                  ).pack(side=tk.LEFT, padx=(8, 4))
        self._btn(inner, "✕ Clear",  self._clear_search, C["warning"]
                  ).pack(side=tk.LEFT)

        # ── Record counter (far right) ──
        self.lbl_count = tk.Label(
            inner, text="", font=("Segoe UI", 10, "italic"),
            bg=C["card"], fg=C["subtext"])
        self.lbl_count.pack(side=tk.RIGHT, padx=4)

    # ─────────────────────────────────────────
    #  WORKSPACE  (Treeview + Form Panel)
    # ─────────────────────────────────────────

    def _build_workspace(self):
        ws = tk.Frame(self.root, bg=C["bg"])
        ws.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        # Left: data grid
        self._build_datagrid(ws)
        # Right: input form
        self._build_formpanel(ws)

    # ── Data Grid ──

    def _build_datagrid(self, parent):
        card = tk.Frame(parent, bg=C["card"],
                         highlightthickness=1,
                         highlightbackground=C["border"])
        card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        # Card header
        ch = tk.Frame(card, bg=C["tree_head"], height=38)
        ch.pack(fill=tk.X)
        ch.pack_propagate(False)
        tk.Label(ch, text="📋  Records",
                 font=("Segoe UI", 11, "bold"),
                 bg=C["tree_head"], fg="#ffffff"
                 ).pack(side=tk.LEFT, padx=14, pady=8)

        self.lbl_table_name = tk.Label(
            ch, text="",
            font=("Segoe UI", 10),
            bg=C["tree_head"], fg="#93c5fd")
        self.lbl_table_name.pack(side=tk.RIGHT, padx=14, pady=8)

        # Treeview + scrollbars inside a grid frame
        grid = tk.Frame(card, bg=C["card"])
        grid.pack(fill=tk.BOTH, expand=True)
        grid.grid_rowconfigure(0, weight=1)
        grid.grid_columnconfigure(0, weight=1)

        vsb = ttk.Scrollbar(grid, orient="vertical")
        hsb = ttk.Scrollbar(grid, orient="horizontal")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self.tree = ttk.Treeview(
            grid,
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set,
            selectmode="browse",
            style="Data.Treeview")
        self.tree.grid(row=0, column=0, sticky="nsew")

        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)

        # Alternating row colours + selection
        self.tree.tag_configure("odd",  background=C["tree_odd"])
        self.tree.tag_configure("even", background=C["tree_even"])
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    # ── Form Panel ──

    def _build_formpanel(self, parent):
        card = tk.Frame(parent, bg=C["card"], width=318,
                         highlightthickness=1,
                         highlightbackground=C["border"])
        card.pack(side=tk.RIGHT, fill=tk.Y)
        card.pack_propagate(False)

        # Card header
        fh = tk.Frame(card, bg=C["accent"], height=38)
        fh.pack(fill=tk.X)
        fh.pack_propagate(False)
        tk.Label(fh, text="📝  Record Form",
                 font=("Segoe UI", 11, "bold"),
                 bg=C["accent"], fg="#ffffff"
                 ).pack(side=tk.LEFT, padx=14, pady=8)

        # Scrollable field area
        canvas = tk.Canvas(card, bg=C["card"], highlightthickness=0)
        fscroll = ttk.Scrollbar(card, orient="vertical", command=canvas.yview)
        self.form_frame = tk.Frame(canvas, bg=C["card"])
        self.form_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.form_frame, anchor="nw")
        canvas.configure(yscrollcommand=fscroll.set)
        
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        # CRUD buttons at bottom (pack before canvas so they stay visible)
        btn_area = tk.Frame(card, bg=C["card"], padx=10, pady=8)
        btn_area.pack(side=tk.BOTTOM, fill=tk.X)
        ttk.Separator(card, orient="horizontal").pack(
            side=tk.BOTTOM, fill=tk.X)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        fscroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Four CRUD buttons
        for text, cmd, color in [
            ("➕  Insert Record",  self._do_insert, C["success"]),
            ("✏️  Update Record",  self._do_update, C["accent"]),
            ("🗑️  Delete Record",  self._do_delete, C["danger"]),
            ("🔄  Clear Form",     self._clear_form, C["warning"]),
        ]:
            tk.Button(btn_area, text=text, command=cmd,
                      bg=color, fg="#ffffff",
                      font=("Segoe UI", 10, "bold"),
                      relief="flat", cursor="hand2",
                      activebackground=C["accent_dark"],
                      activeforeground="#ffffff",
                      pady=7
                      ).pack(fill=tk.X, pady=3)

        # Initial placeholder
        self.lbl_placeholder = tk.Label(
            self.form_frame,
            text="← Select a table\n   to load the form",
            font=("Segoe UI", 12),
            bg=C["card"], fg=C["subtext"], justify="left")
        self.lbl_placeholder.pack(padx=20, pady=50)

    # ─────────────────────────────────────────
    #  STATUS BAR
    # ─────────────────────────────────────────

    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=C["header_bg"], height=26)
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        bar.pack_propagate(False)

        self.lbl_status = tk.Label(
            bar, text="  Ready",
            font=("Segoe UI", 9),
            bg=C["header_bg"], fg="#94a3b8", anchor="w")
        self.lbl_status.pack(side=tk.LEFT, padx=10, fill=tk.Y)

        tk.Label(bar,
                 text="Disaster Relief Management System  v1.0",
                 font=("Segoe UI", 9),
                 bg=C["header_bg"], fg="#475569"
                 ).pack(side=tk.RIGHT, padx=12)

    # ─────────────────────────────────────────
    #  SMALL WIDGET FACTORIES
    # ─────────────────────────────────────────

    def _label(self, parent, text):
        return tk.Label(parent, text=text,
                        font=("Segoe UI", 11, "bold"),
                        bg=C["card"], fg=C["text"])

    def _btn(self, parent, text, cmd, color):
        return tk.Button(parent, text=text, command=cmd,
                         bg=color, fg="#ffffff",
                         font=("Segoe UI", 10, "bold"),
                         relief="flat", cursor="hand2",
                         padx=12, pady=5,
                         activebackground=C["accent_dark"],
                         activeforeground="#ffffff")

    # ─────────────────────────────────────────
    #  TABLE LOADING
    # ─────────────────────────────────────────

    def _load_tables(self):
        """Populate the table ComboBox; select first table."""
        tables = db_get_tables()
        if tables:
            self.combo_table["values"] = tables
            self.combo_table.current(0)
            self._on_table_select()
            self._status(f"Loaded {len(tables)} tables from '{DB_CONFIG['database']}'")
        else:
            self.lbl_conn.config(text="● Disconnected", fg=C["status_err"])
            self._status("ERROR: Could not load tables – check DB connection")

    # ─────────────────────────────────────────
    #  TABLE SELECTION HANDLER
    # ─────────────────────────────────────────

    def _on_table_select(self, _event=None):
        """Called whenever the user picks a different table."""
        table = self.current_table.get()
        if not table:
            return

        self.lbl_table_name.config(text=f"[ {table} ]")
        self.selected_pk_val = None
        self.search_var.set("")

        # Load schema
        self.columns_info = db_describe(table)

        # Identify primary key
        self.pk_col  = None
        self.pk_auto = False
        for col in self.columns_info:
            if col[3] == "PRI":
                self.pk_col  = col[0]
                self.pk_auto = "auto_increment" in col[5].lower()
                break

        # Rebuild input form
        self._rebuild_form()

        # Load and display records
        self._load_records()
        self._status(f"Table '{table}' selected  —  {len(self.columns_info)} columns")

    # ─────────────────────────────────────────
    #  RECORD LOADING INTO TREEVIEW
    # ─────────────────────────────────────────

    def _load_records(self, search: str = ""):
        """Fetch rows and display in Treeview."""
        table = self.current_table.get()
        if not table:
            return

        col_names, rows = db_fetch(table, search)

        # Clear tree
        self.tree.delete(*self.tree.get_children())

        # Setup columns
        self.tree["columns"] = col_names
        self.tree["show"]    = "headings"
        for col in col_names:
            w = max(110, len(col) * 11)
            self.tree.heading(col, text=col, anchor="w",
                              command=lambda c=col: self._sort_col(c, False))
            self.tree.column(col, width=w, minwidth=70, anchor="w")

        # Insert rows
        for i, row in enumerate(rows):
            tag = "odd" if i % 2 == 0 else "even"
            vals = tuple("" if v is None else str(v) for v in row)
            self.tree.insert("", "end", values=vals, tags=(tag,))

        # Update counter
        n = len(rows)
        self.lbl_count.config(
            text=f"{n} record{'s' if n != 1 else ''}"
        )

    # ─────────────────────────────────────────
    #  DYNAMIC FORM BUILDER
    # ─────────────────────────────────────────

    def _rebuild_form(self):
        """Destroy all form widgets and recreate them for current table."""
        for w in self.form_frame.winfo_children():
            w.destroy()
        self.entry_widgets = {}

        if not self.columns_info:
            return

        # Form heading
        tk.Label(self.form_frame,
                 text=self.current_table.get(),
                 font=("Segoe UI", 12, "bold"),
                 bg=C["card"], fg=C["accent"]
                 ).pack(anchor="w", padx=14, pady=(14, 2))

        ttk.Separator(self.form_frame).pack(fill=tk.X, padx=10, pady=(0, 8))

        for col in self.columns_info:
            field_name = col[0]
            field_type = col[1].lower()
            is_nullable = (col[2] == "YES")
            is_pk       = (col[3] == "PRI")
            is_auto     = ("auto_increment" in col[5].lower())

            # Outer field frame
            ff = tk.Frame(self.form_frame, bg=C["card"])
            ff.pack(fill=tk.X, padx=14, pady=(4, 0))

            # Label text with visual indicators
            lbl_parts = [field_name]
            if is_pk:      lbl_parts.append(" 🔑")
            if not is_nullable and not is_auto:
                lbl_parts.append(" *")

            lbl_fg = C["accent"] if is_pk else C["text"]
            tk.Label(ff,
                     text="".join(lbl_parts),
                     font=("Segoe UI", 9, "bold"),
                     bg=C["card"], fg=lbl_fg, anchor="w"
                     ).pack(anchor="w")

            # ── Widget selection by column type ──

            if "enum" in field_type:
                # Parse enum('a','b','c') → ['a','b','c']
                raw = field_type[field_type.index("(") + 1 : field_type.rindex(")")]
                choices = [v.strip("'\" ") for v in raw.split(",")]
                var = tk.StringVar()
                w = ttk.Combobox(ff, textvariable=var,
                                  values=choices, state="readonly",
                                  font=("Segoe UI", 10))
                w.pack(fill=tk.X, ipady=3)
                w._var = var
                self.entry_widgets[field_name] = w

            elif any(t in field_type for t in ("text", "longtext", "mediumtext")):
                w = tk.Text(ff, height=3, font=("Segoe UI", 10),
                             relief="solid", bd=1, bg="#f8fafc",
                             wrap="word", padx=4, pady=4)
                w.pack(fill=tk.X)
                self.entry_widgets[field_name] = w

            else:
                var = tk.StringVar()
                entry = ttk.Entry(ff, textvariable=var,
                                   font=("Segoe UI", 10))
                entry.pack(fill=tk.X, ipady=3)
                entry._var = var
                self.entry_widgets[field_name] = entry

                # Type hint below the field
                hint = self._type_hint(field_type)
                if hint:
                    tk.Label(ff, text=hint,
                              font=("Segoe UI", 8),
                              bg=C["card"], fg=C["subtext"]
                              ).pack(anchor="w")

            # Disable auto-increment PK (read-only display only)
            if is_auto and is_pk:
                widget = self.entry_widgets[field_name]
                try:
                    widget.config(state="disabled")
                except tk.TclError:
                    pass

        # Legend
        tk.Label(self.form_frame,
                 text="  🔑 Primary Key     * Required",
                 font=("Segoe UI", 8, "italic"),
                 bg=C["card"], fg=C["subtext"]
                 ).pack(anchor="w", padx=14, pady=(8, 12))

    @staticmethod
    def _type_hint(col_type: str) -> str:
        """Return a small hint string for common column types."""
        if "int" in col_type:                            return "Integer"
        if any(t in col_type for t in ("decimal","float","double","numeric")):
            return "Decimal  e.g. 12.50"
        if "datetime" in col_type or "timestamp" in col_type:
            return "YYYY-MM-DD HH:MM:SS"
        if "date" in col_type:                           return "YYYY-MM-DD"
        if "time" in col_type:                           return "HH:MM:SS"
        return ""

    # ─────────────────────────────────────────
    #  ROW SELECTION  →  populate form
    # ─────────────────────────────────────────

    def _on_row_select(self, _event=None):
        """Fill form fields when the user clicks a Treeview row."""
        sel = self.tree.selection()
        if not sel:
            return

        values    = self.tree.item(sel[0], "values")
        col_names = list(self.tree["columns"])

        # Store the PK value for update / delete
        if self.pk_col and self.pk_col in col_names:
            self.selected_pk_val = values[col_names.index(self.pk_col)]

        # Populate each widget
        for i, col_name in enumerate(col_names):
            if col_name not in self.entry_widgets:
                continue
            widget = self.entry_widgets[col_name]
            val    = values[i] if i < len(values) else ""

            # Temporarily enable to allow setting value
            try:
                widget.config(state="normal")
            except tk.TclError:
                pass

            if isinstance(widget, tk.Text):
                widget.delete("1.0", "end")
                widget.insert("1.0", val)
            elif isinstance(widget, ttk.Combobox):
                widget.set(val)
            else:
                widget._var.set(val)

        # Re-disable auto-increment PK
        self._redisable_auto_pk()

    def _redisable_auto_pk(self):
        """Disable auto-increment PK field (it's for display only)."""
        for col in self.columns_info:
            if col[3] == "PRI" and "auto_increment" in col[5].lower():
                w = self.entry_widgets.get(col[0])
                if w:
                    try:
                        w.config(state="disabled")
                    except tk.TclError:
                        pass

    # ─────────────────────────────────────────
    #  FORM DATA COLLECTION + VALIDATION
    # ─────────────────────────────────────────

    def _collect_form(self, skip_auto_pk: bool = False):
        """
        Read all form fields and return a dict {col: value}.
        Returns None if required-field validation fails.
        *skip_auto_pk* – omit auto-increment PK columns (used for INSERT).
        """
        data = {}
        for col in self.columns_info:
            name        = col[0]
            is_nullable = (col[2] == "YES")
            is_pk       = (col[3] == "PRI")
            is_auto     = ("auto_increment" in col[5].lower())

            # Skip auto-increment PK when inserting
            if skip_auto_pk and is_pk and is_auto:
                continue

            widget = self.entry_widgets.get(name)
            if widget is None:
                continue

            # Get raw value
            if isinstance(widget, tk.Text):
                val = widget.get("1.0", "end").strip()
            elif isinstance(widget, ttk.Combobox):
                val = widget.get().strip()
            else:
                val = widget._var.get().strip()

            # Validate required fields
            if not val and not is_nullable and not (is_pk and is_auto):
                messagebox.showwarning(
                    "Validation Error",
                    f"Field  '{name}'  is required and cannot be empty.")
                return None

            data[name] = val if val else None

        return data

    # ─────────────────────────────────────────
    #  CRUD  –  INSERT
    # ─────────────────────────────────────────

    def _do_insert(self):
        table = self.current_table.get()
        if not table:
            messagebox.showwarning("No Table", "Please select a table first.")
            return

        data = self._collect_form(skip_auto_pk=True)
        if data is None:
            return

        # Drop None values so DB defaults apply
        payload = {k: v for k, v in data.items() if v is not None}
        if not payload:
            messagebox.showwarning("Empty Form", "Please fill in at least one field.")
            return

        if db_insert(table, payload):
            messagebox.showinfo("✅ Success",
                                f"Record inserted into  '{table}'  successfully!")
            self._clear_form()
            self._load_records()
            self._status(f"INSERT → '{table}'  succeeded")

    # ─────────────────────────────────────────
    #  CRUD  –  UPDATE
    # ─────────────────────────────────────────

    def _do_update(self):
        table = self.current_table.get()
        if not table:
            messagebox.showwarning("No Table", "Please select a table first.")
            return
        if not self.selected_pk_val:
            messagebox.showwarning("No Selection",
                                   "Please click a row in the table to select a record.")
            return
        if not self.pk_col:
            messagebox.showwarning("No PK",
                                   "Cannot update: no primary key found in this table.")
            return

        data = self._collect_form(skip_auto_pk=False)
        if data is None:
            return

        # Exclude PK from SET clause
        update_payload = {k: v for k, v in data.items() if k != self.pk_col}
        if not update_payload:
            messagebox.showwarning("Nothing to Update", "No fields to update.")
            return

        if not messagebox.askyesno(
                "Confirm Update",
                f"Update record where  {self.pk_col} = {self.selected_pk_val}?"):
            return

        if db_update(table, update_payload, self.pk_col, self.selected_pk_val):
            messagebox.showinfo("✅ Success", "Record updated successfully!")
            self._load_records()
            self._status(
                f"UPDATE → '{table}'  where {self.pk_col}={self.selected_pk_val}"
            )

    # ─────────────────────────────────────────
    #  CRUD  –  DELETE
    # ─────────────────────────────────────────

    def _do_delete(self):
        table = self.current_table.get()
        if not table:
            messagebox.showwarning("No Table", "Please select a table first.")
            return
        if not self.selected_pk_val:
            messagebox.showwarning("No Selection",
                                   "Please click a row in the table to select a record.")
            return
        if not self.pk_col:
            messagebox.showwarning("No PK",
                                   "Cannot delete: no primary key found in this table.")
            return

        if not messagebox.askyesno(
                "⚠️  Confirm Delete",
                f"Permanently delete record where\n"
                f"  {self.pk_col} = {self.selected_pk_val}\n\n"
                "This action CANNOT be undone!"):
            return

        if db_delete(table, self.pk_col, self.selected_pk_val):
            messagebox.showinfo("✅ Success", "Record deleted successfully!")
            self._clear_form()
            self._load_records()
            self._status(
                f"DELETE → '{table}'  where {self.pk_col}={self.selected_pk_val}"
            )

    # ─────────────────────────────────────────
    #  CLEAR FORM
    # ─────────────────────────────────────────

    def _clear_form(self):
        """Reset all form fields and deselect the Treeview row."""
        self.selected_pk_val = None
        sel = self.tree.selection()
        if sel:
            self.tree.selection_remove(sel)

        for col in self.columns_info:
            name    = col[0]
            is_auto = ("auto_increment" in col[5].lower())
            is_pk   = (col[3] == "PRI")
            widget  = self.entry_widgets.get(name)
            if not widget:
                continue

            # Enable before clearing
            try:
                widget.config(state="normal")
            except tk.TclError:
                pass

            if isinstance(widget, tk.Text):
                widget.delete("1.0", "end")
            elif isinstance(widget, ttk.Combobox):
                widget.set("")
            else:
                widget._var.set("")

        self._redisable_auto_pk()

    # ─────────────────────────────────────────
    #  SEARCH & REFRESH
    # ─────────────────────────────────────────

    def _search(self):
        if not self.current_table.get():
            messagebox.showwarning("No Table", "Please select a table first.")
            return
        term = self.search_var.get().strip()
        self._load_records(search=term)
        self._status(f"Search: '{term}'  in '{self.current_table.get()}'")

    def _clear_search(self):
        self.search_var.set("")
        self._load_records()
        self._status("Search cleared")

    def _refresh(self):
        self.search_var.set("")
        self._on_table_select()
        self._status(f"Refreshed  '{self.current_table.get()}'")

    # ─────────────────────────────────────────
    #  COLUMN SORT (click heading to sort)
    # ─────────────────────────────────────────

    def _sort_col(self, col: str, reverse: bool):
        """Sort Treeview rows by the clicked column."""
        data = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        try:
            data.sort(key=lambda x: (float(x[0]) if x[0] else 0), reverse=reverse)
        except ValueError:
            data.sort(key=lambda x: x[0].lower(), reverse=reverse)

        for idx, (_, iid) in enumerate(data):
            self.tree.move(iid, "", idx)
            self.tree.item(iid, tags=("odd" if idx % 2 == 0 else "even",))

        # Toggle next click direction
        self.tree.heading(col, command=lambda: self._sort_col(col, not reverse))

    # ─────────────────────────────────────────
    #  STATUS BAR HELPER
    # ─────────────────────────────────────────

    def _status(self, msg: str):
        self.lbl_status.config(text=f"  {msg}")


# ══════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════

def main():
    root = tk.Tk()
    # App icon (silently skip if not available)
    try:
        root.iconbitmap("icon.ico")
    except Exception:
        pass
    app = DisasterReliefApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()