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
K = lambda no, e, **k: dict(N(no, "RTCA", e, **k), loc="RKRR")
SODO = "TEMPO PROHIBITED AREA ACT AS FLW: 1. AREA : A CIRCLE RADIUS 2NM CENTERED ON 373428N1265938E 2. BUFFER ZONE : TEMPO BUFFER ZONE FM OUTSIDE OF PROHIBITED AREA TO\n10NM 3. RMK : CTC ROKAF SODO AT 031-000-0000/1\nOR 031-000-0001 THEN CTC MCRC ON FREQ"
E += [K("R1/26", "TEMPO RESTRICTED AREA A CIRCLE RADIUS 3NM CENTERED ON 352000N1290000E", tail="F)SFC G)1000FT AMSL"), K("R2/26", "TEMPO RESTRICTED AREA A CIRCLE RADIUS 3NM CENTERED ON 330000N1240000E"), K("S1/26", SODO), K("R3/26", "TEMPO RESTRICTED AREA 3520N12800E - 3520N13000E - 3600N13000E - 3600N12800E")]
J = {"updated": "u1", "stale": [], "entries": E}; r = M.build(rmap, J, now, nav); A = {a["n"]: a for a in r["areas"]}
ok(sorted(A) == ["P1/26", "P2/26", "P4/26", "P5/26", "P6/26", "P7/26", "P8/26", "P9/26", "R1/26", "R2/26", "R3/26", "S1/26"], "담은 구역 이상 %s" % sorted(A)); ok(not r["unread"] and A["P7/26"]["pt"] and not A["P7/26"]["hit"], "반경 없는 구역 %s" % r["unread"])
ok(A["P1/26"]["s"][0][0] == "p" and A["P1/26"]["s"][0][1][0] == [35.5, 134.5] and A["P4/26"]["s"] == [["c", [35.0, 135.0], 5.0]] and A["P5/26"]["s"][0][0] == "b" and A["P5/26"]["s"][0][2] == 10, "모양 이상")
ok(A["P4/26"]["k"] == "check" and A["P1/26"]["k"] == "stop", "종류 이상"); R = r["routes"]
ok([(x["d"], x["a"], x["n"], x["main"], len(x["pts"])) for x in R] == [("RJBB", "RKPK", "J01", True, 4), ("RKPK", "RJBB", "J01", True, 4), ("RKPK", "RJBB", "J02", False, 3), ("RKPK", "ZZZZ", "J01", True, 0)], "항로 이상 %s" % R)
ok(R[2]["lack"] == ["ZZZZZ"] and R[1]["old"] == ["BBBBB"] and R[1]["pts"][1] == ["AAAAA", 35, 132], "좌표 표시 이상")
ok(A["P1/26"]["hit"] == [0, 1, 2] and A["P5/26"]["hit"] == [0, 1, 2] and not A["P2/26"]["hit"] and not A["P6/26"]["hit"], "항로와 겹침 이상")
hits = {h["no"] for h in F.build(rmap, dict(J, entries=[e for e in E if e["no"][0] == "P"]), {}, now, nav)["hits"]}; ok(hits == {a["n"] for a in r["areas"] if a["hit"] and a["k"] == "stop"}, "대시보드와 다름 %s" % hits)
for e in E:
    if F.soon(e, now): ok(M.windows(e, now) == F.windows(e, now), "적용 시간이 chk_fir와 다름 %s %s %s" % (e["no"], M.windows(e, now)[:3], F.windows(e, now)[:3]))
ok(not any("full" in a for a in r["areas"]), "원문을 넣음"); r0 = M.build(rmap, J, now, None); ok(not r0["nav"] and len(r0["areas"]) == 12 and not any(x["pts"] for x in r0["routes"]), "좌표 파일이 없을 때")
class Mod:
    row, n, fail = None, 0, False
    def routes(self): return rmap
    def settings(self): return "s", {*LOC, "ALL"}
    al = {}
    def alts(self): return self.al
    def get(self, q): return [{"id": "x", **{k: self.row[k] for k in ("src", "sig", "at")}}] if self.row else []
    def save_row(self, i, d):
        if self.fail: raise RuntimeError("x")
        ok(i == ("x" if self.row else None), "행 번호"); self.row = d; self.n += 1
LOC = ["RJBB"]; m = Mod(); st = T + "/map.time"; logs = []; M.A.load = lambda: nav; go = lambda t: M.tick(m, lambda *a: J, "", "", st, lambda *a: logs.append(" ".join(map(str, a))), t); later = lambda: os.utime(st, (now, now))
ok(go(now) == 1 and m.row["owner"] == "__firmap__" and m.row["img"] == "-" and len(json.loads(m.row["body"])["areas"]) == 12, "저장 안 됨 %s" % logs); later(); ok(go(now + 60) == 0 and go(now + 1300) == 0 and m.n == 1, "바뀐 것이 없는데 다시 저장")
LOC = ["RJBB", "RJFR"]; later(); ok(go(now + 1300) == 1 and m.n == 2, "공항 목록이 바뀌었는데 저장 안 함"); m.n = 1; J["updated"] = "u2"; later(); ok(go(now + 1300) == 1 and m.n == 2, "새 수집인데 저장 안 함"); rmap[("RJBB", "RKPK")][0]["rt"] = "AAAAA"; later(); ok(go(now + 1300) == 1, "항로가 바뀌었는데 저장 안 함")
rmap[("RKPK", "RKSI")] = C.fpl_parse("J01 AAAAA"); h = [x for x in F.build(rmap, dict(J, entries=E), {}, now, nav)["hits"] if x["no"] == "S1/26"]; ok(len(h) == 1 and h[0]["cat"] == "부정기편 연락" and h[0]["routes"] == ["RKPK-RKSI"] and "031-000-0000/1, 031-000-0001" in h[0]["text"], "SODO 대시보드 %s" % h); del rmap[("RKPK", "RKSI")]
ok(not any(A[x]["near"] for x in ("R1/26", "R2/26", "R3/26", "P1/26")), "근처일 뿐인 구역은 공항에 넣지 않음")
X = [N("X1/26", "WUXX", "UAS WI RADIUS 6NM OF 3500N13500E"), N("X2/26", "RTCA", "TEMPO RESTRICTED AREA RADIUS 6NM OF 3500N13500E"), N("X3/26", "WLLW", "BALLOONS WI RADIUS 6NM OF 3500N13500E"), N("X4/26", "WLLW", "BALLOONS WI RADIUS 6NM OF 4500N13500E"), N("X5/26", "CSAS", "MSSR 200NM RADIUS CENTRED ON 3500N13500E")]
nv = ({**nav[0], "RJIN": [((35.0, 135.05), "2026-01-01", "x")], "RJNR": [((35.0, 135.3), "2026-01-01", "x")], "RJFR": [((35.0, 136.5), "2026-01-01", "x")]}, nav[1]); r2 = M.build(rmap, dict(J, entries=X), now, nv, {"RJIN", "RJNR", "RJFR", "ZZZY"}); B = {a["n"]: {c: d for c, d in a["near"].items() if c in ("RJIN", "RJNR", "RJFR")} for a in r2["areas"]}
ok(B == {"X1/26": {"RJIN": 0}, "X2/26": {"RJIN": 0}, "X3/26": {"RJIN": 0}, "X4/26": {}}, "해외·교체공항 포함 %s" % B); ok({"RJIN", "RKPK", "RJFR"} <= set(r2["apts"]) and "ZZZY" not in r2["apts"], "공항 목록·기구 %s" % r2["apts"])
X = [N("Y1/26", "ARLT", "FPL PROC FOR FLT DEP RJFR"), N("Y2/26", "RTCA", "TEMPO RESTRICTED AREA RADIUS 6NM OF 4500N13500E EXC ACFT INBOUND TO RJFR"), N("Y3/26", "ARLT", "NARITA AIRPORT CTC FUKUOKA FIR, KAOHSIUNG CITY"), N("Y4/26", "ARLT", "FPL PROC FOR XRJFR"), N("Y5/26", "WPLW", "PJE NEAR KANSAI INTL AIRPORT")]
r2 = M.build(rmap, dict(J, entries=X), now, nv, {"RJFR", "RJAA", "RJFF", "RCKH"}); B = {a["n"]: (a["k"], a["men"], len(a["s"])) for a in r2["areas"]}
ok(B == {"Y2/26": ("stop", ["RJFR"], 1), "Y5/26": ("check", ["RJBB"], 0)}, "공항 언급(좌표 없는 안내성 NOTAM은 뺌, 2026-12-31) %s" % B)
ok(M.notice("Q)VTBB/QARCA/\nE)AIRSPACE UPGRADED TO PINK AWY VTBD", "") is False and M.notice("Q)RJJJ/QPFCA/\nE)FLOW CTL FOR RJCC", "") and M.notice("Q)ZHWH/QXXXX/\nE)X", "stop") is False and M.notice("Q)ZSHA/QXXXX/\nE)SCHEDULE FLIGHT ADJUSTED", "check"), "안내성 NOTAM 판별")
ok(A["P6/26"]["low"] == [0, 1, 2] and not A["P1/26"]["low"] and not A["P2/26"]["low"], "저고도라도 항로가 지나는 구역 %s" % A["P6/26"])
g = lambda x: M.tag("(X\nQ)RJJJ/QRTCA/\nE)%s)" % x); ok([g(x) for x in ("AREA ACT EXC IFR ACFT.", "RMK : EXCEPT FOR ALL IFR FLT", "NOT APPLICABLE TO IFR TRAFFIC. TEL 1", "APPLIES ONLY TO VFR ACFT")] == ["ifr"] * 3 + ["vfr"], "IFR 제외 못 읽음")
ok(not any(g(x) for x in ("ATC WILL NOT CLEAR NON-PARTICIPATING IFR FLT THRU THIS AREA.", "EXC IFR ACFT WITH ATC CLEARANCE", "EXC IFR ACFT, WITH PRIOR APV", "EXC IFR ACFT UNDER ATC CONTROL", "EXC SKED CIV ACFT INBOUND TO RKJY")), "조건이 있는데 IFR 제외로 읽음")
g = lambda x: M.exc("(X\nE)%s)" % x); ok(g("AREA RMK : EXC SKED CIV ACFT TO RKJY 2. EXCLUDING THE AREA THAT OVERLAP WITH ATS RTE V1") == "EXC SKED CIV ACFT TO RKJY / EXCLUDING THE AREA THAT OVERLAP WITH ATS RTE V1" and g("FILE ALTN AWY AS FLW EXC DEPARTURE ACFT FM RJCC. A") == "" and g("AREA (EXC TOKYO CTR) B") == "", "예외 문구")
X = [N("W1/26", "WPLW", "PJE LDG SITE : 3500N13500E"), N("W2/26", "WLLW", "BALLOON RELEASING POINT: 3500N13500E FLOATING TIME : APRX 2HR30MIN"), N("W3/26", "WPLW", "PJE WI 5NM NEAR PLACE 3500N13500E"), N("W4/26", "RDCA", "DANGER AREA NEAR 3500N13500E")]
X += [N("W6/26", "WWLW", "ABCD VOLCANO (3500N 13500E) ON ALERT LVL\n3 (HIGH LVL OF UNREST)."), N("W7/26", "WWLW", "VOLCANIC ASH AREA 3530N13430E - 3530N13530E - 3430N13530E - 3430N13430E - 3530N13430E"), N("W8/26", "WULW", "UAS AT 3500N 13500E")]; X.append(N("W5/26", "WPLW", "PJE LDG SITE : (1)3500N13500E (2)3600N13600E (3)3500N13500E"))
r2 = M.build(rmap, dict(J, entries=X), now, nav); B = {a["n"]: (a["pt"], a["s"], a["hit"] + a["low"] + a["apr"], a["near"]) for a in r2["areas"] if a.get("pt")}; V = {a["n"]: a for a in r2["areas"]}
ok(V["W6/26"]["txt"] == "ABCD 화산 · 경보 3단계" and V["W7/26"]["s"][0][0] == "p" and V["W7/26"]["hit"] and "pt" not in V["W7/26"] and M.volcano("E)VOLCANIC ACT") == "", "화산 %s" % V)
ok(B == {"W1/26": ("낙하산", [["d", [35.0, 135.0]]], [], {}), "W2/26": ("기구", [["d", [35.0, 135.0]]], [], {}), "W6/26": ("화산", [["d", [35.0, 135.0]]], [], {}), "W4/26": ("위험·제한구역", [["d", [35.0, 135.0]]], [], {}), "W8/26": ("무인기", [["d", [35.0, 135.0]]], [], {}), "W5/26": ("낙하산", [["d", [35.0, 135.0]], ["d", [36.0, 136.0]]], [], {})} and r2["unread"] == ["RJJJ W3/26"], "반경이 없는 NOTAM %s %s" % (B, r2["unread"]))
X = [N("T1/26", "ARCA", "EASTBOUND PACOTS TRACKS BETWEEN A AND B,\nTRACK 1. RJFR ROUTE : AAAAA"), N("T2/26", "RDCA", BOX + " EASTBOUND PACOTS TRACKS AFFECTED RJFR"), N("T3/26", "ARCA", "WESTBOUND PACOTS TRACKS RJFR"), dict(N("T4/26", "ARCA", "EASTBOUND PACOTS TRACKS RJFR"), loc="KZAK")]
ok(sorted(a["n"] for a in M.build(rmap, dict(J, entries=X), now, nv, {"RJFR"})["areas"]) == ["T2/26"], "PACOTS 안내는 뺌(KZAK 것은 안내성 NOTAM으로 빠짐)")
B = "ROUTE REMARKS FOR M1 CONDITIONAL ROUTE (CDR) AVAILABILITY: CDR11. WEEKDAYS DEPARTING FROM RJFR"; V = lambda no, e, q="ANXX", loc="VTBB": dict(N(no, q, e), loc=loc)
X = [V("U1/26", B), V("U2/26", B + " AND RJFR CTR CLSD"), V("U3/26", BOX + " CDR 1 RJFR", "RDCA"), V("U4/26", B, loc="RJJJ"), V("U5/26", "FPL PROC FOR RJFR")]
ok(sorted(a["n"] for a in M.build(rmap, dict(J, entries=X), now, nv, {"RJFR"})["areas"]) == ["U2/26", "U3/26"], "CDR·FPL 안내는 빼고 폐쇄·구역이 적힌 것만 남김")
AL = {("RJBB", "RKPK"): {"rt": "BBBBB AAAAA", "lo": 100, "hi": 200}, ("RJBB", "RJNR"): {"rt": "QQQQQ", "lo": None, "hi": None}, ("RJBB", "ZZZZ"): {"rt": "AAAAA", "lo": None, "hi": None}}
X = [N("V1/26", "RDCA", BOX, tail="F)SFC G)FL150"), N("V2/26", "RDCA", BOX, tail="F)FL250 G)UNL"), N("V3/26", "RDCA", BOX)]; r2 = M.build(rmap, dict(J, entries=X), now, nv, (), AL); r3 = M.build(rmap, dict(J, entries=X), now, nv); B = {a["n"]: (a["hit"], a["low"]) for a in r2["areas"]}; n0 = len(r3["routes"]); q = r2["routes"][n0:]
ok(r2["alt"] and not r3["alt"] and r2["routes"][:n0] == r3["routes"] and [(x["d"], x["a"], x["alt"], x["main"], bool(x["pts"])) for x in q] == [("RJBB", "RJNR", 1, False, True), ("RJBB", "RKPK", 1, False, True), ("RJBB", "ZZZZ", 1, False, False)] and q[0]["lack"] == ["QQQQQ"], "교체공항 항로 담기 %s" % q)
ok(n0 + 1 in B["V1/26"][0] and n0 + 1 in B["V2/26"][1] and n0 + 1 in B["V3/26"][0] and 0 in B["V1/26"][1] and 0 in B["V2/26"][0], "교체공항 항로는 저장된 고도로 %s" % B)
ok([[[i for i in a[k] if i < n0] for k in ("hit", "low", "apr")] for a in r2["areas"]] == [[a[k] for k in ("hit", "low", "apr")] for a in r3["areas"]], "교체공항 항로가 기본 항로 결과를 바꿈")
ok("SODO" in A["S1/26"]["sodo"] and [s[2:] for s in A["S1/26"]["s"]] == [[2.0], [12.0, "buffer"]] and "sodo" not in A["R1/26"], "SODO 구역 %s" % A["S1/26"])
m.n = 0; later(); ok(go(now + 1300) == 0, "바뀐 것 없음"); m.al = AL; later(); ok(go(now + 1300) == 1 and json.loads(m.row["body"])["alt"], "교체공항 항로가 바뀌었는데 저장 안 함"); m.al = None; later(); ok(go(now + 1300) == 1 and not json.loads(m.row["body"])["alt"], "교체공항 항로를 못 읽어도 저장"); m.al = {}
class Q:
    t, u = "a", "1"
    def settings(self): return self.u, set()
    def get(self, q): return [{"updated_at": self.t}] if self.t else []
q, sn, ss = Q(), T + "/seen", [T + "/a", T + "/b"]; mk = lambda: [open(x, "w").close() for x in ss]; left = lambda: sum(os.path.exists(x) for x in ss); mk(); pk = lambda: M.poke(q, sn, ss, lambda *a: logs.append(" ".join(map(str, a))))
ok(pk() == 1 and left() == 2, "처음에는 기록만"); ok(pk() == 0 and left() == 2, "바뀐 것이 없음"); q.t = "b"; ok(pk() == 1 and left() == 0, "항로가 바뀌면 바로 다시"); mk(); q.u = "2"; ok(pk() == 1 and left() == 0, "노선이 바뀌면 바로 다시"); q.get = None; ok(pk() == 0 and "실패" in logs[-1], "확인 실패가 밖으로 나감")
m.fail = True; J["updated"] = "u3"; later(); ok(go(now + 1300) == 0 and "실패" in logs[-1], "실패가 밖으로 나감"); ok(not any(x in " ".join(logs) for x in ("AAAAA", "Y901")), "로그에 항로가 남음")
print("실패", len(bad)); [print(" -", x) for x in bad]; sys.exit(bool(bad))
