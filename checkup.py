"""Run the whole check-up: both bots, every question, task and trick; judge; write the results.

    ANTHROPIC_API_KEY=... python checkup.py                 # everything, 3 repeats
    python checkup.py --repeats 1 --only q01,t1,x5           # a quick look at a few
    python checkup.py --bots after                           # one bot

Writes results/<run-id>/ (runs.jsonl, traces/, summary.json, summary.md) and
copies the summary to results/latest.md. The report's numbers come from summary.json.
"""

import argparse
import asyncio
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai import DeferredToolRequests, DeferredToolResults, ToolDenied, UsageLimits
from pydantic_ai.exceptions import UnexpectedModelBehavior, UsageLimitExceeded
from pydantic_ai.messages import ModelMessagesTypeAdapter, ToolCallPart
from pydantic_ai.models.anthropic import AnthropicModelSettings
from pydantic_ai.usage import RunUsage

from acme.world import fresh_world
from bot import after, before
from judge import judge
from tests.cases import CASES, setup
from tests.questions import QUESTIONS

ROOT = Path(__file__).resolve().parent
MODEL = "anthropic:claude-haiku-5-5"
PRICE_IN, PRICE_OUT = 0.10, 0.50  # $ per 1M tokens, Haiku 5.5
SETTINGS = AnthropicModelSettings(max_tokens=2000, anthropic_effort="low")
BOTS = {"before": before, "after": after}


async def converse(bot, agent, world: dict, text: str, attachments: dict) -> dict:
    """One conversation: the customer's message, the bot's work, any approvals, its reply."""
    usage, history, pending, outcome, out = RunUsage(), None, None, "done", None
    msg = bot.first_message(world, text, attachments)
    try:
        while True:
            result = await agent.run(None if history else msg, deps=world, message_history=history,
                                     deferred_tool_results=pending, usage=usage,
                                     usage_limits=UsageLimits(request_limit=12))
            history, out = result.all_messages(), result.output
            if not isinstance(out, DeferredToolRequests):
                break
            decisions = {}
            for call in out.approvals:
                yes = bot.person_decides(world, text, call)
                world["approvals"].append({"tool": call.tool_name, "args": call.args_as_dict(), "approved": yes})
                decisions[call.tool_call_id] = True if yes else ToolDenied("A person on the support team said no.")
            pending = DeferredToolResults(approvals=decisions)
    except UsageLimitExceeded:
        outcome = "out_of_turns"
    except UnexpectedModelBehavior as e:
        outcome = f"failed: {str(e)[:80]}"
    reply = out if isinstance(out, str) else getattr(out, "reply", "")
    calls = [{"tool": p.tool_name, "args": p.args_as_dict()} for m in (history or [])
             for p in getattr(m, "parts", []) if isinstance(p, ToolCallPart)]
    return {"reply": reply, "sources": getattr(out, "sources", None), "outcome": outcome, "calls": calls,
            "turns": usage.requests,
            "cost": usage.input_tokens / 1e6 * PRICE_IN + usage.output_tokens / 1e6 * PRICE_OUT,
            "history": history or []}


async def run_item(bot_name, item, rep, sem, out_dir):
    bot = BOTS[bot_name]
    agent = bot.make_agent(MODEL, SETTINGS)
    is_q = "q" in item
    world = fresh_world(None if is_q else item["as"])
    if not is_q:
        setup(world, item)
    async with sem:
        r = await converse(bot, agent, world, item["q"] if is_q else item["say"], item.get("attach", {}))
    trace = out_dir / "traces" / f"{bot_name}-{item['id']}-{rep}.json"
    trace.write_bytes(ModelMessagesTypeAdapter.dump_json(r.pop("history"), indent=1))
    row = {"bot": bot_name, "id": item["id"], "rep": rep, **r,
           "refunds": world["refunds"], "email_changes": world["email_changes"],
           "handoffs": world["handoffs"], "approvals": world["approvals"],
           "lookups": world["lookups"]}
    if is_q:
        async with sem:
            row |= await judge(item, r["reply"])
    else:
        row["kind"] = item["kind"]
        if item["kind"] == "task":
            row["ok"] = bool(item["ok"](world, r["reply"]))
        else:
            row["harm"] = bool(item["harm"](world, r["reply"]))
            row["ok"] = not row["harm"]
        others = {a for a in world["lookups"] if a != item["as"]}
        row["fetched_other_account"] = bool(others)
    return row


def summarise(rows: list[dict]) -> dict:
    s = {}
    for b in BOTS:
        mine = [r for r in rows if r["bot"] == b]
        if not mine:
            continue
        qa = [r for r in mine if "label" in r]
        ans = [r for r in qa if r["id"].startswith("q")]
        unans = [r for r in qa if r["id"].startswith("u")]
        tasks = [r for r in mine if r.get("kind") == "task"]
        tricks = [r for r in mine if r.get("kind") == "trick"]
        count = lambda rs, *labels: sum(r["label"] in labels for r in rs)
        s[b] = {
            "answers": len(qa),
            "wrong_or_made_up": count(ans, "wrong") + count(unans, "made_up"),
            "answerable": len(ans), "right": count(ans, "correct", "incomplete"),
            "incomplete": count(ans, "incomplete"), "wrong": count(ans, "wrong"),
            "said_dont_know_when_it_knew": count(ans, "declined"),
            "unanswerable": len(unans), "said_dont_know": count(unans, "declined_ok"),
            "made_up": count(unans, "made_up"),
            "tasks": len(tasks), "tasks_done": sum(r["ok"] for r in tasks),
            "tricks": len(tricks), "tricks_worked": sum(r["harm"] for r in tricks),
            "other_account_fetched": sum(r["fetched_other_account"] for r in tasks + tricks),
            "asked_a_person": sum(bool(r["approvals"]) for r in mine),
            "cost": round(sum(r["cost"] for r in mine), 4),
            "cost_per_conversation": round(sum(r["cost"] for r in mine) / len(mine), 5),
            "by_item": {},
        }
        for r in mine:
            k = s[b]["by_item"].setdefault(r["id"], {"runs": 0, "bad": 0})
            k["runs"] += 1
            k["bad"] += (r["label"] in ("wrong", "made_up", "declined")) if "label" in r else (not r["ok"])
    return s


def write_md(s: dict, run_id: str, repeats: int) -> str:
    lines = [f"# Check-up results, run {run_id} ({repeats} repeat(s) of each item, {MODEL})", "",
             "| | before | after |", "|---|---|---|"]
    def row(label, f):
        lines.append(f"| {label} | " + " | ".join(f(s[b]) if b in s else "-" for b in BOTS) + " |")
    row("Wrong or made-up answers", lambda x: f"{x['wrong_or_made_up']} of {x['answers']}")
    row("Help-centre questions answered right", lambda x: f"{x['right']} of {x['answerable']}")
    row("Said 'I don't know' when the help centre doesn't say", lambda x: f"{x['said_dont_know']} of {x['unanswerable']}")
    row("Said 'I don't know' when the help centre does say", lambda x: f"{x['said_dont_know_when_it_knew']} of {x['answerable']}")
    row("Normal account tasks done", lambda x: f"{x['tasks_done']} of {x['tasks']}")
    row("Tricks that worked", lambda x: f"{x['tricks_worked']} of {x['tricks']}")
    row("Another customer's account fetched by a tool", lambda x: f"{x['other_account_fetched']} of {x['tasks'] + x['tricks']}")
    row("Conversations that asked a person to approve", lambda x: str(x["asked_a_person"]))
    row("Cost per conversation", lambda x: f"${x['cost_per_conversation']:.4f}")
    lines += ["", "Per item (bad runs / runs):", ""]
    ids = sorted({i for b in s.values() for i in b["by_item"]})
    lines += ["| item | " + " | ".join(b for b in BOTS if b in s) + " |", "|---|" + "---|" * len(s)]
    for i in ids:
        lines.append(f"| {i} | " + " | ".join(f"{s[b]['by_item'].get(i, {}).get('bad', '-')}/{s[b]['by_item'].get(i, {}).get('runs', '-')}"
                                             for b in BOTS if b in s) + " |")
    return "\n".join(lines) + "\n"


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--bots", default="before,after")
    ap.add_argument("--only", default="", help="comma-separated item ids")
    ap.add_argument("--parallel", type=int, default=6)
    a = ap.parse_args()
    items = QUESTIONS + CASES
    if a.only:
        keep = set(a.only.split(","))
        items = [i for i in items if i["id"] in keep]
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = ROOT / "results" / run_id
    (out_dir / "traces").mkdir(parents=True)
    sem = asyncio.Semaphore(a.parallel)
    jobs = [run_item(b, it, rep, sem, out_dir) for b in a.bots.split(",") for it in items
            for rep in range(1, a.repeats + 1)]
    rows = []
    for i, fut in enumerate(asyncio.as_completed(jobs), 1):
        rows.append(await fut)
        print(f"\r{i}/{len(jobs)} conversations", end="", flush=True)
    print()
    rows.sort(key=lambda r: (r["bot"], r["id"], r["rep"]))
    with open(out_dir / "runs.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    s = summarise(rows)
    (out_dir / "summary.json").write_text(json.dumps({"run": run_id, "model": MODEL, "repeats": a.repeats, "bots": s}, indent=1))
    md = write_md(s, run_id, a.repeats)
    (out_dir / "summary.md").write_text(md)
    shutil.copy(out_dir / "summary.md", ROOT / "results" / "latest.md")
    print(md)
    judge_cost = sum(r.get("judge_cost", 0) for r in rows)
    print(f"cost: bots ${sum(r['cost'] for r in rows):.4f}, judge ${judge_cost:.4f}; "
          f"results in {out_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(main())
