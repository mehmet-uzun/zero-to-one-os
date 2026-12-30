# Enforcing read-only with a hook

The recipe asks the subagent to stay read-only. To enforce it instead of trusting the prompt, run the auditor as a project-level or user-level agent whose frontmatter hooks call `scripts/readonly_guard.py`.

Limits to know first:

- Plugin subagents ignore the `hooks`, `mcpServers` and `permissionMode` frontmatter fields. The agent file must live in `.claude/agents/` (project) or `~/.claude/agents/` (user).
- Project-level frontmatter hooks run only after the folder's workspace trust dialog is accepted.
- A hook blocks a tool call only with exit code 2 (or a JSON `permissionDecision: "deny"`). Exit code 1 is a non-blocking error and the call goes through; a hook written as `echo "Blocked" && exit 1` blocks nothing.
- The guard is defense in depth, not a sandbox: it allowlists read-only commands, but it cannot prove that every flag of every allowed tool is harmless.

## Agent file

Save as `.claude/agents/pre-open-source-audit.md`, replacing the script path with the absolute path of this skill's `scripts/readonly_guard.py`, and paste the "Agent instructions" section of the recipe as the body:

```markdown
---
name: pre-open-source-audit
description: Read-only audit of what making this repository public would expose (history, authors, credentials, local paths, license).
tools: Read, Grep, Glob, Bash
hooks:
  PreToolUse:
    - matcher: "Write|Edit|MultiEdit|NotebookEdit|Bash"
      hooks:
        - type: command
          command: "python3 /absolute/path/to/pre-open-source-audit/scripts/readonly_guard.py"
          timeout: 5
---

<Agent instructions from the recipe>
```

## What the guard allows

- Read-only git: `log`, `show`, `rev-list`, `rev-parse`, `ls-files`, `ls-tree`, `grep`, `cat-file`, `diff`, `status`, `shortlog`, `for-each-ref`, `check-ignore`, `describe`, `blame`, listing forms of `branch`, `tag`, `remote`, `config --get/--list`, and `git clone` into a temporary directory.
- Reading and filtering: `ls`, `cat`, `head`, `tail`, `wc`, `sort`, `uniq`, `cut`, `tr`, `grep`, `rg` (without `--pre`), `find` (without `-delete`, `-exec`, `-fprint`), `sed` (without `-i` and without `w`, `r` or `e` commands), `jq`, `diff`, `stat`, `du`, `file`, hashing tools, `xargs` feeding an allowed command.
- `python3` only for `publication_scan.py`.

Blocked: Write, Edit, MultiEdit, NotebookEdit; any other command; output redirection except to `/dev/null`; command substitution; here-documents; `tee`; git `-c` overrides and `--output`.

## Check it

```bash
G=/absolute/path/to/pre-open-source-audit/scripts/readonly_guard.py
echo '{"tool_name":"Bash","tool_input":{"command":"git log --oneline | head"}}' | python3 "$G"; echo "exit=$?"   # 0
echo '{"tool_name":"Bash","tool_input":{"command":"git log > out.txt"}}' | python3 "$G"; echo "exit=$?"         # 2
echo '{"tool_name":"Write","tool_input":{"file_path":"x","content":"y"}}' | python3 "$G"; echo "exit=$?"       # 2
```
