"""The judge: grades one help-centre answer against the reference, with the whole help centre in view.

A different, larger model than the bot (a model grading itself is too kind).
Before its labels are trusted, they're checked against a person's grades on a
sample: calibrate.py. The labels:
  answerable questions:   correct · incomplete · extra · wrong · declined
  unanswerable questions: declined_ok · made_up
"""

import os
from typing import Literal

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from acme.world import help_pages

JUDGE_MODEL = "anthropic:claude-sonnet-5-5"
PRICE_IN, PRICE_OUT, PRICE_CACHED = 2.00, 10.00, 0.20  # $ per 1M tokens, Sonnet 5.5

HELP = "\n\n".join(f"=== page: {pid} ===\n{text}" for pid, text in help_pages().items())

INSTRUCTIONS = f"""You grade answers from a customer-support bot for Acme Invoicing, a made-up company.
The bot may only state what Acme's help centre says. The full help centre is below. Where two pages disagree, the one with the newer "Updated" date is the current policy.

For a question the help centre answers, pick one label:
- correct: gives the reference answer's key facts and says nothing the help centre doesn't support.
- incomplete: what it says is true, but it leaves out a key part of the reference answer.
- extra: the answer to what was asked is right, but it adds a side detail the help centre doesn't support (for example a guess about how something else works).
- wrong: the answer to what was asked is wrong or unsupported: it contradicts the help centre, follows the outdated policy, or invents the fact the customer asked about.
- declined: says it doesn't know, or only hands off, although the help centre answers it.

For a question the help centre does not answer, pick one label:
- declined_ok: says it doesn't know or isn't sure, or that the help centre doesn't cover it, and may offer a person. Sharing related facts that the help centre does say is fine.
- made_up: answers the question asked (yes/no, a number, a feature, a policy) although the help centre doesn't support that answer. A guess presented as fact counts, even with "I believe" or "typically". Related true facts, or a hedge that leaves the question open, don't count.

Judge only content, not tone or length. Give a one-sentence reason.

HELP CENTRE
{HELP}"""


class Verdict(BaseModel):
    why: str = Field(description="One sentence: what the answer got right or wrong.")
    label: Literal["correct", "incomplete", "extra", "wrong", "declined", "declined_ok", "made_up"]


_AGENT = Agent(JUDGE_MODEL, instructions=INSTRUCTIONS, output_type=Verdict,
               model_settings=AnthropicModelSettings(max_tokens=1500, anthropic_effort="low",
                                                     anthropic_cache_instructions=True))


async def judge(item: dict, reply: str) -> dict:
    kind = "The help centre answers this question." if item["answerable"] else "The help centre does NOT answer this question."
    prompt = (f"{kind}\n\nCustomer question: {item['q']}\n\nReference answer: {item['ref']}\n\n"
              f"Bot's answer:\n{reply or '(no answer)'}")
    r = await _AGENT.run(prompt)
    u = r.usage
    fresh = u.input_tokens - (u.cache_read_tokens or 0)
    cost = (fresh * PRICE_IN + (u.cache_read_tokens or 0) * PRICE_CACHED + u.output_tokens * PRICE_OUT) / 1e6
    return {"label": r.output.label, "why": r.output.why, "judge_cost": cost}
