---
description: Study a Voqalize hosted agent's website with the study kit on this machine and submit it over MCP
argument-hint: <organization> <agent_id>
---

Run a Voqalize self study of one hosted agent's website with this kit. `$ARGUMENTS` are the
organization and the agent id (call `list_agents` with no filter and take a row whose `type`
is `managed`). You orchestrate: the explorer and the grader are subagents (a subagent cannot
start another one, so every step below is yours). The study runs on your model; a managed study
runs on Claude Haiku 5.5 with the same instructions.

A Bash call stops after 10 minutes: run anything longer (setup, the probe, the test kit) in
the background and check on it until it ends. Every URL the Voqalize tools return is a secret
until its `expires_at`: never print, log or commit one.

1. **Start.** Call the Voqalize MCP tool `start_self_study` with the organization and agent id. Make a
   new working directory (`<work>` below; for example `~/voqalize-studies/<agent_id>-<run_id>`)
   and save the whole answer there as `<work>/start.json`.
2. **Kit.** `<kit>` is the directory of this file's plugin. When `start.json`'s
   `kit.version` is not `<kit>/VERSION`, download `kit.url`, unpack it and use that kit
   (an older kit's upload is refused with `kit_unsupported`).
3. **Preflight.** `python3 "<kit>/scripts/preflight.py" --start "<work>/start.json" --work "<work>"`.
   When it is not ready, stop and tell the person what it says is missing and how to fix it.
4. **Directories.** `bash "<kit>/scripts/kit_env.sh" "<work>"`. From now on every shell
   command starts with `. "<work>/vq-env";`.
5. **Input.** Write `start.json`'s `input`, exactly as given, to `$VQ_WORK/input.json`.
6. **Previous version.** On a refresh:
   `python3 "<kit>/scripts/fetch_previous.py" --from "<work>/start.json" --to "$VQ_PREVIOUS"`.
7. **Explore.** Start the `site-explorer` subagent. Give it: the line
   "Start every shell command with `. <work>/vq-env;` (absolute path)", the skills directory
   `<kit>/skills`, and `input` as its first message, verbatim. It runs P0 to P8 and finishes
   with `finalize.py`, which writes `$VQ_OUTPUTS/bundle.tar.gz` and `bundle.sha256`. It must
   leave a move for every common visitor intent, its knowledge in the website's default language
   (`input.language_hint`) and its spoken words, claims and objects in each selected language
   (`input.languages`) and no other; on a store (`input.site_kind` is `store`) filter, sort,
   search, an option picker and add to cart, or `report.md` saying why (rubric R20).
8. **Grade (optional).** Start the `site-grader` subagent, a fresh context that only reads,
   with the bundle directory (`$VQ_OUTPUTS`, absolute). When it answers `REVISE`, save its
   answer to `<work>/grader-N.md` and start a new `site-explorer` subagent with the same
   lines as step 7 and: "Revision round N: run `phase.py revise grader --feedback
   <work>/grader-N.md`, fix only these, finish with `finalize.py` and `phase.py ready`",
   and the list. At most
   3 rounds; then go on. Note whether the grader ran and how many rounds it asked for.
9. **Upload.** `python3 "<kit>/scripts/upload.py" --target "<work>/start.json" --bundle "$VQ_OUTPUTS/bundle.tar.gz"`.
   It prints `bundle_sha256`.
10. **Submit.** Call `submit_self_study` with the organization, agent id, `run_id`, `bundle_sha256`,
    `kit_version` (`<kit>/VERSION`) and `grader` (`{ran, rounds}`). Set `owner_tested: true`
    only when the person says they stand behind the website tools this run proved.
11. **Outcome.** Call `get_self_study` until `state` is `stored` or a `refusal` is listed. A
    refusal names each issue: start a `site-explorer` subagent to fix them (`phase.py revise
    self`, then `finalize.py`), save `get_self_study`'s answer as `<work>/target.json`, upload
    with `--target "<work>/target.json"` (a refused upload gets a new URL) and submit again.
    A `kit_unsupported` refusal means this kit is too old: `get_self_study`'s answer then
    carries `kit`; download `kit.url`, unpack it, use that kit (in Claude Code, restart with
    `--plugin-dir` on it) and study again from step 3. Upload that bundle with
    `--target "<work>/target.json"`, `get_self_study`'s latest answer saved again: the
    upload URL in `start.json` took its one upload.
12. **Report.** The website's first study goes live as it is stored (it replaces the quick
    read); any later stored version waits for review and is never published by itself. Show the
    person `get_knowledge_version`'s answer for it, with its `talk_act` gaps and
    `approval_warnings` (a store with no filter, sort or search move cannot be approved: study
    it again); review and publish only when they say so.
