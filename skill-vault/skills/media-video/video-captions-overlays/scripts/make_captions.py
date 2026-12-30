#!/usr/bin/env python3
"""Turn a word-timed transcript into grouped SRT and word-highlight ASS captions.

Input: JSON list of {"text": str, "start": float, "end": float} (key "word" also
accepted), or an object with a "words" list. Output: an SRT (interchange and
accessibility) and an ASS (burn-in with the active word highlighted).

Grouping follows speech: a new group starts at a pause, a sentence end, a comma
followed by a pause, or when the word or duration cap is reached. Groups never
exceed two lines. Standard library only.
"""
import argparse
import json
import re
import sys

FILLERS = {"um", "umm", "uh", "uhh", "erm", "er", "hmm", "mm"}
SENTENCE_END = (".", "?", "!", "…")


def load_words(path, drop_fillers):
    data = json.load(open(path, encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("words", [])
    words = []
    for item in data:
        text = str(item.get("text", item.get("word", ""))).strip()
        if not text or item.get("type") == "spacing":
            continue
        start, end = float(item["start"]), float(item["end"])
        if end < start:
            raise SystemExit(f"word '{text}' ends before it starts ({start} > {end})")
        if drop_fillers and re.sub(r"\W", "", text.lower()) in FILLERS:
            continue
        words.append({"text": text, "start": start, "end": end})
    if not words:
        raise SystemExit("no words found in transcript")
    words.sort(key=lambda w: w["start"])
    return words


def wrap(words, max_chars):
    """Wrap word texts into lines of at most max_chars; two lines are balanced (no dangling word)."""
    lines, cur = [], []
    for w in words:
        trial = " ".join([x["text"] for x in cur] + [w["text"]])
        if cur and len(trial) > max_chars:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    if len(lines) == 2:
        best, best_len = None, None
        for i in range(1, len(words)):
            a = len(" ".join(x["text"] for x in words[:i]))
            b = len(" ".join(x["text"] for x in words[i:]))
            if max(a, b) <= max_chars and (best is None or max(a, b) < best_len):
                best, best_len = i, max(a, b)
        if best:
            lines = [words[:best], words[best:]]
    return lines


def split_group(group, max_chars, max_lines=2):
    """Split a group recursively until it fits in max_lines."""
    if len(wrap(group, max_chars)) <= max_lines or len(group) < 2:
        return [group]
    mid = len(group) // 2
    return split_group(group[:mid], max_chars, max_lines) + split_group(group[mid:], max_chars, max_lines)


def group_words(words, max_words, max_seconds, pause, max_chars):
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = (nxt["start"] - w["end"]) if nxt else 99
        span = w["end"] - cur[0]["start"]
        ends_sentence = w["text"].endswith(SENTENCE_END)
        strong_comma = w["text"].endswith(",") and gap >= 0.25
        if (nxt is None or gap >= pause or ends_sentence or strong_comma
                or len(cur) >= max_words or span >= max_seconds):
            groups.append(cur)
            cur = []
    out = []
    for g in groups:
        out.extend(split_group(g, max_chars))
    return out


def time_windows(groups, lead, linger, min_dur):
    """Give each group an on-screen window that envelops its words, never overlapping."""
    wins = []
    for i, g in enumerate(groups):
        first, last = g[0]["start"], g[-1]["end"]
        prev_out = wins[-1][1] if wins else 0.0
        t_in = max(prev_out, first - lead)
        nxt_first = groups[i + 1][0]["start"] if i + 1 < len(groups) else None
        t_out = last + linger
        if nxt_first is not None:
            t_out = min(t_out, nxt_first - 0.04)
        t_out = max(t_out, last)
        if t_out - t_in < min_dur:
            cap = (nxt_first - 0.04) if nxt_first is not None else t_in + min_dur
            t_out = max(t_out, min(t_in + min_dur, cap))
        wins.append((round(t_in, 3), round(max(t_out, t_in + 0.05), 3)))
    return wins


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ass_time(t):
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def ass_escape(text):
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def hex_to_ass(color, alpha="00"):
    c = color.lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", c):
        raise SystemExit(f"invalid color '{color}', expected #RRGGBB")
    r, g, b = c[0:2], c[2:4], c[4:6]
    return ("&H" + alpha + b + g + r).upper()


def build_srt(groups, wins, max_chars):
    out = []
    for n, (g, (a, b)) in enumerate(zip(groups, wins), 1):
        lines = [" ".join(w["text"] for w in ln) for ln in wrap(g, max_chars)]
        out.append(f"{n}\n{srt_time(a)} --> {srt_time(b)}\n" + "\n".join(lines) + "\n")
    return "\n".join(out)


def build_ass(groups, wins, args):
    w, h = args.width, args.height
    size = args.font_size or round(0.045 * h)
    margin_v = round(h * (0.22 if h > w else 0.09))
    margin_lr = round(w * 0.08)
    base = hex_to_ass(args.base_color)
    accent = hex_to_ass(args.accent)
    plate = hex_to_ass("#000000", alpha="99")
    head = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {w}\nPlayResY: {h}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Narration,{args.font},{size},{base},{base},{plate},{plate},-1,0,0,0,100,100,0,0,3,"
        f"{max(6, round(size * 0.14))},0,2,{margin_lr},{margin_lr},{margin_v},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events = []
    for g, (t_in, t_out) in zip(groups, wins):
        lines = wrap(g, args.max_chars)
        # window boundaries: group in, each word start, group out
        starts = [x["start"] for x in g]
        bounds = [t_in] + starts[1:] + [t_out]
        for idx in range(len(g)):
            a, b = bounds[idx], bounds[idx + 1]
            if idx == 0:
                a = t_in
            if b <= a:
                continue
            parts, k = [], 0
            for ln in lines:
                seg = []
                for word in ln:
                    t = ass_escape(word["text"])
                    if k == idx and not args.no_highlight:
                        seg.append("{\\c%s}%s{\\c%s}" % (accent, t, base))
                    else:
                        seg.append(t)
                    k += 1
                parts.append(" ".join(seg))
            text = "\\N".join(parts)
            events.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Narration,,0,0,0,,{text}")
    return head + "\n".join(events) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--words", required=True, help="word-timed transcript JSON")
    ap.add_argument("--srt", help="output SRT path")
    ap.add_argument("--ass", help="output ASS path")
    ap.add_argument("--width", type=int, default=1080, help="final render width (ASS PlayResX)")
    ap.add_argument("--height", type=int, default=1920, help="final render height (ASS PlayResY)")
    ap.add_argument("--max-words", type=int, default=6)
    ap.add_argument("--max-seconds", type=float, default=2.5)
    ap.add_argument("--pause", type=float, default=0.5, help="gap in seconds that starts a new group")
    ap.add_argument("--max-chars", type=int, help="characters per line (default 24 vertical, 38 landscape)")
    ap.add_argument("--min-dur", type=float, default=0.5, help="minimum on-screen time per group")
    ap.add_argument("--drop-fillers", action="store_true", help="drop um/uh style fillers")
    ap.add_argument("--font", default="DejaVu Sans")
    ap.add_argument("--font-size", type=int, help="ASS font size in final pixels (default 4.5%% of height)")
    ap.add_argument("--base-color", default="#FFFFFF")
    ap.add_argument("--accent", default="#FFE276", help="active-word color")
    ap.add_argument("--no-highlight", action="store_true", help="plain captions, no active-word color")
    args = ap.parse_args()
    if not args.srt and not args.ass:
        ap.error("give --srt and/or --ass")
    if args.max_chars is None:
        args.max_chars = 24 if args.height > args.width else 38

    words = load_words(args.words, args.drop_fillers)
    groups = group_words(words, args.max_words, args.max_seconds, args.pause, args.max_chars)
    wins = time_windows(groups, lead=0.08, linger=0.6, min_dur=args.min_dur)
    if args.srt:
        open(args.srt, "w", encoding="utf-8").write(build_srt(groups, wins, args.max_chars))
    if args.ass:
        open(args.ass, "w", encoding="utf-8").write(build_ass(groups, wins, args))
    print(json.dumps({"words": len(words), "groups": len(groups), "srt": args.srt, "ass": args.ass,
                      "play_res": f"{args.width}x{args.height}"}))


if __name__ == "__main__":
    sys.exit(main())
