"""TriSecure trainer UI — defensive fraud-awareness education."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

from .. import __product__, __version__
from ..lessons import list_lessons, load_lesson
from ..licensing import LicenseManager, LicenseStatus
from .theme import COLORS, FONTS


class TriSecureApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{__product__} — Fraud Awareness")
        self.geometry("980x720")
        self.minsize(860, 620)
        self.configure(bg=COLORS["bg"])
        self.license_mgr = LicenseManager()
        self._lesson: Optional[Dict[str, Any]] = None
        self._scenario_idx = 0
        self._score_correct = 0
        self._score_total = 0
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
        ttk.Label(outer, text="TriSecure — Spot fraud & hacking attempts", style="Head.TLabel").pack(
            anchor="w", pady=(4, 0)
        )
        ttk.Label(
            outer,
            text=(
                "Interactive defensive training: recognize phishing, social engineering, "
                "credential traps, payment scams, and account-takeover warning signs. "
                "Education only — no offensive tooling."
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

        self.tree = ttk.Treeview(inner_l, columns=("title",), show="headings", height=18, selectmode="browse")
        self.tree.heading("title", text="Module")
        self.tree.column("title", width=280)
        self.tree.pack(fill="y")
        for L in list_lessons():
            self.tree.insert("", "end", iid=L["id"], values=(f"{L['title']}  ({L['minutes']} min)",))
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        btns = ttk.Frame(inner_l, style="Card.TFrame")
        btns.pack(fill="x", pady=(10, 0))
        ttk.Button(btns, text="Start lesson", style="Accent.TButton", command=self._start_lesson).pack(fill="x")
        ttk.Button(btns, text="Enter purchase code", style="Ghost.TButton", command=self._activate).pack(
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
            "Select a lesson to learn how to spot fraud and hacking attempts.\n\n"
            "TriSecure never teaches how to attack others — only how to recognize and refuse scams.",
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
            text=f"{__product__} v{__version__}  ·  Tier 1 Recon Corp  ·  Defensive awareness education",
            style="Sub.TLabel",
        )
        foot.pack(anchor="w", pady=(12, 0))

    def _status_license(self) -> None:
        lic = self.license_mgr.current()
        if lic.ok:
            self.status_var.set(f"Purchase unlocked — {lic.customer_label or lic.license_id}")
        elif lic.status == LicenseStatus.MISSING:
            self.status_var.set("Try it free — after you pay $29.99, enter your purchase code for one scan.")
        else:
            self.status_var.set(lic.message)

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
        text.pack(fill="x", padx=20, pady=8)

        def submit() -> None:
            info = self.license_mgr.activate(text.get("1.0", "end").strip())
            if info.ok:
                messagebox.showinfo("Unlocked", "You are all set. Your one scan is ready.")
                self._status_license()
                win.destroy()
            else:
                messagebox.showerror("Could not unlock", info.message)

        ttk.Button(win, text="Unlock", style="Accent.TButton", command=submit).pack(anchor="e", padx=20, pady=12)


def run_app() -> None:
    TriSecureApp().mainloop()
