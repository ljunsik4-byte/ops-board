"""chk_src.py 점검. 가짜 NOTAM만 씀. python3 test_src.py"""
import json, os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chk_check as C, chk_fir as F, chk_map as M, chk_src as N, chk_watch as W
T = tempfile.mkdtemp(); N.DIR = T; bad = []; now = N.ep("2026-12-30T13:00Z")
def ok(c, m): bad.append(m) if not c else None
E = lambda no, la=35: {"loc": "RJJJ", "no": no, "from": "2026-12-20T00:00", "to": "2027-01-20T00:00", "est": False, "seen": "", "full": "(%s NOTAMN\nQ)RJJJ/QRDCA/IV/BO/W/000/999/3500N13500E030\nA)RJJJ B)1 C)2\nE)DANGER AREA %d30N13430E - %d30N13530E - %d30N13530E - %d30N13430E - %d30N13430E\nF)SFC G)UNL)" % (no, la, la, la - 1, la - 1, la)}
J = lambda upd, faa, *L, **k: {"updated": upd, "stale": [], "entries": list(L), **({"faa_updated": faa} if faa else {}), **k}
n = [0]
def put(j, name="fir"):
    p = os.path.join(T, name + "-notams.json"); n[0] += 1
    with open(p, "w", encoding="utf-8") as f: f.write(j if isinstance(j, str) else json.dumps(j))
    os.utime(p, ns=(n[0] * 10**9,) * 2)
site = J("2026-12-30T07:13Z", "", E("P1/26")); pick = lambda s=site: N.take("fir", lambda: s, now)[0]
def down(): raise OSError("x")
def fails(f):
    try: f(); return False
    except OSError: return True
ok(pick() == site, "NUC 파일이 없으면 사이트"); ok(fails(lambda: N.take("fir", down, now)), "둘 다 없으면 실패")
mine = J("2026-12-30T07:13Z", "2026-12-30T12:57Z", E("P1/26"), E("P2/26")); put(mine)
ok(pick() == mine and N.take("fir", lambda: site, now)[1] == site, "NUC 파일이 새것이면 그것"); ok(N.take("fir", down, now) == (mine, None), "사이트가 안 돼도 NUC 파일로 계속")
ok(pick(J("2026-12-30T12:59Z", "", E("P1/26")))["updated"].endswith("12:59Z"), "사이트의 AIM이 더 새것이면 사이트"); ok(pick(J("2026-12-30T07:13Z", "2026-12-30T12:59Z", E("P9/26")))["entries"][0]["no"] == "P9/26", "사이트의 NMS가 더 새것이면 사이트")
for x, m in ((J("2026-12-30T07:13Z", "2026-12-30T12:20Z", E("P2/26")), "오래된 파일"), (J("2026-12-30T07:13Z", "2026-12-30T12:57Z"), "빈 파일"), (J("2026-12-30T07:13Z", "", E("P2/26")), "합친 시각이 없는 파일"), ("{깨짐", "깨진 파일"), ("[1]", "모양이 다른 파일")): put(x); ok(pick() == site, m + "은 쓰지 않음")
two = [dict(E("P7/26"), loc=c) for c in ("ZYSH", "ZSHA", "ZGZU")] + [dict(E("P7/26", 36), loc="VHHK")]; ok([e["loc"] for e in pick(J("2026-12-30T12:59Z", "", *two))["entries"]] == ["VHHK", "ZGZU"] and len(N.take("day", lambda: J("2026-12-30T12:59Z", "", *two), now)[0]["entries"]) == 4, "여러 공역에 걸친 같은 NOTAM은 하나만(공항 자료는 그대로)")
ok(N.sig(mine) == N.sig(dict(mine, faa_updated="x", updated="y", entries=mine["entries"][::-1])) != N.sig(site), "시각만 바뀌면 같은 내용")
mk, st = T + "/mark", [T + "/a", T + "/b"]; logs = []
def fr(at=now): [open(x, "w").close() for x in st]; return N.fresh(mk, st, lambda *a: logs.append(a), at), sum(map(os.path.exists, st))
put(mine); ok(fr() == (1, 0), "새 내용이면 바로 다시"); ok(fr() == (0, 2), "파일이 그대로면 기다림"); put(dict(mine, faa_updated="2026-12-30T13:00Z")); ok(fr() == (0, 2), "시각만 바뀌면 기다림")
put(dict(mine, entries=[E("P3/26")])); ok(fr() == (1, 0), "내용이 바뀌면 바로 다시"); put(dict(mine, entries=[E("P4/26")])); ok(fr(now + 9999) == (0, 2) and fr() == (1, 0), "오래된 파일은 알리지 않음"); os.remove(T + "/fir-notams.json"); ok(fr() == (0, 2) and not logs, "파일이 없으면 조용히 %s" % logs)
# Map과 항로 대조: NMS로만 온 NOTAM이 AIM 시각이 그대로여도 들어가고, 사이트에 없는 원문만 담음
P = lambda k, la, lo: {k: [((la, lo), "2026-12-24", "x")]}; nav = ({**P("RKPK", 35, 129), **P("RJBB", 35, 141), **P("AAAAA", 35, 132)}, {}); M.A.load = lambda: nav; rmap = {("RKPK", "RJBB"): C.fpl_parse("J01 AAAAA")}
class Mod:
    row = None
    def routes(self): return rmap
    def fir_pairs(self): return {}
    def alts(self): return {}
    def settings(self): return "s", {"RJBB"}
    def get(self, q): return [{"id": "x", **{k: self.row.get(k) for k in ("src", "sig", "at", "body")}}] if self.row else []
    def save_row(self, i, d): self.row = d
def go(X, m):
    if os.path.exists(st[0]): os.remove(st[0])
    return X.tick(m, lambda *a: site, "", "", st[0], lambda *a: logs.append(a), now)
for X in (F, M):
    m = Mod(); ok(go(X, m) == 1 and go(X, m) == 0, "%s 사이트 자료로 저장 %s" % (X.__name__, logs)); put(mine); ok(go(X, m) == 1 and "P2/26" in m.row["body"], X.__name__ + " NMS NOTAM이 안 들어감"); ok(go(X, m) == 0, X.__name__ + " 바뀐 것이 없는데 다시 저장")
    b = json.loads(m.row["body"]); ok(b["src"] == site["updated"], X.__name__ + " 수집 시각은 AIM 시각 그대로"); put(dict(mine, updated="2026-12-30T12:50Z")); ok(go(X, m) == 1 and json.loads(m.row["body"])["src"].endswith("12:50Z"), X.__name__ + " AIM만 새로 받아도 다시 저장"); os.remove(T + "/fir-notams.json")
ok(list(b["raw"]) == ["RJJJ:P2/26"] and b["raw"]["RJJJ:P2/26"] == mine["entries"][1]["full"], "사이트에 없는 원문만 담음 %s" % list(b["raw"]))
ok(M.extra({"areas": [], "unread": ["RJJJ P2/26"]}, mine, site).keys() == {"RJJJ:P2/26"} and M.extra(b, site, site) == {} == M.extra(b, mine, None), "못 그린 NOTAM의 원문, 사이트 자료일 때")
# Check 검수
W.site = lambda name: J("2026-12-30T12:07Z", "", E("S-" + name)); s = N.dt.datetime.now(N.dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"); x = W.notams(); ok([e["no"] for e in x[0]] == ["S-night", "S-day"] and x[2] == "NOTAM 기준 12.30 21:07 KST 수집", "Check: 사이트 자료 %s" % x[2])
for k in ("night", "day", "fir"): put(J("2026-12-30T12:07Z", s, E("L-" + k)), k)
x = W.notams(); ok([e["no"] for e in x[0]] == ["L-night", "L-day"] and x[2].startswith("NOTAM 기준 12.30 21:07 KST 수집, NMS "), "Check: 공항 NOTAM %s" % x[2]); ok(W.firs()[0][0]["no"] == "L-fir", "Check: 공역 NOTAM")
# 비엔티안(VLVT)은 공역 NOTAM이 공항 수집에 들어옴(2026-12-31): 공역에 관한 것만 공역 자료에 더함
V = lambda no, q, sc: {"loc": "VLVT", "no": no, "full": "(%s NOTAMN\nQ) VLVT/Q%s/IV/BO/%s/000/999/1759N10234E005\nA) VLVT\nE) X)" % (no, q, sc)}
d = N.dual({"entries": [{"loc": "RKRR", "no": "A1"}], "locations": ["RKRR"]}, lambda k: {"entries": [V("L1", "RACH", "E"), V("L2", "FFCG", "A"), V("L3", "OATT", "AE"), V("L4", "MXLC", ""), V("L5", "WELW", ""), dict(V("L6", "RACH", "E"), loc="VTBS")]} if k == "night" else {"entries": [V("L1", "RACH", "E")]})
ok([e["no"] for e in d["entries"]] == ["A1", "L1", "L3", "L5"] and d["locations"] == ["RKRR", "VLVT"], "VLVT 공역 NOTAM 더하기 %s" % [e["no"] for e in d["entries"]])
def boom(k): raise OSError()
d = N.dual({"entries": [], "locations": ["RKRR"]}, boom); ok(d["entries"] == [] and d["locations"] == ["RKRR"], "공항 자료를 못 읽으면 그대로")
x, o = N.period({"loc": "VTBB", "no": "H1/26", "to": "", "full": "(H1/26 NOTAMN\nA) VTBB B) 2612010815 C) 2612010943\nE) TEST)", "from": "2026-12-01T08:15"})
ok(x["to"] == "2026-12-01T09:43" and o == ["종료"], "원문 C)로 종료 시각 채우기 %s %s" % (x, o))
x, o = N.period({"to": "2026-12-31T09:43", "est": False, "from": "2026-12-01T08:15", "full": "A) VTBB B) 2612010815 C) 2612310943 EST\nE) X"}); ok(x["est"] is True and o == ["예정"], "EST 표시 %s" % o)
x, o = N.period({"to": "2027-01-01T00:00", "from": "2026-12-01T08:15", "full": "B) 2612010815 C) PERM\nE) X"}); ok(x["to"] == "" and o == ["종료"], "PERM인데 종료 칸이 있음 %s" % o)
x, o = N.period({"to": "", "from": "2026-12-01T08:15", "full": "B) 2612010815 C) PERM\nE) X"}); ok(not o, "PERM 정상")
x, o = N.period({"to": "", "from": "2026-12-01T08:15", "full": "B) 2612010815\nE) CNL NOTAM"}); ok(not o and x["to"] == "", "C) 없는 것은 그대로")
x, o = N.period({"to": "2026-12-05T00:00", "from": "2026-12-02T08:15", "full": "B) 2612010815 C) 2612050000\nE) X"}); ok(x["from"] == "2026-12-01T08:15" and o == ["시작"], "시작 시각 %s" % o)
e0 = {"to": "2026-12-05T00:00", "from": "2026-12-01T08:15", "est": False, "full": "B) 2612010815 C) 2612050000\nE) X"}; ok(N.period(e0) == (e0, []), "같으면 그대로")
import tempfile
SITE = {"updated": "2026-12-31T07:14Z", "faa_updated": "", "entries": [{"loc": "VTBB", "no": "H1/26", "from": "2026-12-01T08:15", "to": "", "full": "B) 2612010815 C) 2612010943\nE) X"}, {"loc": "RKRR", "no": "A2/26", "from": "2026-12-01T08:15", "to": "2026-12-31T09:43", "full": "B) 2612010815 C) 2612310943 EST\nE) X"}], "locations": []}
keep = N.DIR; N.DIR = tempfile.mkdtemp(); j, _ = N.take("fir", lambda: SITE); N.DIR = keep
ok(j["entries"][1]["to"] == "2026-12-01T09:43" and j["entries"][0]["est"] is True and N.ODD["fir"] == ["RKRR A2/26 예정", "VTBB H1/26 종료"], "take가 원문 기준으로 맞춤 %s" % N.ODD)
mk = os.path.join(tempfile.mkdtemp(), "odd"); logs, al = [], []
ok(N.report(mk, lambda *a: logs.append(a), lambda *a: al.append(a)) == 1 and len(al) == 1 and "VTBB H1/26" in al[0][2] and "A2/26" not in al[0][2], "기간 대조 알림 %s" % al)
ok(N.report(mk, lambda *a: logs.append(a), lambda *a: al.append(a)) == 0 and len(al) == 1 and len(logs) == 1, "같은 내용은 다시 알리지 않음")
N.ODD["fir"] = ["RKRR A2/26 예정"]; ok(N.report(mk, lambda *a: logs.append(a), lambda *a: al.append(a)) == 1 and len(al) == 1, "예정 표시만 다르면 알림 없이 기록")
N.ODD.clear()
print("실패", len(bad)); [print(" -", x) for x in bad]; sys.exit(bool(bad))
