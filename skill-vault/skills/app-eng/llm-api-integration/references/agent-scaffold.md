# New agent app: scaffold procedure

For a new application built on an LLM SDK, an agent SDK, or an agent framework. The scaffold is done when the starter runs against a mock model, the type check passes, and the verification checklist below is clean.

## 1. Scope interview

Ask one question at a time and wait for the answer. Skip anything the user already supplied, and ask only for what is missing and relevant. Record the user's own words; never invent specifics they did not state.

| Slot | Question | Becomes |
|---|---|---|
| Job | "What one job should this agent do end to end?" | System prompt and the definition of the task |
| Trigger | "What starts it: you ask, an event, or a schedule?" | On-demand entry point, event handler, or scheduler |
| Inputs | "What does it read?" (files, repo, memory, mail, chat, web, APIs) | Resources, tools, connectors |
| Actions | "What does it do?" (draft, write files, call APIs, run code) | Tool set and permissions |
| Done | "How would you grade a good run?" | 3-5 checkable rubric lines, later the first eval cases |
| Recurrence | "Once, on request, or on a cadence?" | Single pass, bounded iterate loop, or scheduled run |

Forcing questions, each with a default recommendation:

1. One job, singular? Recommend the most repeated task. Two jobs means two agents.
2. Real integration now, or a mock in the first version? Recommend a mock.
3. How do you grade it? Recommend 3-5 lines grounded in the output.
4. Should run ten be smarter than run one? Attach memory only if yes; memory adds an injection surface.
5. Once or on a cadence? Recommend on-demand first, scheduling later.

Then the build questions, one at a time: language (TypeScript or Python), project name, starting point (minimal hello-world, basic agent with common features, or a specific example), and tooling (confirm the package manager the user prefers).

## 2. First-version rules

- The first version does the core job only. Everything else is a written deferral with a reason and the exact mechanism that will add it.
- External connectors start as schema-true mock tools: same name, same input schema, canned outputs. Wiring the real connector is the next version.
- Irreversible actions (send, publish, pay, delete) are deferred or sit behind an explicit approval step, never auto-approved.
- External tool servers default to "ask before each call" permissions until the user decides otherwise.

## 3. Setup plan (show it, get a yes, then execute)

1. **Initialize.** Create the directory only if it does not exist.
   - TypeScript: `package.json` with `"type": "module"` and scripts `build`, `start`, `typecheck` (`tsc --noEmit`); `tsconfig.json` with an ESM-compatible `module` and `moduleResolution` (for example `NodeNext` for both), a modern `target`, and `strict: true`.
   - Python: `pyproject.toml` or `requirements.txt`, a virtual environment, the Python version the SDK requires.
2. **Check the latest version before installing** (`npm view <pkg> version`, `python3 -m pip index versions <pkg>`, or the registry page) and tell the user which version you will install. Check the SDK's runtime requirements (Node or Python version).
3. **Install, then report the installed version** (`npm list <pkg>`, `pip show <pkg>`).
4. **Starter file** (`src/index.ts` or `main.py`) built from the installed version's docs: one working call or agent run, error handling for the SDK's typed errors, comments that explain each part. Model ID read from configuration.
5. **Environment.** `.env.example` with placeholder variable names only; `.env` added to `.gitignore`; a sentence on where the user creates a key in the provider's console. The key is set by the user in their shell or `.env`, never pasted into chat.
6. **Tests.** One unit test that runs the starter against a mock model (no network, no key).
7. **Optional project config** for the coding agent (agents, commands, settings) only if the user wants it.

## 4. Execution shape

Pick and write down one shape:

- **Single pass:** one run produces the output.
- **Bounded iterate loop:** grade the output against the rubric, revise, repeat; always with a maximum iteration count between 1 and 20. Add token and cost ceilings and a finish-reason stop beside the count ([loop-control.md](loop-control.md)).
- **Scheduled:** a recurring trigger, optionally with a self-grading step per run.

Heavy intake (large documents, build sheets, many files) runs in a separate context (a subagent or separate job) that returns a short digest of 100 words or less: what was done, artifact paths, next step.

A run that outlives one request or one worker also needs a durable transcript and a resume rule ([durable-agent-sessions.md](durable-agent-sessions.md)).

## 5. Launch safety (remote or hosted resources)

- The key lives only in the runtime environment. Scripts read it from an environment variable; it never appears in chat, files, payloads or logs.
- Before launch, scan the generated files for key literals (`scripts/sdk_probe.py --strict` covers source; also grep generated payloads). A finding stops the launch.
- Create remote resources in order with an idempotent script: each step writes its returned ID to `<step>.id` and skips itself on re-run when the file exists, so a failed launch resumes instead of duplicating.
- Watch the first run in the foreground and confirm a clean status before declaring success.
- Nothing in the scaffold makes paid calls on its own; the user runs the launch.

## 6. Verification checklist

Run it yourself, or hand it to a separate reviewer. Report `PASS`, `PASS WITH WARNINGS`, or `FAIL` with critical issues, warnings, passed checks, and recommendations.

**Installation and configuration**
- [ ] SDK installed; version reported; not a major version behind latest.
- [ ] TypeScript: `"type": "module"`; module resolution supports ESM; target modern enough for the SDK; `npx tsc --noEmit` passes with zero errors.
- [ ] Python: imports resolve in the venv; `python3 -m py_compile` passes; the configured type checker passes if the project has one.
- [ ] Scripts for build, start and typecheck exist and run.

**SDK usage**
- [ ] Imports, constructors and method calls match the installed version's docs.
- [ ] Response handling matches the mode used (streaming versus single response) and checks stop reasons.
- [ ] Permissions and tool access are scoped to the job; tool servers configured as documented.
- [ ] Errors from the SDK are handled with typed classes; retries bounded.

**Security**
- [ ] `.env.example` present with placeholders; `.env` in `.gitignore`.
- [ ] No hard-coded keys (`sdk_probe.py --strict` exits 0).
- [ ] Irreversible actions need approval.

**Function and docs**
- [ ] The mock-model test passes.
- [ ] README with setup, how to set the key, and how to run.

Not in scope for this checklist: formatting, naming style, and general language preferences unrelated to SDK use.

## 7. Hand-off

Tell the user: how to set the key, how to run (`npm start` or `python main.py`), where to change the system prompt, tools and permissions, and the deferred items with their mechanisms. Report measured values only (installed versions, test results, type-check result); never present a placeholder as a result.
