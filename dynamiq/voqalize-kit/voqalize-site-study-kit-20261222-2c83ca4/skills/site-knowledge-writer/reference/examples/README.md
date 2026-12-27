# Worked examples

Two complete knowledge sets for made-up businesses. Every name, address, phone number, email
and URL is fictional (`.example` domains). Read them for shape and density. Never copy their
facts, wording, currency or country into a real site's bundle.

Each directory holds exactly the files the knowledge writer owns, at their bundle paths:

```
<example>/
  knowledge/L1.md
  knowledge/l2/topics.json
  knowledge/l2/<topic>.md
  knowledge/questions.md
  questions.json
  facts.jsonl
  conflicts.json        what goes into manifest.json "conflicts" (the rest of the manifest is not ours)
```

Both pass `sitekit.validate` and `sitekit.coverage`, and the test kit's `coverage.py` with no
rejected answer, when placed in a full bundle (the managed agents test suite checks this).
Every `evidence` string quotes the line that answers its question, label included. `knowledge/coverage.md` is not here: `python -m
sitekit.coverage` writes it.

Each set is an excerpt: a real run writes 40-80 questions, and these hold 28 each.

## shop/: an online store

Hollowbrook Linen Co., bedding and home linen sold online, with prices in the site's own
currency. It shows:

- Offerings named as categories, never products. "How to read this" explains the item page's
  fields (pocket depth, GSM, Final Sale, the colour option).
- Route, don't recall: no prices or stock in L1. Price, stock and delivery-date questions are
  answered `live:page`, and "what is it made of" is answered `page_note`.
- A **conflict**: the sleep-trial page and the FAQ give different trial lengths. Both facts are
  in `facts.jsonl`, `conflicts.json` names them, L1 carries one marked "ask a person" line
  (`<!-- conflict:c001 -->`), and neither length appears in any knowledge file. The L2 returns
  file mentions the trial without a length and without a marker.
- Two L2 topics, each 600-900 words, with `when ...` trigger descriptions. "L1 thin" questions
  carry `follow_up_in`.
- Private pages: order status says where the visitor's own account page is, never what is on it.

## clinic/: a specialist clinic (the medical facts-only boundary)

Elmstead Specialist Clinic, a private outpatient clinic. It shows
`reference/medical-facts-only.md` applied:

- Written: specialities and diagnostic services by name, sites, hours, how to book, move or
  cancel, referral and insurance rules as published, what to bring, contacts, and the site's
  own emergency instruction.
- Not written, though the fictional site states them: symptoms each department sees,
  scan preparation, recovery times, success rates, testimonials, and consultants' names and
  clinic days (profiles are items, read live).
- Health-problem questions ("which doctor for chest pain?", "is this rash serious?", "who is
  your best surgeon?") are in `questions.json` on purpose. They are answered by L1's routing
  lines: the appointments team helps choose, and a consultant answers at an appointment.
- One L2 topic (insurance and payment), no conflicts (`conflicts.json` is `[]`).
