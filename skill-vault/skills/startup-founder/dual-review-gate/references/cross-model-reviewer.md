# Optional reviewer from a different model provider

Two subagents of the same model are isolated in context but share training biases. Replacing reviewer B with a model from another provider adds diversity. It is optional: the gate is complete with two local subagents.

## Requirements

- A command-line client for the other provider, already installed and logged in under the user's own account. Usage may be billed to that account.
- The user's explicit agreement for this run, after seeing which files go to which provider (step 2).
- No API key handling by you. If the client is not authenticated, stop and tell the user; do not ask for or paste keys.

## Steps

1. **Pick the client and check it.** Run its version and help commands. Confirm it has a read-only or no-tools mode and can read the prompt from stdin. Record the requested model only if the user named one; otherwise record "client default". A model shown in your own UI says nothing about what a separate client will use.

2. **Preview the payload before anything leaves the machine.** List the exact files, their sizes and the total characters. Leave out `.env*`, key and certificate files, credentials, tokens, customer data and anything outside the review scope unless the user explicitly includes it.
   ```bash
   # files that would be sent, with sizes
   wc -c path/to/file1 path/to/file2 | sort -n
   ```
   Tell the user in one line: what is sent, to which provider, and that it leaves the machine. Proceed only on a clear yes.

3. **Assemble the prompt privately and delete it on every exit path.** The prompt is the same brief reviewer A received ([reviewer-brief.md](reviewer-brief.md)), with file contents inlined if the client cannot read the repo itself.
   ```bash
   (
     set -eu
     umask 077
     PROMPT_FILE=$(mktemp "${TMPDIR:-/tmp}/review-gate-b.XXXXXX")
     cleanup() { rc=$?; trap - EXIT; rm -f -- "$PROMPT_FILE" || rc=1; exit "$rc"; }
     trap cleanup EXIT
     trap 'exit 129' HUP; trap 'exit 130' INT; trap 'exit 143' TERM
     cat "$GATE_DIR/scope.txt" "$GATE_DIR/brief.md" > "$PROMPT_FILE"   # scope.txt: step 4
     # Replace with the client's own read-only invocation; send the prompt on stdin,
     # never as an argument (arguments are visible in the process list).
     # Example for the Codex CLI:
     codex exec --sandbox read-only -C "$PWD" - < "$PROMPT_FILE" > "$GATE_DIR/round-$ROUND-b.raw"
   )
   ```
   The subshell removes the prompt on success, on failure and on HUP, INT or TERM. A forced kill cannot run cleanup: after an interrupted run, check `$TMPDIR` for leftover `review-gate-b.*` files and remove them.

4. **Restrict the reviewer.** Use the client's documented read-only mode, no write tools, no shell if it can be disabled, and no extra integrations (plugins or MCP servers that can write elsewhere). A shell sandbox does not stop side effects of an attached integration. Never weaken the restrictions to make an old client work; upgrade it or report the incompatibility.

   A read-only mode still lets the client read whatever the user account can read. Save the read-scope block below as `$GATE_DIR/scope.txt` before step 3 runs; the step 3 snippet puts it at the top of the prompt, before the brief:
   ```text
   Read scope: only the repository under review and the files listed in this brief.
   Do not read agent configuration, personal rules, memory or secret files in the
   user's home directory (for example ~/.claude, ~/.codex, .env files). If the work
   under review is itself such files, read only the ones listed in this brief.
   ```
   Do not ban skill or agent folders wholesale: when the target is a skill library, those folders are the work. The line is an instruction, not enforcement; the payload preview in step 2 stays the real limit on what you send.

5. **Parse and validate.** Extract the single JSON object and apply the validation rules in [reviewer-brief.md](reviewer-brief.md). Exit code zero means the client finished a turn, not that it approved.

6. **On failure, do not switch silently.** A failed, refused, timed-out or malformed external review is not an approval. Do not retry blindly in a loop and do not quietly move to another provider or model. Either rerun once with the same client, or tell the user and fall back to a second local subagent, and write in the report that both reviewers now share one model family.

7. **Record identity.** In the gate log write: client and version, requested model (or "client default"), model reported by the client if any, and "unknown" where it is unknown.

## Writing a brief for a zero-context reviewer

The external model starts with no project knowledge and remembers nothing between runs. Include:

- A 6-30 sentence project briefing: stack, build and test commands, platform limits.
- Where things live: key directories, entry points, config files, boundaries.
- The exact question, what was already tried, and any error text verbatim.
- Constraints: what must not change.
- The desired output: the verdict JSON, nothing else.

Keep the brief and file list in the gate directory so the same review can be rerun later with identical input.

## Choosing the smallest file set

Send the fewest files that still contain the truth: the artifact, the spec it must satisfy, and the files it directly depends on. Exclude generated output, dependency folders, build artifacts, lockfiles (unless they are the subject) and large binaries.
