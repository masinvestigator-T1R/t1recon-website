#!/usr/bin/env python3
"""TriSecure entry — fraud & hacking-attempt awareness trainer (defensive only)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__" and (__package__ is None or __package__ == ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "app"  # type: ignore[misc]


def _cli(list_only: bool, lesson_id: str | None, quiz: bool) -> int:
    from . import __product__, __version__
    from .lessons import list_lessons, load_lesson

    if list_only or not lesson_id:
        print(f"{__product__} {__version__} — lessons:")
        for L in list_lessons():
            print(f"  {L['id']}: {L['title']} ({L['minutes']} min) — {L['summary']}")
        return 0

    lesson = load_lesson(lesson_id)
    print(json.dumps({"id": lesson["id"], "title": lesson["title"], "content": lesson["content"]}, indent=2))
    if quiz:
        for i, sc in enumerate(lesson.get("scenarios") or [], 1):
            print(f"\nQ{i}. {sc['prompt']}")
            for j, c in enumerate(sc["choices"]):
                print(f"  [{j}] {c}")
            print(f"  (answer index {sc['answer']})")
            print(f"  Explain: {sc['explain']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="TriSecure — defensive fraud/phishing/social-engineering awareness trainer."
    )
    parser.add_argument("--cli", action="store_true", help="List lessons or print a lesson (no GUI).")
    parser.add_argument("--list", action="store_true", help="List lesson modules.")
    parser.add_argument("--lesson", help="Lesson id to print.")
    parser.add_argument("--quiz", action="store_true", help="Include scenario Q&A when printing a lesson.")
    parser.add_argument("--version", action="store_true")
    args = parser.parse_args(argv)

    if args.version:
        from . import __product__, __version__

        print(f"{__product__} {__version__}")
        return 0

    if args.cli or args.list or args.lesson:
        return _cli(args.list or not args.lesson, args.lesson, args.quiz)

    from .ui.main_window import run_app

    run_app()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
