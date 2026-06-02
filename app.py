"""
Personal Expense Tracker - Desktop App
Run: python app.py
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
import json
from datetime import datetime, date
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")

# ─── Database Setup ───────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('income','expense'))
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            date           TEXT NOT NULL,
            amount         REAL NOT NULL,
            type           TEXT NOT NULL CHECK(type IN ('income','expense')),
            category_id    INTEGER REFERENCES categories(id),
            payment_method TEXT,
            note           TEXT
        );
        CREATE TABLE IF NOT EXISTS budgets (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER REFERENCES categories(id),
            amount      REAL NOT NULL
        );
    """)
    # Seed default categories
    c.execute("SELECT COUNT(*) FROM categories")
    if c.fetchone()[0] == 0:
        defaults = [
            ("Salary","income"),("Freelance","income"),("Investment","income"),
            ("Food","expense"),("Transport","expense"),("Utilities","expense"),
            ("Entertainment","expense"),("Health","expense"),("Shopping","expense"),
            ("Rent","expense"),("Education","expense"),("Other","expense"),
        ]
        c.executemany("INSERT INTO categories (name,type) VALUES (?,?)", defaults)
    conn.commit()
    conn.close()

def get_conn(): return sqlite3.connect(DB_PATH)

# ─── Main Application ─────────────────────────────────────────────────────────
class ExpenseTracker(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("💰 Personal Expense Tracker")
        self.geometry("1100x680")
        self.configure(bg="#1e1e2e")
        self.resizable(True, True)
        self._build_ui()
        self._load_transactions()

    def _build_ui(self):
        # ── Top bar
        top = tk.Frame(self, bg="#181825", pady=10)
        top.pack(fill="x")
        tk.Label(top, text="💰 Personal Expense Tracker", font=("Segoe UI",18,"bold"),
                 bg="#181825", fg="#cdd6f4").pack(side="left", padx=20)

        # Summary frame
        self.sum_frame = tk.Frame(top, bg="#181825")
        self.sum_frame.pack(side="right", padx=20)
        self.lbl_income  = tk.Label(self.sum_frame, text="Income: ₹0", font=("Segoe UI",11),
                                    bg="#181825", fg="#a6e3a1")
        self.lbl_expense = tk.Label(self.sum_frame, text="Expense: ₹0", font=("Segoe UI",11),
                                    bg="#181825", fg="#f38ba8")
        self.lbl_balance = tk.Label(self.sum_frame, text="Balance: ₹0", font=("Segoe UI",11,"bold"),
                                    bg="#181825", fg="#89b4fa")
        self.lbl_income.pack(side="left", padx=10)
        self.lbl_expense.pack(side="left", padx=10)
        self.lbl_balance.pack(side="left", padx=10)

        # ── Main area
        main = tk.Frame(self, bg="#1e1e2e")
        main.pack(fill="both", expand=True, padx=15, pady=10)

        # Left: Add form
        form_frame = tk.LabelFrame(main, text=" ➕ Add Transaction ", font=("Segoe UI",10,"bold"),
                                   bg="#1e1e2e", fg="#cdd6f4", bd=1, relief="solid")
        form_frame.pack(side="left", fill="y", padx=(0,10), pady=5)

        fields = [("Date (YYYY-MM-DD)","date_var"),("Amount","amount_var"),
                  ("Note","note_var"),("Payment Method","method_var")]
        self.date_var   = tk.StringVar(value=date.today().isoformat())
        self.amount_var = tk.StringVar()
        self.note_var   = tk.StringVar()
        self.method_var = tk.StringVar(value="Cash")

        for lbl, var in fields:
            tk.Label(form_frame, text=lbl, bg="#1e1e2e", fg="#a6adc8",
                     font=("Segoe UI",9)).pack(anchor="w", padx=12, pady=(8,0))
            tk.Entry(form_frame, textvariable=getattr(self,var), width=24,
                     bg="#313244", fg="#cdd6f4", insertbackground="#cdd6f4",
                     relief="flat", font=("Segoe UI",10)).pack(padx=12)

        tk.Label(form_frame, text="Type", bg="#1e1e2e", fg="#a6adc8",
                 font=("Segoe UI",9)).pack(anchor="w", padx=12, pady=(8,0))
        self.type_var = tk.StringVar(value="expense")
        type_frame = tk.Frame(form_frame, bg="#1e1e2e")
        type_frame.pack(padx=12, anchor="w")
        for t in ("expense","income"):
            tk.Radiobutton(type_frame, text=t.capitalize(), variable=self.type_var, value=t,
                           bg="#1e1e2e", fg="#cdd6f4", selectcolor="#313244",
                           activebackground="#1e1e2e", command=self._refresh_cats).pack(side="left")

        tk.Label(form_frame, text="Category", bg="#1e1e2e", fg="#a6adc8",
                 font=("Segoe UI",9)).pack(anchor="w", padx=12, pady=(8,0))
        self.cat_var = tk.StringVar()
        self.cat_combo = ttk.Combobox(form_frame, textvariable=self.cat_var, width=22, state="readonly")
        self.cat_combo.pack(padx=12)
        self._refresh_cats()

        btn_frame = tk.Frame(form_frame, bg="#1e1e2e")
        btn_frame.pack(pady=15)
        tk.Button(btn_frame, text="Add", width=10, bg="#89b4fa", fg="#1e1e2e",
                  font=("Segoe UI",10,"bold"), relief="flat", cursor="hand2",
                  command=self._add_transaction).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Delete", width=10, bg="#f38ba8", fg="#1e1e2e",
                  font=("Segoe UI",10,"bold"), relief="flat", cursor="hand2",
                  command=self._delete_transaction).pack(side="left", padx=5)

        # Export buttons
        exp_frame = tk.Frame(form_frame, bg="#1e1e2e")
        exp_frame.pack(pady=5)
        tk.Button(exp_frame, text="Export CSV", bg="#a6e3a1", fg="#1e1e2e",
                  font=("Segoe UI",9), relief="flat", cursor="hand2",
                  command=self._export_csv).pack(side="left", padx=4)
        tk.Button(exp_frame, text="Import CSV", bg="#fab387", fg="#1e1e2e",
                  font=("Segoe UI",9), relief="flat", cursor="hand2",
                  command=self._import_csv).pack(side="left", padx=4)

        # ── Filter bar above table
        right = tk.Frame(main, bg="#1e1e2e")
        right.pack(side="left", fill="both", expand=True)

        filter_frame = tk.Frame(right, bg="#1e1e2e")
        filter_frame.pack(fill="x", pady=(0,8))
        tk.Label(filter_frame, text="🔍 Search:", bg="#1e1e2e", fg="#a6adc8").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self._load_transactions())
        tk.Entry(filter_frame, textvariable=self.search_var, width=20,
                 bg="#313244", fg="#cdd6f4", insertbackground="#cdd6f4",
                 relief="flat").pack(side="left", padx=6)

        tk.Label(filter_frame, text="Filter:", bg="#1e1e2e", fg="#a6adc8").pack(side="left", padx=(10,0))
        self.filter_var = tk.StringVar(value="All")
        ttk.Combobox(filter_frame, textvariable=self.filter_var,
                     values=["All","income","expense"], width=10, state="readonly"
                     ).pack(side="left", padx=4)
        self.filter_var.trace("w", lambda *a: self._load_transactions())

        # ── Transaction table
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#313244", foreground="#cdd6f4",
                        fieldbackground="#313244", rowheight=28, font=("Segoe UI",10))
        style.configure("Treeview.Heading", background="#45475a", foreground="#cdd6f4",
                        font=("Segoe UI",10,"bold"))
        style.map("Treeview", background=[("selected","#89b4fa")], foreground=[("selected","#1e1e2e")])

        cols = ("ID","Date","Type","Category","Amount","Method","Note")
        self.tree = ttk.Treeview(right, columns=cols, show="headings", height=20)
        widths   = [40,110,80,120,90,100,200]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, anchor="center" if col!="Note" else "w")
        self.tree.tag_configure("income",  background="#1e3a2f")
        self.tree.tag_configure("expense", background="#3a1e2f")

        vsb = ttk.Scrollbar(right, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _refresh_cats(self):
        conn = get_conn()
        cats = [r[0] for r in conn.execute(
            "SELECT name FROM categories WHERE type=? ORDER BY name",
            (self.type_var.get(),)).fetchall()]
        conn.close()
        self.cat_combo["values"] = cats
        if cats: self.cat_combo.set(cats[0])

    def _load_transactions(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        conn = get_conn()
        q = """SELECT t.id, t.date, t.type, c.name, t.amount, t.payment_method, t.note
               FROM transactions t LEFT JOIN categories c ON t.category_id=c.id
               WHERE 1=1"""
        params = []
        if self.filter_var.get() != "All":
            q += " AND t.type=?"; params.append(self.filter_var.get())
        kw = self.search_var.get().strip()
        if kw:
            q += " AND (t.note LIKE ? OR c.name LIKE ?)"; params += [f"%{kw}%",f"%{kw}%"]
        q += " ORDER BY t.date DESC"
        rows = conn.execute(q, params).fetchall()
        income = expense = 0
        for r in rows:
            tag = r[2]
            amount_str = f"₹{r[4]:,.2f}"
            self.tree.insert("", "end", values=(r[0],r[1],r[2],r[3] or "",amount_str,r[5] or "",r[6] or ""), tags=(tag,))
            if r[2]=="income":  income  += r[4]
            else:               expense += r[4]
        conn.close()
        self.lbl_income.config( text=f"Income: ₹{income:,.2f}")
        self.lbl_expense.config(text=f"Expense: ₹{expense:,.2f}")
        bal = income - expense
        self.lbl_balance.config(text=f"Balance: ₹{bal:,.2f}",
                                fg="#a6e3a1" if bal>=0 else "#f38ba8")

    def _add_transaction(self):
        try:
            amt = float(self.amount_var.get())
            dt  = self.date_var.get().strip()
            datetime.strptime(dt, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Error", "Invalid amount or date (use YYYY-MM-DD)."); return
        conn = get_conn()
        cat_id = conn.execute("SELECT id FROM categories WHERE name=? AND type=?",
                               (self.cat_var.get(), self.type_var.get())).fetchone()
        conn.execute(
            "INSERT INTO transactions (date,amount,type,category_id,payment_method,note) VALUES (?,?,?,?,?,?)",
            (dt, amt, self.type_var.get(), cat_id[0] if cat_id else None,
             self.method_var.get(), self.note_var.get()))
        conn.commit(); conn.close()
        self.amount_var.set(""); self.note_var.set("")
        self._load_transactions()

    def _delete_transaction(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Warning","Select a row first."); return
        if not messagebox.askyesno("Confirm","Delete selected transaction?"): return
        tid = self.tree.item(sel[0])["values"][0]
        conn = get_conn()
        conn.execute("DELETE FROM transactions WHERE id=?", (tid,))
        conn.commit(); conn.close()
        self._load_transactions()

    def _export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv",
               filetypes=[("CSV","*.csv")], title="Export to CSV")
        if not path: return
        conn = get_conn()
        rows = conn.execute("""SELECT t.date,t.type,c.name,t.amount,t.payment_method,t.note
                               FROM transactions t LEFT JOIN categories c ON t.category_id=c.id
                               ORDER BY t.date DESC""").fetchall()
        conn.close()
        with open(path,"w",newline="",encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["date","type","category","amount","payment_method","note"])
            w.writerows(rows)
        messagebox.showinfo("Done", f"Exported {len(rows)} rows to {path}")

    def _import_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV","*.csv")], title="Import CSV")
        if not path: return
        conn = get_conn(); count = 0
        with open(path,"r",encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    cat = conn.execute("SELECT id FROM categories WHERE name=?",
                                       (row.get("category",""),)).fetchone()
                    conn.execute(
                        "INSERT INTO transactions (date,amount,type,category_id,payment_method,note) VALUES (?,?,?,?,?,?)",
                        (row["date"], float(row["amount"]), row["type"],
                         cat[0] if cat else None, row.get("payment_method",""), row.get("note","")))
                    count += 1
                except Exception: pass
        conn.commit(); conn.close()
        self._load_transactions()
        messagebox.showinfo("Done", f"Imported {count} transactions.")

if __name__ == "__main__":
    init_db()
    app = ExpenseTracker()
    app.mainloop()
