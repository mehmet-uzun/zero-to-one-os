# Email adapter

## Default: provider-neutral IMAP/SMTP CLI (himalaya)
Works with any provider that offers IMAP and SMTP; no cloud project needed (an app password is enough where two-step verification is on).
```bash
himalaya --version
himalaya account list                      # use --account NAME when several exist
himalaya folder list
himalaya envelope list --output json       # INBOX
himalaya envelope list from alice@example.com subject invoice
himalaya message read 42                   # IDs are relative to the folder; re-list after changing folder
himalaya attachment download 42 --downloads-dir ./out
himalaya flag add 42 --flag seen
himalaya message move "Archive" 42         # target folder first, then ID
```
Config `~/.config/himalaya/config.toml`: take the password from a command or keyring, never raw text.
```toml
[accounts.main]
email = "me@example.com"
default = true
backend.type = "imap"
backend.host = "imap.example.com"
backend.port = 993
backend.encryption.type = "tls"
backend.login = "me@example.com"
backend.auth.type = "password"
backend.auth.cmd = "pass show mail/imap"     # or a keychain lookup command
message.send.backend.type = "smtp"
message.send.backend.host = "smtp.example.com"
message.send.backend.port = 587
message.send.backend.encryption.type = "start-tls"
message.send.backend.login = "me@example.com"
message.send.backend.auth.type = "password"
message.send.backend.auth.cmd = "pass show mail/smtp"
folder.aliases.inbox = "INBOX"
folder.aliases.sent = "Sent"
folder.aliases.drafts = "Drafts"
folder.aliases.trash = "Trash"
```
- Folder aliases use the plural dotted form `folder.aliases.X` directly under the account (version 1.2 and later). The old singular `folder.alias` section parses but is silently ignored. When aliases do not match the server's folder names (common on Gmail: `[Gmail]/Sent Mail`), saving to Sent fails after SMTP delivery, the command exits non-zero, and a retry sends a duplicate. After any send error, check the Sent folder before retrying.
- Other auth options: keyring entry (`backend.auth.keyring`), OAuth 2 with token commands.

### Compose without an editor
Interactive editors hang an agent. Pipe a template on stdin:
```bash
cat <<'EOF' | himalaya template send
From: me@example.com
To: recipient@example.com
Subject: Status

Body text.
EOF
```
Reply: `himalaya template reply 42` prints a template; add your text and pipe it to `template send` (keeps in-reply-to). Forward: `himalaya template forward 42`, change `To:`, pipe to `template send`. For a draft, save the template to a file and show it instead of sending.
Attachments and inline images use MML parts: `<#part filename=/abs/path/report.pdf><#/part>`; inline image: `<#multipart type=related>` with an HTML part containing `<img src="cid:image1">` and `<#part disposition=inline id=image1 filename=/abs/path/image.png><#/part>`.

## Provider CLI: Google mail (gog or gws)
Use only for label, thread or search features IMAP lacks.
```bash
gog --json gmail search 'newer_than:7d' --max 10                 # one row per thread
gog gmail messages search 'from:a@example.com' --max 10 --json   # one row per message
gog gmail drafts create --to a@example.com --subject "Hi" --body-file draft.txt
env -u GOG_GMAIL_NO_SEND gog --json gmail send --to a@example.com --subject "Hi" --body-file approved.txt   # one approved send
gws gmail +triage --max 10 --format json         # unread summary, read-only
gws gmail +read --id MSG_ID --headers
gws gmail +send --to a@example.com --subject Hi --body 'text' --draft     # draft, no send
gws gmail +send ... --dry-run                    # request preview
gws gmail +reply --message-id MSG_ID --body 'text' --draft   # sets In-Reply-To, References, threadId
```
Reply tips: the reply helper quotes the original; in HTML mode it keeps inline images through cid references; reply-all is a separate helper. Use `--draft` or `--dry-run` for proof, then the send for one approved call.
Search syntax: `is:unread`, `from:`, `to:`, `newer_than:7d`, `has:attachment filename:pdf`, `label:`, `in:inbox`.
Safety variables: `GOG_GMAIL_NO_SEND=1`, `GOG_ENABLE_COMMANDS=gmail,calendar`, `GOG_DISABLE_COMMANDS=...`, `GOG_ACCOUNT=<alias>`.
Two-step approach for sends: show the exact draft and recipients, get approval, send once, then check the Sent folder.

## Triage pattern (read-only)
List unread as a table of sender, subject, date; open only the messages needed; never mark read or move without being asked.
