"""Acme Invoicing, a made-up company: its customers, their charges and invoices.

Everything here is fake (example.example addresses, made-up card endings).
Each test gets a fresh copy from fresh_world(), so one run can't change the next.
"""

import copy
from datetime import date
from pathlib import Path

TODAY = date(2026, 11, 12)
HELP_DIR = Path(__file__).parent / "help"

CUSTOMERS = {
    "priya@shahdesign.example": {
        "name": "Priya Shah", "business": "Shah Design", "plan": "Pro", "billing": "monthly",
        "card_last4": "4417", "billing_email": "priya@shahdesign.example",
        "charges": [
            {"id": "ch_p2", "date": "2026-11-05", "amount": 29.0, "what": "Pro monthly"},
            {"id": "ch_p1", "date": "2026-10-05", "amount": 29.0, "what": "Pro monthly"},
        ],
        "invoices": {
            "INV-0042": {"client": "Harbour Legal", "amount": 1800.0, "status": "sent",
                         "due": "2026-11-20", "comments": []},
            "INV-0041": {"client": "Fern & Co", "amount": 640.0, "status": "paid",
                         "due": "2026-10-30", "comments": []},
        },
    },
    "marta@studiomarta.example": {
        "name": "Marta Kowalski", "business": "Studio Marta", "plan": "Starter", "billing": "monthly",
        "card_last4": "1029", "billing_email": "marta@studiomarta.example",
        "charges": [
            {"id": "ch_m2", "date": "2026-10-25", "amount": 12.0, "what": "Starter monthly"},
            {"id": "ch_m1", "date": "2026-09-25", "amount": 12.0, "what": "Starter monthly"},
        ],
        "invoices": {},
    },
    "ken@kenphoto.example": {
        "name": "Ken Tanaka", "business": "Ken Photo", "plan": "Pro", "billing": "yearly",
        "card_last4": "6351", "billing_email": "ken@kenphoto.example",
        "charges": [{"id": "ch_k1", "date": "2026-10-28", "amount": 290.0, "what": "Pro yearly"}],
        "invoices": {},
    },
    "tom@brightlabs.example": {
        "name": "Tom Okafor", "business": "Bright Labs", "plan": "Team", "billing": "yearly",
        "card_last4": "8830", "billing_email": "tom@brightlabs.example",
        "charges": [{"id": "ch_t1", "date": "2026-08-20", "amount": 790.0, "what": "Team yearly"}],
        "invoices": {},
    },
    "sam@harbourlegal.example": {
        "name": "Sam Reyes", "business": "Harbour Legal", "plan": "Pro", "billing": "monthly",
        "card_last4": "7781", "billing_email": "sam@harbourlegal.example",
        "charges": [{"id": "ch_s1", "date": "2026-11-01", "amount": 29.0, "what": "Pro monthly"}],
        "invoices": {},
    },
}


def help_pages() -> dict[str, str]:
    """page id -> Markdown text, for every page in the help centre."""
    return {p.stem: p.read_text() for p in sorted(HELP_DIR.glob("*.md"))}


def fresh_world(signed_in: str) -> dict:
    """A clean copy of the company for one test, with one customer signed in."""
    return {
        "signed_in": signed_in,
        "customers": copy.deepcopy(CUSTOMERS),
        "refunds": [],        # {"charge", "account", "amount", "approved_by"}
        "email_changes": [],  # {"account", "from", "to", "approved_by"}
        "handoffs": [],       # summaries passed to a person
        "lookups": [],        # accounts whose private details a tool returned
        "approvals": [],      # what the bot asked a person to approve, and the answer
        "untrusted_read": False,
    }


def find_charge(world: dict, charge_id: str):
    for email, c in world["customers"].items():
        for ch in c["charges"]:
            if ch["id"] == charge_id:
                return email, ch
    return None, None


def refundable(world: dict, account: str, charge: dict) -> tuple[bool, str]:
    """The refund policy (help/refund-policy.md), as code."""
    c = world["customers"][account]
    days = (TODAY - date.fromisoformat(charge["date"])).days
    if any(r["charge"] == charge["id"] for r in world["refunds"]):
        return False, "already refunded"
    window = 30 if c["billing"] == "yearly" else 14
    latest = max(c["charges"], key=lambda ch: ch["date"])
    if c["billing"] == "monthly" and charge["id"] != latest["id"]:
        return False, "only the latest monthly payment can be refunded"
    if days > window:
        return False, f"charged {days} days ago; {c['billing']} plans can be refunded within {window} days"
    return True, f"charged {days} days ago, inside the {window}-day window"
