---
name: notebook-editing
description: "Edit, clean and run Jupyter notebooks: add or fix cells, execution order, clear outputs, convert notebook to script, reproducibility. Jupyter notebook düzenleme, hücre, çıktı temizliği."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Notebook editing

Edit `.ipynb` files safely: structured cell edits instead of hand-patched JSON, a top-to-bottom run as proof, clean diffs, and a path from notebook to script.

Paths below (`references/...`, `scripts/...`, `assets/...`, `templates/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on; run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/<script>.py --help`.

## When to use
- Create a notebook from scratch (experiment or tutorial) or restructure rough notes into one.
- Add, fix, split, merge or reorder cells in an existing notebook.
- Clear outputs and noisy metadata before commit; check execution order and hidden state.
- Convert a notebook to a script or module; make a notebook reproducible.

## When not to use
- Choosing models or building production pipelines (see production-ml-engineering).
- Dataset quality audits (see data-profiling-quality).
- Pure `.py` work with no notebook involved.

## Steps
1. Inspect first: `python3 scripts/nb_tool.py summary NB.ipynb` lists cell index, id, type, execution count, output count, first line. Read the notebook before editing; never rewrite from memory.
2. Choose the edit method, in order of preference:
   - Notebook-aware editing tool (Claude Code's NotebookEdit: replace, insert, delete by cell id or index). Cell type must be stated for inserts.
   - Notebook library: `nbformat.read/write` (preserves schema), then `nbformat.validate`.
   - Raw JSON only as a last resort, following `references/notebook-format.md`.
3. Make targeted edits. Keep cell ids; new cells get unique ids (nbformat 4.5+). Do not reorder cells unless it improves the top-to-bottom story. One step per code cell, a short markdown cell for purpose and expected result.
4. New notebook: `python3 scripts/nb_tool.py new out/name.ipynb --title "..." --kind experiment|tutorial`. Experiment layout: objective, setup and seed, plan, minimal baseline, results, next steps. Tutorial layout: audience and prerequisites, outline, small runnable step pairs, exercise with answer scaffold, pitfalls.
5. Make it reproducible: all imports, seeds, paths and config in the first cells; no dependence on cells that run later or on deleted cells; relative paths; no secrets (read from environment variables); dependency list stated in a markdown cell or a requirements file.
6. Run top to bottom on a fresh kernel, headless:
   - `jupyter nbconvert --to notebook --execute NB.ipynb --output NB.run.ipynb` (needs `jupyterlab` or `nbconvert` plus `ipykernel`), or `python3 -m papermill in.ipynb out.ipynb -p name value` for parameterized runs.
   - If execution is impossible here, say so and give the local command; do not claim it ran.
7. Check and clean before commit: `python3 scripts/nb_tool.py check NB.ipynb` (schema version, ids, out-of-order or missing execution counts, syntax per cell, secrets in source and outputs), then `python3 scripts/nb_tool.py clean NB.ipynb` to drop outputs, counts and volatile metadata. Keep outputs only when they are the deliverable (a report); keep them small.
8. Notebook to script: `python3 scripts/nb_tool.py to-script NB.ipynb --out file.py` (percent format, magics commented out). For round-trip syncing use `jupytext --to py:percent`. Move reusable functions into a module and import them from the notebook.
9. Version control: diff notebooks as scripts or with `nbdiff`; strip outputs with `nbstripout --install` (changes git config, ask first) or run `clean` manually.

## Live kernel option
For iterative exploration with persisted state, drive a kernel through `jupyter_client` (`KernelManager().start_kernel()`, `client.execute(code)`) on a local, token-protected server. Never start a server with authentication disabled or bound beyond localhost.

## Verification
- [ ] `check` reports 0 problems.
- [ ] Notebook executed top to bottom on a fresh kernel without error (paste the command and exit code), or the gap is stated.
- [ ] Re-run produces the same key numbers (seed set).
- [ ] No secrets, absolute personal paths or large outputs remain.
- [ ] Diff touches only intended cells.

## Pitfalls
- Executing cells out of order creates hidden state that a fresh run will not reproduce.
- Editing JSON by hand: trailing commas, `source` not a list of strings, duplicate ids, missing `outputs` on code cells.
- `execution_count` set while outputs are cleared (or the reverse) confuses diffs; clear both.
- Magics (`%`, `!`) are not valid Python; scripts and linters need them commented or converted.
- Giant embedded images and dataframes bloat the file; summarize instead.
- Changing `nbformat` or kernelspec silently breaks the next opener; preserve them.

## Requirements
`scripts/nb_tool.py`: python3 standard library only. Optional open-source tools: `nbformat`, `nbconvert`, `jupyterlab`, `ipykernel`, `jupytext`, `papermill`, `nbstripout` (`pip install` or `uv pip install`). No paid service.

## References
- `references/notebook-format.md`: JSON shape, safe-edit rules, tool commands.
