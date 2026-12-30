---
name: {{task_id}}
description: {{description}}
---

Unattended scheduled job. Ask no questions and request no approval; send nothing outside this machine; write only the local outputs named below. Write the result in {{lang_name}}.

The task may start in another folder; that is expected. The job runs by path A in the unattended profile of the runner folder.
{{gate_step}}
Path A: make two SEPARATE Bash calls. Add no pipe (|), redirection, `&&` or `;` to the second call: with any of them the sandbox exception does not match and the CLI cannot read its credentials.
1) cd {{runner_dir}}
2) {{claude_bin}} -p --permission-mode auto --settings {{settings}} "{{job}}"
Start the second call with `run_in_background: true` and wait for its completion notice; a foreground call stops at the 2 minute timeout.
Path A succeeded: exit code 0 and {{success}} written during this run (check with `date` and `ls -la`).

Path B: if path A failed (non-zero exit, credential or OAuth error, wrapper error, output missing), do the same job in this session by running `{{job}}` directly. Exception: when the error contains "session limit", "usage limit" or "rate limit", do not try path B; write the state and stop. Path B adds nothing: run only the named saved workflow or the described steps inline; no extra ad-hoc workflow, subagent, paid step or step that sends data out.
{{gate_finish}}
Result (at most 5 lines): which path ran (the first line of the error when path A failed), the output path, {{result}}.
