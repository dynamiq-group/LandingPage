---
description: Change what a Voqalize hosted agent knows through a knowledge edit, proving changed website tools with this kit
argument-hint: <organization> <agent_id>
---

Change a hosted agent's knowledge through one draft with the Voqalize MCP tools. `$ARGUMENTS`
are the organization and the agent id (call `list_agents` with no filter and take a row whose
`type` is `managed`). A Bash call stops after 10 minutes: run the test kit in the background.
Every URL the tools return is a secret until its `expires_at`.

1. Call `start_knowledge_edit` (or continue the open draft). Read what you change first with
   `read_knowledge`.
2. Change the draft with `edit_knowledge` (operations, all or none), the draft's `revision` as
   `expected_revision`. Fix what each answer's `check.errors` name. A tool for a page no page
   type matches needs its page type first: `put_page_type` (the `adapter.json` page-type shape),
   then `put_component` and `put_tool` on it.
3. **A new or changed website tool, or a changed navigation (`set_navigation`), needs proof.** Once, in a new working directory `<work>`:
   `python3 "<kit>/scripts/preflight.py" --work "<work>"`, then
   `bash "<kit>/scripts/kit_env.sh" "<work>"` and
   `. "<work>/vq-env"; bash "$VQ_SKILLS/site-discovery-playbook/scripts/setup.sh"` (exit 75: still installing, run it again).
   Then for each draft revision to prove: `get_draft_bundle`, download its `url` and unpack it
   into a new directory `<draft>`, and run
   `. "<work>/vq-env"; node "$VQ_SKILLS/site-test-kit/scripts/run_adapter_checks.mjs" "<draft>"`.
   When `get_draft_bundle`'s `kit.version` is not `<kit>/VERSION`, download `kit.url`, unpack
   it and use that kit instead.
4. Attach the run with `edit_knowledge`'s `attach_test_results`: `<draft>/checks/adapter-test.json`
   as `adapter_test`, `<draft>/checks/kit-background-requests.json` (when written) as
   `background_requests`, and `<kit>/VERSION` as `kit_version`.
5. `check_knowledge_edit` until `check.ok` is true, then `submit_knowledge_edit`. Set
   `owner_tested: true` only when the person says they stand behind the tools their run proved.
6. The new version waits for review and is never published by itself. Review and publish
   (`review_knowledge_version`, `publish_knowledge_version`) only when the person says so.
