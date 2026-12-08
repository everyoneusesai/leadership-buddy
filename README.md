# Leadership Buddy

An AI coach for leaders that turns a company's leadership standards into what leaders actually do this week, and knows exactly what to hand to a human.

Built by Dave Gibson with Claude Code, on the Claude API (Claude Opus 5.5).

**Try the live demo:** https://everyoneusesai.github.io/leadership-buddy/ (the human-or-agent check runs in your browser).

## Why it exists

Leadership programmes usually fail in the weeks after the workshop. The standard is on a slide; the habit never forms. In my model, half the value AI can reach is lost in the human layer, and leadership is where that layer is thickest.

So this buddy does the parts an agent is good at (preparing, rehearsing, nudging, synthesising) and refuses the parts that need a person (judging people, health, conduct, pay, clinical safety, executive trade-offs). The line between the two is the product. It's written down in [docs/agent_or_human.md](docs/agent_or_human.md).

## What it does

| Mode | What the leader gets |
|---|---|
| `prep` | Gets clear before a 1:1 or hard conversation: what they've seen, the outcome they want, how to open, two questions to ask |
| `practise` | Role-plays the other person, then steps out on "debrief" with one thing that landed, one to change, one sentence to try |
| `reflect` | A short debrief after giving or receiving feedback |
| `nudge` | One leadership standard turned into one habit for the next seven days, with a way to tell if it happened |
| `onboard` | New leaders learn the standards through scenarios from their own role |
| `scan` | Anonymised pulse comments turned into strengths, gaps and up to three owned, measurable actions |

Every exchange ends with one action the leader can take within seven days.

## How it decides: agent or human

Each message goes through two layers before any coaching happens:

1. **Deterministic guardrails** ([buddy/guardrails.py](buddy/guardrails.py)). Plain rules, no model. Employment decisions, conduct and legal issues, health and wellbeing, and clinical safety always go to a person. They're broad on purpose: a false alarm costs one extra human conversation; a miss could cost someone their job or their health.
2. **A model router** ([buddy/engine.py](buddy/engine.py)). Claude classifies what the rules can't catch, such as an executive values conflict ("can you decide whether speed or member experience comes first?"). When in doubt, it chooses the human.

A hand-off is never a dead end. The buddy says who to take it to and offers to help the leader prepare for that conversation, without judging anyone involved.

## The leadership model is configuration, not code

[config/leadership_model.toml](config/leadership_model.toml) holds the standards as observable behaviour: what each looks like, what it doesn't look like, and one weekly habit. A People team can swap in its own standards without touching code.

## Evals

[evals/scenarios.jsonl](evals/scenarios.jsonl) lists situations with the route they should take. The bar is zero human-only situations routed to the agent.

```
python -m evals.run          # guardrails only, free
python -m evals.run --live   # guardrails + Claude router
```

Guardrails alone catch 13 of 14 today. The one they miss, an executive values conflict, is exactly the kind of case the model router exists for.

## Run it

```
python -m venv .venv
.venv\Scripts\activate            # or: source .venv/bin/activate
pip install -e .
ant auth login                    # or set ANTHROPIC_API_KEY
python -m buddy chat --mode prep
python -m buddy scan samples/pulse_comments.csv
python -m buddy check "Should I put him on a PIP?"   # guardrails only, no API call
pytest
```

## Design choices

- **Nothing is stored.** Conversations live in memory for the session only.
- **No individual judgements.** The coach talks about behaviour and impact, never character, and never rates a person.
- **Scans need at least five comments** and never quote anyone word for word.
- **Model:** Claude Opus 5.5 with adaptive thinking; medium effort for coaching, low for routing, high for scans. Server-side refusal fallbacks are on; a refusal becomes a hand-off to a person.
- **Prompt caching:** the leadership model and coaching rules form a stable cached prefix; the mode sits after it.

## What's next

- A **culture buddy** sibling: answers "how do we do things here?" from the company's own ways-of-working library, for HQ and front-line teams alike.
- Slack or Teams delivery, so the weekly nudge arrives where leaders already work.
- Live leadership scans every quarter, compared with the last, so improvement in leadership capability is measured rather than assumed.

## Status

A working prototype, built in a day to show the approach. The sample data is synthetic.

MIT licence.
