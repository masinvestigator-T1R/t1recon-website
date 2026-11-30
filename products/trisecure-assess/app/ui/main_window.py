"""
TriSecure Assess main window — transparent consumer-security UI.

Shows what the scan does, progress, findings, and recommended actions.
No dark-pattern or offensive aesthetics.
"""

from __future__ import annotations

import json
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List, Optional, Set

from .. import __product__, __version__
from ..integrity import IntegrityChecker
from ..licensing import LicenseManager, LicenseStatus
from ..scanner import ScanEngine, ScanProgress, ScanResult
from .theme import COLORS, FONTS, SEVERITY_COLORS


MODULE_LABELS = [
    ("system", "System & OS posture"),
    ("accounts", "Account & authentication"),
    ("network", "Network exposure basics"),
    ("software", "Software & updates"),
    ("sharing", "Sharing & remote access"),
    ("browser", "Browser & phishing readiness"),
    ("backup", "Backup & recovery"),
]


class AssessApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{__product__} — Secure · Tri-secure · Linux")
        self.geometry("980x700")
        self.minsize(860, 600)
        self.configure(bg=COLORS["bg"])

        self.license_mgr = LicenseManager()
        self.scan_result: Optional[ScanResult] = None
        self._module_vars: dict[str, tk.BooleanVar] = {}
        self._scanning = False

        self._style()
        self._build()
        self.after(100, self._startup_checks)

    def _style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=COLORS["bg"])
        style.configure("Card.TFrame", background=COLORS["bg2"])
        style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"], font=FONTS["body"])
        style.configure("Head.TLabel", background=COLORS["bg"], foreground=COLORS["white"], font=FONTS["head_lg"])
        style.configure("Sub.TLabel", background=COLORS["bg"], foreground=COLORS["grey2"], font=FONTS["body"])
        style.configure("Accent.TLabel", background=COLORS["bg"], foreground=COLORS["accent"], font=FONTS["head"])
        style.configure("Card.TLabel", background=COLORS["bg2"], foreground=COLORS["text"], font=FONTS["body"])
        style.configure("TCheckbutton", background=COLORS["bg2"], foreground=COLORS["text"], font=FONTS["body"])
        style.map("TCheckbutton", background=[("active", COLORS["bg3"])])
        style.configure(
            "Accent.TButton",
            background=COLORS["white"],
            foreground="#0b0a0a",
            font=FONTS["head"],
            padding=(16, 10),
        )
        style.map("Accent.TButton", background=[("active", COLORS["accent"])])
        style.configure(
            "Ghost.TButton",
            background=COLORS["bg3"],
            foreground=COLORS["white"],
            font=FONTS["body"],
            padding=(12, 8),
        )
        style.configure("TProgressbar", troughcolor=COLORS["bg3"], background=COLORS["accent"], bordercolor=COLORS["line"])
        style.configure(
            "Treeview",
            background=COLORS["bg2"],
            fieldbackground=COLORS["bg2"],
            foreground=COLORS["text"],
            rowheight=28,
            font=FONTS["body_sm"],
        )
        style.configure("Treeview.Heading", background=COLORS["bg3"], foreground=COLORS["white"], font=FONTS["body"])
        style.map("Treeview", background=[("selected", COLORS["accent_ink"])], foreground=[("selected", COLORS["white"])])

    def _build(self) -> None:
        outer = ttk.Frame(self, style="TFrame")
        outer.pack(fill="both", expand=True, padx=28, pady=22)

        ttk.Label(outer, text="TRISECURE ASSESS", style="Accent.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Secure · Tri-secure preventative assessment", style="Head.TLabel").pack(
            anchor="w", pady=(4, 0)
        )
        ttk.Label(
            outer,
            text=(
                "Linux-ready secure assessment of your own device. "
                "Tri-secure posture checks stay local — no passwords, personal files, or secrets are collected. "
                "Results stay on this computer unless you export the report. "
                "A matching CLI binary is available for the same local scan."
            ),
            style="Sub.TLabel",
            wraplength=900,
        ).pack(anchor="w", pady=(10, 16))

        self.status_var = tk.StringVar(value="Checking the app…")
        ttk.Label(outer, textvariable=self.status_var, style="Sub.TLabel").pack(anchor="w", pady=(0, 12))

        # Modules card
        card = ttk.Frame(outer, style="Card.TFrame")
        card.pack(fill="x", pady=(0, 14))
        inner = ttk.Frame(card, style="Card.TFrame")
        inner.pack(fill="x", padx=16, pady=14)
        ttk.Label(inner, text="Choose what to inventory", style="Card.TLabel").pack(anchor="w", pady=(0, 8))

        grid = ttk.Frame(inner, style="Card.TFrame")
        grid.pack(fill="x")
        for i, (key, label) in enumerate(MODULE_LABELS):
            var = tk.BooleanVar(value=True)
            self._module_vars[key] = var
            ttk.Checkbutton(grid, text=label, variable=var).grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 28), pady=3)

        # Actions
        actions = ttk.Frame(outer, style="TFrame")
        actions.pack(fill="x", pady=(4, 10))
        self.scan_btn = ttk.Button(actions, text="Start local scan", style="Accent.TButton", command=self._start_scan)
        self.scan_btn.pack(side="left")
        ttk.Button(actions, text="Enter purchase code", style="Ghost.TButton", command=self._activate_dialog).pack(
            side="left", padx=(10, 0)
        )
        ttk.Button(actions, text="Export report", style="Ghost.TButton", command=self._export).pack(side="left", padx=(10, 0))
        ttk.Button(actions, text="About privacy", style="Ghost.TButton", command=self._privacy).pack(side="left", padx=(10, 0))

        self.progress = ttk.Progressbar(outer, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(4, 6))
        self.phase_var = tk.StringVar(value="Ready.")
        ttk.Label(outer, textvariable=self.phase_var, style="Sub.TLabel").pack(anchor="w", pady=(0, 10))

        # Findings
        cols = ("severity", "category", "title", "recommendation")
        self.tree = ttk.Treeview(outer, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("severity", text="Severity")
        self.tree.heading("category", text="Category")
        self.tree.heading("title", text="Finding")
        self.tree.heading("recommendation", text="Recommended action")
        self.tree.column("severity", width=90, stretch=False)
        self.tree.column("category", width=140, stretch=False)
        self.tree.column("title", width=240)
        self.tree.column("recommendation", width=420)
        self.tree.pack(fill="both", expand=True)

        scroll = ttk.Scrollbar(self.tree, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        foot = ttk.Frame(outer, style="TFrame")
        foot.pack(fill="x", pady=(10, 0))
        ttk.Label(
            foot,
            text=f"{__product__} v{__version__}  ·  Tier 1 Recon Corp  ·  Defensive use on systems you own or administer",
            style="Sub.TLabel",
        ).pack(anchor="w")

    def _startup_checks(self) -> None:
        integrity = IntegrityChecker().verify(soft=True)
        if not integrity.ok:
            self.status_var.set(f"Integrity check failed: {integrity.message}")
            messagebox.showerror(
                "App check failed",
                "Some app files look wrong.\n"
                "Please download TriSecure Assess again from the Tier 1 Recon website.",
            )
            self.scan_btn.configure(state="disabled")
            return

        lic = self.license_mgr.current()
        if lic.ok:
            label = lic.customer_label or lic.license_id or "ok"
            self.status_var.set(f"App OK. Purchase unlocked — {label}.")
        elif lic.status == LicenseStatus.MISSING:
            # HARD RULE: never offer TriSecure as free / $0 / complimentary.
            self.status_var.set(
                "App OK. Purchase required — after you pay $29.99, enter your purchase code for one scan."
            )
        else:
            self.status_var.set(f"App OK. {lic.message}")

    def _selected_modules(self) -> Set[str]:
        return {k for k, v in self._module_vars.items() if v.get()}

    def _start_scan(self) -> None:
        if self._scanning:
            return
        modules = self._selected_modules()
        if not modules:
            messagebox.showinfo("Select modules", "Choose at least one inventory area to scan.")
            return

        lic = self.license_mgr.current()
        # HARD RULE: never offer TriSecure as free / $0 / complimentary.
        if not lic.ok:
            messagebox.showinfo(
                "Purchase required",
                "A paid purchase code is required before running a scan.\n\n"
                "Pay $29.99 for TriSecure, then paste your purchase code here.",
            )
            return
        self._scanning = True
        self.scan_btn.configure(state="disabled")
        self.progress["value"] = 0
        self.phase_var.set("Starting local scan…")
        for item in self.tree.get_children():
            self.tree.delete(item)

        def worker() -> None:
            engine = ScanEngine(product=__product__, version=__version__)

            def on_progress(p: ScanProgress) -> None:
                self.after(0, lambda: self._on_progress(p))

            try:
                result = engine.run(modules=modules, on_progress=on_progress)
            except Exception as exc:  # noqa: BLE001 — surface to UI
                self.after(0, lambda: self._scan_failed(str(exc)))
                return
            self.after(0, lambda: self._scan_done(result, lic.ok))

        threading.Thread(target=worker, daemon=True).start()

    def _on_progress(self, p: ScanProgress) -> None:
        pct = int((p.current / max(p.total, 1)) * 100)
        self.progress["value"] = pct
        self.phase_var.set(f"Scanning: {p.message} ({p.current}/{p.total})")

    def _scan_failed(self, err: str) -> None:
        self._scanning = False
        self.scan_btn.configure(state="normal")
        self.phase_var.set("Scan failed.")
        messagebox.showerror("Scan failed", err)

    def _scan_done(self, result: ScanResult, licensed: bool) -> None:
        self._scanning = False
        self.scan_btn.configure(state="normal")
        self.scan_result = result
        self.progress["value"] = 100
        counts = result.summary.get("finding_counts", {})
        mode = "" if licensed else " (demo mode)"
        self.phase_var.set(
            f"Scan complete{mode}. {result.summary.get('total_findings', 0)} findings — "
            f"critical {counts.get('critical', 0)}, high {counts.get('high', 0)}, "
            f"medium {counts.get('medium', 0)}."
        )
        for f in result.findings:
            self.tree.insert(
                "",
                "end",
                values=(f.severity.upper(), f.category, f.title, f.recommendation),
                tags=(f.severity,),
            )
        for sev, color in SEVERITY_COLORS.items():
            self.tree.tag_configure(sev, foreground=color)

    def _activate_dialog(self) -> None:
        win = tk.Toplevel(self)
        win.title("Enter purchase code")
        win.configure(bg=COLORS["bg"])
        win.geometry("560x240")
        win.transient(self)
        win.grab_set()

        ttk.Label(win, text="Paste the code from your purchase email", style="Head.TLabel").pack(
            anchor="w", padx=20, pady=(20, 8)
        )
        ttk.Label(
            win,
            text="Pay $29.99 once. Get one scan. See results. Keep them forever.",
            style="Sub.TLabel",
            wraplength=500,
        ).pack(anchor="w", padx=20)

        text = tk.Text(win, height=4, bg=COLORS["bg2"], fg=COLORS["white"], insertbackground=COLORS["white"], relief="flat")
        text.pack(fill="x", padx=20, pady=12)

        def submit() -> None:
            token = text.get("1.0", "end").strip()
            info = self.license_mgr.activate(token)
            if info.ok:
                messagebox.showinfo("Unlocked", "You are all set. Your one scan is ready.")
                self.status_var.set(f"Purchase unlocked — {info.customer_label or info.license_id}")
                win.destroy()
            else:
                messagebox.showerror("Could not unlock", info.message)

        ttk.Button(win, text="Unlock", style="Accent.TButton", command=submit).pack(anchor="e", padx=20, pady=(0, 16))

    def _export(self) -> None:
        if not self.scan_result:
            messagebox.showinfo("No report", "Run a scan before exporting.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON report", "*.json"), ("All files", "*.*")],
            initialfile="trisecure-assess-report.json",
        )
        if not path:
            return
        data = self.scan_result.to_dict()
        if not self.license_mgr.current().ok:
            data["license_mode"] = "demo"
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        messagebox.showinfo("Exported", f"Report saved to:\n{path}")

    def _privacy(self) -> None:
        messagebox.showinfo(
            "Privacy",
            "TriSecure Assess helps you check computers you own.\n\n"
            "• The scan stays on this computer\n"
            "• We do not take passwords or personal files\n"
            "• You get plain tips on what to fix\n"
            "• After you pay, your purchase code is saved on this computer\n"
            "• You choose if and when to save the report\n\n"
            "This is not hacking software.",
        )


def run_app() -> None:
    app = AssessApp()
    app.mainloop()
