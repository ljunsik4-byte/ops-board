"""chk_map.py 점검. 가짜 좌표·항로만 씀(실제 회사 항로를 넣지 말 것). python3 test_map.py"""
import datetime as dt, json, os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chk_check as C, chk_fir as F, chk_map as M
T = tempfile.mkdtemp(); now = dt.datetime(2026, 12, 24, 22, 0, tzinfo=dt.timezone.utc).timestamp(); bad = []
def ok(c, m): bad.append(m) if not c else None
P = lambda n, la, lo, d="2026-12-24": {n: [((la, lo), d, "x")]}
nav = ({**P("RKPK", 35, 129), **P("RJBB", 35, 141), **P("AAAAA", 35, 132), **P("BBBBB", 35, 138, "2013-10-17")}, {})
rmap = {("RKPK", "RJBB"): C.fpl_parse("J01 AAAAA Y901 BBBBB\nJ02 AAAAA DCT ZZZZZ"), ("RJBB", "RKPK"): C.fpl_parse("J01 BBBBB Y901 AAAAA"), ("RKPK", "ZZZZ"): C.fpl_parse("J01 AAAAA")}
def N(no, q, e, d="", f="2026-12-20T00:00", t="2027-01-20T00:00", tail="F)SFC G)UNL", est=False): return {"loc": "RJJJ", "no": no, "from": f, "to": t, "est": est, "seen": "", "full": "(%s NOTAMN\nQ)RJJJ/Q%s/IV/BO/W/000/999/3500N13500E030\nA)RJJJ B)1 C)2\n%sE)%s\n%s)" % (no, q, "D)%s\n" % d if d else "", e, tail)}
BOX = "DANGER AREA 3530N13430E - 3530N13530E - 3430N13530E - 3430N13430E - 3530N13430E"
E = [N("P1/26", "RDCA", BOX, "24-31 1930-2200"), N("P2/26", "RDCA", BOX.replace("353", "453").replace("343", "443")), N("P3/26", "RDCA", BOX, f="2027-01-10T00:00"), N("P4/26", "WPLW", "PJE WI RADIUS 5NM OF 3500N13500E"),
     N("P5/26", "RDCA", "DANGER AREA 10NM EITHER SIDE OF LINE 3400N13500E 3600N13500E"), N("P6/26", "RDCA", BOX, tail="F)SFC G)FL050"), N("P7/26", "RDCA", "DANGER AREA NEAR 3500N13500E"), N("Z1/26", "PFCA", "Y901 FL390 NOT AVBL"),
     N("P8/26", "RDCA", BOX, "24 2300-2359, 25-26 0000-0200 2300-2359"), N("P9/26", "RDCA", BOX, t="2026-12-24T21:00", est=True), N("P10/26", "RDCA", BOX, t="2026-12-24T21:00")]
J = {"updated": "u1", "stale": [], "entries": E}; r = M.build(rmap, J, now, nav); A = {a["n"]: a for a in r["areas"]}
ok(sorted(A) == ["P1/26", "P2/26", "P4/26", "P5/26", "P6/26", "P8/26", "P9/26"], "담은 구역 이상 %s" % sorted(A)); ok(r["unread"] == ["RJJJ P7/26"], "모양을 못 읽은 구역 %s" % r["unread"])
ok(A["P1/26"]["s"][0][0] == "p" and A["P1/26"]["s"][0][1][0] == [35.5, 134.5] and A["P4/26"]["s"] == [["c", [35.0, 135.0], 5.0]] and A["P5/26"]["s"][0][0] == "b" and A["P5/26"]["s"][0][2] == 10, "모양 이상")
ok(A["P4/26"]["k"] == "check" and A["P1/26"]["k"] == "stop", "종류 이상"); R = r["routes"]
ok([(x["d"], x["a"], x["n"], x["main"], len(x["pts"])) for x in R] == [("RJBB", "RKPK", "J01", True, 4), ("RKPK", "RJBB", "J01", True, 4), ("RKPK", "RJBB", "J02", False, 3), ("RKPK", "ZZZZ", "J01", True, 0)], "항로 이상 %s" % R)
ok(R[2]["lack"] == ["ZZZZZ"] and R[1]["old"] == ["BBBBB"] and R[1]["pts"][1] == ["AAAAA", 35, 132], "좌표 표시 이상")
ok(A["P1/26"]["hit"] == [0, 1, 2] and A["P5/26"]["hit"] == [0, 1, 2] and not A["P2/26"]["hit"] and not A["P6/26"]["hit"], "항로와 겹침 이상")
hits = {h["no"] for h in F.build(rmap, dict(J, entries=[e for e in E if e["no"][0] == "P"]), {}, now, nav)["hits"]}; ok(hits == {a["n"] for a in r["areas"] if a["hit"] and a["k"] == "stop"}, "대시보드와 다름 %s" % hits)
for e in E:
    if F.soon(e, now): ok(M.windows(e, now) == F.windows(e, now), "적용 시간이 chk_fir와 다름 %s %s %s" % (e["no"], M.windows(e, now)[:3], F.windows(e, now)[:3]))
ok(not any("full" in a for a in r["areas"]), "원문을 넣음"); r0 = M.build(rmap, J, now, None); ok(not r0["nav"] and len(r0["areas"]) == 7 and not any(x["pts"] for x in r0["routes"]), "좌표 파일이 없을 때")
class Mod:
    row, n, fail = None, 0, False
    def routes(self): return rmap
    def get(self, q): return [{"id": "x", **{k: self.row[k] for k in ("src", "sig", "at")}}] if self.row else []
    def save_row(self, i, d):
        if self.fail: raise RuntimeError("x")
        ok(i == ("x" if self.row else None), "행 번호"); self.row = d; self.n += 1
m = Mod(); st = T + "/map.time"; logs = []; M.A.load = lambda: nav; go = lambda t: M.tick(m, lambda *a: J, "", "", st, lambda *a: logs.append(" ".join(map(str, a))), t); later = lambda: os.utime(st, (now, now))
ok(go(now) == 1 and m.row["owner"] == "__firmap__" and m.row["img"] == "-" and len(json.loads(m.row["body"])["areas"]) == 7, "저장 안 됨 %s" % logs); later(); ok(go(now + 60) == 0 and go(now + 1300) == 0 and m.n == 1, "바뀐 것이 없는데 다시 저장")
J["updated"] = "u2"; later(); ok(go(now + 1300) == 1 and m.n == 2, "새 수집인데 저장 안 함"); rmap[("RJBB", "RKPK")][0]["rt"] = "AAAAA"; later(); ok(go(now + 1300) == 1, "항로가 바뀌었는데 저장 안 함")
m.fail = True; J["updated"] = "u3"; later(); ok(go(now + 1300) == 0 and "실패" in logs[-1], "실패가 밖으로 나감"); ok(not any(x in " ".join(logs) for x in ("AAAAA", "Y901")), "로그에 항로가 남음")
print("실패", len(bad)); [print(" -", x) for x in bad]; sys.exit(bool(bad))
