# Notebook format and tool commands

## JSON shape (nbformat 4)
- Top level: `cells` (ordered list), `metadata` (kernelspec, language_info), `nbformat` (4), `nbformat_minor` (5 adds required unique cell `id`).
- Markdown cell: `cell_type`, `id`, `metadata` (`{}`), `source`.
- Code cell: the same plus `execution_count` (`null` when unrun) and `outputs` (`[]` when scaffolded).
- `source` is a string or a list of lines each ending in `\n` except the last.

## Safe raw-edit rules
1. Load with `json`, change structures, dump with `indent=1`, `ensure_ascii=False`, trailing newline. Never string-replace inside the file.
2. Preserve `nbformat`, `nbformat_minor`, `metadata.kernelspec`.
3. Scaffolded code cells: `execution_count: null`, `outputs: []`.
4. Validate: `python3 -c "import nbformat,sys; nbformat.validate(nbformat.read(sys.argv[1], 4))" NB.ipynb`.

## Tool commands
| Goal | Command |
|---|---|
| Execute in place | `jupyter nbconvert --to notebook --execute --inplace NB.ipynb` |
| Export HTML or script | `jupyter nbconvert --to html NB.ipynb`, `--to script` |
| Clear outputs | `jupyter nbconvert --clear-output --inplace NB.ipynb` or `scripts/nb_tool.py clean` |
| Parameterized run | `papermill in.ipynb out.ipynb -p alpha 0.1` (tag one cell `parameters`) |
| Pair with script | `jupytext --set-formats ipynb,py:percent NB.ipynb` |
| Strip on commit | `nbstripout --install` (modifies git config; ask first) |
| Kernel list | `jupyter kernelspec list` |

## Experiment and tutorial patterns
Experiment: objective and success criteria; setup with seed; plan (hypotheses, sweeps, metrics); minimal baseline that runs end to end; results in a small dict or table next to the code; next steps (continue, pivot, stop).
Tutorial: audience, prerequisites, learning goals; numbered outline; per step a markdown explanation, one small cell, a brief interpretation; one exercise with answer scaffold; one pitfall and one extension.
