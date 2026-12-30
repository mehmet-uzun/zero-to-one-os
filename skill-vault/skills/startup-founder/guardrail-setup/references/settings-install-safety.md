# Installing into settings safely

Rules for any installer, whether it is this skill, a plugin or a companion app, that adds hooks or a status line to a user's settings file. The helper `scripts/merge_settings.py` implements the proposal side; the write itself always goes through the editor tools so the harness and guard hooks see it.

## Sequence

1. **Read, and refuse what you cannot read.** A missing, empty or whitespace-only file starts from nothing. Everything else that fails (permission error, a lock held by another process, invalid JSON, a top-level value that is not an object) is an error and nothing is written. Treating unreadable settings as empty and writing them back destroys the user's configuration.
2. **Strip a UTF-8 byte order mark** before parsing (PowerShell writes one with `Set-Content -Encoding utf8`). That is safe and well defined; guessing at any other encoding is not.
3. **Propose, do not write.** `merge_settings.py --settings FILE --fragment FRAG --diff --out PROPOSED`. It prints the base fingerprint, the proposed fingerprint and a dated backup path that does not exist yet.
4. **Show the diff and wait for a yes.** Point out new `allow` rules (they remove a prompt) and every conflict the merge kept.
5. **Back up.** Copy the current file to the suggested path (`<settings>.bak-<date>-<time>`), keep the original bytes (BOM included), never overwrite an earlier backup.
6. **Write the proposed content** with the editor tool. Re-run with `--expect-fingerprint <base fingerprint>` just before, so a change made in the meantime (another tool, another window, the user's editor) stops you and forces a fresh diff instead of silently reverting someone else's edit.
7. **Prove the written bytes are the approved bytes:** `merge_settings.py --settings FILE --fingerprint-only` must equal the proposed fingerprint. Then run `validate_hooks.py` and read the file back.
8. **Check permissions did not widen.** A settings file can hold keys in its `env` block. After the write, `ls -l` shows the same mode and owner as before (create new files owner-only); if the file is a symlink (dotfiles setups), the link must still be a link and the target is the file that changed.

## Own your entries, remove only your entries

- Add handlers only through the merge (existing hooks, rules and keys stay; identical handlers are not duplicated).
- Give your entries a stable marker (a distinctive script directory or file name in the command) and remove by exact match of what you added. `merge_settings.py --remove` drops a handler, rule or key only when its current value is exactly what the fragment lists; if the user changed it since, it is kept and reported.
- Quote the hook command's script path as one shell word: the command goes through a shell, and `$`, backticks and `\` are still read inside double quotes. Single-quote it, or use a path that contains none of them.
- Offer an uninstall that uses the same fragment.

## Chaining a status line

Settings hold one `statusLine`. Replacing it silently breaks the user's display; refusing outright blocks features that need it. Chain it:

1. At install, save the user's existing `statusLine` object, unchanged, in a private file next to the wrapper (owner-only, mode 0600, in an owner-only directory). Show it in the diff.
2. Install a wrapper as the new `statusLine.command`; keep every other field (`padding`, `refreshInterval`, `type`) as it was, replacing only `command`.
3. The wrapper reads stdin once, does its own work (fire and forget, under 300 ms, no failure may break the display), then runs the saved previous command with the same stdin and prints its stdout unchanged, colour codes included, under a 10 second limit.
4. Run the previous command as an argument list (split with `shlex`), not through a shell. If it uses shell syntax (pipes, redirects, `$`, backticks, `&&`), do not chain automatically: tell the user and let them compose the pipeline by hand. The command string comes only from the saved file, never from the payload or the environment; refuse if that file is group or world writable or not owned by the user.
5. Uninstall restores the saved object byte for byte, but only if `statusLine` is still the wrapper you installed. If the user has changed it since, leave it alone and say so. If there was none, remove the key.

## Checks

| Check | Expected |
|---|---|
| settings.json with invalid JSON | error, nothing proposed, file untouched |
| settings.json with a byte order mark | parsed normally |
| Empty or missing settings.json | starts from `{}` |
| File edited between diff and write | refused by the fingerprint check |
| Install twice | second run reports "already present", no duplicate |
| Uninstall after the user edited a hook | the edited entry is kept and reported |
| Written bytes versus approved bytes | fingerprints equal |
