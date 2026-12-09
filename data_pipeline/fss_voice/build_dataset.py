#!/usr/bin/env python3
"""
FSS '바로 이 목소리' 대화를 단일 JSON 데이터셋으로 통합한다.

소스 우선순위(중복 방지):
  - 본문 텍스트가 있는 게시물 → data/dialogues/<nttId>__<k>.txt (원문 화자라벨) 사용
  - 본문 없는 영상전용 게시물 → data/stt_dialogues/<nttId>__<k>.txt (STT+화자라벨) 사용

각 대화에 메타데이터(원본 게시물 링크 포함)를 붙여 data/fss_dialogues.json 으로 저장.
"""
from __future__ import annotations
import json, re
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
VIEW_URL = "https://www.fss.or.kr/fss/bbs/B0000203/view.do?nttId={ntt}&menuNo=200686"
SPK_RE = re.compile(r"^(사기범|피해자)\s*[:：]\s*(.*)$")


def parse_turns(path: Path) -> list[dict]:
    turns = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = SPK_RE.match(line)
        if not m or not m.group(2).strip():
            raise ValueError(f"{path}:{i}: invalid speaker or empty utterance")
        turns.append({"speaker": m.group(1), "text": m.group(2).strip()})
    if not turns:
        raise ValueError(f"{path}: no utterances")
    return turns


def read_posts(path: Path) -> dict:
    posts = json.loads(path.read_text(encoding="utf-8"))
    by_id = {post["nttId"]: post for post in posts}
    if not posts or len(by_id) != len(posts) or any(not str(k).isdigit() for k in by_id):
        raise ValueError(f"{path}: expected unique numeric post IDs")
    return by_id


def main():
    manifest = read_posts(DATA / "manifest.json")
    index = read_posts(DATA / "dialogues" / "index.json")
    if manifest.keys() != index.keys():
        raise ValueError("Post IDs in manifest.json and dialogues/index.json differ")

    # Video-only index entries have no call count. Protect existing trailing
    # segments as well as gaps in the numbered files during a rebuild.
    output = DATA / "fss_dialogues.json"
    previous_stt = {}
    if output.exists():
        previous = json.loads(output.read_text(encoding="utf-8"))
        for c in previous.get("conversations", []):
            if c["source"] == "fss_stt":
                previous_stt.setdefault(c["nttId"], set()).add(c["conversation_id"])

    convos, needs_manual = [], []
    for ntt, rec in index.items():
        meta = manifest[ntt]
        base = {
            "nttId": ntt,
            "title": meta.get("title", "").strip().rstrip("| ").strip(),
            "date": meta.get("date", ""),
            "source_url": VIEW_URL.format(ntt=ntt),
        }
        if rec["source"] == "body_text":
            source = "fss_body_text"
            names = rec["files"]
            if not names or len(names) != rec["n_dialogues"]:
                raise ValueError(f"{ntt}: incomplete list of body-text dialogues")
            directory = DATA / "dialogues"
            files = [directory / name for name in names]
        elif rec["source"] in ("video_only", "video_only(STT 필요)"):
            source = "fss_stt"
            directory = DATA / "stt_dialogues"
            skip = directory / f"{ntt}__SKIP.txt"
            files = [p for p in directory.glob(f"{ntt}__*.txt") if p != skip]
            if skip.is_file():
                if files:
                    raise ValueError(f"{ntt}: both STT transcripts and a SKIP marker")
                needs_manual.append({**base,
                    "reason": "STT 환청/노이즈 — 사람이 영상 청취 후 수기 전사 필요",
                    "video_path": f"data/videos/{ntt}.mp4"})
                continue
            if not files:
                raise ValueError(f"{ntt}: missing STT transcripts or explicit SKIP marker")
            if previous_stt.get(ntt, set()) - {p.stem for p in files}:
                raise ValueError(f"{ntt}: missing previously released STT segment(s)")
        else:
            raise ValueError(f"{ntt}: unknown source {rec['source']!r}")

        expected = [directory / f"{ntt}__{k}.txt" for k in range(1, len(files) + 1)]
        if set(files) != set(expected):
            raise ValueError(f"{ntt}: expected consecutively numbered files starting at 1")
        for path in expected:
            turns = parse_turns(path)
            convos.append({"conversation_id": path.stem, "source": source,
                           **base, "n_turns": len(turns), "turns": turns})

    if not convos:
        raise ValueError("No dialogues found. Existing files will not be replaced.")

    out = {
        "dataset": "MT-PhishingBench-FSS",
        "description": "금융감독원 '바로 이 목소리' 실 보이스피싱 통화 대화. "
                       "본문 원문(화자라벨) 우선, 없으면 STT 전사.",
        "n_conversations": len(convos),
        "by_source": {
            "fss_body_text": sum(c["source"] == "fss_body_text" for c in convos),
            "fss_stt": sum(c["source"] == "fss_stt" for c in convos),
        },
        "n_needs_manual": len(needs_manual),
        "n_pending_transcription": 0,
        "conversations": convos,
        "needs_manual": needs_manual,      # 환청 → 사람이 청취 후 수기 전사할 목록
    }
    output.write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    # 사람이 보기 쉬운 별도 목록(환청/수기전사 필요)
    (DATA / "needs_manual.json").write_text(
        json.dumps(needs_manual, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"통합 대화 {len(convos)}건 "
          f"(본문 {out['by_source']['fss_body_text']} / STT {out['by_source']['fss_stt']})")
    print(f"환청→수기전사 필요(확정) {len(needs_manual)}건: {[r['nttId'] for r in needs_manual]}")
    print(f"저장 → {DATA/'fss_dialogues.json'} , {DATA/'needs_manual.json'}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"Cannot build FSS dialogues: {exc}") from exc
