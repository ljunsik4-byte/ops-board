"""검수가 끝난 뒤 새로 나온 NOTAM을 아직 출발 전인 편과 다시 대조함(2026-12-31 사용자 요청). chk_watch.py가 검수할 캡처가 없을 때 1분마다 부름.
- 알리는 것: 특이 NOTAM(폐쇄, 접근시설, 최저치에 영향이 있는 등화, 절차, 운영시간, 최저치)과 공역 제한(위험구역, 폐쇄, 고도 제한, 관제 장애). 흐름 관리는 대시보드 "항로 · FIR"과 같이 빼고, 다음 검수에서 봄. 고르고 재확인하는 기준은 검수와 같은 코드(chk_check.py)를 그대로 씀
- 새것: 검수할 때의 자료에 없던 번호이면서 내용도 처음인 것. 번호만 바뀐 대체본은 빼되, 기간이 바뀌어 편 시간에 새로 걸리면 알림
- 저장: 편과 알림은 Supabase 한 줄(owner "__firhit__", kind "late")에만. 이 PC의 late 폴더에는 공개된 NOTAM(검수할 때의 자료)과 다음 확인 시각만 둠. 편 자료는 파일이나 로그에 남기지 않음"""
import json, os, re, shutil, tempfile, time
import chk_area as A, chk_check as C, chk_fir as R, chk_src as N, chk_sort as S

SETS = ("night", "day", "fir")
GAP = 5 * 60         # Claude를 부른 뒤 다시 부르기까지 기다리는 초(새 NOTAM이 잇달아 들어와도 묶어서 봄)
AGAIN = 10 * 60      # 실패하면 이만큼 뒤에 다시. 합친 자료가 없을 때 사이트 자료를 보는 간격도 같음
TRIES = 3            # 이만큼 실패하면 재확인하지 못했다고 표시하고 알림(출발 전에 모르고 지나가지 않게)
HOLD = 12 * 3600     # 출발하고 이만큼 지난 알림은 지움
ROW = ("loc", "no", "from", "to", "est", "full")
KEEP = ("flt", "dep", "arr", "dn", "an", "rte", "cd", "t0", "t1", "altn", "altn_null", "extra")


FLOW = re.compile(r"^(?:TRIGGER NOTAM\W+)?(?:AIR TRAFFIC )?FLOW (?:CTL|CONTROL|MANAGEMENT|MGMT|RESTRICTION)|\bEXP DEP CLR TIME\b|\b(?:EDCT|CTOT)\b")


def key(e, fir=False): return S.key("FIR" if fir else e["loc"], C.body(e.get("full")))


def used(f): return {x for x in (f["dep"], f["arr"], *f["altn"]) if x}


class Base:
    """검수할 때 이미 있던 NOTAM"""
    def __init__(self, d):
        self.has = {k: bool(d.get(k)) for k in ("apt", "fir")}; self.no, self.by = set(), {}
        for k in ("apt", "fir"):
            for e in d.get(k) or []: self.no.add((e["loc"], e["no"])); self.by.setdefault(key(e, k == "fir"), []).append(e)

    def new(self, e, T, fir=False):
        """처음 보는 것이면 True. T는 편이 그 공항이나 공역을 쓰는 시각들"""
        old = self.by.get(key(e, fir), []) if C.body(e.get("full")) else []
        if not old: return (e["loc"], e["no"]) not in self.no   # 출처가 바뀌어 같은 번호의 표기만 달라진 것은 새것이 아님
        if any(b["no"] == e["no"] for b in old): return False
        on = [t for t in T if C.active(e, t)]
        return bool(on) and not any(all(C.active(b, t) for t in on) for b in old)


def times(f, apt=None):
    if apt: return C.spans(f, apt)
    return list(range(int(f["t0"]), int(f["t1"] or f["t0"]) + C.HOURS_AFTER * 3600 + 1, 300))


def special(e):
    """특이 NOTAM일 수 있어 자세히 볼 것"""
    f = e.get("full") or ""; b = C.body(f)
    if not b or C.light_only(f) or C.par_only(f) or C.trigger_info(f) or C.known("", e["loc"], f): return False
    return bool(C.kind_of(f) or C.sup_only(f) or not S.why(f, b) and (S.RISK.search(b) or S.QBAD.search(f)))


def told(e, mails):
    """메일 정리에 같은 공항, 같은 번호로 이미 있는 것"""
    return any(e["no"] in re.findall(C.NO, str(m.get("no") or "")) and e["loc"] in {C.icao(c) or c for c in m.get("apts") or []} for m in mails)


def find(F, base, apt, fir):
    """(새로 나온 공항 NOTAM, 새로 나온 공역 NOTAM)"""
    a, r = [], []
    for e in apt if base.has["apt"] else ():
        T = [t for f in F for t in C.spans(f, e["loc"])]
        if T and any(C.active(e, t) for t in T) and special(e) and base.new(e, T): a.append(e)
    T = sorted({t for f in F for t in times(f)}) if F else []
    for e in fir if base.has["fir"] and T else ():
        s, x, f = C.ts(e.get("from")), C.ts(e.get("to")), e.get("full")
        if not f or (s and s > T[-1]) or (x and x < T[0] and not e.get("est")) or C.known("", e["loc"], f) or C.cdr_only(f) or C.rep_only(f) or FLOW.search(C.body(f)) and not R.atc(e) or C.amdt_trigger(f): continue
        if base.new(e, T, True): r.append(e)
    return a, r


def outage(F, new, pairs, routes, nav):
    """관제 레이더·통신·업무가 멈춘 공역을 지나는 편"""
    L = [(d, a, r["name"], r["rt"]) for (d, a), v in (routes or {}).items() for r in v if r["rt"]]; out = []
    for e in new:
        w = R.atc(e); P = set(R.atc_pairs(e, L, nav, pairs)) if w else ()
        fl = [f for f in F if "%s-%s" % (f["dep"], f["arr"]) in P and any(C.active(e, t) for t in range(int(f["t0"]), int(f["t1"] or f["t0"]) + 1, 300))]
        if fl: out.append({"flt": [f["flt"] for f in fl], "apt": e["loc"], "no": e["no"], "text": "%s 중단 또는 장애" % "·".join(w), "raw": e["full"], "src": "자동 수집"})
    return out


def judge(work, F, a, r, data, exe=None, last=False):
    """새 NOTAM을 검수와 같은 방법으로 고르고 재확인까지 마침 → (알릴 것, 비용). last가 아니면 Claude가 답하지 않을 때 C.Fail(잠시 뒤 다시 함)"""
    mails, M, raws, able, cost = data["mails"], C.notam_input(F, [], data["mails"])[2], {}, set(), 0
    def fail(x):
        if not last: raise x
    try: good = C.weather(F, "", raws, able)[3]
    except Exception: good = {}
    if "good" in C.OFF: good, able = {}, set()
    first, notam, cut, hide = [], [], [], []
    if a:
        text, K, _, _ = C.notam_input(F, a, [])
        try: b, c = C.ask(work, C.NOTAM_PROMPT + "\n" + text, "", exe); cost += c
        except C.Fail as x: fail(x); b = {}
        notam = C.tidy([x for x in b.get("notam") or [] if isinstance(x, dict)], F, K, {}, True, cut, first, good, hide)
        first, notam = ([x for x in L if x.get("raw")] for L in (first, notam))   # 받은 번호가 아닌 것은 버림
    rf, rc, why, c = C.route_check(work, F, data["routes"], (r, []), exe) if r else ([], [], [], 0); cost += c
    af, ac, w2, c = C.alt_check(work, F, data["alts"], (r, []), a, rf + rc, exe) if r else ([], [], [], 0); cost += c
    bad = next((x for x in why + w2 if re.match(r"항로 확인 못 함|교체공항 항로의 폐쇄 구간 확인 못 함", x)), "")
    if bad: fail(C.Fail(bad))
    had = {(x.get("apt"), x.get("no")) for x in rf + rc}
    rf += [x for x in outage(F, r, data["pairs"], data["routes"], data["nav"]) if (x["apt"], x["no"]) not in had]
    rc = [x for x in rc if not re.match(r"승무원 좌표 입력|항로가 활동|CDR |항로: .*흐름 ?(?:통제|관리)", x["text"])]   # 공역 제한만. 조건부 항로는 새 표 하나만으로 판단할 수 없음
    notam += C.missed(F, a, first + notam, hide + cut, good, M)
    notam = C.drop_cat2(notam, able)[0]
    res = {"first": first + rf + af, "wx": [], "notam": notam, "check": rc + ac}
    when = {(e["loc"], e["no"]): e for e in [*r, *a]}; own = {(e["loc"], e["no"]) for e in a}
    for g, v in res.items():
        for x in v:   # 그 공항을 그 시각에 쓰지 않는 편은 코드로도 뺌
            e = when.get((x.get("apt"), x.get("no")))
            if e and (e["loc"], e["no"]) in own and not x.get("_alt"): x["flt"] = [f["flt"] for f in F if f["flt"] in x["flt"] and any(C.active(e, t) for t in C.spans(f, e["loc"]))]
        res[g] = [x for x in v if x.get("raw") and x["flt"]]
    if not any(res.values()): return [], cost
    try: cost += C.notes(work, F, res, M, data["comments"], exe)[1]
    except C.Fail as x: fail(x)
    for g in ("first", "notam", "check"):
        for x in res[g]:
            e = when.get((x.get("apt"), x.get("no")))
            if e: x["_when"] = (e.get("from"), e.get("to"), e.get("est"))
    log = {}; cost += C.verify(work, [], F, res, raws, good, M, exe, (), log, {(e["loc"], e["no"]): e.get("full") for e in data["apt"]}, C.passing(F, data["routes"], data["nav"]))[2]
    if log.get("lost"): fail(C.Fail("재확인 못 함"))
    by, out = {f["flt"]: f for f in F}, []
    for g in ("first", "notam", "check"):
        for x in res[g]:
            t = re.sub(r"누락 확인: (.*?) NOTAM이 편 시간대에 있으나 결과에 없음\.", r"\1 NOTAM이 편 시간대에 걸림.", x["text"])
            out.append({"k": g, "key": "late:" + key({"loc": x.get("apt") or "", "full": x["raw"]}), "flt": x["flt"], "t0": {n: int(by[n]["t0"]) for n in x["flt"]}, "rt": x.get("rt") or "", "apt": x.get("apt") or "", "no": x.get("no") or "", "text": t, "raw": x["raw"], "src": x.get("src") or "자동 수집", "to": (when.get((x.get("apt"), x.get("no"))) or {}).get("to") or ""})
    return out, cost


# ---------- 저장 ----------
def path(d, b): return os.path.join(d, re.sub(r"[^\w-]", "", str(b)) + ".json")


def put(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def read(p):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}


def row(mod):
    L = mod.get({"select": "id,body:data->>body", "data->>owner": "eq.__firhit__", "data->>kind": "eq.late", "order": "created_at"})
    L = [r for r in L or [] if r.get("body")]
    try: j = json.loads(L[0]["body"]) if L else {}
    except ValueError: j = {}
    return (L[0]["id"] if L else None), {"runs": j.get("runs") or [], "items": j.get("items") or []}


def save(mod, rid, j, now):
    mod.save_row(rid, {"owner": "__firhit__", "kind": "late", "title": "검수 뒤에 나온 NOTAM", "img": "-", "at": str(int(now)), "body": json.dumps({"at": int(now), **j}, ensure_ascii=False, separators=(",", ":"))})


def prune(j, now):
    """출발한 편과 오래된 알림을 정리"""
    for r in j["runs"]: r["F"] = [f for f in r["F"] if f["t0"] > now]
    j["runs"] = [r for r in j["runs"] if r["F"]]; j["items"] = [x for x in j["items"] if x["t0"] and max(x["t0"].values()) > now - HOLD]


def tidy(d, j, st):
    """끝난 검수의 자료 파일을 지우고, 언제까지 볼지 적음"""
    st["until"] = max([f["t0"] for r in j["runs"] for f in r["F"]] or [0]); live = {os.path.basename(path(d, r["batch"])) for r in j["runs"]} | {"state.json"}
    for n in os.listdir(d) if os.path.isdir(d) else ():
        if n.endswith(".json") and n not in live: os.remove(os.path.join(d, n))
    put(os.path.join(d, "state.json"), st)


def start(mod, d, batch, F, apt, firs, log, now=None):
    """검수가 끝나면 부름. 이 검수에 나온 편은 이제 이 검수를 기준으로 봄(이전 검수의 같은 편과 그 알림은 지움). 실패해도 검수 결과에는 영향 없음"""
    now = now or time.time()
    try:
        F = [{k: f.get(k) for k in KEEP} for f in F if f.get("t0") and f["t0"] > now]; rid, j = row(mod); prune(j, now)
        same = lambda n, t: any(f["flt"] == n and abs(f["t0"] - t) < 12 * 3600 for f in F)
        for r in j["runs"]: r["F"] = [f for f in r["F"] if not same(f["flt"], f["t0"])]
        for x in j["items"]: x["flt"] = [n for n in x["flt"] if not same(n, x["t0"].get(n) or 0)]; x["t0"] = {n: x["t0"][n] for n in x["flt"] if n in x["t0"]}
        j["items"] = [x for x in j["items"] if x["flt"]]; j["runs"] = [r for r in j["runs"] if r["F"] and r["batch"] != batch]
        if F:
            use = set().union(*map(used, F)); cut = lambda L: [{k: e.get(k) for k in ROW} for e in L]
            put(path(d, batch), {"apt": cut(e for e in apt if e["loc"] in use), "fir": cut((firs or [[]])[0])}); j["runs"].append({"batch": batch, "F": F})
        if F or rid: save(mod, rid, j, now)
        st = read(os.path.join(d, "state.json")); st.update(t=None, next=0, fails=0); tidy(d, j, st); return len(F)
    except Exception as e: log("검수 뒤 NOTAM 준비 실패", type(e).__name__, getattr(e, "code", "") or ""); return 0


def tick(mod, d, site, log, now=None, exe=None):
    """1분마다 부름. 볼 편이 없거나 자료가 그대로면 바로 끝남"""
    now = now or time.time(); sp = os.path.join(d, "state.json"); st = read(sp)
    if st.get("until", 0) <= now or now < st.get("next", 0): return 0
    def mt(k):
        try: return os.stat(os.path.join(N.DIR, k + "-notams.json")).st_mtime_ns
        except OSError: return 0
    try:
        t = [mt(k) for k in SETS]
        if t == st.get("t") and not st.get("fails") and now - st.get("at", 0) < AGAIN: return 0
        J = {k: N.local(k, now) for k in SETS}
        if not all(J.values()):   # 합친 자료가 없거나 멈춤. 사이트 자료는 10분마다만
            if now - st.get("at", 0) < AGAIN: return 0
            J = {k: N.take(k, lambda k=k: site(k), now)[0] for k in SETS}
        elif t == st.get("t") and not st.get("fails"): return 0
        st.update(t=t, at=now); apt, fir = J["night"]["entries"] + J["day"]["entries"], N.one(J["fir"])["entries"]
        rid, j = row(mod); was = json.dumps(j, sort_keys=True); prune(j, now)
        # 취소된 NOTAM의 알림은 지움. 그 공항이나 공역의 자료가 통째로 없으면 수집 문제로 보고 그대로 둠
        locs = {e["loc"] for e in apt + fir}; nos = {(e["loc"], e["no"]) for e in apt + fir}; ks = {}
        for e in apt + fir: k = "late:" + key(e); ks[k] = max(ks.get(k, ""), "9" if e.get("est") else e.get("to") or "9")   # 번호만 바뀐 대체본은 끝나는 시각이 같거나 늦을 때만 같은 것
        j["items"] = [x for x in j["items"] if x["apt"] not in locs or ks.get(x["key"], "") >= (x.get("to") or "9") or any((x["apt"], n) in nos for n in re.findall(C.NO, x["no"]))]
        C.use(mod.rule()); todo = []
        for r in j["runs"]:
            b = read(path(d, r["batch"]))
            if b: todo.append((r, b, *find(r["F"], Base(b), apt, fir)))
        if any(a or f for _, _, a, f in todo):
            mails = mod.mails(); nav = None
            try: nav = A.load()
            except Exception: pass
            data = {"mails": mails, "comments": mod.comments(), "routes": mod.routes(), "alts": mod.alts() or {}, "pairs": mod.fir_pairs(), "nav": nav, "apt": apt}
            for r, b, a, f in todo:
                if not a and not f: continue
                work = tempfile.mkdtemp(prefix="chk-"); t9 = time.time()
                try: L, cost = judge(work, r["F"], [e for e in a if not told(e, mails)], f, data, exe, st.get("fails", 0) + 1 >= TRIES)
                finally: shutil.rmtree(work, ignore_errors=True)
                have = {(x["key"], n) for x in j["items"] for n in x["flt"]}
                for x in L:
                    x["flt"] = [n for n in x["flt"] if (x["key"], n) not in have]; x["t0"] = {n: x["t0"][n] for n in x["flt"]}
                    if x["flt"]: j["items"].append(dict(x, found=int(now)))
                # 본 것은 기준에 더해 다시 묻지 않음
                b["apt"] += [{k: e.get(k) for k in ROW} for e in a]; b["fir"] += [{k: e.get(k) for k in ROW} for e in f]
                if json.dumps(j, sort_keys=True) != was: save(mod, rid, j, now); was = json.dumps(j, sort_keys=True); rid = rid or row(mod)[0]
                put(path(d, r["batch"]), b); st.update(next=now + GAP if cost else 0)
                if L or cost: log("검수 뒤 NOTAM", len(a) + len(f), "건 대조, 알림", len(L), "건", round(time.time() - t9), "초 환산 $%.2f" % cost)
        if json.dumps(j, sort_keys=True) != was: save(mod, rid, j, now)
        st["fails"] = 0; tidy(d, j, st); return 1
    except Exception as e:
        n = st.get("fails", 0) + 1; log("검수 뒤 NOTAM 대조 실패", n, e if isinstance(e, C.Fail) else type(e).__name__, getattr(e, "code", "") or "")
        put(sp, dict(st, fails=n, next=now + AGAIN * min(n, 3))); return 0
