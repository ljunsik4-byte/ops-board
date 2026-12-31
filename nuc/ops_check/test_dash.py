"""chk_dash.py 점검. 가짜 NOTAM만 씀. python3 test_dash.py"""
import json, os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chk_dash as D, chk_fir as F, chk_src as N
T = tempfile.mkdtemp(); N.DIR = T; bad = []; now = N.ep("2026-12-30T13:00Z"); mk = T + "/dash.seen"; logs = []; reads = []
def ok(c, m): bad.append(m) if not c else None
E = lambda no, text="A", loc="RKPK": {"loc": loc, "no": no, "from": "2026-12-20T00:00", "to": "", "est": False, "d": "", "seen": "", "full": "(%s E)%s)" % (no, text)}
J = lambda upd, faa, *L: {"updated": upd, "stale": [], "entries": list(L), **({"faa_updated": faa} if faa else {})}
n = [0]
def put(name, j):
    n[0] += 1; p = os.path.join(T, name + "-notams.json"); open(p, "w").write(json.dumps(j)); os.utime(p, ns=(n[0] * 10**9,) * 2)
S = {"night": J("2026-12-30T12:07Z", "", E("A1/26"), E("A2/26"), E("A3/26")), "day": J("2026-12-30T12:09Z", "", E("B1/26"))}
def site(k): reads.append(k); return S[k]
class Mod:
    rows, fail = [{"id": "hit", "data": {"owner": "__firhit__", "body": "{}"}}], False
    def get(self, q): return [{"id": r["id"], "kind": r["data"].get("kind"), "body": r["data"].get("body")} for r in self.rows]
    def save_row(self, i, d):
        if self.fail: raise RuntimeError("x")
        if i: next(r for r in self.rows if r["id"] == i)["data"] = d
        else: self.rows.append({"id": "ntm", "data": d})
m = Mod(); go = lambda t=now: D.tick(m, site, mk, lambda *a: logs.append(" ".join(map(str, a))), t); body = lambda: json.loads(m.rows[1]["data"]["body"])
ok(go() == 0 and not reads and len(m.rows) == 1, "합친 파일이 없으면 아무것도 안 함")
put("night", J("2026-12-30T12:07Z", "2026-12-30T12:58Z", E("A1/26"), E("A2/26", "B"), E("A4/26"))); put("day", J("2026-12-30T12:09Z", "2026-12-30T12:58Z", E("B1/26")))
ok(go() == 1 and [e["no"] for e in body()["sets"]["night"]["add"]] == ["A2/26", "A4/26"] and body()["sets"]["night"]["gone"] == ["RKPK:A3/26"] and body()["sets"]["day"]["add"] == [] and m.rows[1]["data"]["kind"] == "ntm" and m.rows[1]["data"]["at"] == str(int(now)), "다른 것만 저장 %s" % logs)
reads.clear(); ok(go(now + 60) == 0 and not reads, "그대로면 사이트를 읽지 않음"); put("day", J("2026-12-30T12:09Z", "2026-12-30T13:01Z", E("B1/26"))); ok(go(now + 60) == 0 and not reads, "시각만 바뀌면 다시 저장 안 함")
put("day", J("2026-12-30T12:09Z", "2026-12-30T13:01Z", E("B1/26"), E("B2/26"))); m.fail = True; ok(go(now + 60) == 0 and go(now + 120) == 0 and sum("실패" in x for x in logs) == 1, "실패는 한 번만 기록"); m.fail = False; ok(go(now + 180) == 1 and len(body()["sets"]["day"]["add"]) == 1 and len(m.rows) == 2, "다음에 다시 저장")
for k in ("night", "day"): j = json.load(open(os.path.join(T, k + "-notams.json"))); put(k, dict(j, faa_updated="2026-12-30T13:05Z")); S[k] = dict(j, faa_updated="2026-12-30T13:10Z")
ok(go(now + 200) == 0, "내용이 같으면 그대로")
for k in ("night", "day"): put(k, dict(json.load(open(os.path.join(T, k + "-notams.json"))), faa_updated="2026-12-30T14:00Z"))
ok(go(now + 3800) == 1 and not body()["sets"]["day"]["add"] and not body()["sets"]["night"]["gone"], "한 시간 뒤 사이트와 같아졌으면 비움"); ok(go(now + 9000) == 0 or not body()["sets"]["day"], "비운 뒤")
S["day"]["faa_updated"] = "2026-12-30T14:30Z"; ok(D.diff(N.local("day", now + 3600), S["day"]) is None, "사이트가 더 새것이면 덧붙이지 않음")
os.remove(mk); m.rows[1:] = []; S["day"] = J("2026-12-30T12:09Z", ""); put("day", J("2026-12-30T12:09Z", "2026-12-30T12:58Z", *(E("C%d/26" % i) for i in range(500)))); ok(go() == 1 and len(m.rows) == 1 and "덧붙이지 않음" in logs[-1], "너무 많으면 덧붙이지 않음 %s" % logs[-1:])
put("day", J("2026-12-30T12:09Z", "2026-12-30T12:58Z", E("B2/26"))); ok(go() == 1 and body()["sets"]["day"]["add"], "다시 덧붙임")
for k in ("night", "day"): os.remove(os.path.join(T, k + "-notams.json"))
ok(go(now + 60) == 1 and body()["sets"] == {"night": None, "day": None}, "합친 파일이 없어지면 비움"); ok(go(now + 120) == 0, "비운 뒤에는 그대로")
# 항로 대조는 ntm 행을 건드리지 않음
class M2(Mod):
    rows = [{"id": "ntm", "data": {"kind": "ntm", "body": "{}"}}]
    def routes(self): return {("RKPK", "RJBB"): [{"name": "J01", "rt": "AAAAA", "note": ""}]}
    def fir_pairs(self): return {}
    def save_row(self, i, d): self.got = (i, d)
F.A.load = lambda: None; z = M2(); F.tick(z, lambda *a: J("2026-12-30T07:13Z", "", E("Z1/26")), "", "", T + "/f", lambda *a: logs.append(a), now); ok(z.got[0] is None and z.got[1]["at"] == str(int(now)) and "kind" not in z.got[1], "항로 대조 행이 섞임")
print("실패", len(bad)); [print(" -", x) for x in bad]; sys.exit(bool(bad))
