# Safe changes to settings and shared files

Use for any change that edits settings, a manifest, or a file the user also edits by hand (for example making a skill invocable only by the user so it leaves the model's listing).

## Protocol

1. **Show first.** Print the exact list of what will change (item, current value, new value) before touching anything.
2. **Get approval.** Wait for an explicit yes. A partial yes applies only to the approved subset.
3. **Back up.** Write the old values to a backup file, then read it back and confirm it parses and contains every value that will change. If a backup file already exists, reuse it only if it is valid and was written by this procedure; a corrupt or foreign file is a stop: ask the user to inspect it, move it away or fix it, then retry. Never overwrite it.
4. **Apply** the change.
5. **Offer restore.** Give the exact restore command or steps up front. A restore re-applies the backed-up values and then removes the backup.
6. **Idempotent re-runs.** Running the procedure again proposes only the remaining difference, not a second full change.

## Managed blocks

A routing or instruction file that both a tool and the user write must keep the tool's content between fences, so a re-run rewrites only the inside:

```text
<!-- audit:managed -->
... generated rows ...
<!-- /audit:managed -->
```

Anything outside the fences is preserved byte for byte. If the fences are missing or unbalanced, stop and ask instead of guessing where to write.

## Registration checklist

A component that exists on disk but is missing from the index or manifest is invisible to agents. When one is added or removed, update: the index (regenerate it from source), any manifest listing, the version and changelog if the project keeps them. Then re-run the scan.
