# When the app has no CLI

Order of preference when you need to act on a local app (calendar, contacts, and so on):

1. **Dedicated connector or API** the user has configured (calendar, mail, tasks): use it.
2. **Official or well-known CLI** for the app: check `command -v`, `--version`, `--help` (see SKILL.md step 2).
3. **The app's scripting interface** (for example AppleScript or JXA through `osascript` on macOS, or the platform's equivalent): read the app's scripting dictionary first, run read-only queries first, then the smallest write. Keep scripts short, print their results, and verify by re-querying.
4. **Files**: if the app stores data in a documented file format and the user agrees, edit or export the file, then let the app reload it.
5. **GUI automation** last, and only for steps where the above cannot work. After one verified lost input, stop retrying clicks and return to 2 to 4.

Rules that hold at every step: confirm content and time before creating; list before deleting; verify from data, not from the display; never grant permissions by clicking system dialogs; stop and ask when no scriptable surface exists. Calendar events that involve other people are invitations: confirm attendees with the user before creating them.

## Version awareness

CLIs rename command roots between major versions. Keep a small mapping while working, for example:

| Old | New |
|---|---|
| `tool list apps` | `tool app list` |
| `tool hotkey` | `tool press` |

Take the real mapping from the installed tool's `--help` output; do not carry examples from memory.
