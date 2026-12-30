"""좌표로 적힌 공역 NOTAM(위험구역·제한구역 등)을 편의 항로와 대조.
픽스 좌표 파일(fixes_*.csv, airways_*.csv)은 이 폴더에만 두고 저장소에는 올리지 않음. 형식은 README 참고."""
import csv, glob, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 2            # NM마다 항로를 점검
NEAR = 30           # 출발·도착공항에서 이 거리(NM) 안은 레이더 유도 구간이라 보지 않음
MARGIN = 30 * 60    # 통과 예상 시각 앞뒤로 보는 시간
OLD = "2024"        # 기준 날짜가 이보다 앞서면 오래된 좌표로 적음
KM = 0.539957


def dist(a, b):
    """두 점 사이 NM"""
    p, q = math.radians(a[0]), math.radians(b[0])
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 6880.13 * math.asin(min(1, math.sqrt(h)))


def load(folder=HERE):
    """좌표 파일 → (지점, 항공로). fixes_company.csv(회사 자료)가 있으면 그것을 먼저, 다음은 기준 날짜가 새로운 순(OurAirports는 공식 자료 뒤).
    같은 이름이 100NM 안에 또 있으면 앞의 것만 남김(더 멀면 다른 지점. 예: 대만 BAKER와 홍콩 BAKER는 479NM). 파일이 없으면 None"""
    rows = []
    for p in glob.glob(os.path.join(folder, "fixes_*.csv")):
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                try: rows.append((os.path.basename(p) == "fixes_company.csv", r["date"], r["name"].strip().upper(), (float(r["lat"]), float(r["lon"])), r["src"]))
                except (KeyError, TypeError, ValueError, AttributeError): continue
    if not rows: return None
    P, A = {}, {}
    for own, date, n, xy, src in sorted(rows, key=lambda r: (r[0], r[1] >= OLD and "OurAirports" not in r[4], r[1]), reverse=True):
        if not (abs(xy[0]) <= 90 and abs(xy[1]) <= 180): continue
        L = P.setdefault(n, [])
        if all(dist(xy, c[0]) > 100 for c in L): L.append((xy, date, src))
    for p in glob.glob(os.path.join(folder, "airways_*.csv")):  # awy,a,b,date: 이웃한 두 지점
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                try: a, b, w = r["a"].strip().upper(), r["b"].strip().upper(), r["awy"].strip().upper()
                except (KeyError, AttributeError): continue
                if a in P and b in P: g = A.setdefault(w, {}); g.setdefault(a, set()).add(b); g.setdefault(b, set()).add(a)
    return P, A


def between(g, a, b):
    """항공로 g에서 a와 b 사이의 지점들. 이어지지 않으면 빈 목록"""
    seen, q = {a: None}, [a]
    for x in q:
        if x == b: break
        for y in sorted(g.get(x, ())):
            if y not in seen: seen[y] = x; q.append(y)
    if b not in seen: return []
    out, x = [], seen[b]
    while x and x != a: out.append(x); x = seen[x]
    return out[::-1]


def track(rt, dep, arr, nav):
    """항로 문자열 → (지점 [(이름, 좌표, 기준 날짜)], 좌표가 없는 이름). 같은 이름이 여러 곳이면 전체 길이가 가장 짧은 쪽"""
    P, A = nav
    if dep not in P or arr not in P: return None, [x for x in (dep, arr) if x not in P]
    T, L, lack, way = re.findall(r"[A-Z0-9]+", rt), [(dep, None)], [], None
    for i, x in enumerate(T):
        name = re.fullmatch(r"[A-Z]{5}|[A-Z]{2,3}", x) and x != "DCT"
        if name and x in P: L.append((x, way)); way = None
        elif name: lack.append(x); way = None
        elif re.fullmatch(r"[A-Z]{1,2}\d{1,4}", x): way = x
        else: way = None
    N = [dep]
    for (a, _), (b, w) in zip(L, L[1:]):
        N += between(A[w], a, b) if w in A and a in A[w] and b in A[w] else []
        N.append(b)
    N.append(arr); best = [(0, None)] * len(P[dep]); tab = [best]
    for a, b in zip(N, N[1:]):
        best = [min((best[i][0] + dist(p[0], q[0]), i) for i, p in enumerate(P[a])) for q in P[b]]; tab.append(best)
    k, out = min(range(len(best)), key=lambda i: best[i][0]), []
    for n, t in zip(N[::-1], tab[::-1]): out.append((n, P[n][k][0], P[n][k][1])); k = t[k][1]
    out.reverse(); ends, total = (out[0][1], out[-1][1]), best and min(b[0] for b in best)
    if total > dist(*ends) * 1.6 + 200:  # 이름만 같은 먼 지점이 섞임. 크게 벗어난 지점은 좌표가 없는 것으로 봄
        far = {n for n, xy, _ in out[1:-1] if dist(ends[0], xy) + dist(xy, ends[1]) > dist(*ends) * 1.6 + 200}
        out = [x for x in out if x[0] not in far]; lack += sorted(far)
    while len(out) > 2:  # 그 지점에 들르느라 500NM 넘게 돌아가면 이름만 같은 다른 지점(예: 중국의 PK와 옛 플레이쿠 PK)
        s, i = max((dist(a[1], b[1]) + dist(b[1], c[1]) - dist(a[1], c[1]), i) for i, (a, b, c) in enumerate(zip(out, out[1:], out[2:]), 1))
        if s <= 500: break
        lack.append(out.pop(i)[0])
    return out, lack


def points(tr):
    """항로를 STEP마다 나눈 점 → [(좌표, 출발부터의 거리, 구간 번호)]"""
    out, s = [], 0
    for i, ((_, a, _), (_, b, _)) in enumerate(zip(tr, tr[1:])):
        d = dist(a, b); n = max(1, math.ceil(d / STEP))
        out += [((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n), s + d * k / n, i) for k in range(n + (i == len(tr) - 2))]
        s += d
    return out


def deg(s, n):
    """도분(초) 글자 → 도. n은 도의 자릿수"""
    a, _, f = s.partition("."); f = float("0." + f) if f else 0
    return int(a[:n]) + ((int(a[n:n + 2]) + (f if len(a) <= n + 2 else 0)) + ((int(a[n + 2:]) + f) / 60 if len(a) > n + 2 else 0)) / 60


COORD = re.compile(r"(?<!\d)(\d{6}(?:\.\d+)?|\d{4}(?:\.\d+)?)\s?([NS])[\s/,]*(\d{7}(?:\.\d+)?|\d{5}(?:\.\d+)?)\s?([EW])|\b([NS])(\d{6}(?:\.\d+)?|\d{4}(?:\.\d+)?)[\s/,]*([EW])(\d{7}(?:\.\d+)?|\d{5}(?:\.\d+)?)(?!\d)")
SIZE = r"(\d+(?:\.\d+)?)\s?(NM|KM|M)\b"
CIRCLE = re.compile(r"(?:RADIUS|RADII|RAD)\b(?: OF)? ?%s|%s (?:RADIUS|RAD)\b|CIRCLE[^.]*? %s" % (SIZE, SIZE, SIZE))
WIDE = re.compile(SIZE + r" (?:EITHER|EACH|BOTH) SIDE")


def nm(m):
    v = [x for x in m.groups() if x]; return float(v[0]) * {"NM": 1, "KM": KM, "M": KM / 1000}[v[1]]


def text(full):
    b = re.sub(r"(?<=\d)[ \t]*\n[ \t]*(?=\d)", "", (full or "").upper()).split("E)", 1)[-1]  # 좌표가 줄 끝에서 잘린 것을 이음
    return re.sub(r"\s+", " ", re.split(r"\bF\)", b)[0]).strip()


def shapes(full):
    """원문의 구역 모양 → [("면", 점들) | ("원", 중심, NM) | ("띠", 점들, NM)]. 호로 적힌 변은 직선으로 봄"""
    b, G, end = re.sub(r"(?<=\d),(?=\d{3} ?(?:NM|KM|M)\b)", "", text(full)), [], None  # "1,330M"
    for m in COORD.finditer(b):
        g = m.groups()
        la, ns, lo, ew = g[:4] if g[0] else (g[5], g[4], g[7], g[6])
        xy = (deg(la, 2) * (1 if ns == "N" else -1), deg(lo, 3) * (1 if ew == "E" else -1))
        gap = b[end or 0:m.start()]; center = re.search(r"(?:CENT(?:ER|RE)D?(?: (?:ON|AT|OF|COORD|PSN))*|\d ?(?:NM|KM|M) (?:FM|FROM|OF))[ :]*$", gap)
        if center and G and "ARC" in gap: end = m.end(); continue  # 호의 중심은 꼭짓점이 아님
        joined = G and end is not None and not G[-1]["shut"] and not re.search(r"[A-Z]{4,}(?<!THEN)(?<!THENCE)(?<!ALONG)|\(\w\)|\b\d\.", re.sub(r"ARC.*", "", gap)) and not CIRCLE.search(gap)
        if joined: G[-1]["pts"].append(xy)
        else: G.append({"pts": [xy], "pre": gap[-160:], "shut": False})
        q = G[-1]; q["post"] = b[m.end():m.end() + 60]; q["shut"] = len(q["pts"]) > 2 and dist(q["pts"][0], xy) < 0.2; end = m.end()
    out = []
    for q in G:
        w = WIDE.search(q["pre"]); c = list(CIRCLE.finditer(q["pre"]))
        if w and len(q["pts"]) > 1: out.append(("띠", q["pts"], nm(w)))
        elif c and not w: out += [("원", p, nm(c[-1])) for p in q["pts"]]
        elif len(q["pts"]) > 2: out.append(("면", q["pts"]))
        elif len(q["pts"]) == 1:
            c = CIRCLE.match(re.sub(r"^[ ,:(-]*(?:WITH (?:AN? )?)?", "", q["post"]))  # "CENTERED AT 좌표 WITH RADIUS OF 10KM"
            if c: out.append(("원", q["pts"][0], nm(c)))
    return out


def inside(p, s):
    if s[0] == "원": return dist(p, s[1]) <= s[2]
    if s[0] == "면":
        c = False
        for a, b in zip(s[1], s[1][-1:] + s[1][:-1]):
            if (a[0] > p[0]) != (b[0] > p[0]) and p[1] < (b[1] - a[1]) * (p[0] - a[0]) / (b[0] - a[0]) + a[1]: c = not c
        return c
    k = math.cos(math.radians(p[0]))
    for a, b in zip(s[1], s[1][1:]):
        ax, ay, bx, by = (a[1] - p[1]) * k, a[0] - p[0], (b[1] - p[1]) * k, b[0] - p[0]
        dx, dy = bx - ax, by - ay; t = max(0, min(1, -(ax * dx + ay * dy) / ((dx * dx + dy * dy) or 1)))
        if math.hypot(ax + t * dx, ay + t * dy) * 60 <= s[2]: return True
    return False


def levels(full):
    """하한·상한(100ft). F)·G)를 먼저 보고, 읽지 못하면 Q). 둘 다 없으면 전 고도"""
    m = re.search(r"Q\)[^)]*?/(\d{3})/(\d{3})/", re.sub(r"\s+", "", full or "")); out = [int(m[1]), int(m[2])] if m else [0, 999]
    for i, k in enumerate("FG"):
        v = re.search(r"\b%s\)\s*(?:(SFC|GND)|(UNL)|FL\s?(\d{2,3})|(\d{3,6})\s?(FT|M)\b)" % k, (full or "").upper())
        if v: out[i] = 0 if v[1] else 999 if v[2] else int(v[3]) if v[3] else math.ceil(int(v[4]) * (3.28084 if v[5] == "M" else 1) / 100)
    return tuple(out)


def kind(full):
    """"stop"(위험구역처럼 지나갈 수 없는 구역), "check"(무인기·낙하산 등 활동), ""(대조하지 않음: 기구 띄우기, 시설, 군용기·시계비행에만 해당)"""
    b = text(full); m = re.search(r"Q\)\s*\w{4}\s*/\s*Q(\w{2})", full or ""); q = m[1] if m else ""
    if q[:1] == "N" or q in ("WL", "OB", "OL") or re.search(r"\bALL VFR ACFT\b|APPLIES ONLY TO THE MIL", b): return ""
    if q in ("RD", "RP", "RT", "RR", "WM") or re.search(r"DANGER AREA|PROHIBITED|FORBIDDEN|RESTRICTED AREA|WILL NOT CLEAR|AEROSPACE|ROCKET|MISSILE|AIRSPACE (?:BLOCKED|CLOSED|CLSD)", b): return "stop"
    return "check" if q[:1] in ("R", "W") or q == "XX" else ""


def cross(P, total, S, lv, low=None, top=410):
    """항로 점 가운데 구역 안이면서 고도도 겹칠 수 있는 것. 고도는 공항에서의 거리로 어림(NM당 200~400ft, 순항 FL280~410, 400NM 안 되는 짧은 편은 FL240부터). 순항 고도를 아는 항로는 low·top으로 받음"""
    out, box, low = [], [], low or (240 if total < 400 else 280)
    for s in S:
        L, r = ([s[1]], s[2]) if s[0] == "원" else (s[1], s[2] if s[0] == "띠" else 0)
        r = r / 60 + 0.01; w = r / max(0.2, math.cos(math.radians(max(abs(p[0]) for p in L)))); box.append((min(p[0] for p in L) - r, max(p[0] for p in L) + r, min(p[1] for p in L) - w, max(p[1] for p in L) + w))
    for p, d, i in P:
        e = min(d, total - d)
        if e < NEAR or lv[1] <= min(low, 2 * e) or lv[0] > min(top, 4 * e): continue
        if any(a <= p[0] <= b and c <= p[1] <= f and inside(p, s) for s, (a, b, c, f) in zip(S, box)): out.append((d, i))
    return out


def area_check(plans, entries, nav, active, z):
    """plans = [(편, 저장 항로)] → (항목들, 확인하지 못함). 편마다 통과 예상 시각 앞뒤 30분에 유효한 NOTAM만"""
    R, H, miss, lost, bad = {}, {}, [], {}, set()
    for f, r in plans:
        k = (f["dep"], f["arr"], r["rt"])
        if k not in R:
            tr, lack = track(r["rt"], f["dep"], f["arr"], nav); P = points(tr) if tr else []
            R[k] = (tr, P, P[-1][1] if P else 0, lack)
        if R[k][3]: lost.setdefault("%s/%s" % (f["dn"], f["an"]), []).extend(x for x in R[k][3] if x not in lost.get("%s/%s" % (f["dn"], f["an"]), []))
    lo, hi = min([f["t0"] for f, _ in plans], default=0) - MARGIN, max([f["t1"] for f, _ in plans], default=0) + MARGIN
    for e in entries:
        full = e.get("full"); lv, how = levels(full), kind(full)
        if not how or lv[1] < 60 or not COORD.search(text(full)) or not any(active(e, t) for t in range(int(lo), int(hi) + 1, 300)): continue
        S = shapes(full)
        if not S:
            if how == "stop" and lv[1] >= 240 and not re.search(r"MISSILES MAY BE LAUNCHED", text(full)): bad.add("%s %s" % (e["loc"], e["no"]))
            continue
        for f, r in plans:
            tr, P, total, lack = R[(f["dep"], f["arr"], r["rt"])]
            when = lambda d: f["t0"] + (f["t1"] - f["t0"]) * d / total
            C = [(d, i) for d, i in cross(P, total, S, lv)] if P else []
            C = [(d, i) for d, i in C if any(active(e, when(d) + m * 60) for m in range(-MARGIN // 60, MARGIN // 60 + 1, 5))]
            if C: H.setdefault((e["loc"], e["no"]), (e, how, []))[2].append((f, tr, C, when((C[0][0] + C[-1][0]) / 2), lack, r["rt"]))
    out = []
    for (loc, no), (e, how, L) in H.items():
        seg, note, sure = [], set(), False
        for f, tr, C, t, lack, rt in L:
            i, j = C[0][1], C[-1][1] + 1; a, b = tr[i], tr[j]; s = "%s/%s %s~%s" % (f["dn"], f["an"], a[0], b[0])
            if s not in seg: seg.append(s)
            if any(x[2] < OLD for x in tr[i:j + 1]): note.add("일부 좌표는 %s년 공개 자료" % min(x[2] for x in tr[i:j + 1])[:4])
            T = re.findall(r"[A-Z0-9]+", rt); u = [T.index(x[0]) for x in (a, b) if x[0] in T]; u = [u[0] if a[0] in T else 0, u[-1] if b[0] in T else len(T)] if u else [0, len(T)]
            gone = [x for x in lack if x in T[u[0]:u[1]]]
            sure = sure or not gone
            if gone: note.add("%s 좌표가 없어 앞뒤를 직선으로 이음" % ", ".join(gone))
        lv = levels(e.get("full")); alt = "%s~%s" % ("지상" if lv[0] == 0 else "FL%03d" % lv[0], "무제한" if lv[1] == 999 else "FL%03d" % lv[1])
        out.append({"flt": [f["flt"] for f, *_ in L], "apt": loc, "no": no, "level": how if sure else "check", "text": "항로가 %s 통과: %s 구간, %s, 통과 예상 %s%s" % (
            "위험·제한구역" if how == "stop" else "활동 구역", ", ".join(seg), alt, ", ".join("%s편 %s" % (f["flt"], z(t)) for f, _, _, t, *_ in L), " (%s)" % ", ".join(sorted(note)) if note else "")})
    if lost: miss.append("항로 지점 일부의 좌표가 없어 직선으로 이어 구역 NOTAM과 대조 " + ", ".join("%s %d곳" % (k, len(v)) for k, v in lost.items()))
    if bad: miss.append("구역 모양을 읽지 못한 공역 NOTAM " + ", ".join(sorted(bad)))
    return out, miss


def alt_area(legs, entries, nav, active):
    """legs = {(도착, 교체공항): ({rt, lo, hi}, [(편, 시작, 끝)])} → [(NOTAM, 구간 키, [편], 구간 글자, 확실한지)].
    회항 시각은 알 수 없으므로 편마다 받은 시간대에 한 번이라도 유효하면 걸린 것으로 봄. 지나갈 수 없는 구역(kind가 stop)만"""
    R, out = {}, []
    for k, (r, L) in legs.items():
        tr, lack = track(r["rt"], *k, nav); P = points(tr) if tr else []; R[k] = (tr, P, P[-1][1] if P else 0, lack)
    for e in entries:
        full = e.get("full"); lv = levels(full)
        if kind(full) != "stop" or lv[1] < 60 or not COORD.search(text(full)): continue
        on = {k: [f for f, a, b in L if any(active(e, t) for t in range(int(a), int(b) + 1, 300))] for k, (_, L) in legs.items()}
        S = shapes(full) if any(on.values()) else []
        for k, fl in on.items() if S else ():
            tr, P, total, lack = R[k]; r = legs[k][0]; C = cross(P, total, S, lv, r.get("lo"), r.get("hi") or 410) if fl and P else []
            if C: out.append((e, k, fl, "%s~%s 구간, %s~%s" % (tr[C[0][1]][0], tr[C[-1][1] + 1][0], "지상" if lv[0] == 0 else "FL%03d" % lv[0], "무제한" if lv[1] == 999 else "FL%03d" % lv[1]) + (" (%s 좌표가 없어 앞뒤를 직선으로 이음)" % ", ".join(lack) if lack else ""), not lack))
    return out
