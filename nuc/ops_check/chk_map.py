"""MOD "Map" 화면용 자료: 좌표로 적힌 공역 NOTAM의 구역 모양과 저장 항로의 지점 좌표를 한 줄로 묶어 저장.
chk_watch.py가 검수할 캡처가 없을 때 chk_fir.py 다음에 부름. 결과는 Supabase entries owner "__firmap__" 한 줄에만 저장.
항로와 지점 좌표는 회사 자료·배포 제한 자료라 파일·로그·저장소에 남기지 않음. NOTAM 원문은 사이트가 data/fir-notams.json에서 읽으므로, 아직 그 파일에 없는 것(raw)만 넣음"""
import json, math, os, re, time
import chk_area as A, chk_check as C, chk_fir as F, chk_src as N

FMT = "11"            # 계산이나 저장 모양을 바꾸면 올림(다음 실행 때 다시 저장)


HOME = ("RKSI", "RKSS", "RKPK", "RKPC", "RKTN", "RKTU", "RKPU", "RKJB", "RKJJ", "RKNY", "RKPS", "RKTH", "RKJY", "RKNW")  # 늘 볼 국내공항. Settings 노선에 저장된 공항은 따로 더함(Mod.settings). 화면은 사용 중인 노선의 공항만 씀
# 본문에 이름으로 적힌 공항. 도시·FIR 이름(KAOHSIUNG CITY, FUKUOKA FIR)과 섞이지 않게 바로 뒤에 AIRPORT·AD·CTR 같은 말이 있을 때만 공항으로 봄
NAMES = {"ROAH": "NAHA", "RKPK": "GIMHAE|BUSAN", "RKSI": "INCHEON", "RKSS": "GIMPO", "RKPC": "JEJU", "RKPU": "ULSAN", "RKTU": "CHEONGJU", "RJCC": "NEW CHITOSE|SHIN-?CHITOSE|CHITOSE", "RJEC": "ASAHIKAWA", "RJSS": "SENDAI", "RJFF": "FUKUOKA", "RJFU": "NAGASAKI", "RJFK": "KAGOSHIMA", "RJOM": "MATSUYAMA", "RJOT": "TAKAMATSU", "RJBB": "KANSAI", "RJGG": "CHUBU|CENTRAIR", "RJAA": "NARITA", "RJTT": "HANEDA|TOKYO", "RJNS": "SHIZUOKA", "ZGGG": "GUANGZHOU|BAIYUN", "ZGSZ": "SHENZHEN|BAOAN", "ZGDY": "ZHANGJIAJIE|HEHUA", "ZGHA": "CHANGSHA|HUANGHUA", "ZHHH": "WUHAN|TIANHE", "ZSQD": "QINGDAO|JIAODONG", "ZSYT": "YANTAI|PENGLAI", "ZSJN": "JINAN|YAOQIANG", "ZYYJ": "YANJI", "ZYCC": "CHANGCHUN|LONGJIA", "ZYTX": "SHENYANG|TAOXIAN", "ZLXY": "XIAN|XI'AN|XIANYANG", "VHHH": "HONG KONG|HONGKONG|CHEK LAP KOK", "VMMC": "MACAO|MACAU", "RCTP": "TAOYUAN", "RCSS": "SONGSHAN|SUNGSHAN", "RCKH": "KAOHSIUNG", "VVCR": "CAM RANH", "VVDN": "DA NANG|DANANG", "VVPB": "PHU BAI", "VVTS": "TAN SON NHAT|TANSONNHAT", "VTBS": "SUVARNABHUMI", "VTBD": "DON MUEANG|DON MUANG", "VTBU": "U-?TAPAO", "VTCC": "CHIANG MAI", "VLVT": "VIENTIANE|WATTAY", "RPVM": "MACTAN(?:[- ]CEBU)?|CEBU", "RPSP": "BOHOL|PANGLAO", "RPMD": "DAVAO", "RPLL": "MANILA|NINOY AQUINO|NAIA", "RPLC": "CLARK", "WADD": "BALI|DENPASAR|NGURAH RAI", "WADL": "LOMBOK", "WARR": "SURABAYA|JUANDA", "WAAA": "MAKASSAR|HASANUDDIN", "WBKK": "KOTA KINABALU", "WBSB": "BRUNEI", "PGUM": "GUAM", "PGSN": "SAIPAN"}
PLACE = r"(?:[ /]+(?:INTL|INTERNATIONAL))?[ (/]*(?:AIRPORT|ARPT|AP|AD|AERODROME|CTR|ATZ|CONTROL ZONE)\b"


def windows(e, now):
    """앞으로 F.DAYS일의 적용 시간 [[시작, 끝]] (초). 유효 여부는 시작·끝, D)의 시각, 날짜가 바뀔 때만 달라지므로 그 시각들만 봄(chk_fir.windows와 같은 결과, 수백 건이라 5분마다 보면 느림)"""
    s, t = C.ts(e.get("from")), C.ts(e.get("to")); full = e.get("full") or ""; a, b = int(now // 300 * 300), int(now // 300 * 300) + F.DAYS * 86400
    d = re.search(r"\bD\)(.*?)\bE\)", full, re.S); hm = {0} | {int(x[:2]) * 60 + int(x[2:]) for x in re.findall(r"(?<!\d)\d{4}(?!\d)", d[1] if d else "") if int(x[:2]) <= 24 and int(x[2:]) < 60}
    cut = {a, b} | {int(x) for x in (s, t) if x and a < x < b} | {x for g in range(a // 86400, b // 86400 + 1) for m in hm for x in [g * 86400 + m * 60] if a < x < b}
    cut, out = sorted(cut), []
    for x, y in zip(cut, cut[1:]):
        if not C.active(e, x): continue
        if out and x - out[-1][1] <= 60: out[-1][1] = y  # 2359에 끝나고 0000에 시작하는 것은 이어진 것
        else: out.append([x, y])
    return out


def r4(p): return [round(p[0], 4), round(p[1], 4)]


def spots(full, how):
    """위치만 적히고 반경이 원문에 없는 공역 NOTAM → (종류, 적힌 지점 모두). 화면에서 "기타"로 점만 찍음(2026-12-27 사용자: 종류로 고르지 않고 반경 없는 것 모두).
    장애물·시설 NOTAM은 kind에서 빠지므로 부르지 않음. 거리나 반경이 적혔는데 모양을 못 읽은 것은 ("", [])"""
    b = A.text(full); P = []; q = re.search(r"Q\)\s*\w{4}\s*/\s*Q(\w{2})", full or "")
    if re.search(A.SIZE, b): return "", []
    for m in A.COORD.finditer(b):
        g = m.groups(); la, ns, lo, ew = g[:4] if g[0] else (g[5], g[4], g[7], g[6]); p = r4((A.deg(la, 2) * (1 if ns == "N" else -1), A.deg(lo, 3) * (1 if ew == "E" else -1)))
        if p not in P: P.append(p)
    return {"WP": "낙하산", "WL": "기구", "WW": "화산", "WU": "무인기", "WM": "미사일"}.get(q[1] if q else "", "위험·제한구역" if how == "stop" else "활동"), P


def volcano(full):
    """화산 NOTAM의 이름과 경보 단계(예: "TAAL 화산 · 경보 1단계"). 원문에 없는 것은 적지 않음"""
    b = A.text(full); n = re.search(r"\b([A-Z][A-Z'-]+) VOLCANO\b", b) or re.search(r"\bVOLCANO ([A-Z][A-Z'-]+)\b(?= ?\(| \d)", b); v = re.search(r"\bALERT (?:LVL|LEVEL) ?(\d)\b", b)
    return " · ".join(([n[1] + " 화산"] if n else []) + (["경보 %s단계" % v[1]] if v else []))


def rings(full):
    """SODO 연락 NOTAM의 구역: 금지구역과, "FM OUTSIDE OF PROHIBITED AREA TO 10NM"처럼 적힌 완충구역(금지구역 바깥에서 그 거리까지). 모양을 못 읽으면 Q)의 중심과 반경"""
    S = A.shapes(full); m = re.search(r"BUFFER ZONE [^.]*?OUTSIDE OF[^.]*? TO (\d+(?:\.\d+)?) ?NM", A.text(full))
    out = [(s, "") for s in S] + [(("원", s[1], s[2] + float(m[1])), "buffer") for s in S if m and s[0] == "원"]
    q = re.search(r"Q\)[^)]*?/(\d{4})([NS])(\d{5})([EW])(\d{3})", re.sub(r"\s+", "", full))
    if not out and q: out = [(("원", (A.deg(q[1], 2) * (1 if q[2] == "N" else -1), A.deg(q[3], 3) * (1 if q[4] == "E" else -1)), float(q[5])), "")]
    return out


def exc(full):
    """원문에 적힌 예외 조건(항공기나 항공로를 빼는 것만). 판단하지 않고 그대로 보여 줌. 대체 항로를 안내하는 문장의 예외(AS FLW EXC …)는 구역의 예외가 아니라 뺌"""
    L = [re.sub(r"^([^()]*)\).*", r"\1", m[0]).strip(" .,:;-") for m in re.finditer(r"(?<!AS FLW )\bEXC(?:EPT|LUDING|LUDE|L)?\b.{5,170}?(?= ?(?:$|\.(?!\d)|\b\d{1,2}\. ?[A-Z]| - |\(\w\)|\bRMK\b|\bATC WILL\b))", A.text(full))]
    return " / ".join(x for x in L if re.search(r"\b(?:ACFT|AIRCRAFT|FLT|FLIGHTS?|IFR|VFR|ATS RTE|AWY)\b", x))[:300]


def tag(full):
    """구역을 거르지 않고 구분만 적음(2026-12-27 사용자 요청). ifr = IFR 항공기는 제외한다고 조건 없이 적힌 것, vfr = 시계비행에만 요청하는 것, mil = 군용기에만 해당하는 것.
    "EXC IFR ACFT WITH ATC CLEARANCE"처럼 조건이 붙거나 "WILL NOT CLEAR NON-PARTICIPATING IFR FLT"처럼 IFR에 영향이 있는 것은 ifr이 아님"""
    b = A.text(full); fl = r"(?:ACFT|AIRCRAFT|FLT|FLTS|FLIGHTS?|TRAFFIC|TFC|OPS)"; end = r"(?= ?(?:$|\)|;|\.(?!\d)|\d{1,2}\. ?[A-Z]|- |RMK\b))"
    if re.search(r"(?:\bEXC(?:EPT|LUDING|L)?|\bNOT (?:APPLICABLE|APPLY|APPLIED) (?:TO|FOR)|\bNOT AFFECT(?:ING)?)(?: FOR)?(?: ALL)? IFR " + fl + end, b): return "ifr"
    if re.search(r"\bALL VFR ACFT\b|\bAPPL(?:Y|IES|ICABLE|IED) (?:ONLY (?:TO|FOR)|(?:TO|FOR) ONLY) VFR " + fl + end, b): return "vfr"
    return "mil" if re.search(r"APPLIES ONLY TO THE MIL", b) else ""


def other(full):
    """항로 대조(chk_area.kind)에서는 빼지만 지도에는 보일 구역: 기구 띄우기, 시계비행·군용기에만 해당하는 공역. 시설·장애물 NOTAM은 아님"""
    return bool(re.search(r"Q\)\s*\w{4}\s*/\s*Q(?:WL|R|W|XX)", full or ""))


def cut(P):
    """항로 점을 50개씩 묶고 묶음마다 둘레를 붙임. 멀리 있는 구역을 빨리 거르기 위함(구역 수백 건 × 항로 수십 개)"""
    out = []
    for i in range(0, len(P), 50):
        L = P[i:i + 50]; la, lo = [x[0][0] for x in L], [x[0][1] for x in L]; out.append((min(la), max(la), min(lo), max(lo), L))
    return out


def over(G, total, S):
    """고도와 관계없이 항로가 지나는지: 2 = 공항 30NM 밖에서 지남, 1 = 공항 30NM 안에서만 지남, 0 = 안 지남"""
    box, out = [], 0
    for s in S:
        L, r = ([s[1]], s[2]) if s[0] == "원" else (s[1], s[2] if s[0] == "띠" else 0)
        r = r / 60 + 0.01; w = r / max(0.2, math.cos(math.radians(max(abs(p[0]) for p in L)))); box.append((min(p[0] for p in L) - r, max(p[0] for p in L) + r, min(p[1] for p in L) - w, max(p[1] for p in L) + w))
    for a0, a1, o0, o1, L in G:
        N = [(s, b) for s, b in zip(S, box) if b[0] <= a1 and b[1] >= a0 and b[2] <= o1 and b[3] >= o0]
        for p, d, _ in L if N else ():
            if any(a <= p[0] <= b and c <= p[1] <= f and A.inside(p, s) for s, (a, b, c, f) in N):
                if min(d, total - d) >= A.NEAR: return 2
                out = 1
    return out


def pacots(e):
    """태평양 횡단 항로(PACOTS, 동쪽·서쪽 방향) 안내. 본문이 이 말로 시작하는 것만. 다른 구역 NOTAM이 본문 중간에 PACOTS를 언급한 것은 아님"""
    return e["loc"] == "RJJJ" and A.text(e.get("full")).startswith(("EASTBOUND PACOTS", "WESTBOUND PACOTS"))


def bkk_cdr(e):
    """방콕 FIR(VTBB)의 조건부 항로(CDR) 사용 안내. 구역(좌표)이나 위험·제한구역, 폐쇄가 함께 적힌 것은 아님"""
    full = e.get("full"); b = A.text(full)
    return e["loc"] == "VTBB" and bool(re.search(r"\bCDR ?\d*\b|\bCONDITIONAL ROUTES?\b", b)) and not A.COORD.search(b) and A.kind(full) != "stop" and not re.search(r"\bCLSD\b|\bCLOSED\b|\bCLOSURE\b|\bSUSPENDED\b", b)


def notice(full, how):
    """좌표 없이 공항 이름만 적힌 NOTAM 가운데 막힌 공역이 아니라 절차나 변경을 글로 알리는 것(흐름 관리, 비행계획 작성 절차, AIP 개정 안내, 태평양 횡단 항로 등).
    2026-12-31 사용자 결정으로 지도 목록에서 뺌. 위험·제한구역, 활동(Q줄이 W·R), 임시로 막거나 따로 떼어 두거나 닫은 공역은 아님"""
    if how == "stop" or re.search(r"Q\)\s*\w{4}\s*/\s*Q[WR]", full or ""): return False
    return not re.search(r"\bPINK AWY\b|\bAIRSPACE (?:RESERV\w*|UPGRADED|CLOSED|CLSD|BLOCKED)|\bTEMPO (?:RESTRICTED|DANGER|PROHIBITED|RESERVED)|\bCLSD\b|\bCLOSED\b", A.text(full))


def named(full, ports):
    """본문에 ICAO 코드나 공항 이름으로 언급된 공항"""
    b = A.text(full); W = set(re.findall(r"\b[A-Z]{4}\b", b))
    return sorted(c for c in ports if c in W or c in NAMES and re.search(r"\b(?:%s)%s" % (NAMES[c], PLACE), b))


def build(rmap, j, now, nav, more=(), alts=None):
    """alts = Settings의 교체공항 항로 {(내리는 공항, 교체공항): {rt, lo, hi}}(chk_watch.py alts). routes 뒤쪽에 alt 표시를 붙여 넣고, 순항 고도는 저장된 비고의 고도를 씀(Check 검수의 alt_area와 같은 계산). 못 읽었으면 None"""
    routes, P, fl = [], [], {}
    for (d, a), L in sorted(rmap.items()):
        for i, r in enumerate(x for x in L if x["rt"]):
            tr, lack = A.track(r["rt"], d, a, nav) if nav else (None, [])
            if not tr: routes.append({"d": d, "a": a, "n": r["name"], "main": i == 0, "pts": [], "lack": lack}); P.append([]); continue
            routes.append({"d": d, "a": a, "n": r["name"], "main": i == 0, "pts": [[n, *r4(xy)] for n, xy, _ in tr], "lack": lack, "old": sorted({n for n, _, date in tr if date < A.OLD})})
            P.append(A.points(tr))
    for (d, a), r in sorted((alts or {}).items()):
        tr, lack = A.track(r["rt"], d, a, nav) if nav else (None, [])
        fl[len(P)] = (r.get("lo"), r.get("hi") or 410); P.append(A.points(tr) if tr else [])
        routes.append({"d": d, "a": a, "n": "", "alt": 1, "main": False, "pts": [[n, *r4(xy)] for n, xy, _ in tr or []], "lack": lack, "old": sorted({n for n, _, date in tr or [] if date < A.OLD})})
    G = [cut(p) for p in P]; areas, bad = [], []; want = {*HOME, *more, *(c for k in rmap for c in k)}; apt = {c: nav[0][c][0][0] for c in sorted(want) if nav and c in nav[0]}
    for e in j["entries"]:
        full = e.get("full") or ""; how = "stop" if F.is_sodo(e) else A.kind(full); how = how or ("check" if other(full) else "")
        if not F.soon(e, now) or pacots(e) or bkk_cdr(e): continue  # PACOTS, VTBB의 CDR: 2026-12-30 사용자 요청으로 지도에서 뺌
        sodo = F.is_sodo(e); men = named(full, want); xy = A.COORD.search(A.text(full)); K = rings(full) if sodo else [(s, "") for s in A.shapes(full)] if xy and (how or men) else []; S = [s for s, _ in K]
        if men and not S and notice(full, how): men = []
        pt, dots = spots(full, how) if xy and not S and how else ("", [])
        if not S and not men and not dots:
            if not how or not xy: continue
            bad.append("%s %s" % (e["loc"], e["no"]))
            continue
        w = windows(e, now)
        if not w: continue
        lv = A.levels(full); nr = {c: 0 for c, p in apt.items() if any(A.inside(p, s) for s in S)}; how = how or "info"
        way = {i: v for i, p in enumerate(P) if p for v in [over(G[i], p[-1][1], S)] if v}  # A.cross에 걸리는 항로는 모두 way 2에 듦
        hit = [i for i, v in way.items() if v == 2 and lv[1] >= 60 and A.cross(P[i], P[i][-1][1], S, lv, *fl.get(i, ()))]
        areas.append({"l": e["loc"], "n": e["no"], "k": how, "lv": list(lv), "to": e.get("to") or "", "est": bool(e.get("est")), "win": w, "hit": hit, "near": nr, **({"men": men} if men else {}), **({"pt": pt} if dots else {}), **({"txt": x} if pt == "화산" and (x := volcano(full)) else {}), "low": [i for i, v in way.items() if v == 2 and i not in hit], "apr": [i for i, v in way.items() if v == 1], **({"sodo": F.sodo_text(full)} if sodo else {}), **({"tag": x} if (x := tag(full)) else {}), **({"exc": x} if (x := exc(full)) else {}),
                      "s": [(["c", r4(s[1]), round(s[2], 2)] if s[0] == "원" else ["p", [r4(p) for p in s[1]]] if s[0] == "면" else ["b", [r4(p) for p in s[1]], round(s[2], 2)]) + ([t] if t else []) for s, t in K] + [["d", p] for p in dots]})
    return {"src": j.get("updated") or "", "nav": bool(nav), "alt": alts is not None, "routes": routes, "areas": areas, "apts": sorted(apt), "unread": bad, "locs": j.get("locations") or [], "stale": sorted(j.get("stale") or [])}


def extra(out, j, site):
    """지도에 담았지만 배포된 사이트 파일에 아직 없거나 내용이 다른 NOTAM의 원문 {"FIR:번호": 원문}. 사이트를 못 읽었으면 비움"""
    if site is None or site is j: return {}
    have = {(e["loc"], e["no"]): e.get("full") for e in site["entries"]}; want = {(a["l"], a["n"]) for a in out["areas"]} | {tuple(x.split(" ", 1)) for x in out["unread"]}
    return {"%s:%s" % (e["loc"], e["no"]): e["full"] for e in j["entries"] if (e["loc"], e["no"]) in want and have.get((e["loc"], e["no"])) != e.get("full")}


def poke(mod, seen, states, log):
    """Settings에서 노선이나 항로가 새로 저장되었으면 다음 확인 시각을 기다리지 않게 함(1분마다 부름). seen에는 마지막으로 본 저장 시각만 남김"""
    try:
        r = mod.get({"select": "updated_at", "data->>owner": "eq.__fpl__", "order": "updated_at.desc", "limit": "1"}); new = (str(r[0]["updated_at"]) if r else "") + " " + mod.settings()[0]
        try:
            with open(seen) as f: old = f.read()
        except OSError: old = None
        if new == old: return 0
        for p in states if old is not None else ():
            if os.path.exists(p): os.remove(p)
        with open(seen, "w") as f: f.write(new)
        return 1
    except Exception as e: log("항로 변경 확인 실패", type(e).__name__, getattr(e, "code", "") or ""); return 0


def tick(mod, http, url, data, state, log, now=None):
    """chk_fir.tick과 같은 간격. 수집·항로가 바뀌었거나 하루가 지났으면 다시 저장. 실패해도 다른 일에는 영향 없음"""
    now = now or time.time()
    try:
        if now - os.path.getmtime(state) < F.EVERY: return 0
    except OSError: pass
    with open(state, "w") as f: f.write("")
    try:
        j, site = N.take("fir", lambda: http("GET", data + "fir-notams.json?t=%d" % now), now); j = N.dual(j, lambda k: N.take(k, lambda: http("GET", data + k + "-notams.json?t=%d" % now), now)[0]); rmap = mod.routes(); alts = mod.alts(); more = {c for c in mod.settings()[1] if re.fullmatch(r"[A-Z]{4}", c)}
        sig = F.sha(FMT, sorted(more), sorted((k, [r["rt"] for r in L]) for k, L in rmap.items()), None if alts is None else sorted((k, sorted(r.items(), key=str)) for k, r in alts.items()), N.sig(j))
        rows = mod.get({"select": "id,src:data->>src,sig:data->>sig,at:data->>at", "data->>owner": "eq.__firmap__", "order": "created_at"}); old = rows[0] if rows else {}
        if old.get("src") == (j.get("updated") or "") and old.get("sig") == sig and now - float(old.get("at") or 0) < 86400: return 0
        out = dict(build(rmap, j, now, A.load(), more, alts), at=int(now)); out["raw"] = extra(out, j, site)
        mod.save_row(old.get("id"), {"owner": "__firmap__", "title": "공역 NOTAM 지도 자료", "img": "-", "src": out["src"], "sig": sig, "at": str(int(now)), "body": json.dumps(out, ensure_ascii=False, separators=(",", ":"))})
        log("공역 지도", len(out["areas"]), "건, 항로에 걸림", sum(bool(a["hit"]) for a in out["areas"]), "건"); return 1
    except Exception as e: log("공역 지도 실패", type(e).__name__, getattr(e, "code", "") or ""); return 0
