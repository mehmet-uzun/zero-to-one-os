# Repository discovery checklist

Use this during step 1 to collect evidence anchors. Search with ripgrep or grep (add `-I` to skip binary files) and read the files the hits point to. Record each finding as a repo path plus a symbol, config key or short snippet. Name the location of secrets; never copy their values.

## Shape of the repository

- Languages, frameworks, build system, package manifests.
- How it runs: server, CLI, library, worker, daemon, desktop or mobile app; its entry points and build artifacts.
- Runtime code versus CI, build and dev tooling versus tests and examples.

## Security-relevant surfaces and controls

- Network listeners, routes, endpoints, RPC handlers, message consumers, webhooks.
- Authentication, session and token handling, authorization checks, RBAC or ACL logic, tenant scoping.
- Parsing, serialization and deserialization (JSON, YAML, XML, protobuf), template rendering, `eval` or dynamic code.
- File upload and read paths, archive extraction, image and document parsing.
- Database, queue and cache clients, and how queries are built.
- Secrets and configuration loading, environment variables, key management.
- HTTP clients that can reach attacker-chosen URLs (SSRF-capable), URL fetchers, webhook senders.
- Sandboxing and isolation, privilege boundaries, subprocess execution.
- Logging, auditing and error handling paths.
- CI, build and release: pipelines, dependency management, artifact publishing, signing.
- For LLM or agent features: prompts, tool definitions, retrieved content, model output handling.

## Questions the summary must answer

- Where does user input originate?
- How is untrusted data parsed, validated and handled?
- What security assumptions must not be violated?
- Where are the likely choke points for security bugs?

## Adapt to the project type

| Project type | Look first at |
|---|---|
| Web application or API | where requests enter, how they are parsed, routed, authenticated and authorized, where data is stored and rendered |
| Command-line tool | arguments, files, environment variables and stdin, and what the tool does with them (paths, shell, network) |
| Network daemon | exposed ports, protocols, message formats, request handling, resource limits |
| Library | the public API: callers are the victims, whoever controls the data passed in is the attacker |
| OS-level or native component | memory safety, privilege transitions, local privilege escalation and code execution |
| Data or ML pipeline | data sources and their trust, model and weight integrity, training data poisoning, output consumers |
