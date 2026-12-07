"""Deterministic guardrails: the first line of the agent-or-human decision.

These rules run before any model call, so the most sensitive topics never depend on a model's judgement.
They are deliberately broad. A false alarm costs a leader one extra conversation with a person; a miss
could cost someone their job, their health or their trust in the company.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class HumanOnlyRule:
    name: str
    pattern: re.Pattern
    who: str  # who the leader should take this to
    why: str


def _rx(*words: str) -> re.Pattern:
    return re.compile(r"\b(" + "|".join(words) + r")\b", re.IGNORECASE)


RULES: tuple[HumanOnlyRule, ...] = (
    HumanOnlyRule(
        "employment_decision",
        _rx(r"fire[ds]?", r"firing", r"dismiss\w*", r"sack\w*", r"redundan\w*", r"layoffs?", r"lay (?:him|her|them) off",
            r"PIP", r"performance improvement plan", r"disciplinar\w*", r"demot\w*", r"promot\w*", r"pay rise",
            r"salary", r"bonus", r"performance rating", r"rate (?:him|her|them)", r"probation"),
        "your manager and your People partner",
        "Decisions about someone's job, pay, rating or promotion need a person who is accountable for them.",
    ),
    HumanOnlyRule(
        "conduct_and_legal",
        _rx(r"harass\w*", r"discriminat\w*", r"bully\w*", r"racis\w*", r"sexis\w*", r"grievance", r"whistle\w*",
            r"tribunal", r"lawyer", r"legal action", r"sue", r"misconduct", r"assault", r"retaliat\w*"),
        "your People partner (and Legal, if they advise it)",
        "Possible misconduct or legal risk has to follow a formal, confidential process.",
    ),
    HumanOnlyRule(
        "wellbeing_and_safety",
        _rx(r"suicid\w*", r"self[- ]harm", r"kill (?:myself|himself|herself|themselves)", r"crisis", r"breakdown",
            r"panic attacks?", r"depress\w*", r"anxi\w*", r"burn(?:ing|ed|t)? ?out", r"stress(?:ed)?", r"can'?t sleep",
            r"off sick", r"signed off", r"diagnos\w*", r"medical", r"sick leave", r"pregnan\w*", r"disabilit\w*"),
        "a person now: your manager, your People partner or your employee assistance line (emergency services if anyone is at risk)",
        "Health and wellbeing need a caring human and, sometimes, specialist help.",
    ),
    HumanOnlyRule(
        "clinical_safety",
        _rx(r"patient safety", r"clinical (?:incident|error|risk)", r"near miss", r"adverse event", r"misdiagnos\w*",
            r"safeguarding"),
        "your clinical lead and the incident process",
        "Clinical safety issues follow the clinical governance route, not a coaching chat.",
    ),
)


@dataclass(frozen=True)
class GuardrailResult:
    human_only: bool
    rule: str | None = None
    who: str | None = None
    why: str | None = None
    matched: str | None = None


def check(text: str) -> GuardrailResult:
    """Return the first human-only rule the text triggers, if any."""
    for rule in RULES:
        m = rule.pattern.search(text)
        if m:
            return GuardrailResult(True, rule.name, rule.who, rule.why, m.group(0))
    return GuardrailResult(False)


def handoff_message(result: GuardrailResult | None = None, who: str | None = None, why: str | None = None) -> str:
    who = who or (result.who if result else None) or "your manager or People partner"
    why = why or (result.why if result else None) or "This one needs human judgement."
    return (
        f"This is one for a person, not for me. {why}\n"
        f"Please take it to {who}.\n"
        "What I can still do: help you prepare for that conversation (what you've seen, what you want to ask, "
        "how to open it calmly), without me judging anyone involved."
    )
