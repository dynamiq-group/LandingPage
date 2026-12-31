# L2 template

One file per visitor topic, `knowledge/l2/<topic-id>.md`, read whole by the brain's
`look_up(<topic-id>)` when a question goes past L1. Copy everything between the two
`----8<----` lines and replace each `<...>`.

Rules: 600-900 words in the body, at most 1,300 tokens (characters / 4) for the file. The
body is everything but the `Answers:` line and the `# <Topic title>` line; Markdown marks
(`##`, `-`) are not words. `validate_bundle.py` prints each file's count
(`L2 body words: <topic> <n>`). Organised by what a
visitor asks, not by the site's pages: merge every page and PDF that bears on the topic. Every
sentence that states a fact has a line in `facts.jsonl` whose `used_in` names this file. No
items, no reviews, no stock, no prices (unless the brief's `price_locations` are all
`scale: "few"`: then with when they were read), nothing addressed to an assistant. Conflicting values
are never stated: write `the site gives two different figures; ask a person`, without a
marker (markers live in L1 only).

----8<----
Answers: <the questions this file answers, as a visitor would ask them, comma separated>.

# <Topic title>

## <First thing a visitor asks about this topic>
<Short paragraphs or bullets. The facts behind the pages, in plain words. Numbers exactly as
the site writes them.>

## <Next question>
<...>

## What is not here
<Where the live parts come from (an order's status, a price, an appointment slot), and when
to hand over to a person, with the route L1's "Reaching a person" gives.>
----8<----

## Its menu line in `knowledge/l2/topics.json`

```json
[
  {"id": "<topic-id>", "description": "when they ask <the trigger: the questions and situations that need this file>"}
]
```

- `id` matches `^[a-z0-9][a-z0-9_-]{0,47}$` and the file name, one to one.
- `description` starts with `when` and names the questions that should make the brain read
  the file. It is a trigger condition, not a title.
- One read, never more: a question that would need two topic files means a bridging fact
  belongs in L1.
