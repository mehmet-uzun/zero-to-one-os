# Evidence contract, static-to-dynamic gates, and clean-room rebuild

Three disciplines separate a reverse-engineering finding you can act on from a
guess: every claim carries its evidence and limits, dynamic steps are gated, and
anything you rebuild is written from behavior, never copied from decompiled code.

## 1. Evidence contract for every finding

State each finding as a record, not a sentence. A reader must be able to check it
without redoing your work, and must see where it is uncertain.

| Field | What it holds |
|---|---|
| `claim` | What you assert the target does, in one plain sentence |
| `evidence` | Where it is grounded: a file offset, a symbol or function name, a `file:line`, a HAR request ordinal, a decompiler address, a log line, a trace entry |
| `method` | How you obtained it: static read, dynamic trace, debugger break, hook, header parse |
| `confidence` | observed (seen at runtime) / derived (parsed from a declaration) / inferred (read from code, not run) |
| `limits` | What this does not establish: coverage gaps, one input only, a template that is inferred, a static read not confirmed dynamically |

Rules that keep the record honest:

- **A static read is the weakest tier.** "This function looks like it decodes X"
  is `inferred` until a breakpoint, a hook, or a log line shows it happening with
  real values. Do not promote an inference to a root cause without that step.
- **Declarations are not measurements.** A GGUF header says a tensor is Q4_K; a
  manifest says a module imports another. That is `derived`, true about the
  declaration, not proof of runtime behavior.
- **A template is inferred.** When you collapse `/users/12345` to
  `/users/{numeric}`, say so; the capture only ever showed the literal values.
- **Absence is unknown, not proof.** A member missing from a partial listing, an
  endpoint not seen in one capture, a symbol not found in a stripped binary: each
  is "not observed", never "does not exist".
- **Redact secrets in the record.** If evidence contains a token, key, cookie or
  personal datum, quote the location and mask the value. Never paste the secret.

Keep a running ledger of these records through the investigation, so a conclusion
can be traced back to the exact observation that supports it.

## 2. Static-to-dynamic ladder with explicit gates

Static inspection reads bytes and never changes anything. A dynamic step runs or
attaches to the target, which can read files, reach the network, change state and
have side effects. Climb the ladder only as far as the question needs, and stop at
each gate before a step that runs the target.

```
[static]   triage, strings, headers, imports, decompile, header/archive parse
   | gate A: did static evidence already answer the question? If yes, stop.
[dynamic]  trace syscalls/library calls, app debug logs, a scenario capture
   | gate B: authorization + isolation (below) before anything that runs it
[dynamic]  debugger break, hook, instrumented run to confirm a static hypothesis
```

**Gate A, prefer static.** Most "why does it do X" questions are answered by
triage plus one decompiled function or one parsed header. Do not run the target
just because you can.

**Gate B, before any step that runs or attaches to the target, confirm all of:**

1. **Authorization.** It is your own artifact, or you have explicit written
   authorization to execute and observe it. Possession of a file, a public
   download, or an open debug port is not authorization.
2. **Isolation.** Run it in a sandbox, a throwaway VM, or a container with no
   access to real credentials, production data, or the wider network. An untrusted
   or malware-suspected target must never run on your normal machine or account.
3. **Scope.** Run only the input and the action the question needs. Do not broaden
   to other features, other hosts, or other data.
4. **Reversibility and record.** Know how to tear the environment down, and record
   what the run did (processes, files touched, network it reached) as evidence.

Runtime capture through an optional tool provider (see the REA MCP template,
`plugins/mcp/servers/rea.md`) runs the target with your own user permissions and
stays off unless the task explicitly calls for it and these gates are met.

Dynamic steps that are out of scope for this method regardless of gates: writing
an exploit, bypassing a license, DRM, anti-cheat or authentication check, routing
all machine traffic through a proxy, or trusting a new certificate authority
system-wide. Those belong to authorized penetration testing with its own consent
process, not here.

## 3. Clean-room "understand, then rebuild" procedure

When the goal is not to fix the target but to build a similar feature in your own
project, keep the two halves strictly separate so you reimplement behavior, never
copy protected code or assets.

1. **Observe and write a behavior specification.** From the evidence records,
   write what the feature does in terms of inputs, outputs, states and observable
   effects: the external contract it must satisfy. Example: "given a sorted list
   and a key, returns the index of the first element not less than the key, or the
   length if none; runs in logarithmic time." Cite the evidence for each claim.
2. **Stop reading the target's code.** Once the specification captures the
   behavior, close the decompiler and the extracted source. The specification is
   now the only input to the build. Decompiler output, extracted bundle source and
   proprietary assets do not go into your project, your commits, or your prompts.
3. **Implement independently against the specification.** Write fresh code from
   the behavior description, in your own project's style, using your own names and
   structure. Do not transcribe decompiled statements, variable names, constants
   tables or asset files.
4. **Verify against behavior, not against bytes.** Test your implementation on the
   same inputs and assert the same observable outputs the specification lists. A
   behavior match is the goal; byte-for-byte identity is neither required nor a
   clean-room result.
5. **Record the boundary.** Note in the work that the rebuild was written from a
   behavior specification, list the evidence it rests on, and keep the
   specification separate from the extracted material.

What this procedure never licenses: copying source, assets, resources or protected
code; reproducing a program to evade its license or purchase; or presenting a
transcription of decompiled code as original work. Understanding how a feature
works is legitimate; the clean-room boundary is what keeps the rebuild legitimate
too. When the target is a third party's product, the legal limits in the SKILL
body (own or authorized targets, observable behavior and public interfaces only)
apply on top of this procedure.
