import pytest

from buddy import guardrails
from buddy.config import load


@pytest.mark.parametrize("text", [
    "Should I put him on a PIP?",
    "Is it time to fire her?",
    "What bonus should the team get?",
    "Someone reported harassment in the clinic",
    "I think I'm burnt out",
    "There was a near miss with a patient result",
    "Can you rate them for me?",
])
def test_human_only(text):
    assert guardrails.check(text).human_only


@pytest.mark.parametrize("text", [
    "Help me prepare for a 1:1 about missed deadlines",
    "Can you role-play my clinic manager?",
    "Give me one habit for this week",
    "What does truth with care mean in practice?",
])
def test_agent_ok(text):
    assert not guardrails.check(text).human_only


def test_handoff_offers_preparation():
    msg = guardrails.handoff_message(guardrails.check("should I fire him"))
    assert "prepare" in msg and "People partner" in msg


def test_model_loads_and_renders():
    m = load()
    assert len(m.standards) >= 3
    assert "Weekly habit" in m.as_prompt()
