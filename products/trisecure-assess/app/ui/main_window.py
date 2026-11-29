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

PRICE_DISPLAY = "$29.99"
CTA_LABEL = "Buy TriSecure"


def _credit_store():
    """Shared sweep credit ledger with TriSecure (same $29.99 Stripe Price)."""
    import sys
    from pathlib import Path

    trisecure_root = Path(__file__).resolve().parents[3] / "trisecure"
    if trisecure_root.is_dir() and str(trisecure_root) not in sys.path:
        sys.path.insert(0, str(trisecure_root))
    from app.billing.credits import SweepCreditStore  # type: ignore
    from app.billing.checkout import open_buy_trisecure, checkout_config_from_env  # type: ignore

    return SweepCreditStore(), open_buy_trisecure, checkout_config_from_env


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
        try:
            self._credits, self._open_buy, self._checkout_cfg_fn = _credit_store()
        except Exception:  # noqa: BLE001
            self._credits = None
            self._open_buy = None
            self._checkout_cfg_fn = None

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
                f"{PRICE_DISPLAY} per sweep — same Stripe product as the website and TriSecure app. "
                "One payment unlocks one sweep’s results; you keep the report forever. No subscription. "
                "Scans stay local — no passwords, personal files, or secrets are collected."
            ),
            style="Sub.TLabel",
            wraplength=900,
        ).pack(anchor="w", pady=(10, 16))

        self.status_var = tk.StringVar(value="Checking integrity and license…")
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
        self.scan_btn = ttk.Button(actions, text="Start paid sweep", style="Accent.TButton", command=self._start_scan)
        self.scan_btn.pack(side="left")
        ttk.Button(actions, text=CTA_LABEL, style="Accent.TButton", command=self._buy).pack(
            side="left", padx=(10, 0)
        )
        ttk.Button(actions, text="Activate access key", style="Ghost.TButton", command=self._activate_dialog).pack(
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
                "Integrity check failed",
                "Bundled files do not match the signed manifest.\n"
                "Re-download TriSecure Assess from the official Tier 1 Recon site.",
            )
            self.scan_btn.configure(state="disabled")
            return

        unused = self._credits.unused_count if self._credits else 0
        reports = len(self._credits.list_reports()) if self._credits else 0
        lic = self.license_mgr.current()
        self.status_var.set(
            f"Integrity OK ({integrity.checked} files). "
            f"{PRICE_DISPLAY}/sweep · unused credits: {unused} · saved reports: {reports} (forever). "
            + (
                f"Key: {lic.customer_label or lic.license_id}"
                if lic.ok
                else "Buy TriSecure for one sweep access key."
            )
        )

    def _buy(self) -> None:
        if not self._open_buy:
            messagebox.showerror(CTA_LABEL, "Billing module unavailable.")
            return
        cfg = self._checkout_cfg_fn() if self._checkout_cfg_fn else None
        ok, msg = self._open_buy(config=cfg)
        if ok:
            messagebox.showinfo(
                CTA_LABEL,
                f"Stripe Checkout opened for {PRICE_DISPLAY} (one sweep, same Price as the website).\n"
                "After payment, Activate access key with your token.\n\n" + msg,
            )
        else:
            messagebox.showerror(CTA_LABEL, msg)
        self._startup_checks()

    def _selected_modules(self) -> Set[str]:
        return {k for k, v in self._module_vars.items() if v.get()}

    def _start_scan(self) -> None:
        if self._scanning:
            return
        modules = self._selected_modules()
        if not modules:
            messagebox.showinfo("Select modules", "Choose at least one inventory area to scan.")
            return

        if not self._credits or self._credits.unused_count < 1:
            if messagebox.askyesno(
                "Payment required",
                f"No unused sweep credit.\n\n{CTA_LABEL} ({PRICE_DISPLAY}) — same Stripe Price as "
                "the website — unlocks one sweep. Past reports stay forever.\n\nOpen Checkout now?",
            ):
                self._buy()
            return

        self._scanning = True
        self.scan_btn.configure(state="disabled")
        self.progress["value"] = 0
        self.phase_var.set("Starting paid preventative sweep…")
        for item in self.tree.get_children():
            self.tree.delete(item)

        def worker() -> None:
            engine = ScanEngine(product=__product__, version=__version__)

            def on_progress(p: ScanProgress) -> None:
                self.after(0, lambda: self._on_progress(p))

            try:
                result = engine.run(modules=modules, on_progress=on_progress)
                payload = result.to_dict()
                payload["purchase_model"] = "one_time_sweep_key"
                payload["price"] = PRICE_DISPLAY
                payload["report_kept_forever"] = True
                report_path = self._credits.save_report_json(payload, license_id="pending")
                used = self._credits.consume_for_sweep(str(report_path), summary=payload.get("summary") or {})
                if used is None:
                    try:
                        report_path.unlink(missing_ok=True)
                    except OSError:
                        pass
                    self.after(
                        0,
                        lambda: self._scan_failed(
                            f"Sweep credit unavailable. {CTA_LABEL} ({PRICE_DISPLAY}) for one sweep."
                        ),
                    )
                    return
                payload["sweep_license_id"] = used.get("license_id", "")
                report_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            except Exception as exc:  # noqa: BLE001 — surface to UI
                self.after(0, lambda: self._scan_failed(str(exc)))
                return
            self.after(0, lambda: self._scan_done(result, True, str(report_path)))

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

    def _scan_done(self, result: ScanResult, licensed: bool, report_path: str = "") -> None:
        self._scanning = False
        self.scan_btn.configure(state="normal")
        self.scan_result = result
        self.progress["value"] = 100
        counts = result.summary.get("finding_counts", {})
        kept = f" Report kept forever: {report_path}" if report_path else ""
        self.phase_var.set(
            f"Sweep unlocked ({PRICE_DISPLAY}). {result.summary.get('total_findings', 0)} findings — "
            f"critical {counts.get('critical', 0)}, high {counts.get('high', 0)}, "
            f"medium {counts.get('medium', 0)}.{kept}"
        )
        self._startup_checks()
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
        win.title("Activate license")
        win.configure(bg=COLORS["bg"])
        win.geometry("560x240")
        win.transient(self)
        win.grab_set()

        ttk.Label(win, text=f"Paste your {PRICE_DISPLAY} TriSecure access key", style="Head.TLabel").pack(
            anchor="w", padx=20, pady=(20, 8)
        )
        ttk.Label(
            win,
            text="Same key as website Checkout — unlocks one sweep; report kept forever.",
            style="Sub.TLabel",
            wraplength=500,
        ).pack(anchor="w", padx=20)

        text = tk.Text(win, height=4, bg=COLORS["bg2"], fg=COLORS["white"], insertbackground=COLORS["white"], relief="flat")
        text.pack(fill="x", padx=20, pady=12)

        def submit() -> None:
            token = text.get("1.0", "end").strip()
            info = self.license_mgr.activate(token)
            if info.ok:
                messagebox.showinfo("Activated", f"License active.\n{info.message}")
                self.status_var.set(f"License active — {info.customer_label or info.license_id}")
                win.destroy()
            else:
                messagebox.showerror("Activation failed", info.message)

        ttk.Button(win, text="Activate", style="Accent.TButton", command=submit).pack(anchor="e", padx=20, pady=(0, 16))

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
            "TriSecure Assess is preventative software for systems you own or administer.\n\n"
            "• Scans stay local on this device\n"
            "• No passwords, keys, or file contents are collected\n"
            "• Findings are risk categories and recommended hardening actions only\n"
            "• Optional license activation stores a signed token locally\n"
            "• Export is under your control\n\n"
            "This is not offensive hacking software.",
        )


def run_app() -> None:
    app = AssessApp()
    app.mainloop()
