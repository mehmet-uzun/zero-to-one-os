# LLM and agent application code: secure defaults

Snippet-level rules for code that calls a model or lets a model call tools. Prompt injection has no complete fix; these patterns limit what an injected instruction can achieve. For the full control design (tool allowlists and human approval, content isolation, red-team tests, CI gates) use the `llm-app-security` skill.

## Keep instructions and data in separate roles

```python
# INSECURE: user text concatenated into the instruction string
prompt = f"You are a support assistant.\nUser: {user_input}\nAssistant:"
# SECURE: structured messages; untrusted text only ever in the user or tool role
messages = [
    {"role": "system", "content": "Answer questions about the caller's own orders only."},
    {"role": "user", "content": user_input},
]
```
Role separation and input hygiene (length caps, control characters stripped) are basic hygiene, not an injection defense: instruction-like text passes through unchanged. Retrieved documents, web pages, emails and tool results are untrusted too; never let them change which tools run or with what authority.

## Confine file and path tools

```python
# INSECURE: rejects absolute paths but still allows ../../
def read_doc(name):
    if name.startswith("/"):
        raise ValueError("absolute path")
    return open(name).read()

# SECURE: resolve, then require the result to stay under the allowed root
from pathlib import Path
ROOT = Path("/srv/docs").resolve()
def read_doc(name: str) -> str:
    target = (ROOT / name).resolve()
    if not target.is_relative_to(ROOT):
        raise PermissionError("outside the document root")
    return target.read_text()
```
This check-then-open form is open to symlink swaps when the root is writable by others; see [path-confinement.md](path-confinement.md) for the handle-relative form.

## Authorize tools by the caller, not by the model

```python
TOOL_PERMISSIONS = {"view_report": {"user", "analyst", "admin"}, "export_data": {"analyst", "admin"}, "delete_user": {"admin"}}

def execute_tool(name: str, caller_role: str, **params):
    if caller_role not in TOOL_PERMISSIONS.get(name, set()):
        raise PermissionError(f"{caller_role} may not run {name}")
    validate_params(name, params)          # schema per tool; reject unknown fields
    if name in DESTRUCTIVE_TOOLS:
        require_human_approval(name, params)   # show the exact action before running it
    return TOOLS[name](**params)
```
The model chooses a tool; the application decides whether the authenticated caller may run it, with which parameters, and whether a human must approve. Bound side effects (row limits on exports, no wildcard deletes).

## Treat model output as untrusted

- Never pass model output to `eval`, a shell, SQL or a template without the same validation you give user input.
- Escape or sanitize it before rendering as HTML or Markdown that becomes HTML; block `javascript:` links and remote images that could exfiltrate data through URLs.
- Filter secrets and personal data from output before display or logging (key-shaped strings, card numbers); filtering is a backstop, not a reason to give the model secrets.

## Log metadata, not raw prompts

```python
logger.info(json.dumps({
    "event": "agent_query", "user_id": user_id,
    "input_length": len(user_input), "tools_called": tool_names, "outcome": outcome,
}))
```
Raw prompts and outputs often contain personal data and credentials; log lengths, tool names, decisions and identifiers, and keep any raw capture behind access control and a retention limit.
