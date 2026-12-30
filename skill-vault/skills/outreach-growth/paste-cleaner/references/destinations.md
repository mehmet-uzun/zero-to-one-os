# Destination rules

After the universal cleaning (Step 4 in SKILL.md), apply the transform for the chosen destination class. Destinations are classes, not products: pick the class whose formatting the target app actually renders, and ask if unsure.

| Class | Typical targets | Markdown? |
|---|---|---|
| `plain` (default) | any text field, terminal, plain-text forms | stripped |
| `chat` | team chat apps with their own mrkdwn subset | converted |
| `notes` (`wiki`) | notes and wiki apps that parse markdown on paste | kept |
| `social-short` | microblog posts (about 280 characters) | stripped |
| `social-long` | professional-network and long-form social posts | stripped |
| `email` | plain-text email | stripped, links as `text (url)` |
| `email-rich` | rich email composers | rendered to HTML |
| `code-host` | issues, pull requests, review comments on code-hosting sites | kept, terminal output fenced |
| `markdown` | rendered in this chat | kept |
| `html` | anything rich-text that accepts formatted paste from a browser | rendered to HTML |

---

## plain

Strip all markdown syntax. Result: text and line breaks only.

- `**bold**`, `*italic*`, `_italic_`, `~~strike~~` → remove the marks, keep the text.
- `# Heading`, `## Heading` → keep the text, drop the `#`.
- `> blockquote` → drop the `>`.
- `[link text](url)` → `link text (url)`, or just `link text` if the URL is noise.
- Inline `` `code` `` → drop the backticks.
- Fenced code blocks → keep the content as plain text (drop the fences and the language hint).
- Tables → bulleted list, one row per bullet, columns joined with `: ` or `, `.
- Bullets and numbered lists → keep, normalized to `- ` and `1. `.

---

## chat

Chat apps with their own markdown subset (single-asterisk bold).

- `**bold**` → `*bold*`
- `*italic*` → `_italic_`
- `~~strike~~` → `~strike~`
- `# H1` / `## H2` / `### H3` → bold text on its own line (no headers): `*Heading*`
- `[link text](https://url)` → `<https://url|link text>`
- Inline `` `code` `` → keep.
- Fenced code blocks → keep (drop the language hint if the app shows it literally).
- Bullet lists → keep with `• ` or `- `; numbered lists → keep.
- Tables → bulleted list (chat tables render badly):
  ```
  | Name  | Role |
  | Ada   | PM   |
  | Linus | Eng  |
  ```
  →
  ```
  • Ada: PM
  • Linus: Eng
  ```

If the target chat app renders standard markdown (`**bold**`), use the `notes` rules instead.

---

## notes (wiki)

Notes and wiki apps that parse markdown on paste. Keep everything.

- Keep all markdown syntax (bold, italic, strike, headers `#` to `###`).
- Keep tables (many apps turn them into native tables on paste).
- Keep fenced code blocks with the language hint (syntax highlighting is preserved).
- Keep inline links `[text](url)` and blockquotes.
- Result: clean, idiomatic markdown.

---

## social-short

Microblog posts. Plain text only.

- Strip all markdown (`**`, `*`, `_`, `~`, `#`, `>`, backticks).
- Drop headers entirely (a flat header looks odd in a post).
- Strip code fences, keep the code; if it is long, say it does not fit a post and offer a snippet or a link instead.
- Tables → flatten to a short list.
- URLs: list the URLs found below the preview so the user can decide whether they stay in the body or go in a reply. Keep them in the body unless the user asks otherwise.
- Do not add hashtags or emoji unless asked.
- Length: warn above 280 characters (or `--limit`), say how far over, and offer to trim or pick another destination. Never cut silently.

---

## social-long

Professional-network and long-form social posts. Plain text.

- Strip all markdown.
- Keep line breaks; short paragraphs read better on these platforms.
- No headers: use a strong first line instead.
- Do not use Unicode "bold" or "italic" letters as a substitute for formatting: screen readers read them poorly and search does not match them.
- URLs: list them separately as for `social-short`; keep them in the body unless the user asks otherwise.
- Do not add hashtags unless asked.
- Length: mention when above about 400 characters (a comfortable post length, no action needed); warn above 3000 (or `--limit`) and offer to trim.

---

## email

Plain-text email; the safest across clients.

- Strip markdown syntax, keep the text.
- Links → `text (url)`: most clients do not turn inline markdown into links.
- Tables → keep as aligned ASCII if short (monospace is not guaranteed), otherwise convert to bullets.
- Keep line breaks.

---

## email-rich

Render to HTML so the user can copy from a browser into a rich email composer with formatting preserved.

- Convert markdown → HTML: `pandoc -f gfm -t html5 -s --metadata title=Paste` if installed, else write the HTML by hand.
- Minimal inline CSS: system font stack, 16px base, 1.5 line height, max-width 640px.
- Write to `"${TMPDIR:-/tmp}/paste-<YYYYMMDD-HHMMSS>.html"` (never into the project).
- Offer to open it (`open <file>` on macOS, `xdg-open <file>` on Linux); the user selects all and copies from the browser.
- Skip the clipboard: raw HTML pasted as text arrives as markup.

---

## code-host

Markdown is native on code-hosting sites. Keep almost everything.

- Keep all markdown, tables, inline links and `> blockquotes`.
- Keep code blocks with the language hint.
- Terminal output: after stripping ANSI, **wrap it in a fenced block** with a hint (`bash`, `shell`, `console` or `text`).
- `@mentions` and `#123` references: leave as is, but point them out; they notify people or link issues when posted.

---

## markdown

Render the cleaned markdown directly in this chat for the user to read.

- Apply universal cleaning; keep the markdown structure.
- Also copy the raw markdown to the clipboard, in case the user wants to paste it elsewhere.
- Offer: "Also open this as HTML in your browser?" If yes, follow the `html` rules.

---

## html

For copying rich-formatted content from a browser into any rich-text destination (notes app in a browser, email composer, online document).

- Convert markdown → HTML (pandoc if installed, else by hand), minimal inline CSS for clean reading.
- Write to `"${TMPDIR:-/tmp}/paste-<YYYYMMDD-HHMMSS>.html"`.
- Opening in the default browser is optional: offer it, then `open` / `xdg-open`.
- Skip the clipboard.
- Tell the user: "Select all and copy in the browser to grab the formatted version."
