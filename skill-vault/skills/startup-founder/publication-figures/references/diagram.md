# Method and architecture diagrams inside a paper (TikZ)

**Answers:** what the method *is*: the pipeline, the architecture, where the contribution sits.

Draw paper schematics in TikZ: vector, typeset by the same engine as the paper, diffable, and a reviewer's "move the loss term" is a one-line edit. Keep the division clean: **TikZ for schematics, matplotlib for data.** A bar chart in pgfplots is a second plotting stack for no gain. For a standalone HTML/SVG diagram outside a LaTeX paper, use the editorial-diagrams method instead; for diagrams embedded in Markdown, docs-text-diagrams.

Whatever draws it, the diagram is genuinely vector (a PDF, not a PNG of a canvas) and built at the width it will print at. A drawing tool is fine for heavily illustrative figures; TikZ fits boxes, arrows and symbols, which is most method figures.

## Build from the shared scaffold

`assets/tikz-preamble.tex` defines block, data, arrow and stage styles and the same colorblind-safe colors the plots use. Copy it as the head of the figure's `.tex`:

```bash
mkdir -p figs && cp <skill>/assets/tikz-preamble.tex figs/method.tex
```

`figs/method.tex` compiles where it sits (`pdflatex -no-shell-escape figs/method.tex` from inside `figs/`) and produces `figs/method.pdf` next to it.

## Position relatively, always

Use the `positioning` library (`right=of encoder`, `below=4mm of loss`), never absolute coordinates. A diagram built from relative positions reflows when a box gets a longer name; one built from absolute coordinates has to be rebuilt.

## One accent, one direction

- **The contribution is the only accented element** (`ours`); everything else is `block` or `muted`.
- **One flow direction**, left to right or top to bottom. Arrows that double back look different on purpose (`backflow`: gradients, stop-gradient, teacher signals).
- **Shape carries type**: rectangles are computations, trapezoids (`data`) are tensors and datasets, dashed boxes (`stage`) group phases.

## Sizing and the `scale` trap

`\begin{tikzpicture}[scale=0.8]` scales coordinates but not node text, so boxes close in on labels until they collide. `transform shape` scales text too, and then the text is smaller than the caption. Build at the printed width; if too wide, shorten labels, stack the layout or drop a stage. Check the compiled PDF's width before including it.

## Label the edges

Shapes, losses and dimensionalities on the arrows (`edgelbl`) are the cheapest readability win: `$B\times T\times d$` on an edge replaces a sentence in the method section.

## Traps

| Trap | Fix |
|---|---|
| `scale=0.7` to make it fit | Rebuild at the target width; shorten labels |
| Absolute `\node at (3.4, -1.2)` | `positioning`: `right=of prev` |
| A title node inside the picture | The caption is the title |
| Every box a different color | One accent for the contribution |
| `\tikzexternalize`, `minted` | Need shell escape; assume `-no-shell-escape` builds |
| Arrows crossing for no reason | Reorder nodes; a crossing should mean something |
| Diagram fonts smaller than the caption | `\footnotesize` nodes, `\scriptsize` edge labels, nothing below |

## Template

`figs/method.tex`: the scaffold followed by the picture.

```latex
% ... contents of tikz-preamble.tex above this line ...

\begin{document}
\begin{tikzpicture}[fig]

  \node[data]  (x)                {Batch\\$B\times T$};
  \node[block, right=of x]   (enc)  {Encoder\\$L$ layers};
  \node[ours,  right=of enc] (mod)  {Adaptive\\router};
  \node[block, right=of mod] (dec)  {Decoder};
  \node[data,  right=of dec] (yhat) {Logits\\$B\times T\times V$};

  \draw[flow] (x)   -- node[edgelbl, above] {$B\times T$} (enc);
  \draw[flow] (enc) -- node[edgelbl, above] {$B\times T\times d$} (mod);
  \draw[flow] (mod) -- (dec);
  \draw[flow] (dec) -- (yhat);

  \node[muted, below=6mm of dec] (loss) {Cross-entropy};
  \draw[flow]     (yhat.south) |- (loss.east);
  \draw[backflow] (loss.west)  -| node[edgelbl, pos=0.25, below] {$\nabla$} (mod.south);

  \begin{scope}[on background layer]
    \node[stage, fit=(enc)(mod)(dec)] (trunk) {};
  \end{scope}
  \node[stagelbl, above=1mm of trunk] {trained end-to-end};

\end{tikzpicture}
\end{document}
```

Include it like every other figure:

```latex
\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figs/method.pdf}
  \caption{\textbf{The router replaces the fixed gate in the decoder trunk.}
  Gradients reach it through the standard cross-entropy path.}
  \label{fig:method}
\end{figure}
```

To put the picture inline instead, move `\usepackage{tikz}`, the `\usetikzlibrary{...}` line and the `\definecolor` and `\tikzset` blocks into the paper's preamble, then `\input` the `tikzpicture` body. Do not carry `\familydefault` across: the sans face rides in the `fig`, `edgelbl` and `stagelbl` styles.

## Checklist

- [ ] Every node placed with `positioning`, no absolute coordinates.
- [ ] Exactly one accented element, and it is the contribution.
- [ ] One flow direction; non-forward edges styled as such.
- [ ] Edges labelled with shapes or quantities where it helps.
- [ ] No `scale=`; the compiled PDF is already the target width.
- [ ] No title node; it compiles, and you have looked at the PDF.
