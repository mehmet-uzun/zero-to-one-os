# Notes CLI (macOS, `memo`)

Manages the system Notes app (synced across the user's devices). Applies only on macOS with Notes.app.

## Setup

```bash
brew tap antoniorodr/memo && brew install antoniorodr/memo/memo
```

Grant Automation access to Notes in System Settings, Privacy and Security, Automation. The user does this.

## View and search

```bash
memo notes                      # list all
memo notes -f "Folder Name"     # filter by folder
memo notes -s "query"           # fuzzy search
```

## Create, edit, delete, move, export

```bash
memo notes -a                   # add: opens $EDITOR to compose
memo notes -a -f "Folder Name"  # add into a folder
memo notes -e                   # edit: interactive picker
memo notes -d                   # delete: interactive picker
memo notes -m                   # move to a folder: interactive picker
memo notes -ex                  # export selected note to HTML or Markdown
```

## Trap: the add flag opens an editor

`-a` is a bare flag that opens `$EDITOR`. Some versions accept an optional title argument (`memo notes -a "Title"`); others do not. Check `memo notes --help` first. In an unattended or non-interactive session, an editor-opening call hangs: run it only inside a PTY-capable session with `EDITOR` set to a non-interactive command, or give the user the command to run. Edit, delete and move use interactive pickers: they also need a terminal.

## Limits

- Notes containing images or attachments cannot be edited this way.
- Interactive prompts need terminal access.
- macOS only.

## Routing

- Notes that need no cross-device sync: use the agent's own memory tool.
- Markdown vault or knowledge base: use the file-based notes or vault skill instead.
- Another notes app: a separate CLI; check its own `--help`.
