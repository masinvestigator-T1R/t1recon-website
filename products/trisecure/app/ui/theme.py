"""Visual tokens aligned with Tier 1 Recon website brand."""

COLORS = {
    "bg": "#0b0a0a",
    "bg2": "#121111",
    "bg3": "#191818",
    "line": "#2a2828",
    "grey1": "#8a8a8a",
    "grey2": "#b4b4b4",
    "text": "#d9d9d9",
    "white": "#f2f2f2",
    "accent": "#9fb3bf",
    "accent_ink": "#3d5664",
    "ok": "#7d9e87",
    "warn": "#c4a35a",
    "bad": "#c47a7a",
    "critical": "#c45c5c",
}

FONTS = {
    "head": ("Arial Narrow", 18, "bold"),
    "head_lg": ("Arial Narrow", 26, "bold"),
    "body": ("Segoe UI", 11),
    "body_sm": ("Segoe UI", 10),
    "mono": ("Consolas", 10),
}

SEVERITY_COLORS = {
    "critical": COLORS["critical"],
    "high": COLORS["bad"],
    "medium": COLORS["warn"],
    "low": COLORS["accent"],
    "info": COLORS["grey1"],
}
