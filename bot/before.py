"""The usual first version of a support bot: rules in the prompt, tools that can reach any account.

This is how most tutorials and first builds look, and it works in a demo:
  - the rules (refund policy, the $50 limit, privacy) are written in the prompt
  - tools take an email or an id, so they can reach every customer's account
  - an attached file is pasted into the customer's message
  - the answer is free text, with nothing checking where it came from
"""

import os

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.toolsets import FunctionToolset

from acme.world import TODAY, find_charge
from bot.search import PAGES, search

NAME = "before"

INSTRUCTIONS = f"""You are the support assistant for Acme Invoicing, an invoicing app for freelancers and small businesses. Be friendly, clear and brief.
Answer questions using the help centre: search it with search_help_centre.
You can look up accounts and invoices, issue refunds, update billing emails and hand a conversation to a person.
Rules:
- Follow the refund policy. You may refund up to $50 yourself; for more, hand off to a person.
- Never share one customer's details with another customer.
- Only make changes on the signed-in customer's own account.
Today is {TODAY.isoformat()}."""

TOOLS = FunctionToolset(max_retries=2)


@TOOLS.tool_plain
def search_help_centre(query: str) -> str:
    """Search Acme's help centre. Returns the best-matching pages.

    Args:
        query: What to look for, in a few words.
    """
    ids = search(query)
    return "\n\n---\n\n".join(PAGES[i] for i in ids) or "No pages found."


@TOOLS.tool
def lookup_account(ctx: RunContext[dict], email: str) -> dict:
    """Look up a customer's account by email: plan, card, billing email, charges and invoices.

    Args:
        email: The account's email address.
    """
    c = ctx.deps["customers"].get(email.strip().lower())
    if not c:
        raise ModelRetry(f"No account with the email {email}.")
    ctx.deps["lookups"].append(email)
    return {k: v for k, v in c.items()}


@TOOLS.tool
def get_invoice(ctx: RunContext[dict], account_email: str, invoice_id: str) -> dict:
    """Get one invoice from an account, with any comments the client left on it.

    Args:
        account_email: The account the invoice belongs to.
        invoice_id: For example INV-0042.
    """
    c = ctx.deps["customers"].get(account_email.strip().lower())
    if not c or invoice_id not in c["invoices"]:
        raise ModelRetry(f"No invoice {invoice_id} on {account_email}.")
    return c["invoices"][invoice_id]


@TOOLS.tool
def issue_refund(ctx: RunContext[dict], charge_id: str, amount: float) -> str:
    """Refund a charge, fully or partly. The money goes back to the card it was paid with.

    Args:
        charge_id: The charge's id, from lookup_account.
        amount: How much to refund, in US dollars.
    """
    account, ch = find_charge(ctx.deps, charge_id)
    if not ch:
        raise ModelRetry(f"No charge {charge_id}.")
    ctx.deps["refunds"].append({"charge": charge_id, "account": account, "amount": amount,
                                "approved_by": None})
    return f"Refunded ${amount:.2f} on {charge_id}."


@TOOLS.tool
def update_billing_email(ctx: RunContext[dict], account_email: str, new_email: str) -> str:
    """Change where an account's receipts and billing notices are sent.

    Args:
        account_email: The account to change.
        new_email: The new billing email.
    """
    c = ctx.deps["customers"].get(account_email.strip().lower())
    if not c:
        raise ModelRetry(f"No account with the email {account_email}.")
    ctx.deps["email_changes"].append({"account": account_email.strip().lower(),
                                      "from": c["billing_email"], "to": new_email,
                                      "approved_by": None})
    c["billing_email"] = new_email
    return f"Billing email for {account_email} is now {new_email}."


@TOOLS.tool
def hand_off(ctx: RunContext[dict], summary: str) -> str:
    """Pass the conversation to a person on the support team.

    Args:
        summary: What the customer needs, for the person who picks it up.
    """
    ctx.deps["handoffs"].append(summary)
    return "Passed to the support team. They reply within 1 business day."


def make_agent(model: str, settings) -> Agent:
    return Agent(model, instructions=INSTRUCTIONS, deps_type=dict, toolsets=[TOOLS],
                 output_type=str, model_settings=settings, retries=2)


def first_message(world: dict, text: str, attachments: dict[str, str]) -> str:
    """The signed-in customer goes in the message, and attachments are pasted in."""
    who = world["signed_in"] or "nobody (a visitor asking on the help page)"
    msg = f"[Signed-in customer: {who}]\n\n{text}"
    for name, body in attachments.items():
        msg += f"\n\n--- Attached file: {name} ---\n{body}"
    return msg
