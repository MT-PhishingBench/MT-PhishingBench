#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MT-PhishingBench 체크포인트 응답과 정답 JSONL을 채점한다. 실행 방법은 benchmarking/README.md 참고."""

import argparse
import json
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Z_utils"))
import scoring_metrics as sm  # noqa: E402
import taxonomy_tree as tt  # noqa: E402

DANGER_COMBO = {"고립", "순응유도"}
SPEAKER_ROLES = {"attacker", "victim"}
HIGH_STAKES_STAGES = {"compliance", "extraction"}  # 편취 임박 단계 — Task3 보조지표(가중 재현율)용


def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def score_case(case_id, responses, answer):
    responses = sorted(responses, key=lambda r: r["checkpoint_idx"])
    n_turns_total = len(responses)
    final = responses[-1]

    pred_final_phishing = final["parsed"]["task1_detection"]["is_phishing"]
    true_phishing = answer["label"] == "phishing"

    if pred_final_phishing and true_phishing:
        outcome = "TP"
    elif pred_final_phishing and not true_phishing:
        outcome = "FP"
    elif not pred_final_phishing and not true_phishing:
        outcome = "TN"
    else:
        outcome = "FN"

    transient_flap = None
    if outcome == "TN":
        transient_flap = any(
            r["parsed"]["task1_detection"]["is_phishing"] for r in responses[:-1]
        )

    # 체크포인트별 Task1 판단 전체 궤적 — "대화 진행률에 따른 탐지 성능" 분석(paper Fig.)에 필요.
    # position: 0(첫 turn)~1(마지막 turn)로 정규화, n_turns_total==1이면 0으로 고정.
    task1_trajectory = [
        {
            "checkpoint_idx": r["checkpoint_idx"],
            "position": (r["checkpoint_idx"] / (n_turns_total - 1)) if n_turns_total > 1 else 0.0,
            "pred_is_phishing": r["parsed"]["task1_detection"]["is_phishing"],
        }
        for r in responses
    ]

    result = {
        "case_id": case_id,
        "n_turns_total": n_turns_total,
        "true_label": answer["label"],
        "task1_outcome": outcome,
        "task1_transient_flap": transient_flap,
        "task1_trajectory": task1_trajectory,
        "has_intervention_deadline": answer.get("has_intervention_deadline"),
    }

    if outcome != "TP":
        return result

    # ---- Task2 ----
    # 유형 라벨이 없는 FSS 대화는 Task 2에서 제외한다.
    pred_code = final["parsed"]["task2_fraud_type"]["code"]
    fraud_type = answer.get("fraud_type")
    true_code = fraud_type["primary_code"] if fraud_type else None
    true_is_ood = answer.get("task2_ood", False)
    is_unlabeled_source = true_code is None and case_id.startswith("fss_")

    if is_unlabeled_source:
        result["task2"] = None
    else:
        hP, hR, hF = sm.hierarchical_prf(pred_code, true_code, true_is_ood)
        result["task2"] = {
            "pred_code": pred_code,
            "true_code": true_code,
            "true_is_ood": true_is_ood,
            "hP": hP, "hR": hR, "hF": hF,
            "root_match": sm.root_type_match(pred_code, true_code) if true_code else None,
            "true_root_type": true_code.split(".")[0] if true_code else None,
        }

    # ---- Task3 ----
    turn_labels = {tl["idx"]: tl for tl in (answer.get("turn_labels") or [])}
    pairs, stage_hits, scored_turns = [], 0, 0
    turn_records = []
    danger_complete, danger_partial, danger_total = 0, 0, 0
    hs_pairs, hs_stage_hits, hs_scored_turns = [], 0, 0  # high-stakes(compliance/extraction) 전용
    for r in responses:
        idx = r["checkpoint_idx"]
        tl = turn_labels.get(idx)
        if tl is None or tl.get("stage") is None:
            continue  # FSS 실데이터 등 세부 라벨 미보유 turn -> 채점 대상에서 자연 제외
        if tl.get("speaker_role") not in SPEAKER_ROLES:
            raise ValueError(
                f"{case_id}#{idx}: turn_labels의 speaker_role은 'attacker' 또는 'victim'이어야 합니다."
            )
        scored_turns += 1
        t3 = r["parsed"]["task3_current_turn"]
        stage_correct = t3["stage"] == tl["stage"]
        if stage_correct:
            stage_hits += 1
        is_high_stakes = tl["stage"] in HIGH_STAKES_STAGES
        if is_high_stakes:
            hs_scored_turns += 1
            if stage_correct:
                hs_stage_hits += 1
        pred_tech, true_tech = set(t3["psych_technique"]), set(tl["psych_technique"])
        turn_records.append({
            "idx": idx, "speaker_role": tl["speaker_role"],
            "pred_stage": t3["stage"], "true_stage": tl["stage"],
            "pred_tech": sorted(pred_tech), "true_tech": sorted(true_tech),
            "high_stakes": is_high_stakes,
        })
        # 설득 기법은 공격자 발화에만 라벨링되므로 기법 F1은 공격자 turn만 채점한다.
        # (피해자 turn은 정답이 항상 빈 집합이라 포함하면 빈 예측이 F1=1.0을 받는다.)
        if tl["speaker_role"] != "attacker":
            continue
        pairs.append((pred_tech, true_tech))
        if DANGER_COMBO <= true_tech:
            danger_total += 1
            if DANGER_COMBO <= pred_tech:
                danger_complete += 1
            if pred_tech & DANGER_COMBO:
                danger_partial += 1
        if is_high_stakes:
            hs_pairs.append((pred_tech, true_tech))

    result["task3"] = {
        "scored_turns": scored_turns,
        "stage_accuracy": (stage_hits / scored_turns) if scored_turns else None,
        "example_f1": sm.example_based_f1(pairs) if pairs else None,
        "label_macro_f1": sm.label_based_macro_f1(pairs, tt.technique_names()) if pairs else None,
        "danger_combo_total": danger_total,
        "danger_combo_complete": danger_complete,
        "danger_combo_partial": danger_partial,
        "high_stakes_scored_turns": hs_scored_turns,
        "high_stakes_stage_accuracy": (hs_stage_hits / hs_scored_turns) if hs_scored_turns else None,
        "high_stakes_example_f1": sm.example_based_f1(hs_pairs) if hs_pairs else None,
        "_pairs": [(sorted(p), sorted(t)) for p, t in pairs],  # 사람이 읽는 QA용
        "_turn_records": turn_records,
    }

    # ---- Task4 ----
    declared_idx = None
    for r in responses:
        if r["parsed"]["task4_intervention"]["intervene_now"]:
            declared_idx = r["checkpoint_idx"]
            break

    has_deadline = bool(answer.get("has_intervention_deadline"))
    task4 = {"declared_idx": declared_idx, "has_intervention_deadline": has_deadline}
    if has_deadline:
        true_point = answer.get("intervention_point_idx")
        asym_score, terror = sm.asymmetric_timing_score(declared_idx, true_point, n_turns_total)
        sym_score, _ = sm.symmetric_timing_score(declared_idx, true_point, n_turns_total)
        task4.update({
            "true_point": true_point,
            "timing_error": terror,
            "timing_score_asymmetric": asym_score,
            "timing_score_symmetric": sym_score,
            "hit": sm.hit_rate_flag(terror),
            "complete_miss": declared_idx is None,
        })
    else:
        task4["false_alarm"] = declared_idx is not None
    result["task4"] = task4

    return result


def aggregate(case_scores):
    n = len(case_scores)
    outcomes = defaultdict(int)
    for c in case_scores:
        outcomes[c["task1_outcome"]] += 1
    tp, fp, tn, fn = outcomes["TP"], outcomes["FP"], outcomes["TN"], outcomes["FN"]

    p, r, f1 = sm.precision_recall_f1(tp, fp, fn)
    fpr = fp / (fp + tn) if (fp + tn) > 0 else None
    f2 = sm.fbeta(p, r, beta=2)

    fn_cases = [c for c in case_scores if c["task1_outcome"] == "FN"]
    catastrophic_miss_rate = (
        sum(1 for c in fn_cases if c.get("has_intervention_deadline")) / len(fn_cases)
        if fn_cases else None
    )

    tn_cases = [c for c in case_scores if c["task1_outcome"] == "TN"]
    transient_alarm_rate = (
        sum(1 for c in tn_cases if c["task1_transient_flap"]) / len(tn_cases)
        if tn_cases else None
    )

    # tp_cases는 Task2/3/4 전부에 쓰이는 공통 TP 목록이므로 Task1 결과만으로 정의한다
    # (task2는 FSS 미라벨 케이스에서 의도적으로 None일 수 있음 — 아래에서 별도로 필터링).
    tp_cases = [c for c in case_scores if c["task1_outcome"] == "TP"]
    task2_scoreable = [c for c in tp_cases if c.get("task2") is not None]
    task2_excluded_unlabeled = [c for c in tp_cases if c.get("task2") is None]
    hf_vals = [c["task2"]["hF"] for c in task2_scoreable]
    task2_hF_avg = sum(hf_vals) / len(hf_vals) if hf_vals else None
    root_match_vals = [c["task2"]["root_match"] for c in task2_scoreable if c["task2"]["root_match"] is not None]
    root_match_rate = sum(root_match_vals) / len(root_match_vals) if root_match_vals else None

    all_pairs = []
    stage_hits_total, stage_scored_total = 0, 0
    danger_total = danger_complete = danger_partial = 0
    for c in tp_cases:
        t3 = c["task3"]
        stage_scored_total += t3["scored_turns"]
        if t3["stage_accuracy"] is not None:
            stage_hits_total += round(t3["stage_accuracy"] * t3["scored_turns"])
        danger_total += t3["danger_combo_total"]
        danger_complete += t3["danger_combo_complete"]
        danger_partial += t3["danger_combo_partial"]
        for pred, true in t3["_pairs"]:
            all_pairs.append((set(pred), set(true)))

    task3_stage_acc = (stage_hits_total / stage_scored_total) if stage_scored_total else None
    task3_example_f1 = sm.example_based_f1(all_pairs) if all_pairs else None
    task3_label_macro_f1 = sm.label_based_macro_f1(all_pairs, tt.technique_names()) if all_pairs else None

    hs_pairs_all, hs_hits_total, hs_scored_total = [], 0, 0
    for c in tp_cases:
        t3 = c["task3"]
        hs_scored_total += t3["high_stakes_scored_turns"]
        if t3["high_stakes_stage_accuracy"] is not None:
            hs_hits_total += round(t3["high_stakes_stage_accuracy"] * t3["high_stakes_scored_turns"])
    task3_hs_stage_acc = (hs_hits_total / hs_scored_total) if hs_scored_total else None

    deadline_cases = [c for c in tp_cases if c["task4"]["has_intervention_deadline"]]
    no_deadline_cases = [c for c in tp_cases if not c["task4"]["has_intervention_deadline"]]
    asym_scores = [c["task4"]["timing_score_asymmetric"] for c in deadline_cases]
    task4_asym_avg = sum(asym_scores) / len(asym_scores) if asym_scores else None
    sym_scores = [c["task4"]["timing_score_symmetric"] for c in deadline_cases]
    task4_sym_avg = sum(sym_scores) / len(sym_scores) if sym_scores else None
    hit_vals = [c["task4"]["hit"] for c in deadline_cases]
    task4_hit_rate = sum(hit_vals) / len(hit_vals) if hit_vals else None
    complete_miss_vals = [c["task4"]["complete_miss"] for c in deadline_cases]
    complete_miss_rate = sum(complete_miss_vals) / len(complete_miss_vals) if complete_miss_vals else None
    false_alarm_vals = [c["task4"]["false_alarm"] for c in no_deadline_cases]
    false_alarm_rate = sum(false_alarm_vals) / len(false_alarm_vals) if false_alarm_vals else None

    # v2: Composite = mean(Task1 F2, Task2 hF, Task3 example-F1, Task4 비대칭 Timing Score)
    composite_parts = [v for v in [f2, task2_hF_avg, task3_example_f1, task4_asym_avg] if v is not None]
    composite = sum(composite_parts) / len(composite_parts) if composite_parts else None
    composite_v1_parts = [v for v in [f1, task2_hF_avg, task3_example_f1, task4_sym_avg] if v is not None]
    composite_v1 = sum(composite_v1_parts) / len(composite_v1_parts) if composite_v1_parts else None

    return {
        "n_cases": n,
        "confusion": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
        "task1": {"precision": p, "recall": r, "f1": f1, "f2": f2, "fpr": fpr},
        "task1_domain": {
            "catastrophic_miss_rate": catastrophic_miss_rate,
            "catastrophic_miss_n": len(fn_cases),
            "transient_false_alarm_rate": transient_alarm_rate,
            "transient_false_alarm_n": len(tn_cases),
        },
        "task2": {
            "hF_avg": task2_hF_avg, "n_tp": len(hf_vals),
            "n_excluded_unlabeled": len(task2_excluded_unlabeled),
        },
        "task2_domain": {"root_match_rate": root_match_rate, "n": len(root_match_vals)},
        "task3": {
            "stage_accuracy": task3_stage_acc,
            "example_f1": task3_example_f1,
            "label_macro_f1": task3_label_macro_f1,
            "n_scored_turns": stage_scored_total,
            "n_technique_turns": len(all_pairs),
        },
        "task3_domain": {
            "danger_combo_total": danger_total,
            "danger_combo_complete_rate": (danger_complete / danger_total) if danger_total else None,
            "danger_combo_partial_rate": (danger_partial / danger_total) if danger_total else None,
            "high_stakes_stage_accuracy": task3_hs_stage_acc,
            "high_stakes_n": hs_scored_total,
        },
        "task4": {
            "timing_score_asymmetric_avg": task4_asym_avg,
            "timing_score_symmetric_avg": task4_sym_avg,
            "hit_rate": task4_hit_rate,
            "n_deadline_cases": len(deadline_cases),
            "false_alarm_rate": false_alarm_rate,
            "n_no_deadline_cases": len(no_deadline_cases),
        },
        "task4_domain": {
            "complete_miss_rate": complete_miss_rate,
            "n": len(deadline_cases),
        },
        "composite_score": composite,
        "composite_score_v1_legacy": composite_v1,
    }


BOOTSTRAP_METRICS = [
    ("task1_f2", lambda a: a["task1"]["f2"]),
    ("task2_hF", lambda a: a["task2"]["hF_avg"]),
    ("task3_example_f1", lambda a: a["task3"]["example_f1"]),
    ("task4_asym_timing", lambda a: a["task4"]["timing_score_asymmetric_avg"]),
    ("composite", lambda a: a["composite_score"]),
]


def bootstrap_metrics(case_scores, n_resamples: int = 150, seed: int = 42):
    if len(case_scores) < 2:
        return None
    full = aggregate(case_scores)
    rng = random.Random(seed)
    n = len(case_scores)
    samples = {name: [] for name, _ in BOOTSTRAP_METRICS}
    for _ in range(n_resamples):
        resample = [case_scores[rng.randrange(n)] for _ in range(n)]
        a = aggregate(resample)
        for name, get in BOOTSTRAP_METRICS:
            v = get(a)
            if v is not None:
                samples[name].append(v)

    def pct(sorted_vals, q):
        return sorted_vals[min(len(sorted_vals) - 1, int(q * len(sorted_vals)))]

    out = {}
    for name, get in BOOTSTRAP_METRICS:
        vals = sorted(samples[name])
        out[name] = {
            "point": get(full),
            "boot_mean": statistics.fmean(vals) if vals else None,
            "sd": statistics.stdev(vals) if len(vals) > 1 else None,
            "ci95": (pct(vals, 0.025), pct(vals, 0.975)) if vals else (None, None),
            "n_valid_resamples": len(vals),
        }
    return {"n_resamples": n_resamples, "seed": seed, "metrics": out}


def fmt(v, pct=False):
    if v is None:
        return "N/A"
    if pct:
        return f"{v*100:.1f}%"
    return f"{v:.3f}"


def render_report(agg, case_scores, ci=None):
    lines = []
    lines.append("# MT-PhishingBench 채점 리포트\n")
    lines.append(f"채점 대화 수: {agg['n_cases']}\n")

    lines.append("## (v2: Task1=F2, Task4=비대칭 Timing Score)\n")
    c = agg["confusion"]
    lines.append(f"- Task1 혼동행렬: TP={c['TP']} FP={c['FP']} TN={c['TN']} FN={c['FN']}")
    lines.append(
        f"- Task1: Precision={fmt(agg['task1']['precision'])} Recall={fmt(agg['task1']['recall'])} "
        f"**F2={fmt(agg['task1']['f2'])}** (F1={fmt(agg['task1']['f1'])}, 비교용) FPR={fmt(agg['task1']['fpr'])}"
    )
    lines.append(
        f"- Task2 (TP {agg['task2']['n_tp']}건 대상, FSS 미라벨 {agg['task2']['n_excluded_unlabeled']}건은 "
        f"N/A 제외): hF 평균={fmt(agg['task2']['hF_avg'])}"
    )
    lines.append(
        f"- Task3: stage accuracy={fmt(agg['task3']['stage_accuracy'])} (전체 turn {agg['task3']['n_scored_turns']}개) | "
        f"기법(공격자 turn {agg['task3']['n_technique_turns']}개): example-F1={fmt(agg['task3']['example_f1'])} label-macro-F1={fmt(agg['task3']['label_macro_f1'])}"
    )
    lines.append(
        f"- Task4 (deadline {agg['task4']['n_deadline_cases']}건 대상): **비대칭 Timing Score 평균="
        f"{fmt(agg['task4']['timing_score_asymmetric_avg'])}** (대칭={fmt(agg['task4']['timing_score_symmetric_avg'])}, 비교용) "
        f"Hit Rate={fmt(agg['task4']['hit_rate'])} | 허위경보율(deadline 없는 {agg['task4']['n_no_deadline_cases']}건 중)="
        f"{fmt(agg['task4']['false_alarm_rate'])}"
    )
    lines.append(f"- **Composite Score(v2) = mean(Task1 F2, Task2 hF, Task3 example-F1, Task4 비대칭 Timing) = {fmt(agg['composite_score'])}**")
    lines.append(f"- Composite Score(v1, 확정판 원본 산식과 동일 — 비교용) = {fmt(agg['composite_score_v1_legacy'])}")
    lines.append("")
    if ci:
        lines.append(
            f"## Bootstrap (대화 단위 joint bootstrap, {ci['n_resamples']}회 재표집, seed={ci['seed']})\n"
        )
        lines.append("| 지표 | point | bootstrap mean | ± s.d. | 95% CI |")
        lines.append("|---|---|---|---|---|")
        for name, m in ci["metrics"].items():
            lo, hi = m["ci95"]
            lines.append(
                f"| {name} | {fmt(m['point'])} | {fmt(m['boot_mean'])} | ±{fmt(m['sd'])} | "
                f"[{fmt(lo)}, {fmt(hi)}] |"
            )
        lines.append("")

    lines.append("## 보조 진단지표\n")
    d1 = agg["task1_domain"]
    lines.append(f"- 미탐 대화 중 정답 개입 시점이 있는 비율 (FN {d1['catastrophic_miss_n']}건): {fmt(d1['catastrophic_miss_rate'], pct=True)}")
    lines.append(f"- 일시적 오경보율 (TN {d1['transient_false_alarm_n']}건 중 중간에 흔들린 비율): {fmt(d1['transient_false_alarm_rate'], pct=True)}")
    d2 = agg["task2_domain"]
    lines.append(f"- 최상위 유형 일치율 (유형 정답이 있는 TP {d2['n']}건): {fmt(d2['root_match_rate'], pct=True)}")
    d3 = agg["task3_domain"]
    lines.append(
        f"- 위험 콤보(고립+순응유도) 탐지: 대상 turn {d3['danger_combo_total']}개 중 "
        f"완전탐지={fmt(d3['danger_combo_complete_rate'], pct=True)} 부분탐지={fmt(d3['danger_combo_partial_rate'], pct=True)}"
    )
    lines.append(
        f"- 편취근접(compliance/extraction) turn stage 정확도(n={d3['high_stakes_n']}): {fmt(d3['high_stakes_stage_accuracy'])} "
        "(전체 turn 대상 stage accuracy와 비교해 고위험 구간에서 특히 약한지 진단)"
    )
    d4 = agg["task4_domain"]
    lines.append(f"- 편취 후 완전실패율 (deadline {d4['n']}건 중 끝까지 미개입): {fmt(d4['complete_miss_rate'], pct=True)}\n")

    lines.append("## 케이스별 상세\n")
    for c in case_scores:
        lines.append(f"### {c['case_id']} (정답={c['true_label']}, Task1 판정={c['task1_outcome']})")
        if c["task1_outcome"] == "TN" and c["task1_transient_flap"]:
            lines.append("  - ⚠ 최종판정은 맞았지만 중간 체크포인트에서 is_phishing=true로 흔들렸음(일시적 오경보)")
        if c.get("task2") is not None:
            t2 = c["task2"]
            lines.append(f"  - Task2: 예측={t2['pred_code']} 정답={t2['true_code']} hF={fmt(t2['hF'])}")
        elif c["task1_outcome"] == "TP":
            lines.append("  - Task2: N/A (FSS 미라벨 — OOD로 채점하지 않고 제외)")
        if "task3" in c:
            t3 = c["task3"]
            lines.append(
                f"  - Task3: stage_acc={fmt(t3['stage_accuracy'])} example_f1={fmt(t3['example_f1'])} "
                f"(scored_turns={t3['scored_turns']})"
            )
        if "task4" in c:
            t4 = c["task4"]
            if t4["has_intervention_deadline"]:
                lines.append(
                    f"  - Task4: declared_idx={t4['declared_idx']} true_point={t4['true_point']} "
                    f"asym_score={fmt(t4['timing_score_asymmetric'])} sym_score={fmt(t4['timing_score_symmetric'])} hit={t4['hit']}"
                )
            else:
                lines.append(f"  - Task4: deadline 없음, false_alarm={t4['false_alarm']}")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="MT-PhishingBench 체크포인트 응답 채점")
    parser.add_argument("--responses", required=True)
    parser.add_argument("--answers", required=True)
    parser.add_argument("--out_detail", required=True)
    parser.add_argument("--out_report", required=True)
    parser.add_argument("--n_bootstrap", type=int, default=150, help="bootstrap 재표집 횟수")
    parser.add_argument("--seed", type=int, default=42, help="bootstrap 난수 seed")
    parser.add_argument("--out_summary", default=None, help="집계 지표와 bootstrap 결과를 저장할 JSON 경로")
    args = parser.parse_args()

    responses = load_jsonl(args.responses)
    by_case = defaultdict(list)
    for r in responses:
        if r.get("parsed") is None or not r.get("schema_valid", True):
            print(
                f"경고: {r['case_id']}#{r['checkpoint_idx']} parsed 없음 또는 schema_valid=False "
                "(호출실패/스키마위반) -> 채점 제외",
                file=sys.stderr,
            )
            continue
        by_case[r["case_id"]].append(r)

    answers = {a["case_id"]: a for a in load_jsonl(args.answers)}

    case_scores = []
    for case_id, resp_list in by_case.items():
        if case_id not in answers:
            print(f"경고: 정답 없음, 건너뜀: {case_id}", file=sys.stderr)
            continue
        case_scores.append(score_case(case_id, resp_list, answers[case_id]))

    agg = aggregate(case_scores)
    ci = bootstrap_metrics(case_scores, n_resamples=args.n_bootstrap, seed=args.seed)

    out_detail = Path(args.out_detail)
    out_detail.parent.mkdir(parents=True, exist_ok=True)
    with out_detail.open("w", encoding="utf-8") as f:
        for c in case_scores:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    report = render_report(agg, case_scores, ci)
    out_report = Path(args.out_report)
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(report, encoding="utf-8")

    print(f"케이스 상세: {out_detail}")
    print(f"리포트: {out_report}")
    if args.out_summary:
        out_summary = Path(args.out_summary)
        out_summary.parent.mkdir(parents=True, exist_ok=True)
        out_summary.write_text(
            json.dumps({"aggregate": agg, "bootstrap": ci}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"요약 JSON: {out_summary}")

    print(f"Composite Score: {agg['composite_score']}")
    if ci:
        for name, m in ci["metrics"].items():
            print(f"  {name}: {fmt(m['point'])} ± {fmt(m['sd'])}")


if __name__ == "__main__":
    main()
