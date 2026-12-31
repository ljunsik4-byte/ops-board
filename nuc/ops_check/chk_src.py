"""NOTAM 자료 고르기. NUC의 수집기(자동화 담당, notam_api)가 NMS와 AIM을 합쳐 약 3분마다 저장하는 파일이 있으면 그것을, 없거나 오래됐으면 배포된 사이트 파일을 씀.
사이트에는 30분에 한 번만 올라가므로, 이 파일을 읽어야 NMS에서 새로 확인된 NOTAM이 Map·항로 대조·Check에 몇 분 안에 들어감(2026-12-30 사용자 요청). 읽기만 하고 고치지 않음"""
import datetime as dt, hashlib, json, os, re, time

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "notam_api", "merged")
MAX_AGE = 30 * 60    # 합친 시각이 이보다 오래되면 수집이 멈춘 것으로 보고 쓰지 않음


def ep(s): return dt.datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc).timestamp()


def local(name, now=None):
    """NUC에 저장된 합친 파일. 없거나, 읽지 못하거나, 오래됐으면 None"""
    try:
        with open(os.path.join(DIR, name + "-notams.json"), encoding="utf-8") as f: j = json.load(f)
        ep(j["updated"]); return j if j["entries"] and abs((now or time.time()) - ep(j["faa_updated"])) <= MAX_AGE else None
    except (OSError, ValueError, KeyError, TypeError): return None


def one(j):
    """여러 공역에 걸친 NOTAM은 NMS가 공역마다 한 건씩 주므로, 번호와 원문이 같으면 코드가 앞선 공역의 것 하나만 남김(같은 내용이 여러 번 나오지 않게)"""
    seen, out = set(), []
    for e in sorted(j["entries"], key=lambda e: str(e.get("loc"))):
        k = (e.get("no"), " ".join(str(e.get("full") or "").split()))
        if k not in seen: seen.add(k); out.append(e)
    return dict(j, entries=out)


def take(name, fetch, now=None):
    """(쓸 자료, 사이트 파일). fetch()는 사이트 파일을 받아 옴. NUC 파일이 사이트보다 AIM이나 NMS 시각이 이르면 사이트 것을 씀. 사이트를 못 읽어도 NUC 파일이 있으면 계속함"""
    mine = local(name, now)
    if mine: mine = tidy(name, one(mine) if name == "fir" else mine)
    try: site = fetch(); site = tidy(name, one(site) if name == "fir" else site)
    except (OSError, ValueError):
        if not mine: raise
        return mine, None
    old = lambda k: (mine.get(k) or "") < (site.get(k) or "")
    return (site if not mine or old("updated") or old("faa_updated") else mine), site


DUAL = ("VLVT",)     # 공항과 공역의 코드가 같아 공역 NOTAM이 공항 수집(night·day)에만 들어오는 곳(비엔티안). 2026-12-31 사용자 요청으로 항로 대조와 Map에도 씀


ODD = {}             # 자료 이름 → 기간 칸이 원문과 달랐던 NOTAM("VTBB H1721/26 종료"). report가 기록


def period(e):
    """(원문 기준으로 고친 항목, 달랐던 점). 화면과 검수에 쓰는 시작·종료 시각은 원문의 B), C) 줄이 기준(2026-12-31 사용자 지적: 12/01에 끝난 VTBB H1721/26이 종료 칸이 비어 Map에 계속 나옴).
    원문에서 읽을 수 있을 때만 고침: B) 10자리, C) 10자리(+EST) 또는 PERM. 읽지 못하면 수집 칸 그대로"""
    t = str(e.get("full") or "").upper(); P = lambda g: "20%s-%s-%sT%s:%s" % g; new, odd = {}, []
    b = re.search(r"\bB\)\s*(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})\b", t); c = re.search(r"\bC\)\s*(?:(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})\b(\s*EST)?|(PERM))", t)
    if b and P(b.groups()) != str(e.get("from") or "")[:16]: new["from"] = P(b.groups()); odd.append("시작")
    if c:
        to, est = ("", False) if c[7] else (P(c.groups()[:5]), bool(c[6]))
        if to != str(e.get("to") or "")[:16]: new["to"] = to; odd.append("종료")
        if est != bool(e.get("est")): new["est"] = est; odd.append("예정")
    return (dict(e, **new) if new else e), odd


def tidy(name, j):
    """자료의 모든 항목을 원문 기준 기간으로 맞추고, 달랐던 것을 ODD에 적음"""
    out, odd = [], []
    for e in j["entries"]:
        x, o = period(e); out.append(x)
        if o: odd.append("%s %s %s" % (e.get("loc"), e.get("no"), "·".join(o)))
    ODD[name] = sorted(odd); return dict(j, entries=out)


def report(mark, log, alert=None):
    """기간 칸이 원문과 다른 NOTAM이 달라졌을 때만 기록. 시작·종료가 다른 것은 알림도 남김(예정 표시만 다른 것은 건수만 기록)"""
    L = sorted({x for v in ODD.values() for x in v}); hard = [x for x in L if "시작" in x or "종료" in x]; s = "\n".join(L)
    try:
        with open(mark, encoding="utf-8") as f: old = f.read()
    except OSError: old = None
    if old == s: return 0
    with open(mark, "w", encoding="utf-8") as f: f.write(s)
    oldhard = {x for x in (old or "").split("\n") if "시작" in x or "종료" in x}
    log("기간이 원문과 다른 NOTAM", len(L), "건(원문 기준으로 처리)", *(["시작·종료:"] + hard[:8] if hard else []))
    if alert and set(hard) - oldhard: alert("", "기간 대조", "수집 자료의 기간이 원문과 다름: " + ", ".join(sorted(set(hard) - oldhard)[:6]))
    return 1


def dual(j, get):
    """공항 수집에 들어온 DUAL 공역의 NOTAM 가운데 공역에 관한 것(Q줄의 범위에 E나 W가 있는 것, 범위가 없으면 공항 시설이 아닌 것)을 공역 자료에 더함.
    get(이름)은 night·day 자료를 줌. 못 읽은 쪽은 건너뜀. 수집기와 파일은 건드리지 않음"""
    have, add, got = {(e.get("loc"), e.get("no")) for e in j["entries"]}, [], False
    for k in ("night", "day"):
        try: E = get(k)["entries"]
        except Exception: continue
        got = True
        for e in E:
            if e.get("loc") not in DUAL or (e["loc"], e.get("no")) in have or not e.get("full"): continue
            m = re.search(r"Q\)\s*\w{4}\s*/\s*Q(\w{2})\w{2}\s*/([^/\n]*)/([^/\n]*)/([^/\n]*)/", str(e["full"]).upper()); scope = m[4].strip() if m else ""
            if ("E" in scope or "W" in scope) if scope else not (m and m[1][0] in "MLFIPO"): have.add((e["loc"], e["no"])); add.append(e)
    locs = list(j.get("locations") or [])
    return dict(j, entries=j["entries"] + add, locations=locs + [c for c in DUAL if got and c not in locs])


def sig(j):
    """내용이 바뀌었는지 보는 값. 시각만 바뀐 것은 같은 것으로 봄"""
    rows = sorted([str(e.get(k) or "") for k in ("loc", "no", "from", "to", "est", "full")] for e in j["entries"])
    return hashlib.sha256(json.dumps([rows, sorted(j.get("stale") or [])], ensure_ascii=False).encode()).hexdigest()[:16]


def fresh(mark, states, log, now=None):
    """NUC의 공역 파일 내용이 바뀌었으면 states(다음 확인 시각)를 지워 바로 다시 대조하게 함. 1분마다 부르므로 파일이 그대로면 열지 않음"""
    try:
        t = str(os.stat(os.path.join(DIR, "fir-notams.json")).st_mtime_ns)
        try:
            with open(mark) as f: old = f.read().split()
        except OSError: old = []
        if old[:1] == [t]: return 0
        j = local("fir", now)
        if not j: return 0
        s = sig(j); new = old[1:] != [s]
        for p in states if new else ():
            if os.path.exists(p): os.remove(p)
        with open(mark, "w") as f: f.write(t + " " + s)
        return int(new)
    except FileNotFoundError: return 0
    except Exception as e: log("NUC NOTAM 확인 실패", type(e).__name__); return 0
