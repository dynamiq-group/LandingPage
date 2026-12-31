---
description: Build a Voqalize hosted agent's site bundle from this website's own code (no browser) and submit it over MCP
argument-hint: <organization> <agent_id>
---

Run a Voqalize code study of the website whose code is open here. `$ARGUMENTS` are the
organization and the agent id. `<kit>` is the directory of this file's plugin.

Read `<kit>/code-study/CODE_STUDY.md`: it is the whole guide (every file you write, its
shape and the rules the checks apply). Follow its steps exactly, start to finish: start
(`start_code_study`), set up, read the code into the bundle, check with `--repo` pointing at
this repository until it has no errors, pack, upload, submit (`submit_code_study`, with the
changed files the repo check prints as `paths`) and wait for the outcome. Every URL the
Voqalize tools return is a secret until its `expires_at`: never print, log or commit one.
Finish by telling the person which files you changed to add `data-stage-thing` marks (if
any), which tools ship and which do not and why, that every form fill needs one try on the
live site, and whether the version was published (a site's first) or waits for review.
