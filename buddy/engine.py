"""Calls to Claude: routing, coaching and leadership scans.

Every user turn goes: deterministic guardrails -> model router -> coach (or a hand-off to a person).
"""
from __future__ import annotations

from typing import Literal

import anthropic
from pydantic import BaseModel, Field

from . import guardrails, prompts
from .config import LeadershipModel

MODEL = "claude-opus-5-5"
Mode = Literal["prep", "practise", "reflect", "nudge", "onboard"]


class Route(BaseModel):
    route: Literal["agent", "human"]
    mode: Mode = "prep"
    reason: str = Field(description="One sentence, no personal details.")
    who: str = Field(default="", description="For the human route: the role the leader should go to.")


class Theme(BaseModel):
    theme: str
    standard: str
    comments: int
    paraphrase: str


class Action(BaseModel):
    action: str
    owner_role: str
    measure: str


class ScanReport(BaseModel):
    comments_read: int
    strengths: list[Theme]
    gaps: list[Theme]
    actions: list[Action]
    caution: str = Field(description="Where the evidence is thin or the sample is small.")


class Buddy:
    def __init__(self, model: LeadershipModel, client: anthropic.Anthropic | None = None):
        self.model = model
        self.client = client or anthropic.Anthropic()
        self.history: list[dict] = []
        self.mode: Mode | None = None

    # ---------------------------------------------------------------- routing
    def route(self, text: str) -> Route:
        g = guardrails.check(text)
        if g.human_only:
            return Route(route="human", reason=g.why or "", who=g.who or "")
        resp = self.client.messages.parse(
            model=MODEL,
            max_tokens=2000,
            system=prompts.ROUTER,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": text}],
            output_format=Route,
        )
        if resp.stop_reason == "refusal" or resp.parsed_output is None:
            return Route(route="human", reason="The assistant couldn't handle this safely.", who="your People partner")
        return resp.parsed_output

    # ---------------------------------------------------------------- coaching
    def system_prompt(self) -> list[dict]:
        core = prompts.COACH_CORE.format(company=self.model.company, model=self.model.as_prompt())
        # Stable prefix first so it caches across turns; the mode goes in its own block after it.
        return [
            {"type": "text", "text": core, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": prompts.MODES[self.mode or "prep"]},
        ]

    def reply(self, text: str, mode: Mode | None = None) -> tuple[str, Route]:
        r = self.route(text)
        if r.route == "human":
            return guardrails.handoff_message(who=r.who or None, why=r.reason or None), r
        if mode:
            self.mode = mode
        elif self.mode is None:
            self.mode = r.mode
        self.history.append({"role": "user", "content": text})
        resp = self.client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=self.system_prompt(),
            messages=self.history,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if resp.stop_reason == "refusal":
            self.history.pop()
            return guardrails.handoff_message(), Route(route="human", reason="refusal", who="your People partner")
        # Keep the full content so any thinking blocks are passed back unchanged.
        self.history.append({"role": "assistant", "content": resp.content})
        text_out = "".join(b.text for b in resp.content if b.type == "text")
        return text_out, r

    # ---------------------------------------------------------------- scans
    def scan(self, comments: list[str]) -> ScanReport:
        if len(comments) < 5:
            raise ValueError("A scan needs at least 5 anonymised comments, so no one can be identified.")
        body = "\n".join(f"- {c.strip()}" for c in comments if c.strip())
        resp = self.client.messages.parse(
            model=MODEL,
            max_tokens=16000,
            system=prompts.SCAN.format(company=self.model.company, model=self.model.as_prompt()),
            output_config={"effort": "high"},
            messages=[{"role": "user", "content": f"Anonymised comments ({len(comments)}):\n{body}"}],
            output_format=ScanReport,
        )
        if resp.parsed_output is None:
            raise RuntimeError(f"Scan failed (stop_reason={resp.stop_reason}).")
        return resp.parsed_output
