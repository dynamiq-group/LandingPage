# L1 template

Copy everything between the two `----8<----` lines into `knowledge/L1.md` and replace each
`<...>`. Keep the three header lines exactly as shaped. Keep the seven `##` headings, in this
order, spelled as here. Delete the guidance in `( )` as you fill each bullet.

Budget: at most 5,000 tokens. The estimate is characters / 4, so about 20,000 characters.
`validate_bundle.py` fails above 5,500. Dense fragments; no transitions, no marketing tone.
Use the budget: every topic the questions touch gets its short answer here, with the site's
numbers and conditions; a large site's L1 is typically 3,000-5,000 tokens. Topics whose
questions go deeper also get an L2 file (SKILL.md, "Depth first"), and their line here ends
`Details: l2 <topic-id>.`

----8<----
# <Business name> — what the assistant knows
Compiled <YYYY-MM-DD> from <https://origin> (<sources used: llms.txt, policy pages, FAQ, contact page, ...>).
Every fact here is the business's own. NOT here, on purpose: <prices, stock, delivery dates, appointment slots, individual items, ...> — these come live from the page or a tool.

## Identity
- <Business name>: <what they do, for whom, in one line>.
- <Where they operate, as the site states it: online only / branches / countries served.>

## Offerings
- <Category or service>: <the sub-categories or services named on the site. Never an individual item.>
- <Main offering (a service, product line, plan or programme with its own page or section)>: <two or three key facts the site states: what it is or does, for whom, how it works or what it includes>. Details: l2 <topic-id>. (The pointer only when an L2 topic covers it.)
- <What they do not offer, only if the site says so (in the site's own words: "<what it says it does not offer>").>

## Facts by topic
- <Topic>: <the policy in short, with its number>. Details: l2 <topic-id>.
- <Topic>: <how the visitor does it (books, returns, pays). Never what the assistant does.>
- <Topic>: the site states two different <values>; ask a person. <!-- conflict:c001 -->
  (Only when pages disagree. One line per conflict, nothing else on it; see SKILL.md "Conflicts".)
- Next steps: <each call to action, said as a visitor hears it: "<its label>" in <the top bar, the footer, the main area or a named section> of <its page, or every page>: <what happens next>. One fact each, topic call_to_action.>
- <Prices, stock, dates: never stated (a short price list whose `price_locations` are all `scale: "few"` is the one exception: each price with when it was read). Say where they live: "<What>: on <the page that shows it>", adding "read live" only for a page type the adapter reads (an item, a listing, the cart).>

## Numbers with their source
- <the site's number with its currency as the site writes it, or its unit in full words (kilowatt, not kW)> <what it is> — <page name>.

## How to read this
- "<Term a visitor sees on the pages>": <what it means here>.
- <Item page field or option>: <what its values mean. Fields, never items.>

## Common questions and objections
- <Question visitors keep asking>: <short answer from the site, or "not on the site"; a contact route only where the site offers one for this topic>.

## Reaching a person
- Phone: <as published, with the hours it is answered>
- Email: <as published>
- Address: <as published>
- Hours: <as published>
----8<----

## What goes where

| Content | Section |
|---|---|
| Name, one-line pitch, where they operate | Identity |
| Categories, services, specialities, departments (names); each main offering with two or three key facts | Offerings |
| Returns, delivery, payment methods, warranty, booking, cancellation, referral, insurance (short) | Facts by topic |
| Each number L1 states, with the page it came from | Numbers with their source |
| Domain terms, size codes, badges, option names, what the item page's fields mean | How to read this |
| Recurring questions and objections, with a contact route where the site offers one for that topic | Common questions and objections |
| Phone, email, chat, address, hours, emergency line, only as published | Reaching a person |

`## Reaching a person` holds contact lines only: the pack takes that section's text as the
site's default human contact. When the site publishes no contact details, write
`- The site publishes no contact details.` rather than leaving the section out.
