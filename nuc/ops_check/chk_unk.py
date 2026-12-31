"""대시보드의 "분류 못 한 NOTAM"에 쓸 자료(2026-12-31 사용자 요청).
- items: 공항·공역 NOTAM 가운데 빼도 되는 내용인지 정해진 규칙으로 판단하지 못한 것. 특이 NOTAM(index.html specialCat)과 항로에 걸린 것, 메일로 받은 것, 이미 확인한 것은 화면이 뺌
- 새 AIP SUP·AMDT의 시행을 미리 알리는 TRIGGER NOTAM은 넣지 않음(사용자 결정 2026-12-31). 폐쇄 등이 적힌 것은 화면의 특이 NOTAM이 따로 봄
결과는 Supabase entries owner "__firhit__", kind "unk" 한 줄. 내용은 공개된 NOTAM뿐이고, 저장된 항로는 대조에만 쓰고 결과·파일·로그에 남기지 않음"""
import hashlib, json, os, re, time
import chk_area as A, chk_check as C, chk_fir as F, chk_sort as K, chk_src as N

SETS, EVERY, AGAIN = ("night", "day", "fir"), 20 * 60, 6 * 3600   # EVERY: 파일이 그대로여도 항로가 바뀌었는지 보는 간격. AGAIN: 결과가 같아도 다시 저장하는 간격(화면이 멈춘 것을 알아보게)
VER = "2"            # 고르는 기준을 바꾸면 올림
TRIG = re.compile(r"TRIGGER NOTAM")
# 절차(SID·STAR·계기접근)를 못 쓴다는 말. 다른 내용(불꽃놀이, 크레인 등)에 섞여 있어도 빼지 않음(2026-12-31 사용자 요청)
_P, _X = r"\b(?:SIDS?|STARS?|IAP|IAC|(?:FLT|FLIGHT|INSTR|INSTRUMENT|APCH|APPROACH|DEPARTURE|ARRIVAL|DEP|ARR) (?:PROC|PROCEDURES?|ROUTES?))\b", r"\b(?:U/S|UNSERVICEABLE|NOT (?:AVBL|AVAILABLE|AUTHORI[SZ]ED|USABLE)|UNAVBL|UNAVAILABLE|UNUSABLE|SUSPENDED|WITHDRAWN|DO NOT USE)(?!\w)"
PROC = re.compile(r"%s[^.;]{0,120}%s|%s[^.;]{0,60}%s" % (_P, _X, _X, _P))
RVR = re.compile(r"\bRVR\b|TRANSMISSOMETER")
# 공역에서 빼도 되는 내용. 좌표 대조(chk_fir)와 이름 대조(Claude)를 거치고 남은 것에만 씀
FDROP = [(n, re.compile(p)) for n, p in [
    ("무인기·기구·VFR·군", r"UNMANNED|DRONE|\bUA[SV]?\b|BALLOON|PARACHUT|\bPJE\b|GLIDER|KITE|FIREWORK|MODEL ACFT|LASER|AERIAL (?:SURVEY|PHOTO)|SEARCHLIGHT|\bALL VFR ACFT\b|APPLIES ONLY TO THE MIL"),
    ("장애물", r"\bOBST|\bCRANE"),
    ("흐름 관리", r"FLOW|MINUTES? (?:IN )?TRAIL|\bMIT\b|SEPARATION|CTOT|SLOT"),
    ("태평양 횡단 트랙", r"^\(?TDM TRK|^(?:EAST|WEST)BOUND PACOTS"),
    ("태국 VIP 항로", r"UPGRADED TO PINK AWY"),
    ("인공강우·곡예·헬기장", r"WATER SPRAY|RAINMAKING|AEROBATIC|ACROBATIC|NIL AIRAC|HELIPORT"),
]]


def qcode(full):
    m = re.search(r"Q\)\s*\w{4}\s*/\s*Q(\w{2})(\w{2})", full); return (m[1], m[2]) if m else ("--", "--")


def trig(b): return bool(TRIG.search(b[:60]))


def airport(e):
    """공항 NOTAM을 빼도 되는 이유. 모르겠으면 빈칸. Q코드만 보고 빼지 않고 본문을 읽음.
    폐쇄·접근·절차 등 중요한 종류(kind_of, PROC)는 빼지 않고 보냄. 특이 NOTAM에 나오는 것은 화면이 빼므로, 여기서 빼면 양쪽 모두에서 사라질 수 있음(2026-12-31)"""
    f = e.get("full") or ""; b = C.body(f)
    if not b: return ""                   # 본문을 읽지 못하면 그대로 보여 줌
    if C.light_only(f): return "무관한 등화"
    if C.par_only(f): return "PAR"
    if trig(b): return "TRIGGER"
    if C.known("*", e["loc"], f): return "이미 아는 것"
    k = C.kind_of(f)
    if k == "최저치" and RVR.search(b): return "RVR 장비"   # 대시보드 특이 NOTAM에서도 빼는 것
    return "" if k or PROC.search(b) else K.why(f, b)


def fir(e, rt):
    """공역 NOTAM을 빼도 되는 이유. 모르겠으면 빈칸. rt는 저장된 항로를 모두 이은 것"""
    f = e.get("full") or ""; b = A.text(f); s, _ = qcode(f)
    if not b: return ""
    if F.is_sodo(e) or F.atc(e) or F.gnss(e) or F.ash(e): return "항로 대조에서 다룸"
    if C.known("*", e["loc"], f): return "이미 아는 것"
    if s == "KK" or re.match(r"CHECKLIST|CNL", b): return "목록·취소"
    if re.match(r"\s*OBST", b) or s in ("OL", "OB") and re.search(r"OBST|CRANE|MAST|TOWER|ANTENNA|BUILDING|BLDG|TURBINE", b): return "장애물"
    if C.on_route(rt, f): return "항로 대조에서 다룸"
    if s[0] == "N" and re.search(r"U/S|LIMITED|UNUSABLE|NOT AVBL|WITHDRAWN|MAINT", b): return "항행시설"
    if trig(C.body(f)): return "TRIGGER"
    k, lv = A.kind(f), A.levels(f)
    if k and A.COORD.search(b):           # 좌표로 적힌 구역: 모양을 읽었으면 항로와 대조했고, 못 읽은 높은 구역은 "구역 모양을 읽지 못함"으로 이미 알림
        return "낮은 구역" if lv[1] < 60 else "좌표 대조" if A.shapes(f) else "모양 못 읽음" if k == "stop" and lv[1] >= 240 else "활동" if k == "check" else ""
    n = next((n for n, p in FDROP if p.search(b)), "")
    if n: return n
    if s in ("RD", "RR", "RP", "RT", "RA", "RM", "RO", "WM", "WE") and re.search(r"\bACT\b|ACTIVATED|HR OF OPS|HOURS OF OPERATION", b): return "이름만 적힌 구역"   # 하루 2건쯤이라 넣지 않기로 함(사용자 결정 2026-12-31)
    return "다른 항공로" if s in ("AR", "AN", "AP", "AX", "AT") and re.search(r"(?<![A-Z0-9])[A-Z]{1,2}\d{1,3}(?![A-Z0-9])", b) else ""


def build(J, rmap, now):
    """J = {"night","day","fir": 자료} → 저장할 내용. 끝난 것은 뺌(시작 전인 것은 화면이 고름)"""
    rt = " ".join(r["rt"] for L in rmap.values() for r in L if r["rt"]); items, had = [], set()
    for name in ("fir", "night", "day"):  # 공항 수집분에서 공역 자료로 옮긴 것(chk_src.dual)은 공역으로 봄
        for e in J[name]["entries"]:
            f, k = e.get("full") or "", (e["loc"], e["no"]); t = C.ts(e.get("to"))
            if not f or k in had or t and t <= now and not e.get("est"): continue
            had.add(k)
            if fir(e, rt) if name == "fir" else airport(e): continue
            x = {"loc": e["loc"], "no": e["no"], "from": e.get("from") or "", "to": e.get("to") or "", "est": bool(e.get("est")), "seen": e.get("seen") or "", "e": e.get("e") or "", "full": f[:6000]}
            items.append(dict(x, fir=name == "fir", key=K.key("FIR" if name == "fir" else e["loc"], C.body(f) or f)))
    return {"items": sorted(items, key=lambda x: (x["loc"], x["no"]))}


def tick(mod, site, mark, log, now=None):
    """1분마다 부름. NOTAM 파일이 그대로면 EVERY마다만 봄. 실패하면 다음 1분에 다시 하고, 기록은 처음 한 번만"""
    now = now or time.time(); st = {}
    try:
        with open(mark, encoding="utf-8") as f: st = json.load(f)
    except (OSError, ValueError): pass
    def save(**k):
        st.update(k)
        with open(mark, "w", encoding="utf-8") as f: json.dump(st, f)
    try:
        def mt(k):
            try: return os.stat(os.path.join(N.DIR, k + "-notams.json")).st_mtime_ns
            except OSError: return 0
        t = [mt(k) for k in SETS]
        if t == st.get("t") and not st.get("fail") and now - st.get("ran", 0) < EVERY: return 0
        J = {}
        for k in SETS:                    # 합친 파일이 없거나 오래됐으면 사이트 파일
            J[k] = N.local(k, now) or site(k)
        J["fir"] = N.dual(J["fir"], J.get); rmap = mod.routes()               # 여러 공역에 걸린 것은 공역마다 남겨 두고(사용 중인 공역이 어느 것이든 나오게) 화면이 key로 묶음
        if not rmap:                      # 항로 없이는 공역을 가릴 수 없음
            if not st.get("noroute"): log("분류 못 한 NOTAM 고르지 않음(저장된 항로 없음)")
            save(t=t, ran=now, noroute=1, fail=0); return 0
        out = build(J, rmap, now); sig = hashlib.sha256((VER + json.dumps(out, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()[:16]
        if sig == st.get("sig") and not st.get("fail") and now - st.get("at", 0) < AGAIN: save(t=t, ran=now, noroute=0); return 0
        rows = mod.get({"select": "id,kind:data->>kind", "data->>owner": "eq.__firhit__", "order": "created_at"}); rid = next((r["id"] for r in rows if r.get("kind") == "unk"), None)
        mod.save_row(rid, {"owner": "__firhit__", "kind": "unk", "title": "분류 못 한 NOTAM", "img": "-", "at": str(int(now)), "body": json.dumps(dict(out, at=int(now)), ensure_ascii=False, separators=(",", ":"))})
        if sig != st.get("sig"): log("분류 못 한 NOTAM", len(out["items"]), "건")
        save(t=t, ran=now, sig=sig, at=now, fail=0, noroute=0); return 1
    except Exception as e:
        if not st.get("fail"): log("분류 못 한 NOTAM 저장 실패", type(e).__name__, getattr(e, "code", "") or "")
        save(fail=1); return 0
