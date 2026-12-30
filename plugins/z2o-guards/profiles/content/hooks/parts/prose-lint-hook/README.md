# prose-lint-hook

A deterministic prose gate. It scans text on its way out (files Claude writes, messages it sends, and optionally its own replies) for the hard AI-writing tells and chat or meta leftovers, so the check does not depend on anyone remembering to run an editor. Rules are derived from the `ai-writing-pattern-editor` catalog; that skill rewrites, this hook only reports or blocks.

Why a hook and not a rule file: an advisory writing rule fires in the step a model thinks of as writing and stays silent in steps it thinks of as layout, so slide titles, table headers, labels and message bodies slip through. The hook scans the text whatever produced it.

## What it scans

| Event | Surface | Scope |
|---|---|---|
| PreToolUse `Write`, `Edit`, `MultiEdit` | prose files: `.md .mdx .markdown .txt .rst .adoc` | Only what the change introduces. Hard rules diff the file before and after (Edit and MultiEdit are applied to the current file first); density rules count the whole post-edit file and fire when the count reaches the limit and went up. |
| PreToolUse on message-sending MCP tools | string values under `text`, `message`, `body`, `content`, `markdown`, `html`, `comment`, `caption`, `post`, `reply` | Tool names must match a `message_tools` regex (send, reply, forward, post, draft, publish, comment, schedule shapes; read-shaped tools such as `get_message` or `list_drafts` never match). |
| Stop (off by default) | `last_assistant_message` | Enable with `MASTER_PROSE_LINT_STOP=1`. Silent when `stop_hook_active` is true; the same set of findings is reported once per session. |

Body rules (meta leftovers, a body wrapped in a code fence, a body that is empty once leftovers are removed) apply to message tools and to files under `outbox/` or `drafts/` (`body_paths`). The rule: the body of a message is only the text the recipient reads.

## Modes

- **warn** (default): findings go back to Claude as context next to the tool result; nothing is blocked.
- **block**: PreToolUse returns `deny` with the finding list; Stop returns `decision: block`. Voice-baseline findings never block.

Set with `MASTER_PROSE_LINT_MODE=warn|block`, `"mode"` in `.prose-lint.json`, or `MASTER_GUARD_PROFILE=strict` (block). Single-hit rules such as the em dash produce false positives in a general install; warn mode is the default for that reason.

## Rules

`python3 scripts/prose-lint-hook.py rules` lists them. Tiers:

- **hard**, one hit is a finding: chat residue (English and Turkish), sycophancy, cutoff disclaimers, chat citation markup, AI-tool URL parameters, unfilled placeholders, reasoning artifacts, minimizer contrast frames ("It's not just X, it's Y"), staged candor and infomercial hooks, verdict kickers, fake-profound closers, throat-clearing, recap endings, fake-casual props, rhetorical and "The <Noun>" headings, emoji headings, em dashes.
- **density**, counted: decorative vocabulary (3), plain contrast frames (2), hedge stacks (2), stock transitions (3), emphasis cues (3), interpretive metadiscourse such as "As you can see," or "This distinction matters." (2, English and Turkish).
- **body**: meta leftovers (English and Turkish), wrapped body, empty body after cleanup.

Each rule carries `lang` (`*`, `en`, `tr`); language-specific rules run only when the text is detected as that language, so English vocabulary rules stay silent on Turkish text while the em dash and markup rules still apply.

Masked before scanning: quoted spans, inline and fenced code, blockquote lines, HTML comments, leading frontmatter, and `<!-- ai-writing:ignore-start -->` regions. A file or message that contains `slop-ok: <reason>` with a reason of 10 or more characters is exempt; use it for style guides and fixtures that quote tells on purpose, never to get past a gate you disagree with (disable the rule and say why instead).

## Project configuration

`.prose-lint.json`, found by walking up from the edited file (or the working directory for messages and replies). Every key is optional:

```json
{
  "enabled": true,
  "mode": "warn",
  "disable": ["em-dash", "the-noun-heading"],
  "extensions": [".md", ".txt"],
  "skip_paths": ["*/fixtures/*"],
  "body_paths": ["*/outbox/*"],
  "message_tools": ["^mcp__.*__send_message$"],
  "message_keys": ["text", "body"],
  "languages": ["en", "tr"],
  "voice_profile": "voice/acme.md",
  "voice_baseline": "voice/acme.baseline.json"
}
```

- `voice_profile`: a profile from the `writing-voice-profile` method. Rules named on its `lint_allow: [...]` line and marked `voice_relaxable` (today: `em-dash`) are counted instead of failing on one hit, with limit `voice_limit` (default 3). A writer whose samples use dashes keeps them.
- `voice_baseline`: the JSON written by that method's census script (`census.py CORPUS --json-out FILE`). On prose files, watched words used above the writer's per-file rate, more than one paragraph-ending verdict sentence, or a kicker closer are reported as warn-only voice findings. Off unless configured.

## CLI (CI and pre-commit)

```bash
S=plugins/guards/scripts/prose-lint-hook.py
python3 $S scan docs/*.md            # exit 0 clean, 1 findings, 2 usage
python3 $S scan - --surface message < draft.txt
python3 $S scan README.md --json
python3 $S deep docs/guide.md --threshold 6   # node detector gate from ai-writing-pattern-editor (exit 2 if node or the skill is missing)
python3 $S drift                     # rules.json against the catalog's Gate markers and every rule's fire/pass examples
python3 $S --self-test
```

`scan` reports every hit in the file (no before/after diff). `deep` runs `scripts/gate.js` from the editor skill: a per-file count of deterministic findings against a threshold, using context profiles; it never uses the composite score. Set `MASTER_PROSE_LINT_EDITOR_DIR` when the skill is not in a sibling plugin.

## Keeping rules and catalog in sync

Every rule names a catalog section (`catalog`) and every rule id appears in `references/full-catalog.md` of `ai-writing-pattern-editor` as a `Gate:` marker. `drift` fails when a section is missing, a marker has no rule, a rule has no marker, or a rule's `fire` example does not fire or `pass` example does. Run it after changing either side.

## Optional second pass on message bodies

Regex rules catch the stock leftovers. For a model pass that reads the body for agent commentary, print a prompt-type hook and add it to settings yourself:

```bash
python3 plugins/guards/scripts/prose-lint-hook.py print-prompt-hook
```

It asks a fast model to return `ok: false` with the lines to remove when a message body contains the sending agent's own commentary, and to keep content when in doubt. Each matching send then costs one model call; leave it out where that cost or sending message bodies to the model is unwanted.

## Requirements and limits

- python3 standard library. node 18+ only for `deep`.
- Hook mode spawns no process and opens no network connection; it reads at most 512 KB per file and finishes in well under a second (about 60 ms on a typical edit). Failures exit 0 silently (fail-open).
- Regex rules see surface tells only. Uniform rhythm, invented frameworks, restated paragraphs and missing evidence need a reader: run `ai-writing-pattern-editor` in detect mode, or the `content-publish-reviewer` method for a full pre-publish review.
- Bash-made file changes are not seen.

Kill switch: `MASTER_PROSE_LINT_OFF=1`. Other variables: `MASTER_PROSE_LINT_RULES` (another rules file), `MASTER_PROSE_LINT_EXT` (extension list), `MASTER_PROSE_LINT_STATE_DIR` (Stop de-duplication state, default temp dir).
