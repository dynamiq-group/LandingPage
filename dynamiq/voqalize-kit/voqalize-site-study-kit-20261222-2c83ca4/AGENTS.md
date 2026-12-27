# Voqalize study kit

This kit studies one hosted agent's website on this machine and submits the result to
Voqalize over MCP; the tools name the agent by its `agent_id`. Any coding agent with a shell
can run it (Codex, Claude Code, others). The steps are `commands/study.md` (a self study) and
`commands/knowledge-edit.md` (a knowledge edit); this file says how to run them without
Claude Code's subagents. A **code study** (the bundle written from the website's own code,
no browser) follows `code-study/CODE_STUDY.md` alone, with any assistant.

- **The explorer** is `agents/site-explorer.md` (its text after the front matter). Run it in a
  fresh session of its own, for example a new `codex exec`, with that text as its
  instructions, the line "Start every shell command with `. <work>/vq-env;`", the skills
  directory `<kit>/skills`, and `start.json`'s `input` as its first message, verbatim. It may
  use a shell and read and write files; it never fetches a web page with its own tools: every
  site page goes through the kit's scripts.
- **The grader** (optional) is `GRADER.md`. Run it in another fresh session (another
  `codex exec`) that only reads `$VQ_OUTPUTS`. It answers `PASS`, or `REVISE` and a numbered
  list; save it to `<work>/grader-N.md` and give it to a new explorer session ("Revision
  round N: run `phase.py revise grader --feedback <work>/grader-N.md`, fix only these,
  finish with `finalize.py` and `phase.py ready`"). At most 3 rounds. Report
  `grader: {ran, rounds}` with the submit.
- **Talk and act.** The study must give the voice agent a move for every common visitor
  intent. Knowledge is written in the site's default language (`input.language_hint`); what a
  visitor hears or sees (labels, say lines) and every move's claims and objects are in each of
  the owner's selected languages (`input.languages`) and only those, English only when it is
  one of them. A store (`input.site_kind`) ships filter, sort, search, an option picker and add
  to cart, or its report says why (rubric R20, in `GRADER.md`).
- A shell command stops when your agent's time limit says so: run setup, the probe and the
  test kit in the background and check on them.
- Every URL the Voqalize tools return is a secret until its `expires_at`.

Everything else (start, preflight, directories, previous files, upload, submit, refusals,
review) is step for step `commands/study.md`.
