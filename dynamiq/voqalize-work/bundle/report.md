## Tools

- `fill_inquiry` (fill_form): types visitor details into the contact form. Ships. The form's `onSubmit` handler in `components/ContactForm.tsx:82` sends a POST to `/api/contact` — the tool only types fields, never clicks Send; the visitor presses Send Project Inquiry themselves.

## Not offered

- **Service radio buttons** (service and budget fields on the contact form): these are radio buttons and a select dropdown. The fill_form tool types the text fields only; the visitor picks service and budget themselves or tells the agent and the agent explains.
- **WhatsApp and email links** on the contact page: external links, not site actions.
- **Social media links**: external navigation.
- **Case study navigation**: simple page links, the agent navigates with page moves.

## Read live

- Case study details (challenge, approach, solution, technology, results) are defined in `content/site.ts` as static data, so they are in the code. However, since these are sample projects marked with `sample: true`, the actual live content may change as real projects replace them.

## Disagreements

- None found.

## Marks

- `components/ContactForm.tsx`: added `data-stage-thing="inquiry-form"` to the form element to locate the contact form.
