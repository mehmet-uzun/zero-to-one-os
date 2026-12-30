# Per-project plugin settings and state

Use a git-ignored `.claude/<plugin-name>.local.md` file in the project for user-tunable settings and small state. YAML frontmatter holds structured values, the Markdown body holds free text (notes, or a prompt a loop hook feeds back).

```markdown
---
enabled: true
strict_mode: false
max_retries: 3
---
Free-form notes or a prompt body.
```

Rules:

- Add `.claude/*.local.md` to the plugin's and the project's `.gitignore`. Never commit it.
- Hooks must exit fast: if the file is missing or `enabled` is not `true`, exit 0 immediately. A plugin that is installed but not configured must cost nothing.
- Parse frontmatter with the standard library only. The minimal safe pattern in Python:
  ```python
  import re, sys
  def frontmatter(path):
      try:
          text = open(path, encoding="utf-8").read()
      except OSError:
          return {}
      m = re.match(r"---\n(.*?)\n---", text, re.S)
      out = {}
      for line in (m.group(1).splitlines() if m else []):
          k, sep, v = line.partition(":")
          if sep:
              out[k.strip()] = v.strip().strip('"')
      return out
  ```
- Treat every value as untrusted input: validate numbers with `isdigit()`, never interpolate a value into a shell command.
- For values that need a prompt dialog or secure storage (tokens), prefer the manifest's `userConfig` with `sensitive: true` over a plain file. Non-sensitive `userConfig` values are saved in the user's settings and read in hooks through `CLAUDE_PLUGIN_OPTION_<KEY>` environment variables.
- State that must survive plugin updates belongs in `${CLAUDE_PLUGIN_DATA}`, not in `${CLAUDE_PLUGIN_ROOT}` (it changes on update) and not in the settings file.
- Settings changes take effect on the next session; tell users to restart.
- Using the body as a loop prompt: a Stop hook may read the body and return it as the next instruction. Always include an iteration counter and a maximum in the frontmatter so the loop terminates.
