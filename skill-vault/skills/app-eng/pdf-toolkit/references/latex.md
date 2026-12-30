# LaTeX to PDF

Use LaTeX for papers, math-heavy documents and posters. A document that does not compile is not delivered.

## Environment

Engine, in order of preference: `tectonic` (self-contained), `latexmk -pdf`, `pdflatex`. Check what exists: `which tectonic latexmk pdflatex xelatex lualatex`. With no engine installed, say so; give the user the `.tex` file and an alternative (an online editor or an installed engine). Do not claim the PDF exists.

```bash
tectonic paper.tex                       # writes paper.pdf next to the source
latexmk -pdf -interaction=nonstopmode paper.tex
pdflatex -interaction=nonstopmode paper.tex   # run twice for references
```
Bibliography with a `.bib` needs `bibtex` or `biber` passes; prefer an inline `thebibliography` block for single-pass builds.

## Preamble that compiles

```latex
\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage{amsmath,amssymb,amsthm}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{listings}
\usepackage{natbib}
\usepackage[hidelinks]{hyperref}
\newtheorem{theorem}{Theorem}
\newtheorem{lemma}[theorem]{Lemma}
```
Every environment needs the package that defines it:

| Using | Requires |
|---|---|
| `theorem`, `lemma`, `proof` | `amsthm` and a `\newtheorem` for each |
| `lstlisting` | `listings` |
| `align`, `equation*`, `\text` | `amsmath` |
| `\toprule`, `\midrule` | `booktabs` |
| `\includegraphics` | `graphicx` |
| `\url`, `\href` | `hyperref` |
| `\citet`, `\citep` | `natbib` |

Load only packages you use; never invent a macro without defining it. If the user supplies a template or class file, keep its `\documentclass` and package list and replace only the placeholder content.

## Choosing the engine

pdfLaTeX is the default. A document using `fontspec`, `unicode-math` or system fonts needs XeLaTeX or LuaLaTeX; declare it on the first line: `% !TeX program = lualatex`. Do not add the line otherwise.

## Structure and citations

- `abstract`, then `\section` and `\subsection`; label every float and refer to it as `Table~\ref{tab:main}`, never "the table below".
- Number only equations you refer to; cite with `\eqref{}`.
- Inline bibliography compiles in one pass:
```latex
\begin{thebibliography}{9}
\bibitem[Author et al.(2020)]{key2020} Author et al. Title. 2020.
\end{thebibliography}
```
The `[Author(Year)]` label is what `\citet` prints. `\citet` when the citation is the subject, `\citep` for a parenthetical aside.
- Every citation must be a real source. Never invent references; if a source is unknown, leave a visible TODO instead.
- Reference only image files that exist, with the extension spelled out: `\includegraphics[width=\linewidth]{figs/loss.pdf}`.
- Every number in a results table comes from a run you can point to; unmeasured values are stated as such.

## Diagnosing a failed build

Read the log: the first line starting with `!` names the problem and the source line. Fix the source and rebuild; repeat until no `!` line remains.

## Quality checks after a successful build

```bash
python3 scripts/pdf_check.py paper.pdf --pages 8 --size 612x792 --log paper.log
```
- Treat every `Overfull \hbox` or `\vbox` warning as an error: content is cut off or runs past the margin. Cut content first, then shrink figure widths (`0.9\linewidth`). Enlarging margins is a last resort: it narrows the usable area and can make overflow worse, so fix the offending box or reduce content before touching margins.
- Page size matches the target (A4 595x842 pt, Letter 612x792; A0 poster 2384x3370). PDF points are 72 per inch, TeX points 72.27; compare PDF sizes in PDF points.
- All fonts embedded (the check lists unembedded fonts); images at 300 DPI or more for print.
- Look at rendered pages at 100 percent for clipped edges, overlaps and unreadable text.
- For a reduced-scale test (posters), render the page and view it small: body text must stay legible.
- No placeholder text (Lorem ipsum, TODO) left in the output.

## Posters

Poster classes: `tikzposter`, `baposter`, `beamerposter`. Keep margins small and uniform so the content fills the sheet; avoid more than 5 or 6 sections and about 300 to 500 words; title 72 pt or larger, section heads 48 to 72 pt, body 24 to 36 pt. Compile, then run the overflow check above before anything else.

Compile with `pdflatex -interaction=nonstopmode -halt-on-error poster.tex`, twice. Never add `-shell-escape` just to build a poster; convert SVG artwork to PDF beforehand instead.

Class-specific pitfalls:
- **beamerposter**: beamer already loads `geometry`; adjust with `\geometry{...}` instead of loading the package again with new options. Paper size comes from the package options (`size=a0,orientation=portrait` or `size=custom,width=...,height=...` in cm); content margins from `\setbeamersize{text margin left=...,text margin right=...}`.
- **tikzposter**: blocks have no `width`, `x` or `y` keys. Control spacing with `blockverticalspace`, widths with `titlewidthscale` and `bodywidthscale`; `\vfill` does not distribute positioned blocks. Inspect the rendered page.
- **baposter**: a box can reference only boxes already declared (declare the footer before a box placed `above=footer`, and position the box's top too, or it grows tall). No blank paragraphs inside the option list. Forks of the class differ; note the revision used.

Reference sizes in PDF points, portrait: A0 2383.94 x 3370.39, A1 1683.78 x 2383.94, 36 x 48 in 2592 x 3456. A recognized size name is not proof of the venue's exact specification. Proof at reduced scale `s` and view it from `s` times the intended distance (a 25 percent proof at 1 ft approximates the full poster at 4 ft); on Letter a 36 x 48 in poster needs about 23 percent. Confirm the printer's PDF/X variant, bleed and colour profile; plain pdfLaTeX output is not PDF/X, and CMYK is not always required. Test QR codes on a device and check the destination.
