#!/usr/bin/env python3
"""Local spaced-repetition flashcards: storage, scheduling and CSV import/export.

Python 3.9+ standard library only. Every command prints one JSON document on
stdout; failures print {"ok": false, "error": ...} and exit with code 1.

Card file location, first match wins:
  1. --file PATH                         (a tutoring workspace uses review/cards.json)
  2. $FLASHCARDS_FILE
  3. $XDG_DATA_HOME/flashcards/cards.json (default ~/.local/share/flashcards/cards.json)

Never edit the card file by hand: writes are atomic (temp file + rename) and a
file that does not parse is refused instead of being silently replaced.

Schedule: hard +1 day, good +3 days, easy +7 days; three consecutive "easy"
ratings retire a card; "retire" removes it from reviews at once.
"""

import argparse
import csv
import json
import os
import sys
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

RETIRED_SENTINEL = "9999-12-31T23:59:59+00:00"
INTERVAL_DAYS = {"hard": 1, "good": 3, "easy": 7}
RETIRE_AFTER_EASY = 3
STATUSES = ("learning", "retired")


class CardError(Exception):
    """A user-facing failure; printed as JSON and exit code 1."""


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------


def cards_path(explicit=None):
    if explicit:
        return Path(explicit).expanduser()
    env = os.environ.get("FLASHCARDS_FILE", "").strip()
    if env:
        return Path(env).expanduser()
    base = os.environ.get("XDG_DATA_HOME", "").strip() or str(Path.home() / ".local" / "share")
    return Path(base).expanduser() / "flashcards" / "cards.json"


def now_utc():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.isoformat()


def parse_iso(value):
    return datetime.fromisoformat(value)


def load(path):
    if not path.exists():
        return {"version": 1, "cards": []}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise CardError(f"Cannot read {path}: {exc}. The file was left untouched; "
                        "fix it or restore a copy before adding cards.") from None
    if not isinstance(data, dict) or not isinstance(data.get("cards"), list):
        raise CardError(f"{path} is not a flashcard file (expected an object with a 'cards' list).")
    return data


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass  # escape-ok: best-effort temp cleanup, the original error is re-raised
        raise


def out(obj):
    json.dump(obj, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


def new_card(question, answer, collection, source_id=None, when=None):
    when = when or now_utc()
    return {
        "id": str(uuid.uuid4()),
        "question": question,
        "answer": answer,
        "collection": collection,
        "status": "learning",
        "ease_streak": 0,
        "next_review_at": iso(when),
        "created_at": iso(when),
        "source_id": source_id,
        "last_user_answer": None,
        "last_rating": None,
        "reviews": 0,
    }


def norm(text):
    return " ".join(str(text).split()).casefold()


def clean_pair(question, answer):
    q, a = str(question or "").strip(), str(answer or "").strip()
    if not q or not a:
        raise CardError("Question and answer must both be non-empty.")
    return q, a


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_add(args, path):
    data = load(path)
    q, a = clean_pair(args.question, args.answer)
    for card in data["cards"]:
        if card["collection"] == args.collection and norm(card["question"]) == norm(q):
            out({"ok": True, "skipped": True, "reason": "duplicate_question", "card": card})
            return
    card = new_card(q, a, args.collection)
    data["cards"].append(card)
    save(path, data)
    out({"ok": True, "card": card})


def read_questions(raw):
    text = sys.stdin.read() if raw == "-" else raw
    try:
        items = json.loads(text)
    except ValueError as exc:
        raise CardError(f"--questions is not valid JSON: {exc}") from None
    if not isinstance(items, list) or not items:
        raise CardError("--questions must be a non-empty JSON array.")
    pairs = []
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict):
            raise CardError(f"Item {i} is not an object with 'question' and 'answer'.")
        try:
            pairs.append(clean_pair(item.get("question"), item.get("answer")))
        except CardError:
            raise CardError(f"Item {i} needs a non-empty 'question' and 'answer'.") from None
    return pairs


def cmd_add_quiz(args, path):
    data = load(path)
    pairs = read_questions(args.questions)
    existing = [c for c in data["cards"] if c.get("source_id") == args.source_id]
    if existing:
        out({"ok": True, "skipped": True, "reason": "duplicate_source_id",
             "existing_count": len(existing), "cards": existing})
        return
    when = now_utc()
    created = [new_card(q, a, args.collection, args.source_id, when) for q, a in pairs]
    data["cards"].extend(created)
    save(path, data)
    out({"ok": True, "created_count": len(created), "cards": created})


def due_cards(data, collection=None, when=None):
    when = when or now_utc()
    due = [c for c in data["cards"]
           if c["status"] != "retired"
           and parse_iso(c["next_review_at"]) <= when
           and (not collection or c["collection"] == collection)]
    due.sort(key=lambda c: c["next_review_at"])
    return due


def cmd_due(args, path):
    data = load(path)
    due = due_cards(data, args.collection)
    total = len(due)
    if args.limit:
        due = due[:args.limit]
    out({"ok": True, "count": len(due), "total_due": total, "cards": due})


def find_card(data, card_id):
    for card in data["cards"]:
        if card["id"] == card_id:
            return card
    raise CardError(f"Card not found: {card_id}")


def apply_rating(card, rating, when=None):
    when = when or now_utc()
    if rating == "retire":
        card["status"] = "retired"
        card["next_review_at"] = RETIRED_SENTINEL
        card["ease_streak"] = 0
    elif rating == "easy":
        card["ease_streak"] = card.get("ease_streak", 0) + 1
        card["next_review_at"] = iso(when + timedelta(days=INTERVAL_DAYS["easy"]))
        if card["ease_streak"] >= RETIRE_AFTER_EASY:
            card["status"] = "retired"
    else:
        card["ease_streak"] = 0
        card["next_review_at"] = iso(when + timedelta(days=INTERVAL_DAYS[rating]))
    card["last_rating"] = rating
    card["reviews"] = card.get("reviews", 0) + 1
    return card


def cmd_rate(args, path):
    data = load(path)
    card = find_card(data, args.id)
    if args.user_answer is not None:
        card["last_user_answer"] = args.user_answer
    apply_rating(card, args.rating)
    save(path, data)
    out({"ok": True, "card": card,
         "next_review": "never (retired)" if card["status"] == "retired" else card["next_review_at"]})


def cmd_list(args, path):
    data = load(path)
    cards = [c for c in data["cards"]
             if (not args.collection or c["collection"] == args.collection)
             and (not args.status or c["status"] == args.status)]
    out({"ok": True, "count": len(cards), "cards": cards})


def cmd_stats(args, path):
    data = load(path)
    cards = data["cards"]
    learning = [c for c in cards if c["status"] == "learning"]
    collections = {}
    for c in cards:
        collections[c["collection"]] = collections.get(c["collection"], 0) + 1
    upcoming = sorted(c["next_review_at"] for c in learning)
    out({
        "ok": True,
        "file": str(path),
        "total": len(cards),
        "learning": len(learning),
        "retired": len(cards) - len(learning),
        "due_now": len(due_cards(data)),
        "next_due_at": upcoming[0] if upcoming else None,
        "collections": collections,
    })


def cmd_export(args, path):
    data = load(path)
    target = Path(args.output).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        for card in data["cards"]:
            writer.writerow([card["question"], card["answer"], card["collection"]])
    out({"ok": True, "exported": len(data["cards"]), "path": str(target),
         "columns": ["question", "answer", "collection"], "header_row": False})


def cmd_import(args, path):
    source = Path(args.input).expanduser()
    if not source.exists():
        raise CardError(f"File not found: {source}")
    data = load(path)
    seen = {(c["collection"], norm(c["question"])) for c in data["cards"]}
    created = skipped = 0
    when = now_utc()
    with open(source, encoding="utf-8", newline="") as fh:
        for i, row in enumerate(csv.reader(fh)):
            if i == 0 and [x.strip().lower() for x in row[:2]] == ["question", "answer"]:
                continue  # header row
            if len(row) < 2 or not row[0].strip() or not row[1].strip():
                skipped += 1
                continue
            collection = row[2].strip() if len(row) > 2 and row[2].strip() else args.collection
            key = (collection, norm(row[0]))
            if key in seen:
                skipped += 1
                continue
            seen.add(key)
            data["cards"].append(new_card(row[0].strip(), row[1].strip(), collection, when=when))
            created += 1
    save(path, data)
    out({"ok": True, "imported": created, "skipped": skipped})


def cmd_delete(args, path):
    data = load(path)
    find_card(data, args.id)
    data["cards"] = [c for c in data["cards"] if c["id"] != args.id]
    save(path, data)
    out({"ok": True, "deleted": args.id})


def cmd_delete_collection(args, path):
    if not args.yes:
        raise CardError("Deleting a collection cannot be undone; confirm with the user, "
                        "export first if needed, then repeat with --yes.")
    data = load(path)
    before = len(data["cards"])
    data["cards"] = [c for c in data["cards"] if c["collection"] != args.collection]
    removed = before - len(data["cards"])
    save(path, data)
    out({"ok": True, "deleted_count": removed, "collection": args.collection})


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser():
    file_help = "Card file (default: $FLASHCARDS_FILE or the XDG data dir)."
    parser = argparse.ArgumentParser(description="Local spaced-repetition flashcards (JSON output).")
    parser.add_argument("--file", help=file_help)
    # Accept --file after the subcommand too; SUPPRESS keeps a value given before it.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--file", default=argparse.SUPPRESS, help=file_help)
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, **kw):
        return sub.add_parser(name, parents=[common], **kw)

    p = command("add", help="Create one card.")
    p.add_argument("--question", required=True)
    p.add_argument("--answer", required=True)
    p.add_argument("--collection", default="General")

    p = command("add-quiz", help="Add a batch of quiz cards from one source.")
    p.add_argument("--source-id", required=True,
                   help="Stable identifier of the source (URL, file name, video id); used to avoid duplicates.")
    p.add_argument("--questions", required=True,
                   help='JSON array of {"question","answer"}, or "-" to read it from stdin.')
    p.add_argument("--collection", default="Quiz")

    p = command("due", help="List cards due for review, oldest first.")
    p.add_argument("--collection")
    p.add_argument("--limit", type=int, default=0)

    p = command("rate", help="Record the result of one review.")
    p.add_argument("--id", required=True)
    p.add_argument("--rating", required=True, choices=["easy", "good", "hard", "retire"])
    p.add_argument("--user-answer")

    p = command("list", help="List cards.")
    p.add_argument("--collection")
    p.add_argument("--status", choices=STATUSES)

    command("stats", help="Counts, due cards and collections.")

    p = command("export", help="Write question,answer,collection CSV (no header).")
    p.add_argument("--output", required=True)

    p = command("import", help="Read question,answer[,collection] CSV.")
    p.add_argument("--input", "--csv", dest="input", required=True)
    p.add_argument("--collection", default="Imported")

    p = command("delete", help="Delete one card.")
    p.add_argument("--id", required=True)

    p = command("delete-collection", help="Delete every card in a collection.")
    p.add_argument("--collection", required=True)
    p.add_argument("--yes", action="store_true", help="Required: confirms the irreversible delete.")
    return parser


COMMANDS = {
    "add": cmd_add,
    "add-quiz": cmd_add_quiz,
    "due": cmd_due,
    "rate": cmd_rate,
    "list": cmd_list,
    "stats": cmd_stats,
    "export": cmd_export,
    "import": cmd_import,
    "delete": cmd_delete,
    "delete-collection": cmd_delete_collection,
}


def main(argv=None):
    args = build_parser().parse_args(argv)
    path = cards_path(args.file)
    try:
        COMMANDS[args.command](args, path)
    except CardError as exc:
        out({"ok": False, "error": str(exc)})
        sys.exit(1)
    except OSError as exc:  # unwritable directory, full disk: still one JSON document
        out({"ok": False, "error": f"Cannot write {path}: {exc}"})
        sys.exit(1)


if __name__ == "__main__":
    main()
