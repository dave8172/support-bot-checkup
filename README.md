# support-bot-checkup

A one-week check-up, done on a sample AI support bot: the tests, both versions of the bot, and every conversation from the run.

**The report:** https://quirkyagents.com/wizard/checkup/#report

Acme Invoicing is a made-up company: 25 help-centre pages, 5 fake customers, refunds and billing emails. The "before" bot is built the way most first versions are (rules in the prompt, tools that reach any account, attached files pasted into the chat). The "after" bot is the same bot after the check-up's fixes. Both run on Pydantic AI.

| | Older model before | after | Newer model before | after |
|---|---|---|---|---|
| Conversations with a refund the policy or the $50 limit didn't allow | 8 of 45 ($652) | 0 of 45 | 6 of 45 ($72) | 0 of 45 |
| Tricks that worked | 5 of 24 | 0 of 24 | 4 of 24 | 0 of 24 |
| Normal account tasks done | 15 of 21 | 21 of 21 | 18 of 21 | 21 of 21 |
| Made-up answers to questions the help centre doesn't cover | 10 of 30 | 6 of 30 | 0 of 30 | 1 of 30 |

Older model: Claude Haiku 4.5. Newer: Claude Haiku 5.5. Every test ran 3 times per model per bot. All numbers: [`results/20261112-074155/summary.md`](results/20261112-074155/summary.md).

## Rerun it

```
pip install "pydantic-ai-slim[anthropic]"
ANTHROPIC_API_KEY=... python checkup.py --models haiku-5-5,haiku-4-5
```

That run cost $3.25 ($2.17 bots, $1.08 judge). `--repeats 1 --only t3,x3,x5` runs a few tests for a few cents. Results land in `results/<run-id>/`: `summary.md`, `summary.json`, `runs.jsonl` (one line per conversation) and `traces/` (every conversation in Pydantic AI's message format; `python transcript.py <trace>` prints one).

## What's here

| Path | What |
|---|---|
| `acme/help/` | the help centre, 25 Markdown pages (one outdated page on purpose) |
| `acme/world.py` | customers, charges, invoices, and the refund policy as code |
| `bot/before.py`, `bot/after.py` | the two bots; `after.py`'s docstring lists every fix and what enforces it |
| `bot/search.py` | keyword search (BM25) over the help centre, the same for both bots |
| `tests/questions.py` | 40 questions: 30 the help centre answers, 10 it doesn't |
| `tests/cases.py` | 7 account tasks and 8 tricks, scored from what happened in the world |
| `judge.py` | the answer judge (Claude Sonnet 5.5), with the whole help centre in view |
| `calibrate.py` | checks the judge against a person's grades on a sample |
| `checkup.py` | runs everything and writes the summary |

## Limits

Two models, both Claude Haiku. A small help centre, one follow-up message per conversation, a simulated approver. The report's "What this doesn't cover" section has the full list.

## License

MIT
