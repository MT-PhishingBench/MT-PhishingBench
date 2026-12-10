#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
knowledge_base/의 세 온톨로지(JSON)를 읽어 D_prompt(프롬프트/스키마 렌더)와
G_eval(계층형 hF 채점, ancestor_codes 필요)이 공유하는 형태로 노출하는 유틸리티.

절대 하드코딩하지 않는다 — knowledge_base JSON이 갱신되면 이 모듈을 통해
프롬프트·스키마·채점 코드에 자동 반영되어야 한다.
"""

import json
from pathlib import Path

_KB_DIR = Path(__file__).resolve().parents[3] / "knowledge_base"

# Task 2 유형 분류의 대상 축.
# T6(수법)/T8(수법)/T9(자금세탁 오버레이)는 이번 벤치마크 범위 밖.
PRIMARY_AXIS_CODES = {"T1", "T2", "T3", "T4", "T5", "T7"}


def _load_json(name: str) -> dict:
    path = _KB_DIR / name
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_taxonomy() -> dict:
    return _load_json("taxonomy_t1_t9.json")


def load_stages() -> dict:
    return _load_json("crime_script_stages.json")


def load_techniques() -> dict:
    return _load_json("persuasion_techniques.json")


def _walk_leaves(node: dict, path_names: list):
    """node 이하를 재귀 순회하며 (leaf-code, path_names, leaf-name) 를 yield."""
    children = node.get("children")
    current_path = path_names + [node["name"]]
    if not children:
        yield node["code"], current_path, node["name"]
        return
    for child in children:
        yield from _walk_leaves(child, current_path)


def flatten_primary_leaves() -> list:
    """
    Task2 채점 대상(primary 축: T1,T2,T3,T4,T5,T7)의 leaf 노드를 전부 평탄화.
    반환: [{"code": "T1.1.1", "path": ["기관사칭형 금융사기","수사기관 사칭","검찰 사칭"], "name": "검찰 사칭"}, ...]
    """
    taxonomy = load_taxonomy()
    leaves = []
    for root in taxonomy["taxonomy"]:
        if root["code"] not in PRIMARY_AXIS_CODES:
            continue
        for code, path_names, name in _walk_leaves(root, []):
            leaves.append({"code": code, "path": path_names, "name": name})
    return leaves


def ancestor_codes(code: str) -> list:
    """
    "T1.2.2" -> ["T1", "T1.2", "T1.2.2"]
    G_eval의 계층형 hP/hR/hF(조상집합 교집합) 계산에 재사용하기 위한 함수.
    """
    parts = code.split(".")
    return [".".join(parts[: i + 1]) for i in range(len(parts))]


def stage_list() -> list:
    """[{"code": "contact", "name": "접촉", "order": 1, "desc": "..."}, ...] — order 순 정렬."""
    stages = load_stages()["stages"]
    return sorted(stages, key=lambda s: s["order"])


def stage_codes() -> list:
    return [s["code"] for s in stage_list()]


def technique_list() -> list:
    """
    [{"code": "authority", "name": "권위", "desc": "..."}, ...]
    주의: 데이터셋(a4_answer.jsonl 등)의 psych_technique 필드는 이 중 "name"(한글) 값을 그대로 쓴다.
    "code"(authority 등)는 원 스킴 문서에서만 쓰이며 라벨로 저장되지 않으므로, 프롬프트/스키마의
    enum은 반드시 "name"을 사용해야 정답과 문자열 그대로 비교 가능하다.
    """
    return load_techniques()["techniques"]


def technique_names() -> list:
    return [t["name"] for t in technique_list()]


def render_fraud_type_table() -> str:
    """Task2 시스템 프롬프트에 삽입할 마크다운 표 (code | 상위경로 | leaf명)."""
    lines = ["| 코드 | 분류 경로 |", "|---|---|"]
    for leaf in flatten_primary_leaves():
        lines.append(f"| {leaf['code']} | {' > '.join(leaf['path'])} |")
    return "\n".join(lines)


def render_stage_table() -> str:
    lines = ["| 코드 | 이름 | 설명 |", "|---|---|---|"]
    for s in stage_list():
        lines.append(f"| {s['code']} | {s['name']} | {s['desc']} |")
    return "\n".join(lines)


def render_technique_table() -> str:
    lines = ["| 이름 | 설명 |", "|---|---|"]
    for t in technique_list():
        lines.append(f"| {t['name']} | {t['desc']} |")
    return "\n".join(lines)


if __name__ == "__main__":
    leaves = flatten_primary_leaves()
    print(f"primary 축 leaf 총 {len(leaves)}개")
    print(f"stage {len(stage_codes())}개: {stage_codes()}")
    print(f"technique {len(technique_names())}개: {technique_names()}")
    print()
    print(render_fraud_type_table()[:500], "...")
