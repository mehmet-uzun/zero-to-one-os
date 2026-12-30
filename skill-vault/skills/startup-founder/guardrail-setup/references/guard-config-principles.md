# Guard configuration principles

Design rules for the files and switches that configure a guard: persistent allow and deny stores, mode values, profiles. They are about what the configuration may do, not about which commands are dangerous (that is the gate's job). Apply them when you write a rule store, a profile variable or an approval list, and check them when you review one.

## 1. A saved allow can only relax a plain ask

- Evaluate the store after danger detection and the hard denylist, never before. A saved `Bash(git)` allow must not green-light a force push that the gate classifies as dangerous.
- A call that carries a danger label is never downgraded by a saved rule; it keeps its confirmation.
- The store may do exactly two things: turn a plain confirm into a pass, or force a deny. It never overrides a hard deny.
- Hard-denied actions stay denied under any auto-approve flag (`--yes`, "approve all", bypass modes). The flag removes prompts, not denials.

## 2. Match every segment and every substitution

- Split a shell command on `&&`, `||`, `|`, `;`, `&` and newlines (the `&` inside a redirect such as `2>&1` is not a separator). An allow must cover every segment; a deny fires on any one segment. Both directions then fail safe.
- Every command the shell would run from `$(...)`, backticks, `<(...)` or `>(...)` is its own segment and needs its own match against the allow list, transitively: `echo $(foo $(bar))` needs `foo` and `bar` authorized, not only `echo`. A deny matches a command nested inside a substitution at any depth.
- Read quotes the way the shell does: a single-quoted span is a literal (`echo '$(rm x)'` is harmless), but a single quote inside double quotes is an ordinary character, so `echo "'$(rm x)'"` still runs the substitution.
- Cap the nesting depth you follow. Past the cap, allow fails closed (no match) and deny fires, rather than recursing until the matcher itself fails.
- Derive the saved prefix from the first meaningful segment, and keep two words for verbs whose first word is too coarse (`git push`, `npm test`, `docker run`), so "always allow npm test" does not also allow `npm publish`.
- A matcher that cannot parse a command must not allow it.

## 3. Mode values tighten, never loosen

- Resolve the effective mode from trusted sources in a fixed order (explicit argument from calling code, then operator environment, then per-run setting, then config, then the default).
- Metadata that arrives with the workload (a task's `scope` or request fields) is input, not a statement about the environment: it may only tighten the mode already resolved, for example off to enforce, never loosen it.
- An unrecognized mode value (a typo such as `enfoce`) must never resolve to the loosest mode. The minimum is to ignore the value, log a warning and keep the more trusted source; for a gate you write, resolve it to the strict mode (ask or deny) and say so in the header. A mistake must not turn a guard off.
- Order modes loosest to strictest so "the stricter of two" is a one-line comparison.

## 4. Say what the boundary is

- A runtime without OS isolation (native process as the current user, host mode) is announced on every run, in the header or first message. Approval, path checks and journaling stay active, but it is not a security boundary and the text must not call it one.
- A containment option the host cannot honour (no user namespaces, no container daemon) must be probed with the real arguments and reported when it falls back, not assumed from the presence of a binary.
- Anything that has to hold whatever the command says goes to the sandbox (`sandbox-configuration`), not to a text matcher.

## 5. Where decisions come from

- The permission store, the mode and any profile variable are read from files and environment the user controls, not from the model's output or tool results.
- Writing a rule file that changes a guard goes through the visible editor path (see Ground rules); the helpers never write it.
- Each saved rule is visible and removable: list it, show which rule fired, and keep removal one command away.

## Checks before you call a rule store done

| Check | Expected |
|---|---|
| Allow `npm test`, run `npm test && npm publish` | ask (second segment unmatched) |
| Allow `echo`, run `echo $(touch x)` | ask (substitution unmatched) |
| Deny `echo`, run `echo $(touch x)` | deny |
| Saved allow `git`, run a force push | still asks or denies (danger beats saved allow) |
| Mode `enfoce` | strict, not off, with a warning |
| Workload metadata asking for `off` | ignored; asking for stricter is honoured |
| Nesting past the cap | allow no, deny yes |

Measure these with a labelled corpus and the zero-missed-danger gate in `guard-gate-eval`.
