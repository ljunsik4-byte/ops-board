"""비행계획·RLS(릴리즈)에 영향이 있는 NOTAM만 고르는 필터.
자동 수집기(FAA NMS API 승인 후 연결)가 쓰는 공용 규칙. 기준은 LOGIC_RULES.md 5-1과 같게 유지할 것.
"""
import re

# Q코드 2~3번째 글자(대상) 기준
SUBJECT = {
    "MR": "활주로", "MX": "유도로", "MA": "이동지역", "MD": "활주로 거리", "MT": "활주로 시단",
    "FA": "공항", "FU": "연료",
    "IC": "ILS", "ID": "ILS DME", "IG": "글라이드패스", "IL": "로컬라이저", "IM": "ILS 마커", "IS": "ILS",
    "NV": "VOR", "ND": "DME", "NB": "NDB", "NM": "VOR/DME", "NT": "VORTAC",
    "PI": "계기접근절차", "PA": "STAR", "PD": "SID", "PM": "운항 최저치", "PH": "대기 절차",
    "LA": "접근등", "LR": "활주로 등화", "LJ": "활주로 정렬등", "LP": "PAPI", "LV": "VASIS",
    "AR": "항로", "AF": "FIR", "AE": "관제구역", "RT": "임시 제한구역", "RR": "제한구역", "RP": "금지구역", "RD": "위험구역",
}
# 본문 키워드(대소문자 무시)
KEYWORDS = re.compile(r"\b(CLSD|CLOSED|U/S|UNSERVICEABLE|NOT AVBL|NOT AVAILABLE|MINIMA|FUEL|ILS|RWY|AD CLSD|SID|STAR|IAP)\b", re.I)
# 영향이 적은 것(장애물·조류·스탠드 등)은 본문 키워드만으로는 넣지 않음
MINOR = re.compile(r"\b(CRANE|OBST|BIRD|STAND|APRON|PARKING|TREE|FIREWORK|BALLOON)\b", re.I)


def qcode(text):
    m = re.search(r"Q\)\s*[A-Z]{4}/Q([A-Z]{4})", text or "")
    return m.group(1) if m else ""


def impact(text):
    """(영향 여부, 이유) 반환"""
    q = qcode(text)
    if q and q[:2] in SUBJECT:
        return True, SUBJECT[q[:2]]
    e = (text or "").split("E)", 1)[-1]
    if KEYWORDS.search(e) and not MINOR.search(e):
        return True, "본문(" + KEYWORDS.search(e).group(1).upper() + ")"
    return False, ""
