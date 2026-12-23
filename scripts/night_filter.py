"""야간 노선 특이 NOTAM 필터 (2026-12-15 사용자 지정 4종).
1) 활주로 폐쇄·제한  2) 정밀접근 불가(ILS/GLS/PAR)  3) 활주로 등화·ALS 고장  4) 야간 운영시간 제한
기준은 LOGIC_RULES.md "야간 노선 자동 NOTAM"과 같게 유지할 것.
2026-12-21부터 수집은 전체 NOTAM이고, 이 함수는 걸러 내지 않고 분류(cat) 표시에만 씀.
"""
import re

RWY = {"MR", "MD", "MT", "MS"}                       # 활주로, 공표거리, 시단, 정지로
PREC = {"IC", "IG", "IL", "IM", "IS", "ID", "IO", "IY", "IU", "IN", "IT", "IW", "IX", "IZ"}  # ILS 계열
LGT = {"LA", "LC", "LE", "LF", "LH", "LI", "LK", "LL", "LM", "LR", "LS", "LT", "LY", "LZ"}   # 활주로 등화·접근등
OK_COND = {"AK", "AO", "CS"}                           # 정상 재개·운용·설치(제외)
HOURS = re.compile(r"\b(OPR HR|OPS HR|HR OF OPS|HOURS OF OPERATION|OPERATING HOURS|CURFEW|AD CLSD|AD CLOSED|AERODROME CLOSED|AD HR|ATS HR|SER HR)\b", re.I)
PREC_TXT = re.compile(r"\b(ILS|GLS|PAR|LOC|GP|GLIDE ?PATH|LOCALIZER|CAT ?(I|II|III)[ABC]?)\b", re.I)
BAD_TXT = re.compile(r"\b(U/S|UNSERVICEABLE|NOT AVBL|NOT AVAILABLE|DOWNGRADED|WITHDRAWN|SUSPENDED|CLSD|CLOSED)\b", re.I)
RWY_TXT = re.compile(r"\bRWY\s*\d{2}[LRC]?(/\d{2}[LRC]?)?\b.*\b(CLSD|CLOSED|NOT AVBL|NOT AVAILABLE|REDUCED|LIMITED|TORA|LDA|ASDA|DISPLACED)\b", re.I | re.S)


def qcode(text):
    m = re.search(r"Q\)\s*[A-Z]{4}/Q([A-Z]{4})", text or "")
    return m.group(1) if m else ""


def category(text):
    """특이 NOTAM이면 분류 이름, 아니면 None"""
    q = qcode(text)
    e = (text or "").split("E)", 1)[-1].split("F)", 1)[0]
    subj, cond = q[:2], q[2:]
    if cond in OK_COND:
        return None
    if subj in RWY:
        return "활주로 폐쇄·제한"
    if subj in PREC:
        return "정밀접근 불가"
    if subj == "PI" and PREC_TXT.search(e) and BAD_TXT.search(e):
        return "정밀접근 불가"
    if subj in LGT:
        return "활주로 등화·ALS"
    if subj == "FA" and (cond in ("AH", "LC") or HOURS.search(e)):
        return "운영시간 제한"
    if not q:  # Q코드 없는 경우 본문으로
        if HOURS.search(e):
            return "운영시간 제한"
        if PREC_TXT.search(e) and BAD_TXT.search(e):
            return "정밀접근 불가"
        if RWY_TXT.search(e):
            return "활주로 폐쇄·제한"
    return None
