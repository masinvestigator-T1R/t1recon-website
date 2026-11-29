"""TriSecure trainer UI — awareness lessons + $29.99 per-sweep paywall."""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

from .. import __product__, __version__
from ..billing import SweepCreditStore, checkout_config_from_env, open_buy_trisecure
from ..billing.checkout import CTA_LABEL, PRICE_DISPLAY
from ..lessons import list_lessons, load_lesson
from ..licensing import LicenseManager, LicenseStatus
from ..sweep import SweepGateError, run_paid_sweep
from .theme import COLORS, FONTS


class TriSecureApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{__product__} — Fraud Awareness & Preventative Sweep")
        self.geometry("980x720")
        self.minsize(860, 620)
        self.configure(bg=COLORS["bg"])
        self.license_mgr = LicenseManager()
        self.credits = SweepCreditStore()
        self._cfg = checkout_config_from_env()
        self._lesson: Optional[Dict[str, Any]] = None
        self._scenario_idx = 0
        self._score_correct = 0
        self._score_total = 0
        self._sweeping = False
        self._style()
        self._build()
        self.after(80, self._status_license)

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
        style.configure(
            "Accent.TButton",
            background=COLORS["white"],
            foreground="#0b0a0a",
            font=FONTS["head"],
            padding=(14, 10),
        )
        style.map("Accent.TButton", background=[("active", COLORS["accent"])])
        style.configure("Ghost.TButton", background=COLORS["bg3"], foreground=COLORS["white"], padding=(12, 8))
        style.configure(
            "Treeview",
            background=COLORS["bg2"],
            fieldbackground=COLORS["bg2"],
            foreground=COLORS["text"],
            rowheight=30,
            font=FONTS["body_sm"],
        )
        style.configure("Treeview.Heading", background=COLORS["bg3"], foreground=COLORS["white"])

    def _build(self) -> None:
        outer = ttk.Frame(self)
        outer.pack(fill="both", expand=True, padx=28, pady=22)

        ttk.Label(outer, text="TRISECURE", style="Accent.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Spot fraud & run one paid preventative sweep", style="Head.TLabel").pack(
            anchor="w", pady=(4, 0)
        )
        ttk.Label(
            outer,
            text=(
                f"{PRICE_DISPLAY} per sweep (same Stripe product as the website). "
                "One payment unlocks one sweep’s results; you keep the report forever. "
                "No subscription. Awareness lessons stay available for practice."
            ),
            style="Sub.TLabel",
            wraplength=900,
        ).pack(anchor="w", pady=(10, 12))

        self.status_var = tk.StringVar(value="Loading…")
        ttk.Label(outer, textvariable=self.status_var, style="Sub.TLabel").pack(anchor="w", pady=(0, 10))

        paned = ttk.Frame(outer)
        paned.pack(fill="both", expand=True)

        left = ttk.Frame(paned, style="Card.TFrame")
        left.pack(side="left", fill="y", padx=(0, 14))
        inner_l = ttk.Frame(left, style="Card.TFrame")
        inner_l.pack(fill="both", padx=12, pady=12)
        ttk.Label(inner_l, text="Lessons", style="Card.TLabel").pack(anchor="w", pady=(0, 8))

        self.tree = ttk.Treeview(inner_l, columns=("title",), show="headings", height=14, selectmode="browse")
        self.tree.heading("title", text="Module")
        self.tree.column("title", width=280)
        self.tree.pack(fill="y")
        for L in list_lessons():
            self.tree.insert("", "end", iid=L["id"], values=(f"{L['title']}  ({L['minutes']} min)",))
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        btns = ttk.Frame(inner_l, style="Card.TFrame")
        btns.pack(fill="x", pady=(10, 0))
        ttk.Button(btns, text="Start lesson", style="Accent.TButton", command=self._start_lesson).pack(fill="x")
        ttk.Button(btns, text=CTA_LABEL, style="Accent.TButton", command=self._buy).pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="Activate access key", style="Ghost.TButton", command=self._activate).pack(
            fill="x", pady=(8, 0)
        )
        ttk.Button(btns, text="Run preventative sweep", style="Accent.TButton", command=self._run_sweep).pack(
            fill="x", pady=(8, 0)
        )
        ttk.Button(btns, text="Past reports (kept forever)", style="Ghost.TButton", command=self._list_reports).pack(
            fill="x", pady=(8, 0)
        )

        self.right = ttk.Frame(paned)
        self.right.pack(side="left", fill="both", expand=True)

        self.content = tk.Text(
            self.right,
            wrap="word",
            bg=COLORS["bg2"],
            fg=COLORS["text"],
            insertbackground=COLORS["white"],
            relief="flat",
            font=FONTS["body"],
            padx=16,
            pady=16,
        )
        self.content.pack(fill="both", expand=True)
        self.content.insert(
            "1.0",
            "Select a lesson to practice spotting fraud and hacking attempts.\n\n"
            f"To run a preventative sweep: {CTA_LABEL} ({PRICE_DISPLAY}) → activate your access key → "
            "Run preventative sweep. Each payment unlocks one sweep; reports stay on this device forever.",
        )
        self.content.configure(state="disabled")

        self.quiz_frame = ttk.Frame(self.right)
        self.choice_var = tk.IntVar(value=-1)
        self.quiz_prompt = ttk.Label(self.quiz_frame, text="", style="Sub.TLabel", wraplength=560)
        self.quiz_prompt.pack(anchor="w", pady=(8, 8))
        self.choice_buttons: List[ttk.Radiobutton] = []
        for i in range(4):
            rb = ttk.Radiobutton(self.quiz_frame, text="", variable=self.choice_var, value=i)
            rb.pack(anchor="w", pady=2)
            self.choice_buttons.append(rb)
        ttk.Button(self.quiz_frame, text="Check answer", style="Accent.TButton", command=self._check_answer).pack(
            anchor="w", pady=(12, 0)
        )

        foot = ttk.Label(
            outer,
            text=f"{__product__} v{__version__}  ·  Tier 1 Recon Corp  ·  {PRICE_DISPLAY}/sweep · Defensive only",
            style="Sub.TLabel",
        )
        foot.pack(anchor="w", pady=(12, 0))

    def _status_license(self) -> None:
        self.credits = SweepCreditStore()
        unused = self.credits.unused_count
        reports = len(self.credits.list_reports())
        amount = self._cfg.display_amount
        currency = self._cfg.currency_label
        lic = self.license_mgr.current()
        parts = [f"{amount} {currency} per sweep (same Stripe Price as website)"]
        parts.append(f"unused credits: {unused}")
        parts.append(f"saved reports: {reports} (kept forever)")
        if lic.ok:
            parts.append(f"last key: {lic.customer_label or lic.license_id}")
        elif lic.status == LicenseStatus.MISSING:
            parts.append("no access key yet — Buy TriSecure to purchase one sweep")
        else:
            parts.append(lic.message)
        self.status_var.set(" · ".join(parts))

    def _buy(self) -> None:
        ok, msg = open_buy_trisecure(config=self._cfg)
        if ok:
            messagebox.showinfo(
                CTA_LABEL,
                f"Stripe Checkout opened for {self._cfg.display_amount} {self._cfg.currency_label} "
                "(one sweep). After payment, paste your access key via Activate access key.\n\n"
                f"{msg}",
            )
        else:
            messagebox.showerror(CTA_LABEL, msg)
        self._status_license()

    def _on_select(self, _evt=None) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        lesson = load_lesson(sel[0])
        self._show_overview(lesson)

    def _show_overview(self, lesson: Dict[str, Any]) -> None:
        self.quiz_frame.pack_forget()
        self.content.configure(state="normal")
        self.content.delete("1.0", "end")
        lines = [
            lesson["title"],
            "",
            lesson["summary"],
            "",
            "Objectives:",
            *[f"• {o}" for o in lesson["objectives"]],
            "",
            "Press Start lesson to study the material and practice recognition scenarios.",
        ]
        self.content.insert("1.0", "\n".join(lines))
        self.content.configure(state="disabled")

    def _start_lesson(self) -> None:
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Choose a lesson", "Select a module from the list first.")
            return
        self._lesson = load_lesson(sel[0])
        self._scenario_idx = 0
        self.content.configure(state="normal")
        self.content.delete("1.0", "end")
        for block in self._lesson["content"]:
            self.content.insert("end", f"{block['heading']}\n\n{block['body']}\n\n")
        self.content.configure(state="disabled")
        if self._lesson.get("scenarios"):
            self._show_scenario()

    def _show_scenario(self) -> None:
        assert self._lesson is not None
        scenarios = self._lesson.get("scenarios") or []
        if self._scenario_idx >= len(scenarios):
            self.quiz_frame.pack_forget()
            messagebox.showinfo(
                "Lesson complete",
                f"Module finished. Practice score this session: {self._score_correct}/{self._score_total}.",
            )
            return
        sc = scenarios[self._scenario_idx]
        self.quiz_frame.pack(fill="x", pady=(10, 0))
        self.quiz_prompt.configure(text=f"Scenario {self._scenario_idx + 1}: {sc['prompt']}")
        self.choice_var.set(-1)
        for i, rb in enumerate(self.choice_buttons):
            if i < len(sc["choices"]):
                rb.configure(text=sc["choices"][i], state="normal")
            else:
                rb.configure(text="", state="disabled")

    def _check_answer(self) -> None:
        if not self._lesson:
            return
        scenarios = self._lesson.get("scenarios") or []
        if self._scenario_idx >= len(scenarios):
            return
        sc = scenarios[self._scenario_idx]
        choice = self.choice_var.get()
        if choice < 0:
            messagebox.showinfo("Pick an answer", "Select one option first.")
            return
        self._score_total += 1
        if choice == sc["answer"]:
            self._score_correct += 1
            messagebox.showinfo("Correct", sc["explain"])
        else:
            messagebox.showinfo("Not quite", sc["explain"])
        self._scenario_idx += 1
        self._show_scenario()

    def _activate(self) -> None:
        win = tk.Toplevel(self)
        win.title("Activate sweep access key")
        win.configure(bg=COLORS["bg"])
        win.geometry("560x240")
        win.transient(self)
        win.grab_set()
        ttk.Label(
            win,
            text=f"Paste the access key from your {PRICE_DISPLAY} TriSecure purchase",
            style="Head.TLabel",
        ).pack(anchor="w", padx=20, pady=(20, 8))
        text = tk.Text(
            win, height=4, bg=COLORS["bg2"], fg=COLORS["white"], insertbackground=COLORS["white"], relief="flat"
        )
        text.pack(fill="x", padx=20, pady=8)

        def submit() -> None:
            info = self.license_mgr.activate(text.get("1.0", "end").strip())
            if info.ok:
                messagebox.showinfo("Activated", info.message)
                self._status_license()
                win.destroy()
            else:
                messagebox.showerror("Activation failed", info.message)

        ttk.Button(win, text="Activate", style="Accent.TButton", command=submit).pack(anchor="e", padx=20, pady=12)

    def _run_sweep(self) -> None:
        if self._sweeping:
            return
        if self.credits.unused_count < 1:
            if messagebox.askyesno(
                "Payment required",
                f"No unused sweep credit.\n\n"
                f"{CTA_LABEL} for {PRICE_DISPLAY} (same Stripe Price as the website) "
                "unlocks one sweep. Reports from past sweeps stay forever.\n\n"
                "Open Stripe Checkout now?",
            ):
                self._buy()
            return

        self._sweeping = True
        self.status_var.set("Running paid preventative sweep…")

        def work() -> None:
            try:
                out = run_paid_sweep(store=self.credits)
                self.after(0, lambda: self._sweep_done(out, None))
            except SweepGateError as err:
                self.after(0, lambda: self._sweep_done(None, str(err)))
            except Exception as err:  # noqa: BLE001
                self.after(0, lambda: self._sweep_done(None, str(err)))

        threading.Thread(target=work, daemon=True).start()

    def _sweep_done(self, out: Optional[dict], err: Optional[str]) -> None:
        self._sweeping = False
        self._status_license()
        if err:
            messagebox.showerror("Sweep blocked", err)
            return
        assert out is not None
        path = out["report_path"]
        summary = (out.get("result") or {}).get("summary") or {}
        self.content.configure(state="normal")
        self.content.delete("1.0", "end")
        self.content.insert(
            "1.0",
            "Sweep complete — results unlocked by your $29.99 payment.\n\n"
            f"Report saved forever at:\n{path}\n\n"
            f"Summary: {summary}\n\n"
            "Buy TriSecure again for another sweep. Past reports remain available.",
        )
        self.content.configure(state="disabled")
        messagebox.showinfo("Sweep unlocked", f"Report kept forever:\n{path}")

    def _list_reports(self) -> None:
        reports = self.credits.list_reports()
        self.content.configure(state="normal")
        self.content.delete("1.0", "end")
        if not reports:
            self.content.insert("1.0", "No saved sweep reports yet. Reports are kept forever after each paid sweep.")
        else:
            lines = ["Past preventative sweep reports (kept forever):", ""]
            for r in reports:
                lines.append(f"• {r.get('path')}  (license {r.get('license_id', '')})")
            self.content.insert("1.0", "\n".join(lines))
        self.content.configure(state="disabled")


def run_app() -> None:
    TriSecureApp().mainloop()
