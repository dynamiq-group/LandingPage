# Voqalize study kit

Study a hosted agent's website on your own machine, with your own coding agent and model
account, and submit the result to Voqalize. It is the same explorer, skills, test kit and
rubric a managed study runs; the result is a new knowledge version of the agent that waits for
a person's review.

The study leaves the voice agent able to talk and act at once: a move for every common
visitor intent, worded in the website's default language. A store must ship filter, sort,
search, an option picker and add to cart, or say why; a store with none of filter, sort and
search cannot be approved.

## Needs

A shell, Python 3.12 or newer, Node 18 or newer, a headless Chromium (setup installs one) and
open internet. macOS and Linux work; on Windows, use WSL2. `scripts/preflight.py` checks all
of it and says in plain words what is missing.

The study's Chromium reports `navigator.platform` as `Win32`, as a visitor's browser would,
whatever machine it runs on (some sites turn their scripts off for "Linux x86"); the user
agent is unchanged. To report another value, `export VQ_NAV_PLATFORM=<value>` before the
study; `VQ_NAV_PLATFORM=native` keeps the browser's own.

## Run it

- **Claude Code:** `claude --plugin-dir <this directory>`, then `/study <organization> <agent_id>`
  (a self study) or `/knowledge-edit <organization> <agent_id>` (a knowledge edit). The Voqalize
  MCP server must be connected. `list_agents` with no filter lists every agent: use a row
  whose `type` is `managed`.
- **Codex and other agents:** follow `AGENTS.md`.
- **From the website's own code (no browser):** with the site's repository open, follow
  `code-study/CODE_STUDY.md` (Claude Code: `/code-study <organization> <agent_id>`).

## What is here

| Path | What |
|---|---|
| `commands/study.md`, `commands/knowledge-edit.md`, `commands/code-study.md` | the steps, in order |
| `agents/site-explorer.md` | the explorer's instructions (the managed explorer's, with this machine's paths) |
| `agents/site-grader.md`, `GRADER.md` | the optional local grader: our rubric and outcome |
| `skills/` | every skill the explorer reads (its own and the Stage skills), with the test kit's built `lib/` |
| `scripts/` | `preflight.py`, `kit_env.sh`, `fetch_previous.py`, `upload.py` |
| `code-study/` | a code study: `CODE_STUDY.md` (the manual), `setup_code.sh` (a Python venv, no browser), `code_study.py` (check, pack) |
| `VERSION`, `SUPPORTED.json` | this kit's version, and the oldest kit Voqalize accepted when it was built |

## Updating the kit

Voqalize refuses an upload made with a kit older than the oldest it accepts
(`kit_unsupported`, in `get_self_study`'s `refusal`). That answer carries `kit`, a signed link
to the current kit, as do `start_self_study` and `get_draft_bundle`: download it, unpack it,
and use it in place of this directory (Claude Code: restart with `--plugin-dir` on the new
one). Kits from before 2026-11-30 name `/site-study`, `/site-edit` and `site_id`; they are no
longer accepted.

Every URL the Voqalize tools return is a secret until its `expires_at`. This kit is private:
do not share it.
