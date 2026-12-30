#!/usr/bin/env python3
"""Chunking optimizer: analyze a real corpus and compare chunking strategies.

Standard library only. Reads .txt/.md files from a directory, runs several
chunking strategies over every document and scores each one on:

- size consistency (coefficient of variation of chunk length)
- boundary quality (share of chunks ending on a sentence or word boundary)
- semantic coherence (vocabulary overlap between neighbouring chunks; a cheap
  heuristic, not an embedding measure)
- input-limit fit (share of chunks over the embedding model's input limit,
  using a ~4 characters per token approximation)

The score is a heuristic for picking a starting point. The retrieval metrics
from retrieval_evaluator.py decide whether the chunking is good enough.

Usage:
  python3 chunking_optimizer.py DOCS_DIR [-o chunking.json] [--extensions .md .txt]
                                [--max-input-tokens 512] [--config strategies.json] [-v]

Config file (optional) overrides the grid, for example:
  {"fixed_sizes": [800, 1200], "overlaps": [80, 160],
   "sentence_max_sizes": [1000], "paragraph_max_sizes": [1500],
   "semantic_max_sizes": [1200, 1800]}
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

CHARS_PER_TOKEN = 4  # rough approximation for English-like text; verify with your tokenizer
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
WORD = re.compile(r"\w+", re.UNICODE)


def approx_tokens(text):
    return max(1, len(text) // CHARS_PER_TOKEN)


def load_corpus(directory, extensions):
    root = Path(directory)
    if not root.is_dir():
        raise FileNotFoundError(f"directory not found: {root}")
    docs = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in extensions:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if text.strip():
                docs.append({"path": str(path), "content": text, "size": len(text)})
    if not docs:
        raise ValueError(f"no non-empty documents with extensions {extensions} in {root}")
    return docs


# --- strategies ---------------------------------------------------------------

def _chunk(text, **extra):
    return dict(text=text, size=len(text), **extra)


def _pack(units, max_size, joiner):
    """Greedily pack units into chunks of at most max_size characters.
    A single unit longer than max_size becomes its own chunk."""
    chunks, current, size = [], [], 0
    for unit in units:
        add = len(unit) + (len(joiner) if current else 0)
        if current and size + add > max_size:
            chunks.append(joiner.join(current))
            current, size = [unit], len(unit)
        else:
            current.append(unit)
            size += add
    if current:
        chunks.append(joiner.join(current))
    return chunks


class FixedSize:
    def __init__(self, size, overlap):
        self.size, self.overlap = size, min(overlap, size - 1)
        self.name = f"fixed_char_{size}_o{overlap}"
        self.config = {"strategy": "fixed_char", "chunk_size": size, "overlap": overlap}

    def chunk(self, text):
        out, start, step = [], 0, self.size - self.overlap
        while start < len(text):
            out.append(_chunk(text[start:start + self.size], start=start))
            if start + self.size >= len(text):
                break
            start += step
        return out


class Sentence:
    def __init__(self, max_size):
        self.max_size = max_size
        self.name = f"sentence_{max_size}"
        self.config = {"strategy": "sentence", "max_size": max_size}

    def chunk(self, text):
        sentences = [s.strip() for s in SENTENCE_END.split(text) if s.strip()]
        return [_chunk(c) for c in _pack(sentences, self.max_size, " ")]


class Paragraph:
    def __init__(self, max_size, min_paragraph=50):
        self.max_size, self.min_paragraph = max_size, min_paragraph
        self.name = f"paragraph_{max_size}"
        self.config = {"strategy": "paragraph", "max_size": max_size, "min_paragraph": min_paragraph}

    def chunk(self, text):
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        merged, carry = [], ""
        for p in paras:  # short paragraphs (headings, one-liners) merge forward, never dropped
            p = f"{carry}\n{p}" if carry else p
            if len(p) < self.min_paragraph:
                carry = p
            else:
                merged.append(p)
                carry = ""
        if carry:
            merged.append(carry)
        return [_chunk(c) for c in _pack(merged, self.max_size, "\n\n")]


class HeadingAware:
    HEADING = re.compile(r"^(#{1,6})\s+(.+)$")

    def __init__(self, max_size):
        self.max_size = max_size
        self.name = f"heading_{max_size}"
        self.config = {"strategy": "heading_aware", "max_size": max_size,
                       "heading_prefix": "every chunk repeats its section heading"}

    def sections(self, text):
        """Split on Markdown headings and underlined (=== / ---) headings."""
        lines = text.split("\n")
        out, heading, body, i = [], "", [], 0

        def flush():
            content = "\n".join(body).strip()
            if content:
                out.append((heading, content))

        while i < len(lines):
            line = lines[i].strip()
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            m = self.HEADING.match(line)
            if m:
                flush()
                heading, body = m.group(2).strip(), []
            elif line and len(line) < 100 and len(nxt) >= 3 and set(nxt) <= set("=-"):
                flush()
                heading, body = line, []
                i += 1  # skip the underline
            else:
                body.append(lines[i])
            i += 1
        flush()
        return out

    def chunk(self, text):
        out = []
        for heading, body in self.sections(text):
            budget = self.max_size - (len(heading) + 2 if heading else 0)
            paras = [p.strip() for p in body.split("\n\n") if p.strip()]
            for piece in _pack(paras, max(budget, 200), "\n\n"):
                out.append(_chunk(f"{heading}\n\n{piece}" if heading else piece, heading=heading))
        return out


def build_strategies(cfg):
    s = []
    for size in cfg.get("fixed_sizes", [512, 1000, 1500]):
        for ov in cfg.get("overlaps", [50, 150]):
            s.append(FixedSize(size, ov))
    s += [Sentence(m) for m in cfg.get("sentence_max_sizes", [800, 1200])]
    s += [Paragraph(m) for m in cfg.get("paragraph_max_sizes", [1500, 2000])]
    s += [HeadingAware(m) for m in cfg.get("semantic_max_sizes", [1200, 1800])]
    return s


# --- analysis -----------------------------------------------------------------

def analyze(chunks, max_input_tokens):
    if not chunks:
        return None
    sizes = [c["size"] for c in chunks]
    mean = statistics.mean(sizes)
    std = statistics.pstdev(sizes) if len(sizes) > 1 else 0.0
    ends_sentence = sum(1 for c in chunks if re.search(r"[.!?:]\s*$", c["text"].strip()))
    ends_word = sum(1 for c in chunks if c["text"].strip() and (c["text"].strip()[-1].isalnum() or c["text"].strip()[-1] in ".!?:)\"'"))
    overlaps = []
    for a, b in zip(chunks, chunks[1:]):
        wa, wb = set(WORD.findall(a["text"].lower())), set(WORD.findall(b["text"].lower()))
        if wa and wb:
            overlaps.append(len(wa & wb) / len(wa | wb))
    over_limit = sum(1 for c in chunks if approx_tokens(c["text"]) > max_input_tokens) if max_input_tokens else 0
    return {
        "count": len(chunks),
        "chars": {"mean": round(mean, 1), "median": statistics.median(sizes), "std": round(std, 1),
                  "min": min(sizes), "max": max(sizes)},
        "approx_tokens_mean": round(mean / CHARS_PER_TOKEN, 1),
        "sentence_boundary_ratio": round(ends_sentence / len(chunks), 3),
        "word_boundary_ratio": round(ends_word / len(chunks), 3),
        "neighbour_overlap": round(statistics.mean(overlaps), 3) if overlaps else 1.0,
        "over_input_limit_ratio": round(over_limit / len(chunks), 3),
    }


def score(stats):
    if not stats:
        return 0.0
    cv = stats["chars"]["std"] / stats["chars"]["mean"] if stats["chars"]["mean"] else 1.0
    consistency = 1.0 - min(cv, 1.0)
    boundary = (stats["sentence_boundary_ratio"] + stats["word_boundary_ratio"]) / 2
    s = 0.3 * consistency + 0.4 * boundary + 0.3 * stats["neighbour_overlap"]
    return round(s * (1.0 - stats["over_input_limit_ratio"]), 4)  # chunks the model would truncate count against


def optimize(docs, cfg, max_input_tokens, verbose):
    results = {}
    strategies = build_strategies(cfg)
    for strat in strategies:
        all_chunks, per_doc = [], []
        for d in docs:
            chunks = strat.chunk(d["content"])
            all_chunks += chunks
            if verbose:
                per_doc.append({"path": d["path"], "chunks": len(chunks)})
        stats = analyze(all_chunks, max_input_tokens)
        results[strat.name] = {"config": strat.config, "analysis": stats, "score": score(stats)}
        if verbose:
            results[strat.name]["documents"] = per_doc
    best_name = max(results, key=lambda n: results[n]["score"])
    best = results[best_name]
    a = best["analysis"]
    reasoning = (f"'{best_name}': mean chunk {a['chars']['mean']:.0f} chars (~{a['approx_tokens_mean']:.0f} tokens), "
                 f"std {a['chars']['std']:.0f}, {a['sentence_boundary_ratio']:.0%} chunks end on a sentence, "
                 f"neighbour overlap {a['neighbour_overlap']:.3f}, {a['over_input_limit_ratio']:.0%} over the input limit.")
    strat = next(s for s in strategies if s.name == best_name)
    samples = [{"size": c["size"], "text": c["text"]} for c in strat.chunk(docs[0]["content"])[:3]]
    ranked = sorted(results.items(), key=lambda kv: kv[1]["score"], reverse=True)
    return {
        "corpus_info": {"document_count": len(docs), "total_chars": sum(d["size"] for d in docs),
                        "avg_document_chars": round(statistics.mean(d["size"] for d in docs), 1),
                        "max_input_tokens": max_input_tokens, "chars_per_token_assumed": CHARS_PER_TOKEN},
        "strategy_results": results,
        "recommendation": {"best_strategy": best_name, "config": best["config"], "score": best["score"],
                           "ranking": [[n, r["score"]] for n, r in ranked], "reasoning": reasoning,
                           "note": "Heuristic starting point. Confirm with retrieval_evaluator.py on labelled queries."},
        "sample_chunks": samples,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Compare chunking strategies on a real corpus.")
    p.add_argument("directory")
    p.add_argument("-o", "--output")
    p.add_argument("-c", "--config", help="JSON file overriding the strategy grid")
    p.add_argument("--extensions", nargs="+", default=[".txt", ".md", ".markdown"])
    p.add_argument("--max-input-tokens", type=int, default=512,
                   help="embedding model input limit in tokens (0 disables the check)")
    p.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args(argv)
    try:
        cfg = json.loads(Path(a.config).read_text()) if a.config else {}
        docs = load_corpus(a.directory, [e.lower() for e in a.extensions])
        out = optimize(docs, cfg, a.max_input_tokens, a.verbose)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if a.output:
        Path(a.output).write_text(json.dumps(out, indent=2, ensure_ascii=False))
    rec = out["recommendation"]
    print(f"Corpus: {out['corpus_info']['document_count']} documents, {out['corpus_info']['total_chars']:,} chars")
    print(f"Recommended: {rec['best_strategy']} (score {rec['score']:.3f})")
    print(rec["reasoning"])
    for name, sc in rec["ranking"][:5]:
        print(f"  {sc:.3f}  {name}")
    for i, c in enumerate(out["sample_chunks"][:2], 1):
        preview = c["text"][:200] + ("..." if len(c["text"]) > 200 else "")
        print(f"\nSample chunk {i} ({c['size']} chars):\n{preview}")
    if a.output:
        print(f"\nWritten: {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
