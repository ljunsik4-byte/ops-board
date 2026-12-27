"""MOD Check 탭의 "검수 기준"에서 사용자가 고친 값 읽기. 값이 이상하면 그 값만 기본값으로 하고 이유를 남김.
화면(index.html의 XR_NUM, XR_SW)과 이름·기본값·범위가 같아야 함. 저장소의 tests/ci/t_xrule.js가 비교함."""
import datetime as dt, json, re

KST = dt.timezone(dt.timedelta(hours=9))
# 이름: (기본값, 가장 작은 값, 가장 큰 값, 화면에 적는 이름)
NUM = {
    "MARGIN_MIN": (30, 0, 180, "구역 통과 예상 시각 앞뒤"), "NEAR": (30, 0, 100, "구역 대조에서 빼는 공항 주변"),
    "VIS_M": (3200, 0, 9000, "시정"), "VIS_DEP": (800, 0, 9000, "출발공항 시정"), "CEIL_FT": (500, 0, 5000, "운고"), "CEIL_OK": (1000, 0, 5000, "NOTAM을 생략하는 운고"), "WIND_KT": (25, 1, 100, "바람"), "GUST_KT": (30, 1, 100, "돌풍"),
    "HOURS_AFTER": (2, 0, 6, "교체공항을 보는 시간"), "EXTRA_DISC": (2000, 0, 30000, "DISC 부족 EXTRA"),
    "EPLD_LOW": (2000, 0, 50000, "EPLD가 작을 때"), "EPLD_GAP": (2000, 0, 50000, "EPLD가 클 때"),
    "LBS": (191, 50, 400, "성인 무게"), "LBS_CHD": (112, 10, 400, "아이 무게"), "CURFEW_NEAR_MIN": (30, 0, 180, "커퓨 임박"), "VIS_DROP": (5000, 0, 9000, "낮아지는 시정"),
}
SWITCH = ("good", "altdiff", "epld", "curfewnear", "visdrop", "missed", "act", "memo")
HOLD = {"epld", "memo"}  # 저장한 기준과 관계없이 쉬는 점검(2026-12-27 사용자 요청: EPLD는 보완할 때까지, 항로 비고(NDB 미등재 등)는 계획할 때 이미 보므로 뺌). 다시 켜려면 비우고 index.html의 XR_HOLD도 비움
# 매일이 아니면 시작 시각의 UTC 요일을, 커퓨가 아니라 활주로가 닫히는 것이면 "폐쇄"를 적음. AIP로 확인한 것만 넣음(출처는 LOGIC_RULES.md)
CURFEW = "RKPK 1400-2100\nRKSS 1400-2100\nWBKK 1845-2115 화수 폐쇄\nRCKH 1601-2230\nRCSS 1500-2200"
DAYS = "월화수목금토일"
SEC = ("first", "wx", "notam", "check")
MAX_ADD, MAX_LEN = 30, 500


def curfew(s):
    """"RKPK 1400-2100", "WBKK 1845-2115 화수 폐쇄" 줄들 → ({공항: (시작, 끝)}, 교체공항으로는 쓸 수 있는 공항, {공항: 요일 번호들}, 활주로 폐쇄인 공항). 읽지 못하는 줄이 있으면 ValueError"""
    out, alt, days, shut = {}, set(), {}, set()
    for l in str(s or "").splitlines():
        if not l.strip(): continue
        m = re.fullmatch(r"\s*([A-Z]{4})\s+(\d{4})\s*[-~]\s*(\d{4})Z?(?:\s+([%s]+))?(\s+폐쇄)?(\s+교체\s?가능)?\s*" % DAYS, l.upper())
        if not m or m[1] in out or any(int(t[:2]) > 24 or int(t[2:]) > 59 or int(t) > 2400 for t in (m[2], m[3])) or m[2] == m[3]: raise ValueError(l)
        out[m[1]] = (int(m[2]), int(m[3]))
        if m[4]: days[m[1]] = {DAYS.index(x) for x in m[4]}
        if m[5]: shut.add(m[1])
        if m[6]: alt.add(m[1])
    return out, alt, days, shut


def default(note=""):
    c, alt, days, shut = curfew(CURFEW)
    return {"num": {k: v[0] for k, v in NUM.items()}, "off": set(), "curfew": c, "curfew_alt": alt, "curfew_days": days, "curfew_shut": shut, "add": [], "at": "기본값", "note": [note] if note else []}


def read(body, saved=None):
    """저장된 JSON 글자 → 기준. body가 없으면(한 번도 저장하지 않음) 기본값"""
    r = default()
    if body is None: return r
    try:
        j = json.loads(body)
        if not isinstance(j, dict): raise ValueError
    except (TypeError, ValueError): return default("저장된 검수 기준을 읽지 못해 기본값으로 검수함")
    num = j.get("num") if isinstance(j.get("num"), dict) else {}
    for k, v in num.items():
        if k not in NUM: continue
        d, lo, hi, name = NUM[k]
        if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi: r["num"][k] = v
        else: r["note"].append("검수 기준의 %s 값이 이상해 기본값 %d으로 검수함" % (name, d))
    r["off"] = {x for x in (j.get("off") if isinstance(j.get("off"), list) else []) if x in SWITCH}
    if j.get("curfew") is not None:
        try: r["curfew"], r["curfew_alt"], r["curfew_days"], r["curfew_shut"] = curfew(j["curfew"])
        except ValueError: r["note"].append("검수 기준의 커퓨 시간을 읽지 못해 기본값으로 검수함")
    for x in (j.get("add") if isinstance(j.get("add"), list) else [])[:MAX_ADD]:
        if isinstance(x, dict) and x.get("k") in SEC and str(x.get("t") or "").strip(): r["add"].append((x["k"], " ".join(str(x["t"]).split())[:MAX_LEN]))
    r["at"] = dt.datetime.fromtimestamp(saved, KST).strftime("%m.%d %H:%M KST에 저장한 기준") if saved is not None else "저장한 기준"
    return r
