"""Add a job to the board from a Claude session.

  python tools/job.py add --mode make "Build a 12-piece diner prop pack in the pizzeria palette"

Modes: plan (research and writing), make (Blender models and clips), build (changes Studio).
"""
import argparse
import json
import uuid
from pathlib import Path

INBOX = Path(__file__).resolve().parent.parent / "data" / "inbox"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["add"])
    ap.add_argument("--mode", choices=["plan", "make", "build"], default="plan")
    ap.add_argument("text")
    args = ap.parse_args()
    INBOX.mkdir(parents=True, exist_ok=True)
    name = uuid.uuid4().hex
    part = INBOX / f"{name}.part"
    part.write_text(json.dumps({"text": args.text, "mode": args.mode}), encoding="utf-8")
    part.rename(INBOX / f"{name}.json")
    print("Added to the board. It may wait for the owner to say yes.")
