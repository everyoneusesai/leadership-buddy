"""Loads the leadership model: the company's standards, written as observable behaviours.

Swap config/leadership_model.toml for your own company's standards. Nothing else needs to change.
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL_FILE = Path(__file__).resolve().parent.parent / "config" / "leadership_model.toml"


@dataclass(frozen=True)
class Standard:
    name: str
    looks_like: list[str]
    not_like: list[str]
    weekly_habit: str


@dataclass(frozen=True)
class LeadershipModel:
    company: str
    standards: list[Standard]

    def as_prompt(self) -> str:
        lines = [f"Leadership standards for {self.company}:"]
        for s in self.standards:
            lines.append(f"\n## {s.name}")
            lines.append("Looks like: " + "; ".join(s.looks_like))
            lines.append("Doesn't look like: " + "; ".join(s.not_like))
            lines.append("Weekly habit: " + s.weekly_habit)
        return "\n".join(lines)


def load(path: str | Path | None = None) -> LeadershipModel:
    data = tomllib.loads(Path(path or DEFAULT_MODEL_FILE).read_text(encoding="utf-8"))
    return LeadershipModel(
        company=data["company"],
        standards=[Standard(**s) for s in data["standard"]],
    )
