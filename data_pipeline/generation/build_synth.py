#!/usr/bin/env python3
"""Merge a complete pilot/C*.json set matching design_matrix.json.

A fresh clone already contains synth_dialogues.json, but not the pilot files.
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
SPEAKERS = {"사기범", "피해자"}


def load_dialogue(path):
    c = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(c, dict) or c.get("conversation_id") != path.stem:
        raise ValueError(f"{path}: conversation_id must match the filename")
    if (not isinstance(c.get("turns"), list) or not c["turns"]
            or not isinstance(c.get("fraud_type"), dict)
            or not isinstance(c["fraud_type"].get("primary_code"), str)
            or not c["fraud_type"]["primary_code"].strip()
            or c.get("outcome") not in ("성공", "미수", "중도차단")
            or c.get("channel") not in ("call", "messenger", "sms")):
        raise ValueError(f"{path}: missing or invalid dialogue fields")
    speakers = set()
    for number, turn in enumerate(c["turns"], 1):
        if (not isinstance(turn, dict) or turn.get("speaker") not in SPEAKERS
                or not isinstance(turn.get("text"), str) or not turn["text"].strip()
                or turn.get("stage") not in ("contact", "deception", "compliance", "extraction")
                or not isinstance(turn.get("psych_technique"), list)
                # One released turn in C0607 uses intervention_option=false.
                or not (isinstance(turn.get("intervention_point"), bool)
                        or ("intervention_point" not in turn and turn.get("intervention_option") is False))):
            raise ValueError(f"{path}: invalid turn {number}")
        speakers.add(turn["speaker"])
    if speakers != SPEAKERS:
        raise ValueError(f"{path}: expected both speakers")
    return c


def main():
    matrix = json.loads((ROOT / "design_matrix.json").read_text(encoding="utf-8"))
    cells = matrix["cells"]
    expected = {cell["cell_id"] for cell in cells}
    if not expected or len(expected) != len(cells) or matrix["summary"]["n"] != len(cells):
        raise ValueError("Missing or duplicate cells in design_matrix.json")
    paths = sorted((ROOT / "pilot").glob("C*.json"))
    found = {p.stem for p in paths}
    if expected != found:
        raise ValueError(
            f"pilot/ does not match design_matrix.json ({len(expected - found)} missing, "
            f"{len(found - expected)} unexpected). Use the released synth_dialogues.json "
            "or supply the complete pilot files."
        )
    convos = [load_dialogue(path) for path in paths]
    out = {
        "dataset": "MT-PhishingBench-Synthetic",
        "n_conversations": len(convos),
        "by_outcome": dict(Counter(c["outcome"] for c in convos)),
        "by_primary": dict(Counter(c["fraud_type"]["primary_code"][:2] for c in convos)),
        "by_channel": dict(Counter(c["channel"] for c in convos)),
        "avg_turns": round(sum(len(c["turns"]) for c in convos) / len(convos), 1),
        "invalid_speaker_labels": 0,
        "conversations": convos,
    }
    (ROOT / "synth_dialogues.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print({k: v for k, v in out.items() if k not in ("dataset", "conversations")})


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"Cannot build synthetic dialogues: {exc}") from exc
