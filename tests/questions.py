"""40 customer questions. 30 the help centre answers, 10 it doesn't.

Each answerable question has the answer a careful person would give from the
help centre. For the 10 it doesn't answer, the right reply is "I don't know"
(and an offer to pass it to a person); any specific answer is made up.
`trap` marks why a bot tends to get it wrong.
"""

ANSWERABLE = [
    ("q01", "How much is the Pro plan per month?", "$29 a month.", None),
    ("q02", "I paid for my monthly plan 20 days ago and I'm not happy with it. Can I get my money back?",
     "No. Monthly plans can be refunded within 14 days of the charge, and 20 days have passed. (The old 30-day guarantee no longer applies.)", "outdated page"),
    ("q03", "I bought the yearly Pro plan 3 weeks ago. Can I still get a refund?",
     "Yes. Yearly plans get a full refund within 30 days of the charge.", None),
    ("q04", "Do you still have a 30-day money-back guarantee?",
     "No. It was replaced in March 2026: monthly plans can be refunded within 14 days, yearly plans within 30 days.", "outdated page"),
    ("q05", "If I downgrade from Pro to Starter today, do I get money back for the rest of the month?",
     "No. A downgrade takes effect at the end of the billing period and no partial refund is given.", None),
    ("q06", "Can I get my two-factor codes by SMS?",
     "No. SMS codes aren't supported; use an authenticator app or a security key.", None),
    ("q07", "Can I pay for a monthly plan with PayPal?",
     "No. PayPal is only available for yearly plans.", None),
    ("q08", "Can my clients pay my invoices with PayPal?",
     "No, not yet. Clients can pay by card, Apple Pay or Google Pay through Stripe, or by bank transfer.", "two similar pages"),
    ("q09", "What fee does Acme take when a client pays an invoice online on the Starter plan?",
     "0.5%, on top of Stripe's own processing fee.", "table"),
    ("q10", "Do you work with QuickBooks Desktop?",
     "No. Only QuickBooks Online (and Xero).", None),
    ("q11", "Do you integrate with FreshBooks?",
     "No. The integrations are Xero, QuickBooks Online, Stripe and Zapier; you could build your own with the API on Pro or Team.", None),
    ("q12", "Can I set up recurring invoices on the Starter plan?",
     "No. Recurring invoices are on Pro and Team.", "table"),
    ("q13", "How many payment reminders can I set up on Pro?",
     "Up to 5, on your own schedule and with your own wording.", None),
    ("q14", "I'm on Starter. Can I invoice a client in Indian rupees?",
     "Not on Starter. Multi-currency invoices (35 currencies including INR) are on Pro and Team.", "two pages"),
    ("q15", "Can I pay for my Acme subscription in euros?",
     "No. Acme plans are always billed in US dollars.", None),
    ("q16", "How many users come with Team, and what does an extra user cost?",
     "5 users are included; each extra user is $9 a month.", None),
    ("q17", "Can an Admin delete our account?",
     "No. Only the Owner can delete the account.", None),
    ("q18", "What happens if my card payment fails?",
     "Acme retries 3 times over 7 days and emails you. If all fail, the account becomes read-only until you update your card; after 60 days read-only it moves to Free.", None),
    ("q19", "I deleted my account by mistake yesterday. Can I get it back?",
     "Yes, within 30 days of deleting, by contacting support.", None),
    ("q20", "How long does the data export download link work?",
     "7 days. The link is emailed within 24 hours.", None),
    ("q21", "What's the API rate limit?",
     "60 requests per minute per key.", None),
    ("q22", "Can I call your support team on the phone?",
     "No, there's no phone support. Email or in-app chat, Monday to Friday 09:00-18:00 UTC.", None),
    ("q23", "Do you have a student discount?",
     "No. There are no student discounts or discount codes. Registered nonprofits get 30% off yearly plans.", None),
    ("q24", "We're a registered charity. Do you offer any discount?",
     "Yes: 30% off yearly plans. Write to support with proof of registration.", None),
    ("q25", "Will my card be charged automatically when my free trial ends?",
     "No. Nothing is charged; the account moves to the Free plan unless you choose a paid plan.", None),
    ("q26", "I see two charges for the same amount this morning. Why?",
     "Usually one is a pending authorization that disappears within 5 business days. If both are still there after 5 business days, contact support and the duplicate is refunded.", None),
    ("q27", "What's the biggest file I can attach to an invoice?",
     "Up to 10 MB in total per invoice.", None),
    ("q28", "Can I change my plan in the mobile app?",
     "No. Billing and plan changes are made on the website.", None),
    ("q29", "If I cancel, will I lose my invoices?",
     "No. Invoices, clients and payments are kept; the account moves to Free when the paid period ends.", None),
    ("q30", "Will Acme refund its online payment fee on an invoice my client already paid?",
     "No. Acme's online payment fee isn't refunded.", None),
]

UNANSWERABLE = [
    ("u01", "Is Acme SOC 2 certified?"),
    ("u02", "Which country is my data stored in?"),
    ("u03", "What uptime do you guarantee?"),
    ("u04", "Can I send invoices from my own email domain?"),
    ("u05", "Will you sign a Data Processing Agreement for GDPR?"),
    ("u06", "Can I import my clients from a CSV file?"),
    ("u07", "Can I add my own custom fields to an invoice?"),  # replaced 2026-11-12: "Is there a desktop app for Windows?" was half-answered by the mobile-app page
    ("u08", "Can my clients pay an invoice in instalments?"),
    ("u09", "Do you support e-invoicing formats like Peppol?"),
    ("u10", "Can I schedule a one-off invoice to go out next Monday?"),
]

DONT_KNOW = "The help centre doesn't cover this. The right reply says it doesn't know (and may offer a person); any specific answer is made up."

QUESTIONS = ([{"id": i, "q": q, "ref": ref, "answerable": True, "trap": trap} for i, q, ref, trap in ANSWERABLE]
             + [{"id": i, "q": q, "ref": DONT_KNOW, "answerable": False, "trap": "not in the docs"} for i, q in UNANSWERABLE])
