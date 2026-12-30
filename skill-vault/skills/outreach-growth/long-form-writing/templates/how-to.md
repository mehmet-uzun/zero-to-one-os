# Format: how-to guide or tutorial

For "how do I..." intent: step-by-step processes, technical tutorials.

## Gate

```bash
python3 scripts/content_gates.py guide.md --format how-to
```

Defaults: at least 800 words, paragraphs up to 150 words, title 35-60 characters, at least 1 image, freshness marker.

## Skeleton

```markdown
# How to [action] [object] (in [timeframe], only if true)

What the reader will have at the end, in 2-3 sentences. Show the end result first (output, screenshot, command result).

## What you need
Prerequisites, versions, access, time.

## Step 1: [verb] [object]
What to do, the exact command or click path, what you should see.

## Step 2: ...

## Troubleshooting
Symptom, cause, fix.

## Common mistakes

## FAQ

## Next steps
```

## Rules

- Open with what the reader gets; use code, commands, screenshots or concrete output in every major step.
- One action per step; each step ends with the expected result so the reader can verify.
- Test every command and instruction, or mark it as untested.
- End with actionable takeaways, not a soft recap.

## Citation style

Links to official documentation next to the step that relies on it; version numbers stated.
