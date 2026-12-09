#!/usr/bin/env python3
"""
MT-PhishingBench 종합 보고서 HTML 생성 (개요·방법론·통계·참고문헌 + 전체 합성 대화).
이후 Chrome headless로 PDF 변환.
"""
import json, html
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).parent
KB = ROOT.parent.parent / "knowledge_base"
FSS = ROOT.parent / "fss_voice" / "data"
OUT = ROOT / "report.html"
DATASET = ROOT.parent.parent / "dataset"
REPO = "https://github.com/MT-PhishingBench/MT-PhishingBench"

synth = json.load(open(ROOT / "synth_dialogues.json", encoding="utf-8"))
convos = synth["conversations"]
stats = json.load(open(FSS / "fss_stats.json", encoding="utf-8"))
fss = json.load(open(FSS / "fss_dialogues.json", encoding="utf-8"))


def normal_count(subset):
    with (DATASET / f"normal_conversations({subset}).json").open(encoding="utf-8") as fp:
        return len(json.load(fp)["conversations"])


consulting = normal_count("consulting")
daily = normal_count("daily")
total = len(convos) + fss["n_conversations"] + consulting + daily
try:
    ver = json.load(open(ROOT / "verify" / "label_verification_report.json", encoding="utf-8"))["metrics"]
except Exception:
    ver = {}
e = html.escape

def tag(t):  # 단계 약어
    return {"contact": "접촉", "deception": "기망", "compliance": "행동유도", "extraction": "편취"}.get(t, t or "")

def dist(key):
    return Counter(key(c) for c in convos)

prim = dist(lambda c: c["fraud_type"]["primary_code"][:2])
outc = dist(lambda c: c["outcome"])
chan = dist(lambda c: c.get("channel"))
TYPE_NAME = {"T1": "기관사칭", "T2": "금융기관사칭", "T3": "대출사기", "T4": "가족·지인사칭",
             "T5": "투자사기", "T6": "전자금융", "T7": "일반사기", "T8": "불법금융", "T9": "자금세탁"}

def row(d):
    return "".join(f"<tr><td>{e(k)}</td><td style='text-align:right'>{v}</td></tr>" for k, v in d)

parts = []
parts.append(f"""<!doctype html><html lang=ko><head><meta charset=utf-8>
<style>
@page {{ size:A4; margin:14mm 12mm; }}
body {{ font-family:'Apple SD Gothic Neo','Noto Sans KR',sans-serif; font-size:10pt; line-height:1.5; color:#1a1a1a; }}
h1 {{ font-size:22pt; }} h2 {{ font-size:15pt; border-bottom:2px solid #2b5; padding-bottom:3px; margin-top:22px; page-break-after:avoid;}}
h3 {{ font-size:12pt; color:#225; margin-top:14px; }}
table {{ border-collapse:collapse; font-size:9pt; margin:6px 0; }} td,th {{ border:1px solid #ccc; padding:2px 7px; }}
.cover {{ text-align:center; margin-top:120px; page-break-after:always; }}
.cover h1 {{ font-size:30pt; margin-bottom:4px;}} .muted {{ color:#666; }}
.dlg {{ page-break-inside:avoid; border:1px solid #ddd; border-radius:6px; padding:7px 10px; margin:9px 0; }}
.dh {{ font-size:8.5pt; color:#444; background:#f3f5f7; padding:3px 6px; border-radius:4px; margin:-7px -10px 6px; }}
.atk {{ color:#b30000; font-weight:600; }} .vic {{ color:#0050b3; font-weight:600; }}
.turn {{ margin:1px 0; }} .tg {{ color:#999; font-size:7.5pt; }}
.ip {{ background:#fff3cd; }}
.toc li {{ margin:2px 0; }}
small {{ color:#666; }}
</style></head><body>""")

# 표지
parts.append(f"""<div class=cover>
<h1>MT-PhishingBench</h1>
<p style='font-size:13pt'>한국어·영어 멀티턴 금융 피싱 대화 벤치마크</p>
<p class=muted>언어별 {total:,}건 · 합성 피싱 {len(convos):,}건 · FSS 실제 피싱 {fss['n_conversations']}건<br>
AI Hub 금융상담 {consulting:,}건 · 합성 일상 대화 {daily:,}건<br>
금융보안원(FSI) · 종합 보고서</p>
<p class=muted style='margin-top:40px;font-size:9pt'><a href="{REPO}">{REPO}</a></p>
</div>""")

# 1. 개요
parts.append(f"""<h2>1. 개요와 기여</h2>
<p>MT-PhishingBench는 한국어 대화와 영어 번역본을 제공한다. 매 턴 현재까지 공개된 대화만으로
피싱 여부, 사기 유형, 진행 단계와 설득 기법, 방어 개입 시점을 평가한다.</p>
<ul>
<li><b>평가 대상</b>은 언어별 4턴 이상 대화 5,310건(피싱 2,141건, 정상 3,169건)이다. 학습용 4,270건과 테스트용 1,040건으로 나뉜다.</li>
<li><b>합성 피싱</b>은 평균 {synth['avg_turns']}턴이며 Nemotron-Personas-Korea의 취약군별 페르소나를 사용한다.</li>
<li><b>라벨</b>은 합성 피싱의 대화별 사기 유형과 발화별 진행 단계, 설득 기법, 개입 시점을 포함한다. FSS 실제 피싱은 탐지 평가에만 사용한다.</li>
<li><b>검증</b>은 합성 피싱 전체의 구조 검사, 36건의 독립 LLM 검토, 30건의 사람 주석으로 구성된다.</li>
</ul>""")

# 2. 방법론
parts.append("""<h2>2. 방법론 요약</h2>
<h3>2.1 3축 토대</h3>
<table><tr><th>축</th><th>내용</th><th>근거</th></tr>
<tr><td>유형</td><td>T1–T5·T7의 59개 세부 유형 (T6·T8·T9는 보조 태그)</td><td>금융사기 분류체계(ASAP)</td></tr>
<tr><td>진행단계</td><td>접촉→기망→행동유도→편취</td><td>Crime Script Analysis (Cornish 1994)</td></tr>
<tr><td>설득기법</td><td>권위·긴급성·공포·고립·신뢰형성·순응유도·사회적증거</td><td>Cialdini / Stajano-Wilson(2011) / Ferreira(2015)</td></tr></table>
<h3>2.2 합성 피싱 생성 파이프라인</h3>
<p>지식베이스[A] → 설계행렬[B](유형×페르소나×outcome×난이도×채널) → 시나리오 스캐폴드[C]
→ 멀티에이전트 합성[D](도메인지식 프롬프트·메타인식 차단·outcome 통제) → 라벨 검증[E] → 품질게이트[F].
턴길이·기법분포는 FSS 실통계에 맞춰 보정.</p>""")

# 3. 통계
ver_rows = "".join(f"<tr><td>{e(k)}</td><td>{e(str(v))}</td></tr>" for k, v in ver.items())
parts.append(f"""<h2>3. 데이터셋 통계</h2>
<h3>3.1 합성 피싱 대화 분포 ({len(convos):,}건)</h3>
<table><tr><th>유형</th><th>건수</th></tr>
{''.join(f"<tr><td>{k} {TYPE_NAME.get(k,'')}</td><td style='text-align:right'>{v}</td></tr>" for k,v in sorted(prim.items()))}</table>
<table><tr><th>결과(outcome)</th><th>건수</th></tr>{row(sorted(outc.items()))}</table>
<table><tr><th>채널</th><th>건수</th></tr>{row(sorted(chan.items()))}</table>
<h3>3.2 합성에 사용한 FSS 통계 (2턴 이상 {stats['n_usable(>=2turns)']}건)</h3>
<table><tr><td>턴/대화 (median)</td><td>{stats['turns_per_conversation']['median']}</td></tr>
<tr><td>사기범과 피해자의 전체 발화 글자 수 비율</td><td>{stats['attacker_vs_victim_char_ratio']} : 1</td></tr>
<tr><td>설득기법 신호빈도(상위)</td><td>{e(', '.join(list(stats['persuasion_technique_signal_freq'])[:4]))}</td></tr></table>
<h3>3.3 독립 LLM 라벨 검토 (합성 피싱 {ver.get('표본 대화수','')}건)</h3>
<table>{ver_rows}</table>""")

# 4. 참고문헌
parts.append("""<h2>4. 참고문헌</h2>
<h3>A. 이론 토대</h3><ul>
<li>Cornish, D. (1994). The Procedural Analysis of Offending (Crime Script Analysis).</li>
<li>Whitty, M. (2013). The Anatomy of the Online Dating Romance Scam. Security Journal.</li>
<li>Cialdini, R. Influence: The Psychology of Persuasion.</li>
<li>Stajano, F. & Wilson, P. (2011). Understanding Scam Victims: Seven Principles. CACM.</li>
<li>Ferreira, A. et al. (2015). Principles of Persuasion in Social Engineering and Their Use in Phishing. Springer.</li></ul>
<h3>B. 합성 대화 방법론</h3><ul>
<li>Wang, Y. et al. (2023). Self-Instruct. ACL.</li>
<li>Kim, H. et al. (2023). SODA: Million-scale Dialogue Distillation. EMNLP.</li>
<li>Li, G. et al. (2023). CAMEL: Communicative Agents. NeurIPS.</li>
<li>Park, J. et al. (2023). Generative Agents. UIST.</li>
<li>Jandaghi, P. et al. (2024). Faithful Persona-based Conversational Dataset Generation (Generator-Critic). NLP4ConvAI.</li>
<li>Liu, Y. et al. (2023). G-Eval. EMNLP.</li></ul>
<h3>C. 한국어 보이스피싱 탐지 선례</h3><ul>
<li>Kim, J.-W. et al. (2021). Real-time Korean voice phishing detection. J. Ambient Intelligence & Humanized Computing (Springer).</li>
<li>Boussougou & Park (2022/2023/2024). KoBERT / CNN-BiLSTM+FastText / KorCCVi v2(back-translation+SMOTE).</li>
<li>Yu, S. et al. (2024). NER + Sentence-Level N-Gram. IEEE Access.</li>
<li>Park, H. et al. (2025). LLM-Based Augmentation & CCDV metric. IEEE Access.</li>
<li>Sim & Kim (2025). Fine-Tuning Small LMs (arXiv 2506.06180); Talking Like a Phisher (arXiv 2507.16291).</li></ul>
<h3>D. AI 기반 공격 연구 (윤리 비교)</h3><ul>
<li>Figueiredo et al. (2024/2025). ViKing / Sounds Vishy (AsiaCCS).</li>
<li>Heiding & Lermen (2025). Jailbreaking LLMs to Phish Elderly (AAAI workshop).</li></ul>
<h3>E. 자원·문서화</h3><ul>
<li>NVIDIA (2026). Nemotron-Personas-Korea (CC BY 4.0).</li>
<li>금융감독원 보이스피싱 체험관 "바로 이 목소리" (실 피싱 음성).</li>
<li>Gebru, T. et al. (2021). Datasheets for Datasets. CACM.</li></ul>
<h3>윤리</h3><p><small>탐지·방어 연구용 텍스트 데이터로, 실제 FSS 피싱 전사문과 개인정보를 마스킹한 AI Hub 금융상담, 합성 피싱 및 일상 대화를 포함한다. FSS 녹음 파일은 제외한다.</small></p>""")

# 5. FSS 실데이터 예시 (앞 3건)
def render_turns(turns, show_tags=True):
    out = []
    for t in turns:
        cls = "atk" if t["speaker"] == "사기범" else "vic"
        ipcls = " ip" if t.get("intervention_point") else ""
        tg = ""
        if show_tags and (t.get("stage") or t.get("psych_technique")):
            tg = f" <span class=tg>[{tag(t.get('stage',''))}{('·'+'/'.join(t['psych_technique'])) if t.get('psych_technique') else ''}]</span>"
        out.append(f"<div class='turn{ipcls}'><span class={cls}>{e(t['speaker'])}</span>: {e(t['text'])}{tg}</div>")
    return "".join(out)

parts.append("<h2>5. FSS 실데이터 예시</h2>")
for c in [x for x in fss["conversations"] if x["source"] == "fss_body_text"][:3]:
    parts.append(f"<div class=dlg><div class=dh>{e(c['conversation_id'])} · {e(c.get('title','')[:40])} · 출처:{e(c['source'])}</div>{render_turns(c['turns'], False)}</div>")

# 6. 합성 대화 전체
parts.append(f"<h2>6. 합성 대화 전체 ({len(convos):,}건)</h2>")
parts.append("<p><small>형식: 발화 끝 <span class=tg>[단계·기법]</span>, 노란 음영 = 방어 개입시점(intervention_point)</small></p>")
order = sorted(convos, key=lambda c: c["conversation_id"])
for c in order:
    p = c["victim_persona"]
    mo = ("·MO:" + ",".join(c["modus_operandi"])) if c.get("modus_operandi") else ""
    ld = ("·세탁:" + ",".join(c["laundering_overlay"])) if c.get("laundering_overlay") else ""
    head = (f"{e(c['conversation_id'])} · {e(c['fraud_type']['primary_code'])} {e(c['fraud_type']['leaf'])} · "
            f"{e(c['outcome'])} · {e(str(p.get('age')))}세 {e(p.get('vulnerability_group',''))} · "
            f"{e(c.get('channel',''))} · {len(c['turns'])}턴{e(mo)}{e(ld)}")
    parts.append(f"<div class=dlg><div class=dh>{head}</div>{render_turns(c['turns'])}</div>")

parts.append("</body></html>")
OUT.write_text("".join(parts), encoding="utf-8")
print(f"HTML 생성: {OUT} ({OUT.stat().st_size//1024} KB, 대화 {len(convos)+3}건 수록)")
