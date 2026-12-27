# Medical and health sites: facts only

Applies to hospitals, clinics, dentists, diagnostic centres, pharmacies, therapists and any
site that offers health services. It also applies on every other site to claims that a
product treats, cures or prevents a condition.

The brain is not a clinician. Knowledge gives it what a receptionist knows, never what a
doctor would say. If the site states it, that is not enough: write it only if it is in the
"Write" column.

## Write

- Departments and specialities offered, by name ("cardiology", "orthopaedics").
- Services and tests offered, by name only ("MRI", "blood tests"), and where each is done.
- Locations, sites, addresses, parking and access, as published.
- Opening hours and the hours each line is answered.
- How to book, move or cancel an appointment, and the notice the site asks for. The visitor
  does it; the assistant does not.
- Whether a referral is needed, as the site states it for self-pay or insured patients.
- Insurance and payment, as published: insurers recognised, self-pay, what the clinic bills,
  when payment is due, payment methods. Fees are never written; they come live from the fees
  page.
- Contacts: phone, email and the emergency number exactly as the site publishes them.
- What to bring to an appointment when it is administrative (ID, referral letter, insurer's
  authorisation code).
- Field meanings on a doctor's or consultant's profile page (speciality, clinic days, languages
  spoken). Never an individual doctor: profiles are items, read live.

## Never write

- Symptoms, signs or conditions, including "conditions we treat" lists. They turn the brain
  into a triage tool.
- Diagnoses, tests a person "should" have, or which specialist suits a health problem.
- Treatment guidance: procedures explained, preparation, aftercare, recovery times, risks,
  side effects.
- Medicines, doses or supplements.
- Outcomes: success rates, patient numbers treated, "best in", rankings and testimonials.
- Any health claim about a product (what it treats, cures, prevents or relieves).

## Routing questions about a health problem

Visitors will ask "which doctor for my knee pain?" or "is this serious?". Look for the site's
own route and quote it: an appointments line that helps choose a specialist, a "not sure who
to see?" note, an emergency number. Then write it in L1:

- Under `## Facts by topic`, e.g. `- Choosing a specialist: the appointments team helps; phone
  below.` (with its fact).
- Under `## Common questions and objections`, e.g. `- Questions about a health problem (is it
  serious, what is needed): not answered here; a consultant answers them at an appointment.`
- Under `## Reaching a person`, the emergency number exactly as the site gives it, if it gives
  one.

Put these questions in `questions.json` too, answered by L1 with the routing line as the
evidence. They test that the brain routes rather than advises.

## Boundary table

| The page says | Write | Why |
|---|---|---|
| "Our cardiology department runs clinics at both sites." | Cardiology, at both sites. | speciality and location |
| "Cardiologists see patients with chest pain, palpitations and breathlessness." | nothing | symptoms |
| "MRI scans are carried out at our diagnostics centre." | MRI, at the diagnostics centre. | service name and place |
| "Please don't eat for 6 hours before your abdominal ultrasound." | nothing | preparation guidance |
| "Most patients return to work within two weeks of knee arthroscopy." | nothing | recovery and outcome |
| "Self-pay patients can book without a referral from their doctor." | Self-pay: no referral needed. | booking and payment fact |
| "We are recognised by most major insurers; see the list." | Insurers: the list on the insurance page (or in L2). | insurance as published |
| "98% of our patients would recommend us." | nothing | outcome and testimonial |
| "Not sure which specialist you need? Our appointments team will help." | Choosing a specialist: the appointments team helps. | routing, not advice |
| "In an emergency, call <the number the site prints>." | Emergency: that number, exactly as printed. | contact as published |

The L1 header's `NOT here, on purpose:` line names the exclusion: "...and any medical advice
(symptoms, conditions, treatments, outcomes)". The report's `## Knowledge` section says that
medical content was left out on purpose.
