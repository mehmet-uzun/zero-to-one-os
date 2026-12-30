# On-device system models

Short reference for a phone or desktop operating system's built-in language model (for example Apple's FoundationModels framework on recent iOS). Use only when the product must run offline or keep data on the device.

## Rules

1. Check availability before creating a session and handle every unavailable reason (device not eligible, feature not enabled in settings, model still downloading). The model is never guaranteed to exist.
2. Context is small (on the order of 4,096 tokens for instructions plus prompt plus output combined on the framework this was written against). Chunk large inputs across sessions; verify the current limit in the platform docs.
3. One request per session at a time. Check the session's busy flag before sending; create several sessions for concurrency.
4. Prefer typed guided generation (a generable struct with range and count guides) over parsing free text.
5. Tool calling: define a tool with typed arguments; handle tool errors explicitly.
6. Stream snapshots of partial typed output for UI (each snapshot is a complete partial state with optional fields), not token deltas.
7. Instructions take priority over prompts: put role, style and safety rules there. Break multi-step logic into several focused prompts.
8. Profile with the platform's profiler; tune creativity with the temperature option.

## Sketch (Swift)

```swift
let model = SystemLanguageModel.default
guard case .available = model.availability else { /* show a fallback */ return }
let session = LanguageModelSession(instructions: "You are a concise cooking assistant.")
let reply = try await session.respond(to: "I have chicken and rice")
print(reply.content)
```

Typed output: declare a `@Generable` struct with `@Guide(description:, .range(0...20))` fields and call `respond(to:generating:)`. Access results through `.content`.

## Anti-patterns

- Creating a session without checking availability.
- Sending inputs that exceed the context window.
- Concurrent requests on one session.
- Parsing raw strings when guided generation is available.
- Assuming eligibility: devices and settings vary.
