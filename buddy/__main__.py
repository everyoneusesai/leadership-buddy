"""Command line.

  python -m buddy chat [--mode prep|practise|reflect|nudge|onboard] [--model-file config/leadership_model.toml]
  python -m buddy scan samples/pulse_comments.csv
  python -m buddy check "text"            # guardrails only, no API call
"""
from __future__ import annotations

import argparse
import csv
import sys

from . import config, guardrails


def cmd_check(args) -> int:
    r = guardrails.check(args.text)
    print("HUMAN ONLY" if r.human_only else "OK for the buddy", f"({r.rule}: '{r.matched}')" if r.human_only else "")
    if r.human_only:
        print(guardrails.handoff_message(r))
    return 0


def cmd_chat(args) -> int:
    from .engine import Buddy

    buddy = Buddy(config.load(args.model_file))
    print(f"Leadership Buddy for {buddy.model.company}. Type 'quit' to end. Nothing is saved.\n")
    while True:
        try:
            text = input("you > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"quit", "exit"}:
            break
        if not text:
            continue
        out, route = buddy.reply(text, mode=args.mode)
        tag = f"[{route.route}{'/' + buddy.mode if route.route == 'agent' else ''}]"
        print(f"\nbuddy {tag} > {out}\n")
    return 0


def cmd_scan(args) -> int:
    from .engine import Buddy

    with open(args.csv, newline="", encoding="utf-8") as f:
        comments = [row["comment"] for row in csv.DictReader(f)]
    report = Buddy(config.load(args.model_file)).scan(comments)
    print(f"Comments read: {report.comments_read}\n")
    for label, items in (("Strengths", report.strengths), ("Gaps", report.gaps)):
        print(label)
        for t in items:
            print(f"  - {t.theme} [{t.standard}] ({t.comments} comments): {t.paraphrase}")
    print("\nActions")
    for a in report.actions:
        print(f"  - {a.action} | owner: {a.owner_role} | measure: {a.measure}")
    print(f"\nCaution: {report.caution}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="buddy")
    p.add_argument("--model-file", default=None, help="Leadership model TOML (default: config/leadership_model.toml)")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("chat")
    c.add_argument("--mode", choices=["prep", "practise", "reflect", "nudge", "onboard"])
    c.set_defaults(fn=cmd_chat)
    s = sub.add_parser("scan")
    s.add_argument("csv")
    s.set_defaults(fn=cmd_scan)
    k = sub.add_parser("check")
    k.add_argument("text")
    k.set_defaults(fn=cmd_check)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
