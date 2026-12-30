---
name: paste-cleaner
description: "Clean terminal output or clipboard text before pasting: secret scan with masking, strip ANSI, box-drawing and prompt residue, reformat for chat, email, notes, social post or markdown. paste-ready, copy to clipboard. Yapıştırmaya hazırla, ANSI temizle, panoya kopyala, sır tara."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Paste cleaner

Make terminal output or clipboard text paste-ready for a chosen destination: scan for secrets first (masked report, default abort), strip terminal residue (ANSI codes, box-drawing, prompt prefixes, carriage returns, extra blank lines), apply the destination's formatting, then copy to the clipboard and preview in chat.

## When to use

- "Clean this for chat / email / notes / a post", "make this paste-ready", "strip the colors", "format this for an issue comment", "copy this to my clipboard cleanly".
- Terminal output, logs or tables with escape codes or box-drawing characters that must go somewhere else.
- Checking text for keys or tokens before it is pasted or shared.

## When not to use

- A secret has already leaked (committed, pushed, posted) and needs rotation or history cleanup: use `secrets-management`.
- Writing or rewriting the content itself (tone, length, a new post): use a writing skill; this skill only cleans and reformats.
- Converting documents between file formats (docx, pdf, slides): use the document skills.

## Requirements

- `python3` 3.8+ standard library for `scripts/paste_clean.py`.
- Clipboard (optional): `pbcopy`/`pbpaste` on macOS; `wl-copy`/`wl-paste` (Wayland), `xclip` or `xsel` (X11) on Linux; PowerShell `Get-Clipboard`/`Set-Clipboard` on Windows and WSL. Without one, the result is a preview only. A sandboxed agent shell may also block clipboard access; then the preview is the deliverable.
- Optional: `pandoc` for markdown → HTML in the `email-rich` and `html` destinations.

## Steps

Set `SKILL_DIR` to the directory containing this SKILL.md; the script is `python3 "$SKILL_DIR/scripts/paste_clean.py"`.

1. **Get the content**, in this order:
   1. Content the user included in the prompt, or referenced from earlier in the conversation: write it to a temp file (`"${TMPDIR:-/tmp}/paste-in.txt"`) and pass the path.
   2. Otherwise the clipboard: `--clipboard-in`.
   3. If both are empty (exit 3), ask the user what to paste.

2. **Pick the destination class.** Default `plain`. Classes: `plain`, `chat`, `notes` (alias `wiki`), `social-short`, `social-long`, `email`, `email-rich`, `code-host`, `markdown`, `html`. Map the user's words to a class ("for our team chat" → `chat`, "for the PR" → `code-host`). If ambiguous, ask. Rules per class: [references/destinations.md](references/destinations.md).

3. **Scan for secrets: always first, before any cleaning or copying.**
   ```bash
   python3 "$SKILL_DIR/scripts/paste_clean.py" INPUT --dest DEST > "${TMPDIR:-/tmp}/paste-clean.txt"
   ```
   The script scans the ANSI-stripped text against [references/secret-patterns.md](references/secret-patterns.md) (high, medium and low confidence, with false-positive guards). On any hit it prints nothing on stdout, copies nothing, writes a masked report to stderr (first 4 + last 4 characters, line number, kind) and exits 2. Then:
   1. **Stop.** Show the masked report; never repeat the full value.
   2. Ask: "Spotted <kind> on line <n>: `<masked>`. Continue, redact (replace with `[REDACTED]`), or abort?"
   3. Redact → re-run with `--redact`. Continue (explicit only) → re-run with `--allow-secrets`. Abort or no clear answer → stop; nothing is copied. Default is **abort**.

4. **Universal cleaning** (done by the same run unless `--no-clean`):
   - ANSI escape sequences: colors, cursor movement, screen control, OSC titles and hyperlinks.
   - Backspace overstrike and other control characters (tabs and newlines are kept).
   - Carriage returns: `\r\n` → `\n`; progress-bar overwrites (`10%\r100%`) keep the last visible state.
   - Box-drawing: border-only lines are dropped, frame characters at line edges are stripped, inner vertical bars become `|`, horizontal lines `-`, junctions `+` (a framed table becomes `Name | Role` rows).
   - Prompt prefixes at line start: `$ `, `% `, `❯ `, `➜ `, `» `, `(venv) user@host:path$ `, `PS C:\path> `. `# ` and `> ` are only stripped with `--aggressive-prompts`, because they are also markdown headings and quotes.
   - Trailing whitespace per line; 3 or more consecutive blank lines collapse to 2; leading and trailing blank lines removed.

5. **Apply the destination rules** from [references/destinations.md](references/destinations.md) to the cleaned text (markdown conversion, tables to lists, link format, code fences for `code-host`). Write the final text to a temp file. Do not change wording beyond what the rules require.

6. **Output.**

   | Destination | Behavior |
   |---|---|
   | `plain`, `chat`, `notes`, `social-short`, `social-long`, `email`, `code-host` | Show the final text in a code fence in chat, then copy it: `python3 "$SKILL_DIR/scripts/paste_clean.py" FINAL --no-clean --dest DEST --copy` (re-scans for secrets, checks length, writes the clipboard or reports "preview only"). |
   | `email-rich`, `html` | Render to HTML (pandoc if installed, else by hand) at `"${TMPDIR:-/tmp}/paste-<YYYYMMDD-HHMMSS>.html"`. Offer to open it in the browser (`open` / `xdg-open`). Skip the clipboard. |
   | `markdown` | Render the cleaned markdown directly in chat and copy the raw markdown to the clipboard. Offer: "Also open this as HTML?" |

   Finish with the script's one-line summary, for example: "Cleaned: 12 ANSI sequences, 4 box-drawing chars, 1 prompt prefix. Characters: 248 / 280."

## Length warnings

Warn, never refuse and never cut silently; offer to trim or to pick another destination.

- `social-short`: warn above 280 characters and give the overage.
- `social-long`: mention above about 400 (comfortable length, no action needed); warn above 3000.
- Any destination: `--limit N` sets the limit the user cares about.
- Other destinations: no length warning.

## URLs in social destinations

For `social-short` and `social-long`, list the URLs found below the preview so the user can decide where they go (body, reply or first comment). Keep them in the body unless the user asks otherwise; never drop a link silently.

## Examples

- "paste this for chat" (clipboard holds colored test output) → reads the clipboard, scan is clean, strips ANSI, converts `**bold**` to `*bold*`, previews, copies.
- "make this a post" with a pasted 412-character error log → cleans, previews, warns "412 / 280: over by 132", asks whether to trim or use another destination.
- "clean this" with a pasted log containing an API key → stops: "Spotted an API secret key on line 3: `sk-1...3kf9`. Continue, redact, or abort?"; nothing is copied until the user answers.

## Verification

- The secret scan ran before any copy: the script exited 0, or exited 2 and the user chose redact (`--redact` run shows `[REDACTED]`) or continue.
- The preview in chat equals what was copied (same file passed to `--copy`) and the stderr line says `clipboard: copied`, or the answer says "preview only" with the reason.
- No escape bytes remain: `grep -c $'\x1b' FINAL` prints 0.
- Script self-test: `python3 "$SKILL_DIR/scripts/paste_clean.py" --selftest` prints `selftest OK`.

## Pitfalls

- Copying before scanning: the clipboard is shared with every app and often synced across devices.
- Echoing a detected secret in full while reporting it; always mask.
- Stripping `# ` or `> ` by default destroys markdown headings and quotes; only use `--aggressive-prompts` for pure shell transcripts.
- Character counts are code points; platforms may count links and emoji differently. Treat limits as approximate near the edge.
- Raw HTML on the clipboard pastes as markup in most targets; rich destinations go through a browser.
- Without a UTF-8 locale, `pbcopy` and `pbpaste` mangle non-ASCII text; the script sets one for the clipboard commands.
- `--allow-secrets` only on the user's explicit "continue"; never as a default to get past a false positive. Prefer `--redact`.

## References

- [references/secret-patterns.md](references/secret-patterns.md): high, medium and low confidence patterns, false-positive guards, masking, action on match.
- [references/destinations.md](references/destinations.md): per-class formatting rules.
- `scripts/paste_clean.py`: scan, clean, length check, clipboard I/O (`--help`, `--selftest`). Exit codes: 0 ok, 2 secrets found, 3 no input, 4 usage error.
