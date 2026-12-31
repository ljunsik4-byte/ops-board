"""AIS Desk 자료 백업과 되살리기 (미니PC, 2026-12-31 사용자 요청).
하루 한 번(KST 04시가 지난 뒤 처음 한가할 때) Supabase의 entries, comments, settings를 C:\\자동화\\ops_backup 에 파일 하나로 저장함. chk_watch가 로그인과 잠금을 쥔 채 부르므로 새 예약이나 새 로그인이 필요 없음.
사내 자료라 이 PC 밖(공개 저장소, 로그, 알림)으로 내보내지 않음. 기록에는 줄 수만 남김.
되살리기: restore.bat (사람이 직접 실행). 지워진 줄을 다시 넣거나 바뀐 줄을 백업 때로 되돌리고, 백업 뒤에 새로 생긴 줄은 절대 지우지 않음
"""
import base64, datetime as dt, gzip, json, os, re, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(os.path.dirname(HERE), "ops_backup")
KST = dt.timezone(dt.timedelta(hours=9))
HOUR, DAYS, MONTHS, AGAIN = 4, 30, 12, 1800     # 시작 시각(KST), 매일 백업 보관 개수, 매달 첫 백업 보관 개수, 실패 뒤 다시 할 때까지 초
SKIP = ("__xchk__", "__firhit__", "__firmap__")   # 3일 뒤 지우는 캡처 사진, 미니PC가 스스로 다시 만드는 대조 결과와 지도
NAME = re.compile(r"ais-desk_(\d{4}-\d\d-\d\d)\.json\.gz")
SAME = {"entries": ("type", "data"), "comments": ("rec", "text"), "settings": ("routes",)}
KEY = {"entries": "id", "comments": "id", "settings": "owner"}
LABEL = {"__fpl__": "항로", "__irr__": "보고서·문자 양식과 예시", "__sys__": "System", "__memo__": "메모장", "__routes__": "이전 노선 기록", "__xres__": "Check 검수 결과", "__xrule__": "Check 검수 기준", "__xunk__": "Check 확인한 NOTAM",
         "__trkhl__": "트래커 하이라이트", "__trkread__": "트래커 읽음 표시", "notam": "메일 NOTAM", "notice": "공지", "altn": "교체공항 안내", "irreg": "운항 기록", "guide": "대응 절차", "prep": "사전 대응 계획", "todo": "Do list"}


# ---------- 백업 ----------
def rows(http, url, tok, table):
    """표 전체. 한 번에 받는 줄 수가 서버에서 잘려도 빠지지 않게, 빈 답이 올 때까지 이어서 받음"""
    if table == "settings": return http("GET", url + "/rest/v1/settings?select=*", token=tok) or []
    out, last = [], ""
    while True:
        q = {"select": "*", "order": "id", "limit": "500"}
        if table == "entries": q["or"] = "(data->>owner.is.null,data->>owner.not.in.(%s))" % ",".join(SKIP)
        if last: q["id"] = "gt." + last
        L = http("GET", url + "/rest/v1/%s?%s" % (table, urllib.parse.urlencode(q, safe="*,()>-:")), token=tok)
        if not L: return out
        out += L; last = str(L[-1]["id"])


def fetch(http, url, tok): return {t: rows(http, url, tok, t) for t in SAME}


def write(path, T, now):
    """임시 파일에 쓰고 다시 읽어 같은지 본 뒤에만 이름을 바꿈"""
    os.makedirs(os.path.dirname(path), exist_ok=True); d = {"format": 1, "at": dt.datetime.fromtimestamp(now, KST).isoformat(timespec="seconds"), "count": {t: len(L) for t, L in T.items()}, "tables": T}
    with gzip.open(path + ".tmp", "wt", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    if read(path + ".tmp") != d: raise OSError("다시 읽은 백업이 다름")
    os.replace(path + ".tmp", path)


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f: d = json.load(f)
    if d.get("format") != 1 or any(len(d["tables"][t]) != n for t, n in d["count"].items()) or set(d["tables"]) != set(SAME): raise ValueError("백업 파일이 온전하지 않음")
    return d


def files():
    try: return sorted(x for x in os.listdir(DIR) if NAME.fullmatch(x))
    except OSError: return []


def prune():
    """최근 DAYS개와 매달 첫 백업 MONTHS개만 남김. 이름이 다른 파일은 건드리지 않음"""
    L = files(); first = {}
    for x in L: first.setdefault(x[9:16], x)
    keep = set(L[-DAYS:]) | set(sorted(first.values())[-MONTHS:])
    for x in L:
        if x not in keep: os.remove(os.path.join(DIR, x))


def shrunk(old, new):
    """지난 백업보다 크게 준 표. 잘못 지워졌거나 권한이 바뀌어 빈 답이 온 것일 수 있음"""
    return [t for t in SAME if old.get(t, 0) and new[t] < old[t] * (.5 if old[t] >= 10 else .01)]


def tick(mod, http, url, log, alert, now=None):
    """1분마다 부름. 오늘 백업이 있으면 파일 이름만 보고 끝남. 실패해도 검수에는 영향 없음"""
    now = now or time.time(); day = (dt.datetime.fromtimestamp(now, KST) - dt.timedelta(hours=HOUR)).strftime("%Y-%m-%d"); L = files(); mark = os.path.join(DIR, "state.json")
    if L and L[-1][9:19] >= day: return 0
    st = {}
    try:
        with open(mark, encoding="utf-8") as f: st = json.load(f)
    except (OSError, ValueError): pass
    if now - st.get("try", 0) < AGAIN: return 0
    def save(**k):
        os.makedirs(DIR, exist_ok=True)
        with open(mark, "w", encoding="utf-8") as f: json.dump(k, f)
    n = st.get("fails", 0)
    try:
        save(**{**st, "try": now})
        T = fetch(http, url, mod.t); c = {t: len(x) for t, x in T.items()}; bad = shrunk(st.get("count") or {}, c)
        if not c["entries"] or not c["settings"]: raise RuntimeError("받은 자료가 비어 있음")
        write(os.path.join(DIR, "ais-desk_%s.json.gz" % day), T, now); save(count=c, fails=0)
        log("자료 백업", day, "항목", c["entries"], "코멘트", c["comments"], "노선표", c["settings"])
        if bad: log("자료 백업: 지난번보다 크게 줄어 옛 백업을 지우지 않음", *bad); alert("", "백업", "저장된 자료가 지난 백업보다 절반 넘게 줄었습니다. AIS Desk를 확인해 주세요."); return 1
        prune(); return 1
    except Exception as e:
        why = "%s %s" % (type(e).__name__, getattr(e, "code", "") or ""); log("자료 백업 실패", why)
        try: save(**{**st, "try": now, "fails": n + 1})
        except OSError: pass
        if n + 1 == 3: alert("", "백업", "AIS Desk 자료 백업이 3번 연속 실패했습니다(%s)" % why.strip())
        return 0


# ---------- 되살리기 ----------
def group(t, r):
    if t == "settings": return "노선"
    if t == "comments": return "숙지·확인 기록" if re.match(r"(ack|new|chk|edit|link):", r["rec"]) else "코멘트"
    o = (r["data"] or {}).get("owner") or ""; return LABEL.get(o if o.startswith("__") else r["type"], o or r["type"])


def compare(old, cur):
    """{묶음: {"gone": [(표, 백업 줄)], "diff": [...]}}. 백업 뒤에 새로 생긴 줄은 세지 않음"""
    out = {}
    for t in SAME:
        now = {r[KEY[t]]: r for r in cur[t]}
        for r in old[t]:
            c = now.get(r[KEY[t]]); k = "gone" if c is None else "diff" if any(c[x] != r[x] for x in SAME[t]) else ""
            if k: out.setdefault(group(t, r), {"gone": [], "diff": []})[k].append((t, r))
    return out


def put(http, url, tok, L):
    """줄 번호(id)를 그대로 넣어 코멘트 연결이 유지됨. 주인은 지금 로그인한 계정"""
    me = json.loads(base64.urlsafe_b64decode(tok.split(".")[1] + "=="))["sub"]; n = 0
    for t in SAME:
        R = [dict(r, owner=me) for x, r in L if x == t]
        for i in range(0, len(R), 50):
            got = http("POST", url + "/rest/v1/%s?on_conflict=%s" % (t, KEY[t]), R[i:i + 50], tok, {"Prefer": "resolution=merge-duplicates,return=representation"}); n += len(got or [])
    if n != len(L): raise RuntimeError("넣은 줄 수가 다름: %d / %d" % (n, len(L)))
    return n


def restore(http, url, token, ask=input, say=print):
    L = files()[::-1]
    if not L: say("백업 파일이 없습니다:", DIR); return 1
    for i, x in enumerate(L, 1): say("%3d. %s" % (i, x[9:19]))
    def num(q, n):
        a = ask(q).strip(); return int(a) if a.isdigit() and 1 <= int(a) <= n else 0
    i = num("되살릴 백업 번호(그냥 Enter는 그만): ", len(L))
    if not i: say("그만둡니다. 바뀐 것은 없습니다."); return 0
    b = read(os.path.join(DIR, L[i - 1])); cur = fetch(http, url, token()); D = compare(b["tables"], cur); G = sorted(D)
    say("\n%s 백업과 지금 자료 비교" % b["at"][:16].replace("T", " "))
    if not G: say("지워지거나 바뀐 것이 없습니다."); return 0
    for j, g in enumerate(G, 1): say("%3d. %s: 지워진 것 %d, 바뀐 것 %d" % (j, g, len(D[g]["gone"]), len(D[g]["diff"])))
    a = ask("되살릴 항목 번호(여러 개는 쉼표, 그냥 Enter는 그만): "); S = sorted({int(x) for x in re.findall(r"\d+", a) if 1 <= int(x) <= len(G)})
    if not S: say("그만둡니다. 바뀐 것은 없습니다."); return 0
    m = num("1 지워진 것만 다시 넣기 / 2 바뀐 것도 백업 때로 되돌리기: ", 2)
    if not m: say("그만둡니다. 바뀐 것은 없습니다."); return 0
    P = [x for j in S for x in D[G[j - 1]]["gone"] + (D[G[j - 1]]["diff"] if m == 2 else [])]
    if not P: say("해당하는 것이 없습니다."); return 0
    if ask("%s, %d건을 되살립니다. 진행하려면 yes 입력: " % (", ".join(G[j - 1] for j in S), len(P))).strip().lower() != "yes": say("그만둡니다. 바뀐 것은 없습니다."); return 0
    now = time.time(); p = os.path.join(DIR, "before-restore_%s.json.gz" % dt.datetime.fromtimestamp(now, KST).strftime("%Y%m%d_%H%M%S")); write(p, cur, now); say("되살리기 직전 자료를 따로 저장함:", os.path.basename(p))
    n = put(http, url, token(), P); left = compare(b["tables"], fetch(http, url, token())); k = {(t, r[KEY[t]]) for g in left.values() for L in g.values() for t, r in L}
    if any((t, r[KEY[t]]) in k for t, r in P): say("일부가 백업과 다릅니다. 다시 확인해 주세요."); return 1
    say("%d건을 되살리고 확인했습니다. AIS Desk를 새로고침하면 보입니다." % n); return 0


def main():
    import chk_watch as W
    for _ in range(300):   # 1분 감시가 도는 중이면 끝나기를 기다림(토큰을 동시에 바꾸지 않게)
        k = W.lock()
        if k: break
        time.sleep(1)
    else: print("검수가 돌고 있습니다. 잠시 뒤 다시 해 주세요."); return 1
    return restore(W.http, W.URL, W.token)


if __name__ == "__main__": sys.exit(main())
