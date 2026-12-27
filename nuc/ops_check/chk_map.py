"""MOD "Map" 화면용 자료: 좌표로 적힌 공역 NOTAM의 구역 모양과 저장 항로의 지점 좌표를 한 줄로 묶어 저장.
chk_watch.py가 검수할 캡처가 없을 때 chk_fir.py 다음에 부름. 결과는 Supabase entries owner "__firmap__" 한 줄에만 저장.
항로와 지점 좌표는 회사 자료·배포 제한 자료라 파일·로그·저장소에 남기지 않음. NOTAM 원문은 사이트가 data/fir-notams.json에서 읽으므로 넣지 않음"""
import json, os, re, time
import chk_area as A, chk_check as C, chk_fir as F

FMT = "2"            # 계산이나 저장 모양을 바꾸면 올림(다음 실행 때 다시 저장)


HOME = ("RKSI", "RKSS", "RKPK", "RKPC", "RKTN", "RKTU", "RKPU", "RKJB", "RKJJ", "RKNY", "RKPS", "RKTH", "RKJY", "RKNW")  # 근처 구역을 볼 국내공항. 화면은 이 가운데 사용 중인 노선의 공항만 씀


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


def rings(full):
    """SODO 연락 NOTAM의 구역: 금지구역과, "FM OUTSIDE OF PROHIBITED AREA TO 10NM"처럼 적힌 완충구역(금지구역 바깥에서 그 거리까지). 모양을 못 읽으면 Q)의 중심과 반경"""
    S = A.shapes(full); m = re.search(r"BUFFER ZONE [^.]*?OUTSIDE OF[^.]*? TO (\d+(?:\.\d+)?) ?NM", A.text(full))
    out = [(s, "") for s in S] + [(("원", s[1], s[2] + float(m[1])), "buffer") for s in S if m and s[0] == "원"]
    q = re.search(r"Q\)[^)]*?/(\d{4})([NS])(\d{5})([EW])(\d{3})", re.sub(r"\s+", "", full))
    if not out and q: out = [(("원", (A.deg(q[1], 2) * (1 if q[2] == "N" else -1), A.deg(q[3], 3) * (1 if q[4] == "E" else -1)), float(q[5])), "")]
    return out


def away(p, S):
    """공항에서 구역 가장자리까지 NM(안에 있으면 0). 변 위의 점은 A.STEP마다 봄"""
    if any(A.inside(p, s) for s in S): return 0
    d = []
    for s in S:
        if s[0] == "원": d.append(A.dist(p, s[1]) - s[2]); continue
        L = s[1] + s[1][:1] if s[0] == "면" else s[1]; tr = [("", q, "") for q in L]
        d += [A.dist(p, q) - (s[2] if s[0] == "띠" else 0) for q, *_ in A.points(tr)]
    return max(0, min(d))


def build(rmap, j, now, nav):
    routes, P = [], []
    for (d, a), L in sorted(rmap.items()):
        for i, r in enumerate(x for x in L if x["rt"]):
            tr, lack = A.track(r["rt"], d, a, nav) if nav else (None, [])
            if not tr: routes.append({"d": d, "a": a, "n": r["name"], "main": i == 0, "pts": [], "lack": lack}); P.append([]); continue
            routes.append({"d": d, "a": a, "n": r["name"], "main": i == 0, "pts": [[n, *r4(xy)] for n, xy, _ in tr], "lack": lack, "old": sorted({n for n, _, date in tr if date < A.OLD})})
            P.append(A.points(tr))
    areas, bad = [], []; apt = {c: nav[0][c][0][0] for c in HOME if nav and c in nav[0]}
    for e in j["entries"]:
        full = e.get("full") or ""; how = "stop" if F.is_sodo(e) else A.kind(full)
        if not how or not F.is_sodo(e) and not A.COORD.search(A.text(full)) or not F.soon(e, now): continue
        sodo = F.is_sodo(e); K = rings(full) if sodo else [(s, "") for s in A.shapes(full)]; S = [s for s, _ in K]
        if not S:
            if how == "stop" and A.levels(full)[1] >= 240 and not re.search(r"MISSILES MAY BE LAUNCHED", A.text(full)): bad.append("%s %s" % (e["loc"], e["no"]))
            continue
        w = windows(e, now)
        if not w: continue
        lv = A.levels(full); hit = [i for i, p in enumerate(P) if p and lv[1] >= 60 and A.cross(p, p[-1][1], S, lv)]
        areas.append({"l": e["loc"], "n": e["no"], "k": how, "lv": list(lv), "to": e.get("to") or "", "est": bool(e.get("est")), "win": w, "hit": hit, "near": {c: round(d) for c, p in apt.items() for d in [away(p, S)] if d <= A.NEAR} if how == "stop" and e["loc"] == "RKRR" else {}, **({"sodo": F.sodo_text(full)} if sodo else {}),
                      "s": [(["c", r4(s[1]), round(s[2], 2)] if s[0] == "원" else ["p", [r4(p) for p in s[1]]] if s[0] == "면" else ["b", [r4(p) for p in s[1]], round(s[2], 2)]) + ([t] if t else []) for s, t in K]})
    return {"src": j.get("updated") or "", "nav": bool(nav), "routes": routes, "areas": areas, "unread": bad, "locs": j.get("locations") or [], "stale": sorted(j.get("stale") or [])}


def poke(mod, seen, states, log):
    """Settings에서 항로가 새로 저장되었으면 다음 확인 시각을 기다리지 않게 함(1분마다 부름). seen에는 마지막으로 본 저장 시각만 남김"""
    try:
        r = mod.get({"select": "updated_at", "data->>owner": "eq.__fpl__", "order": "updated_at.desc", "limit": "1"}); new = str(r[0]["updated_at"]) if r else ""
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
        j = http("GET", data + "fir-notams.json?t=%d" % now); rmap = mod.routes()
        sig = F.sha(FMT, sorted((k, [r["rt"] for r in L]) for k, L in rmap.items()))
        rows = mod.get({"select": "id,src:data->>src,sig:data->>sig,at:data->>at", "data->>owner": "eq.__firmap__", "order": "created_at"}); old = rows[0] if rows else {}
        if old.get("src") == (j.get("updated") or "") and old.get("sig") == sig and now - float(old.get("at") or 0) < 86400: return 0
        out = dict(build(rmap, j, now, A.load()), at=int(now))
        mod.save_row(old.get("id"), {"owner": "__firmap__", "title": "공역 NOTAM 지도 자료", "img": "-", "src": out["src"], "sig": sig, "at": str(int(now)), "body": json.dumps(out, ensure_ascii=False, separators=(",", ":"))})
        log("공역 지도", len(out["areas"]), "건, 항로에 걸림", sum(bool(a["hit"]) for a in out["areas"]), "건"); return 1
    except Exception as e: log("공역 지도 실패", type(e).__name__, getattr(e, "code", "") or ""); return 0
