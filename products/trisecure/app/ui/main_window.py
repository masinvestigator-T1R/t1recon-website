"""
TriSecure main window — installable scanner UI.

Download → install/run → scan → see findings. Not a script or code pack.
"""

from __future__ import annotations

import json
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Optional, Set

from .. import __product__, __version__
from ..billing import SweepCreditStore, checkout_config_from_env, open_buy_trisecure
from ..billing.checkout import CTA_LABEL, PRICE_DISPLAY
from ..licensing import LicenseManager, LicenseStatus
from ..scanner import ScanEngine, ScanProgress, ScanResult
from ..sweep import SweepGateError, run_paid_sweep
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


class TriSecureApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{__product__} — Preventative security scan")
        self.geometry("980x720")
        self.minsize(860, 620)
        self.configure(bg=COLORS["bg"])

        self.license_mgr = LicenseManager()
        self.credits = SweepCreditStore()
        self._cfg = checkout_config_from_env()
        self.scan_result: Optional[ScanResult] = None
        self._last_report_path: str = ""
        self._module_vars: dict[str, tk.BooleanVar] = {}
        self._scanning = False

        self._style()
        self._build()
        self.after(80, self._refresh_status)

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
        style.configure(
            "TProgressbar",
            troughcolor=COLORS["bg3"],
            background=COLORS["accent"],
            bordercolor=COLORS["line"],
        )
        style.configure(
            "Treeview",
            background=COLORS["bg2"],
            fieldbackground=COLORS["bg2"],
            foreground=COLORS["text"],
            rowheight=28,
            font=FONTS["body_sm"],
        )
        style.configure(
            "Treeview.Heading",
            background=COLORS["bg3"],
            foreground=COLORS["white"],
            font=FONTS["body"],
        )
        style.map(
            "Treeview",
            background=[("selected", COLORS["accent_ink"])],
            foreground=[("selected", COLORS["white"])],
        )

    def _build(self) -> None:
        outer = ttk.Frame(self, style="TFrame")
        outer.pack(fill="both", expand=True, padx=28, pady=22)

        ttk.Label(outer, text="TRISECURE", style="Accent.TLabel").pack(anchor="w")
        ttk.Label(
            outer,
            text="Installable scanner — find weak spots before scammers do",
            style="Head.TLabel",
        ).pack(anchor="w", pady=(4, 0))
        ttk.Label(
            outer,
            text=(
                "This is a real program you download and run. It actively scans a computer "
                "you own for common susceptibility to hacking and scams, then shows plain "
                "findings and fixes. The scan stays on your device. Pay "
                f"{PRICE_DISPLAY} once for one scan — keep the report forever."
            ),
            style="Sub.TLabel",
            wraplength=900,
        ).pack(anchor="w", pady=(10, 16))

        self.status_var = tk.StringVar(value="Loading…")
        ttk.Label(outer, textvariable=self.status_var, style="Sub.TLabel").pack(anchor="w", pady=(0, 12))

        card = ttk.Frame(outer, style="Card.TFrame")
        card.pack(fill="x", pady=(0, 14))
        inner = ttk.Frame(card, style="Card.TFrame")
        inner.pack(fill="x", padx=16, pady=14)
        ttk.Label(inner, text="Choose what to scan", style="Card.TLabel").pack(anchor="w", pady=(0, 8))

        grid = ttk.Frame(inner, style="Card.TFrame")
        grid.pack(fill="x")
        for i, (key, label) in enumerate(MODULE_LABELS):
            var = tk.BooleanVar(value=True)
            self._module_vars[key] = var
            ttk.Checkbutton(grid, text=label, variable=var).grid(
                row=i // 2, column=i % 2, sticky="w", padx=(0, 28), pady=3
            )

        actions = ttk.Frame(outer, style="TFrame")
        actions.pack(fill="x", pady=(4, 10))
        self.scan_btn = ttk.Button(
            actions, text="Run scan", style="Accent.TButton", command=self._start_scan
        )
        self.scan_btn.pack(side="left")
        ttk.Button(actions, text=CTA_LABEL, style="Ghost.TButton", command=self._buy).pack(
            side="left", padx=(10, 0)
        )
        ttk.Button(
            actions, text="Enter purchase code", style="Ghost.TButton", command=self._activate_dialog
        ).pack(side="left", padx=(10, 0))
        ttk.Button(actions, text="Export report", style="Ghost.TButton", command=self._export).pack(
            side="left", padx=(10, 0)
        )
        ttk.Button(actions, text="About privacy", style="Ghost.TButton", command=self._privacy).pack(
            side="left", padx=(10, 0)
        )

        self.progress = ttk.Progressbar(outer, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(4, 6))
        self.phase_var = tk.StringVar(value="Ready.")
        ttk.Label(outer, textvariable=self.phase_var, style="Sub.TLabel").pack(anchor="w", pady=(0, 10))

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
            text=(
                f"{__product__} v{__version__}  ·  Tier 1 Recon Corp  ·  "
                "Installable GUI + CLI binary — not a script pack"
            ),
            style="Sub.TLabel",
        ).pack(anchor="w")

    def _refresh_status(self) -> None:
        lic = self.license_mgr.current()
        unused = self.credits.unused_count
        reports = len(self.credits.list_reports())
        amount = self._cfg.display_amount or PRICE_DISPLAY

        if unused > 0:
            self.status_var.set(
                f"Ready. {unused} paid scan credit(s). Past reports kept: {reports}."
            )
        elif lic.ok:
            # Migrated / re-activated licenses grant credit if not already redeemed
            granted = self.credits.grant_from_license(
                lic.license_id, label=lic.customer_label or "", sweeps=1
            )
            if granted:
                self.status_var.set(
                    f"Purchase unlocked — 1 scan credit ready. Past reports kept: {reports}."
                )
            else:
                self.status_var.set(
                    f"Purchase code on file. No unused credits left "
                    f"(Buy TriSecure {amount} for another scan). Reports kept: {reports}."
                )
        elif lic.status == LicenseStatus.MISSING:
            # HARD RULE: never offer TriSecure as free / $0 / complimentary.
            self.status_var.set(
                f"Purchase required. {CTA_LABEL} ({amount}) for one paid scan "
                "with a report you keep forever."
            )
        else:
            self.status_var.set(lic.message)

    def _selected_modules(self) -> Set[str]:
        return {k for k, v in self._module_vars.items() if v.get()}

    def _buy(self) -> None:
        ok, detail = open_buy_trisecure(config=self._cfg)
        if ok:
            messagebox.showinfo(
                CTA_LABEL,
                f"Opened checkout for {PRICE_DISPLAY}.\n\n"
                "After payment, paste your purchase code here to unlock one scan.\n"
                f"({detail})",
            )
        else:
            messagebox.showerror(CTA_LABEL, detail)

    def _start_scan(self) -> None:
        if self._scanning:
            return
        modules = self._selected_modules()
        if not modules:
            messagebox.showinfo("Select modules", "Choose at least one area to scan.")
            return

        use_paid = self.credits.unused_count > 0
        if not use_paid:
            # HARD RULE: never offer TriSecure as free / $0 / complimentary.
            messagebox.showinfo(
                CTA_LABEL,
                "A paid scan credit is required before running a scan.\n\n"
                f"Click {CTA_LABEL} ({PRICE_DISPLAY}) to purchase one scan "
                "with a forever report, then paste your purchase code.",
            )
            return

        self._scanning = True
        self.scan_btn.configure(state="disabled")
        self.progress["value"] = 0
        self.phase_var.set("Starting scan…")
        for item in self.tree.get_children():
            self.tree.delete(item)

        module_list = sorted(modules)

        def worker() -> None:
            def on_progress(p: ScanProgress) -> None:
                self.after(0, lambda: self._on_progress(p))

            try:
                if use_paid:
                    outcome = run_paid_sweep(
                        modules=module_list,
                        on_progress=on_progress,
                        store=self.credits,
                    )
                    result_dict = outcome["result"]
                    report_path = outcome["report_path"]
                    self.after(
                        0,
                        lambda: self._scan_done_paid(result_dict, report_path),
                    )
                    return
                result = ScanEngine(product=__product__, version=__version__).run(
                    modules=module_list, on_progress=on_progress
                )
            except SweepGateError as exc:
                self.after(0, lambda: self._scan_failed(str(exc)))
                return
            except Exception as exc:  # noqa: BLE001
                self.after(0, lambda: self._scan_failed(str(exc)))
                return
            self.after(0, lambda: self._scan_done_demo(result))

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
        self._refresh_status()

    def _fill_findings(self, findings: list) -> None:
        for f in findings:
            if isinstance(f, dict):
                sev = str(f.get("severity", "info"))
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        sev.upper(),
                        f.get("category", ""),
                        f.get("title", ""),
                        f.get("recommendation", ""),
                    ),
                    tags=(sev,),
                )
            else:
                self.tree.insert(
                    "",
                    "end",
                    values=(f.severity.upper(), f.category, f.title, f.recommendation),
                    tags=(f.severity,),
                )
        for sev, color in SEVERITY_COLORS.items():
            self.tree.tag_configure(sev, foreground=color)

    def _scan_done_demo(self, result: ScanResult) -> None:
        self._scanning = False
        self.scan_btn.configure(state="normal")
        self.scan_result = result
        self._last_report_path = ""
        self.progress["value"] = 100
        counts = result.summary.get("finding_counts", {})
        self.phase_var.set(
            f"Demo scan complete. {result.summary.get('total_findings', 0)} findings — "
            f"critical {counts.get('critical', 0)}, high {counts.get('high', 0)}, "
            f"medium {counts.get('medium', 0)}. Buy TriSecure to keep a forever report."
        )
        self._fill_findings(result.findings)
        self._refresh_status()

    def _scan_done_paid(self, result_dict: dict, report_path: str) -> None:
        self._scanning = False
        self.scan_btn.configure(state="normal")
        self._last_report_path = report_path
        # Store a lightweight ScanResult for export convenience
        findings_raw = result_dict.get("findings") or []
        from ..scanner.engine import Finding

        findings = [
            Finding(
                category=f.get("category", ""),
                severity=f.get("severity", "info"),
                title=f.get("title", ""),
                detail=f.get("detail", ""),
                recommendation=f.get("recommendation", ""),
                action_id=f.get("action_id", ""),
            )
            for f in findings_raw
            if isinstance(f, dict)
        ]
        self.scan_result = ScanResult(
            product=result_dict.get("product", __product__),
            version=result_dict.get("version", __version__),
            scanned_at=result_dict.get("scanned_at", ""),
            platform=result_dict.get("platform", ""),
            hostname_hash=result_dict.get("hostname_fingerprint", ""),
            findings=findings,
            summary=result_dict.get("summary") or {},
        )
        self.progress["value"] = 100
        counts = (result_dict.get("summary") or {}).get("finding_counts", {})
        total = (result_dict.get("summary") or {}).get("total_findings", len(findings))
        self.phase_var.set(
            f"Scan complete. {total} findings — "
            f"critical {counts.get('critical', 0)}, high {counts.get('high', 0)}, "
            f"medium {counts.get('medium', 0)}. Report kept forever:\n{report_path}"
        )
        self._fill_findings(findings)
        self._refresh_status()

    def _activate_dialog(self) -> None:
        win = tk.Toplevel(self)
        win.title("Enter purchase code")
        win.configure(bg=COLORS["bg"])
        win.geometry("560x260")
        win.transient(self)
        win.grab_set()

        ttk.Label(win, text="Paste the code from your purchase", style="Head.TLabel").pack(
            anchor="w", padx=20, pady=(20, 8)
        )
        ttk.Label(
            win,
            text=f"Pay {PRICE_DISPLAY} once. Get one scan. See results. Keep the report forever.",
            style="Sub.TLabel",
            wraplength=500,
        ).pack(anchor="w", padx=20)

        text = tk.Text(
            win,
            height=4,
            bg=COLORS["bg2"],
            fg=COLORS["white"],
            insertbackground=COLORS["white"],
            relief="flat",
        )
        text.pack(fill="x", padx=20, pady=12)

        def submit() -> None:
            token = text.get("1.0", "end").strip()
            info = self.license_mgr.activate(token)
            if info.ok:
                granted = self.credits.grant_from_license(
                    info.license_id, label=info.customer_label or "", sweeps=1
                )
                if granted:
                    messagebox.showinfo(
                        "Unlocked",
                        "You are all set. Your one scan credit is ready. "
                        "Run a scan to see findings — the report stays forever.",
                    )
                else:
                    messagebox.showinfo(
                        "Already used",
                        "This purchase code was already redeemed. "
                        f"Buy TriSecure again ({PRICE_DISPLAY}) for another scan. "
                        "Past reports remain on this computer.",
                    )
                self._refresh_status()
                win.destroy()
            else:
                messagebox.showerror("Could not unlock", info.message)

        ttk.Button(win, text="Unlock", style="Accent.TButton", command=submit).pack(
            anchor="e", padx=20, pady=(0, 16)
        )

    def _export(self) -> None:
        if self._last_report_path:
            messagebox.showinfo(
                "Report already saved",
                f"Your paid report is kept forever at:\n{self._last_report_path}",
            )
            return
        if not self.scan_result:
            messagebox.showinfo("No report", "Run a scan before exporting.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON report", "*.json"), ("All files", "*.*")],
            initialfile="trisecure-report.json",
        )
        if not path:
            return
        data = self.scan_result.to_dict()
        if self.credits.unused_count < 1 and not self.license_mgr.current().ok:
            data["license_mode"] = "demo"
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        messagebox.showinfo("Exported", f"Report saved to:\n{path}")

    def _privacy(self) -> None:
        messagebox.showinfo(
            "Privacy",
            "TriSecure is an installable program that scans computers you own.\n\n"
            "• The scan stays on this computer\n"
            "• We do not take passwords or personal files\n"
            "• You see plain findings on what to fix\n"
            "• After you pay, your purchase code unlocks one scan\n"
            "• Paid reports stay on this computer forever\n\n"
            "This is not hacking software and not a script pack.",
        )


def run_app() -> None:
    app = TriSecureApp()
    app.mainloop()
