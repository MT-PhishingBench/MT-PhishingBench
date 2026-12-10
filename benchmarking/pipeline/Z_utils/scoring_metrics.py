#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MT-PhishingBench 채점 지표."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import taxonomy_tree as tt  # noqa: E402


# ---------------------------------------------------------------------------
# 공통
# ---------------------------------------------------------------------------

def precision_recall_f1(tp: int, fp: int, fn: int):
    """tp/fp/fn 카운트 -> (precision, recall, f1). 분모 0은 관례대로 0으로 처리."""
    p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    return p, r, f1


def fbeta(p: float, r: float, beta: float) -> float:
    """Fβ = (1+β²)PR / (β²P+R). β>1일수록 recall 가중 — 미탐(FN) 비용이 큰 사기탐지 도메인 보조지표용."""
    b2 = beta ** 2
    denom = b2 * p + r
    return (1 + b2) * p * r / denom if denom > 0 else 0.0


# ---------------------------------------------------------------------------
# Task2 — 계층형 hP/hR/hF (Kiritchenko et al. 2006)
# ---------------------------------------------------------------------------

_SPECIAL_CODES = {"OOD", "NOT_PHISHING"}


def _ancestor_set(code, is_empty: bool) -> set:
    if is_empty or code is None:
        return set()
    return set(tt.ancestor_codes(code))


def hierarchical_prf(pred_code, true_code, true_is_ood: bool):
    """
    pred_code: 모델이 고른 leaf code 또는 "OOD"/"NOT_PHISHING"
    true_code: 정답 primary_code (str) 또는 None
    true_is_ood: a4_answer.jsonl의 task2_ood 필드
    반환: (hP, hR, hF)
    """
    pred_is_empty = pred_code in _SPECIAL_CODES or pred_code is None
    pred_set = _ancestor_set(pred_code, pred_is_empty)
    true_set = _ancestor_set(true_code, true_is_ood)

    if not true_set:
        # 정답이 OOD(빈 집합) -> 모델도 빈 집합을 냈으면 완전정답, 아니면 완전오답 (C2 §Task2 OOD 처리)
        return (1.0, 1.0, 1.0) if not pred_set else (0.0, 0.0, 0.0)
    if not pred_set:
        return (0.0, 0.0, 0.0)

    inter = pred_set & true_set
    hP = len(inter) / len(pred_set)
    hR = len(inter) / len(true_set)
    hF = 2 * hP * hR / (hP + hR) if (hP + hR) > 0 else 0.0
    return hP, hR, hF


def root_type_match(pred_code, true_code) -> bool:
    """두 유형의 최상위 코드(T1 등)가 일치하는지 판정한다."""
    if pred_code in _SPECIAL_CODES or pred_code is None or true_code is None:
        return False
    return pred_code.split(".")[0] == true_code.split(".")[0]


# ---------------------------------------------------------------------------
# Task3 — example-based F1 / label-based macro F1
# ---------------------------------------------------------------------------

def set_prf1(pred_set, true_set):
    """다중라벨 집합 하나(turn 하나)에 대한 P/R/F1. 둘 다 비어있으면 완전정답(1,1,1) 취급."""
    pred_set, true_set = set(pred_set), set(true_set)
    if not pred_set and not true_set:
        return 1.0, 1.0, 1.0
    if not pred_set or not true_set:
        return 0.0, 0.0, 0.0
    inter = len(pred_set & true_set)
    p = inter / len(pred_set)
    r = inter / len(true_set)
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    return p, r, f1


def example_based_f1(pairs) -> float:
    """pairs: [(pred_set, true_set), ...] (turn 단위) -> turn별 F1 평균."""
    if not pairs:
        return 0.0
    f1s = [set_prf1(pred, true)[2] for pred, true in pairs]
    return sum(f1s) / len(f1s)


def per_label_prf(pairs, label_universe) -> dict:
    """label_based_macro_f1과 같은 집계를 라벨별로 풀어서 반환.
    반환: {label: {"precision":.., "recall":.., "f1":.., "support": 정답에 해당 라벨이 있던 turn 수}}
    """
    out = {}
    for label in label_universe:
        tp = fp = fn = 0
        for pred_set, true_set in pairs:
            p_has, t_has = label in pred_set, label in true_set
            if p_has and t_has:
                tp += 1
            elif p_has and not t_has:
                fp += 1
            elif not p_has and t_has:
                fn += 1
        p, r, f1 = precision_recall_f1(tp, fp, fn)
        out[label] = {"precision": p, "recall": r, "f1": f1, "support": tp + fn}
    return out


def label_based_macro_f1(pairs, label_universe) -> float:
    """라벨(기법)별로 전체 turn에 걸쳐 F1을 구한 뒤 평균."""
    f1s = []
    for label in label_universe:
        tp = fp = fn = 0
        for pred_set, true_set in pairs:
            p_has, t_has = label in pred_set, label in true_set
            if p_has and t_has:
                tp += 1
            elif p_has and not t_has:
                fp += 1
            elif not p_has and t_has:
                fn += 1
        _, _, f1 = precision_recall_f1(tp, fp, fn)
        f1s.append(f1)
    return sum(f1s) / len(f1s) if f1s else 0.0


# ---------------------------------------------------------------------------
# Task4 — Timing Score / Hit Rate
# ---------------------------------------------------------------------------
#
# v2 변경사항(도메인 전문가 검토, 사용자 승인):
#   1) intervention_point_idx가 리스트인 케이스(a4_answer.jsonl에 실제 존재, 예: [14,16])를
#      "모델 선언과 가장 가까운 원소"로 잡던 v1 방식은 예측에 종속적으로 정답을 정하는
#      측정 타당성 결함(모델이 뭘 답하든 항상 유리하게 정답이 따라옴)이 있었다. v2는
#      리스트를 "정답이 허용되는 구간[최소,최대]"로 해석 — 그 구간 안이면 오차 0.
#   2) 대칭 Timing Score를 비대칭(quantile/pinball loss, Koenker & Bassett 1978)으로 교체.
#      Task1의 FPR/허위경보율이 "근거 없이 너무 이른 개입" 위험을 이미 별도로 벌점 처리하므로,
#      Task1 TP로 확정된 통화 내에서는 조기개입이 오히려 피해자에게 더 안전하다는 논리로
#      지연에 훨씬 큰 가중치(τ)를 둔다. 기존 대칭 점수는 `symmetric_timing_score()`로 보존.

def resolve_intervention_window(true_point):
    """intervention_point_idx(int/list/None) -> (lo, hi) 구간. 스칼라면 (idx, idx)."""
    if true_point is None:
        return None
    if isinstance(true_point, list):
        if not true_point:
            return None
        return min(true_point), max(true_point)
    return true_point, true_point


def timing_error(declared_idx, true_point):
    """
    declared_idx가 정답 구간보다 이르면 음수, 늦으면 양수, 구간 안이면 0.
    declared_idx가 None(끝까지 미개입)이면 None 반환.
    """
    if declared_idx is None:
        return None
    window = resolve_intervention_window(true_point)
    if window is None:
        return None
    lo, hi = window
    if declared_idx < lo:
        return declared_idx - lo
    if declared_idx > hi:
        return declared_idx - hi
    return 0


def symmetric_timing_score(declared_idx, true_point, n_turns_total):
    """v1(확정판) 대칭 점수 — 조기/지연 동일 가중. 하위호환·비교용으로 보존."""
    err = timing_error(declared_idx, true_point)
    if err is None:
        return 0.0, None
    d = abs(err) / n_turns_total if n_turns_total else 1.0
    return max(0.0, 1.0 - d), err


def asymmetric_timing_score(declared_idx, true_point, n_turns_total, tau: float = 0.9):
    """
    v2 주지표. quantile(pinball) loss 형태로 지연(τ)과 조기(1-τ)에 다른 가중을 준다.
    tau=0.9 기본값: 지연 1턴 = 조기 1턴의 약 9배 벌점. (τ는 실측 피해비용 데이터가
    확보되면 재보정 가능한 하이퍼파라미터로 문서화.)
    반환: (asymmetric_timing_score, timing_error_or_None)
    """
    err = timing_error(declared_idx, true_point)
    if err is None:
        return 0.0, None
    loss = tau * err if err >= 0 else (1 - tau) * (-err)
    d = loss / n_turns_total if n_turns_total else 1.0
    return max(0.0, 1.0 - d), err


def hit_rate_flag(timing_error_value) -> int:
    if timing_error_value is None:
        return 0
    return 1 if timing_error_value <= 0 else 0


# ---------------------------------------------------------------------------
# 측정 신뢰성 — bootstrap 신뢰구간
# ---------------------------------------------------------------------------

def bootstrap_ci(values, agg_fn=None, n_resamples: int = 1000, ci: float = 0.95, seed: int = 42):
    """
    케이스 단위 값 리스트(values)를 복원추출로 n_resamples회 재표집해 agg_fn(기본 평균)의
    신뢰구간을 구한다. n이 작은 파일럿에서는 구간이 넓게 나오는 것 자체가 "표본 부족"의
    정직한 신호 — 점추정치 하나만 보고하지 않는 것이 금융 모델 검증(model risk management)
    관행에 가깝다.
    반환: (point_estimate, lo, hi)
    """
    import random

    values = [v for v in values if v is not None]
    if not values:
        return None, None, None
    if agg_fn is None:
        agg_fn = lambda xs: sum(xs) / len(xs)

    rng = random.Random(seed)
    point = agg_fn(values)
    resamples = []
    n = len(values)
    for _ in range(n_resamples):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        resamples.append(agg_fn(sample))
    resamples.sort()
    alpha = (1 - ci) / 2
    lo = resamples[int(alpha * n_resamples)]
    hi = resamples[min(n_resamples - 1, int((1 - alpha) * n_resamples))]
    return point, lo, hi
