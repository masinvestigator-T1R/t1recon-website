#!/usr/bin/env python3
"""Nine Brand Vivid commercial compositions."""
from __future__ import annotations

from engine import (
    COBALT,
    EMAIL,
    GOLD,
    HANDLE,
    INK,
    LEGAL,
    LICENCE,
    MIST,
    SITE,
    TEAL,
    WHITE,
    Canvas,
    body,
    clamp,
    ease_out,
    fade_window,
    head,
)


def _chrome(cv: Canvas, t: float, show_logo: bool = True) -> None:
    cv.background_wash(t)
    cv.grid(t)
    cv.triangle(t)
    cv.rings(t)
    cv.light_sweep(t)
    cv.hud_timecode(t, alpha=0.85 if t < cv.duration - 5.0 else 0.0)
    if show_logo and t < cv.duration - 5.0:
        a = ease_out(t / 0.6)
        cv.paste_logo("lockup", cv.pad_x, cv.logo_y, 118 if cv.portrait else 96, alpha=a)


def _kicker_block(cv: Canvas, t: float, kicker: str, lines: list[str], start: float, sub: str | None = None) -> int:
    y = cv.safe_top + (18 if cv.portrait else 16)
    bar_a = ease_out((t - start + 0.2) / 0.45)
    cv.bar(cv.pad_x, y, progress=bar_a)
    y += 28
    ka = fade_window(t, start, 20, 0.4, 0.3)
    cv.text((cv.pad_x, y), kicker, head(30 if cv.portrait else 26, "semibold"), TEAL, alpha=ka)
    y += 48
    title_size = 108 if cv.portrait else 86
    if not cv.portrait and max(len(s) for s in lines) > 16:
        title_size = 74
    y = cv.kinetic_lines(lines, cv.pad_x, y, title_size, t, start + 0.15)
    if sub:
        sa = fade_window(t, start + 0.7, 18, 0.5, 0.3)
        fnt = body(30 if cv.portrait else 26, "regular")
        max_w = cv.w - cv.pad_x * 2 - (40 if cv.portrait else 420)
        yy = y + 18
        for i, line in enumerate(cv.wrap_body(sub, fnt, max_w)):
            cv.text((cv.pad_x, yy + i * 40), line, fnt, MIST, alpha=sa)
        y = yy + 40 * len(cv.wrap_body(sub, fnt, max_w))
    return y


def _footer(cv: Canvas, t: float, left: str) -> None:
    a = fade_window(t, 1.4, cv.duration - 7.0, 0.4, 0.3)
    y = cv.h - cv.safe_bot + (40 if cv.portrait else 8)
    cv.text((cv.pad_x, y), left, body(22, "medium"), MIST, alpha=a)
    cv.text((cv.w - cv.pad_x, y), HANDLE, head(28, "semibold"), GOLD, alpha=a, anchor="rt")


def _end_or_body(cv: Canvas, t: float) -> bool:
    end_start = cv.duration - 5.0
    if t >= end_start:
        cv.end_card(t, end_start)
        return True
    return False


def draw_brand_intro(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    _chrome(cv, t)
    _kicker_block(
        cv,
        t,
        "TORONTO, ONTARIO",
        ["LAWFUL", "INVESTIGATION."],
        1.6,
        "TIER 1 RECON CORP. is a licensed private investigation agency. Discreet work for businesses, HR, law firms and insurers.",
    )
    # service chips
    chips = ["CORPORATE", "DOCUMENTATION", "RETAINER"]
    base = 2.8
    y = cv.h * (0.62 if cv.portrait else 0.68)
    for i, chip in enumerate(chips):
        a = fade_window(t, base + i * 0.35, 12, 0.35, 0.3)
        x = cv.pad_x + (i * (280 if cv.portrait else 240))
        if not cv.portrait:
            x = cv.pad_x + i * 250
        cv.draw.rounded_rectangle([x, y, x + 220, y + 52], radius=4, outline=(*TEAL, int(160 * a)), width=2)
        cv.text((x + 16, y + 10), chip, head(28, "semibold"), WHITE, alpha=a)
    _footer(cv, t, LEGAL)


def draw_surveillance(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    _chrome(cv, t, show_logo=True)
    cv.lens(t, cx=cv.w * (0.72 if not cv.portrait else 0.70), cy=cv.h * (0.58 if cv.portrait else 0.55))
    _kicker_block(cv, t, "SURVEILLANCE", ["SEE THE", "FACTS."], 1.5)
    items = [
        ("01", "CORPORATE SURVEILLANCE"),
        ("02", "UNDERCOVER SURVEILLANCE"),
        ("03", "MOBILE AND STATIC"),
    ]
    y = cv.h * (0.52 if cv.portrait else 0.58)
    for i, (n, label) in enumerate(items):
        a = fade_window(t, 3.0 + i * 0.45, 12, 0.35, 0.25)
        cv.text((cv.pad_x, y + i * 58), n, head(40, "bold"), TEAL, alpha=a)
        cv.text((cv.pad_x + 70, y + i * 58), label, head(36 if cv.portrait else 32, "semibold"), WHITE, alpha=a)
    note_a = fade_window(t, 5.2, 10, 0.4, 0.3)
    note = "Low-light colour cameras with clear timestamps, where footage can be obtained lawfully."
    fnt = body(26 if cv.portrait else 22)
    yy = y + 190
    for i, line in enumerate(cv.wrap_body(note, fnt, cv.w - cv.pad_x * 2 - (0 if cv.portrait else 380))):
        cv.text((cv.pad_x, yy + i * 34), line, fnt, MIST, alpha=note_a)
    _footer(cv, t, "Lawful observation")


def draw_court_ready(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    _chrome(cv, t)
    cv.document_stack(t)
    _kicker_block(cv, t, "FILE HANDLING", ["COURT-READY", "DOCUMENTATION."], 1.5)
    rows = [
        "Timestamped on intake",
        "SHA-256 fingerprint",
        "Chain-of-custody logged",
        "Originals never edited",
    ]
    y = cv.h * (0.48 if cv.portrait else 0.54)
    for i, row in enumerate(rows):
        a = fade_window(t, 3.1 + i * 0.38, 12, 0.3, 0.25)
        cv.draw.rectangle([cv.pad_x, y + i * 52 + 10, cv.pad_x + 10, y + i * 52 + 28], fill=(*TEAL, int(220 * a)))
        cv.text((cv.pad_x + 28, y + i * 52), row, head(34 if cv.portrait else 30, "semibold"), WHITE, alpha=a)
    _footer(cv, t, "Written record")


def draw_locates(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    _chrome(cv, t)
    cv.map_nodes(t)
    _kicker_block(
        cv,
        t,
        "LOCATES",
        ["SKIP", "TRACING."],
        1.5,
        "Lawful research to locate a person whose current whereabouts are unknown. Written summary of findings and sources relied on.",
    )
    _footer(cv, t, "Signed retainer required")


def draw_process(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    _chrome(cv, t)
    _kicker_block(
        cv,
        t,
        "PROCESS SERVING",
        ["DIFFICULT", "SERVICE."],
        1.5,
        "Service of legal documents, including court summonses, on people who are hard to find or hard to serve.",
    )
    # attempt log
    attempts = [
        ("ATTEMPT 01", "Date, time and method recorded"),
        ("ATTEMPT 02", "Date, time and method recorded"),
        ("ATTEMPT 03", "Date, time and method recorded"),
    ]
    y = cv.h * (0.58 if cv.portrait else 0.62)
    for i, (title, meta) in enumerate(attempts):
        a = fade_window(t, 3.4 + i * 0.5, 11, 0.35, 0.25)
        x0 = cv.pad_x
        x1 = cv.w - cv.pad_x - (0 if cv.portrait else 360)
        cv.draw.rounded_rectangle(
            [x0, y + i * 78, x1, y + i * 78 + 66],
            radius=6,
            fill=(20, 26, 34, int(160 * a)),
            outline=(0, 194, 168, int(170 * a)),
            width=2,
        )
        cv.text((x0 + 20, y + i * 78 + 8), title, head(28, "bold"), TEAL, alpha=a)
        cv.text((x0 + 20, y + i * 78 + 36), meta, body(20, "medium"), MIST, alpha=a)
    _footer(cv, t, "Each attempt recorded")


def SLATE_OUT(a: float):
    return (36, 48, 64, int(180 * a))


def draw_law_firms(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    _chrome(cv, t)
    _kicker_block(
        cv,
        t,
        "PROFESSIONAL CLIENTS",
        ["LAW FIRMS", "AND INSURERS."],
        1.5,
        "Clear instructions, a named contact, and court-ready documentation. No particular outcome is promised.",
    )
    cols = [("NAMED CONTACT", "One file lead"), ("CLEAR INSTRUCTIONS", "Scope in writing"), ("COURT-READY FILE", "Logged handling")]
    y = cv.h * (0.62 if cv.portrait else 0.66)
    gap = 20
    width = (cv.w - cv.pad_x * 2 - gap * 2) // 3 if not cv.portrait else cv.w - cv.pad_x * 2
    for i, (title, sub) in enumerate(cols):
        a = fade_window(t, 3.2 + i * 0.3, 11, 0.35, 0.25)
        if cv.portrait:
            yy = y + i * 88
            cv.draw.rounded_rectangle(
                [cv.pad_x, yy, cv.w - cv.pad_x - 40, yy + 76],
                radius=6,
                fill=(20, 26, 34, int(170 * a)),
                outline=(*COBALT, int(180 * a)),
                width=2,
            )
            cv.text((cv.pad_x + 20, yy + 10), title, head(30, "bold"), WHITE, alpha=a)
            cv.text((cv.pad_x + 20, yy + 44), sub, body(20), MIST, alpha=a)
        else:
            x = cv.pad_x + i * (width + gap)
            cv.draw.rounded_rectangle(
                [x, y, x + width, y + 110],
                radius=6,
                fill=(20, 26, 34, int(200 * a)),
                outline=(*COBALT, int(180 * a)),
                width=2,
            )
            cv.text((x + 18, y + 18), title, head(26, "bold"), WHITE, alpha=a)
            cv.text((x + 18, y + 62), sub, body(20), MIST, alpha=a)
    _footer(cv, t, LEGAL)


def draw_drone(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    cv.background_wash(t, accent=COBALT)
    cv.perspective_grid(t)
    cv.altitude_ladder(t)
    cv.light_sweep(t, period=6.0)
    cv.hud_timecode(t)
    a = ease_out(t / 0.6)
    cv.paste_logo("lockup", cv.pad_x, cv.logo_y, 118 if cv.portrait else 96, alpha=a)
    _kicker_block(
        cv,
        t,
        "DRONE SERVICES",
        ["AERIAL", "RECORDS."],
        1.5,
        "Aerial observation and documentation where lawful and within applicable aviation rules. Time-stamped footage with a written report.",
    )
    _footer(cv, t, "Where lawful")


def draw_how(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    _chrome(cv, t)
    _kicker_block(cv, t, "HOW IT WORKS", ["SIX STEPS."], 1.4)
    steps = [
        "Inquiry",
        "Conflict check",
        "Signed retainer",
        "Case code",
        "Status updates",
        "Final report",
    ]
    y = cv.h * (0.42 if cv.portrait else 0.48)
    step_h = 62 if cv.portrait else 50
    for i, step in enumerate(steps):
        a = fade_window(t, 2.4 + i * 0.55, 14, 0.28, 0.2)
        n = f"{i+1:02d}"
        cv.text((cv.pad_x, y + i * step_h), n, head(40 if cv.portrait else 32, "bold"), TEAL, alpha=a)
        cv.text((cv.pad_x + 78, y + i * step_h), step.upper(), head(40 if cv.portrait else 32, "semibold"), WHITE, alpha=a)
        if i == 2:
            underline = y + i * step_h + (48 if cv.portrait else 36)
            cv.draw.line(
                [(cv.pad_x, underline), (cv.pad_x + 300, underline)],
                fill=(*GOLD, int(180 * a)),
                width=3,
            )
    note_a = fade_window(t, 6.2, 10, 0.4, 0.25)
    cv.text(
        (cv.pad_x, cv.h - cv.safe_bot - (70 if cv.portrait else 36)),
        "No work starts before the retainer is signed.",
        body(26 if cv.portrait else 22, "medium"),
        GOLD,
        alpha=note_a,
    )
    _footer(cv, t, LEGAL)


def draw_inquiry(cv: Canvas, t: float) -> None:
    if _end_or_body(cv, t):
        return
    _chrome(cv, t)
    _kicker_block(cv, t, "CONFIDENTIAL INQUIRY", ["START IN", "CONFIDENCE."], 1.5)
    rows = [
        (SITE, 3.0),
        (EMAIL, 3.5),
        ("Signed retainer before work begins", 4.2),
    ]
    y = cv.h * (0.52 if cv.portrait else 0.58)
    for i, (label, start) in enumerate(rows):
        a = fade_window(t, start, 12, 0.35, 0.25)
        cv.text((cv.pad_x, y + i * 64), label, head(42 if cv.portrait else 36, "semibold"), WHITE if i < 2 else TEAL, alpha=a)
    _footer(cv, t, LEGAL)


SPOTS = [
    {
        "num": "01",
        "slug": "brand-intro",
        "title": "Brand intro",
        "duration": 24.0,
        "cover_t": 5.4,
        "draw": draw_brand_intro,
        "seed": 11,
    },
    {
        "num": "02",
        "slug": "surveillance",
        "title": "Corporate and undercover surveillance",
        "duration": 24.0,
        "cover_t": 6.0,
        "draw": draw_surveillance,
        "seed": 22,
    },
    {
        "num": "03",
        "slug": "court-ready-documentation",
        "title": "Court-ready documentation",
        "duration": 24.0,
        "cover_t": 5.8,
        "draw": draw_court_ready,
        "seed": 33,
    },
    {
        "num": "04",
        "slug": "locates-skip-tracing",
        "title": "Locates / skip tracing",
        "duration": 22.0,
        "cover_t": 5.6,
        "draw": draw_locates,
        "seed": 44,
    },
    {
        "num": "05",
        "slug": "process-serving",
        "title": "Process serving",
        "duration": 24.0,
        "cover_t": 5.8,
        "draw": draw_process,
        "seed": 55,
    },
    {
        "num": "06",
        "slug": "law-firms-insurers",
        "title": "Law firms and insurers",
        "duration": 24.0,
        "cover_t": 5.6,
        "draw": draw_law_firms,
        "seed": 66,
    },
    {
        "num": "07",
        "slug": "drone-services",
        "title": "Drone services",
        "duration": 22.0,
        "cover_t": 5.4,
        "draw": draw_drone,
        "seed": 77,
    },
    {
        "num": "08",
        "slug": "how-it-works",
        "title": "How it works",
        "duration": 26.0,
        "cover_t": 7.2,
        "draw": draw_how,
        "seed": 88,
    },
    {
        "num": "09",
        "slug": "confidential-inquiry",
        "title": "Confidential inquiry",
        "duration": 22.0,
        "cover_t": 5.6,
        "draw": draw_inquiry,
        "seed": 99,
    },
]


def render_frame(spot: dict, width: int, height: int, t: float) -> Canvas:
    cv = Canvas(width, height, spot["duration"], seed=spot["seed"])
    spot["draw"](cv, t)
    cv.finish(t)
    return cv
