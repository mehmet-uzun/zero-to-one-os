---
description: "Save the session state as a handoff section in today's daily note (task, done, left, decisions, files, references, next step), split learnings into auto-memory and the lesson queue, then continue at once from the saved next step. Run before the built-in /clear or /compact. TR: durumu kaydet, oturum devri, bağlam temizliği öncesi."
argument-hint: ""
---

# Save state

Make the session state durable, then continue working without waiting for the user. This is a self-handoff into the workspace's daily note; a handoff to another person or agent is `z2o-os:session-handoff`.

Script: `${CLAUDE_PLUGIN_ROOT}/scripts/rituals/ritual.py` (python3, standard library). Write the full path in every call; if the variable is not expanded, glob `**/scripts/rituals/ritual.py` under the plugin cache or the repository checkout.

**Emergency mode** (compaction running, prompt too long): skip every read, summarize from the context you have, go to step 4.

## Rules

- Write in `lang` from the script output; the handoff heading and field labels come from `labels.handoff` and `labels.handoff_fields`; times are `now.time`; honour `no_em_dash`.
- Restorable compression: keep the access paths a continuing session needs. Point to files and references, do not copy their contents.
- Never write a rule file directly: an unverified rule there binds every later session. Rule candidates go through `capture_skill`.

## Steps

1. **Context.** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/rituals/ritual.py" context save-state --json`. Exit 5 `needs-setup` or `needs-input`: write the handoff below into the reply instead of a file, say that `/z2o-commands:setup` gives it a home, and continue with step 7. Exit 3: same, with "isolated directory" as the reason. Exit 2: show the errors, then do the same.
2. **Read in parallel** (skip in emergency mode): `todo.path` and `today_note.file` (create it with `ritual.py note --create --json` if missing).
3. **Summarize from context:** task in one sentence; done and left as two to four results each (results, not process); decisions as one line each (what and why, not how); learnings; every file read or changed that decisions depend on, with full paths; active references (URLs, endpoints, external sources) as pointers only; the next action, exact, including which files to read first.
4. **Write the handoff** at the end of today's note:

   ```markdown
   ## <labels.handoff> <now.time>

   **<task>:** <one sentence>
   **<done>:** <items>
   **<left>:** <items>
   **<decisions>:** <items>
   **<files>:** <full paths>
   **<refs>:** <pointers>
   **<next>:** <exact action + files to read first>
   ```

   The bold labels are the values of `labels.handoff_fields` (keys task, done, left, decisions, files, refs, next). `/z2o-commands:day-start` reads the `next` line back.
5. **Todo**, only when something changed: new step, finished step, changed focus.
6. **Learnings**, only when found. Level 1, auto-memory: the user's explicit corrections and preferences as `feedback`; facts proven by a test or data as `reference` or `project`. Level 2, `capture_skill` into the lesson queue: the root cause of a failure that can repeat, agent inferences and hypotheses (reason "observation, not verified").
7. **Continue (restorable expansion).** Without asking: re-read the todo file and the handoff you just wrote, re-read the files named in the next step and the critical ones from the files list, then run the next action from exactly where you stopped. Before continuing, say in one line where the handoff was saved and what the next action is. If the user really wants an empty context they run the built-in `/clear` or `/compact`; the next `/z2o-commands:day-start` reads the handoff.
