# Large codebases: batching and pacing

For code mode with more than 15 pages or endpoints.

1. Analyze: run `scripts/codebase_analyzer.py <project> -o <scratch>/analysis.json` and show framework, page count, API count, enum count.
2. Scaffold: `scripts/prd_scaffolder.py <scratch>/analysis.json -o prd/ -n "<Name>"` creates README, page stubs and appendix files with TODO markers.
3. Fill in batches of 3-5 pages per module. After each batch show the result and ask the user to confirm before the next batch. Finish the system overview and page inventory first.
4. Finalize the appendix: `enum-dictionary.md`, `api-inventory.md`, `page-relationships.md`.
5. Delete the scratch analysis file when done (use the platform trash command, not recursive delete).

Keep the analysis JSON outside the repository tree being documented, or add it to ignore rules, so it does not end up committed.

Subagents: when pages are independent, one subagent per page (or per module) reading its own files and writing its own `prd/pages/NN-name.md` is faster; the main session owns the README, enum dictionary and relationship map so the pieces stay consistent. Review every subagent page against `prd-quality-checklist.md` before accepting it.
