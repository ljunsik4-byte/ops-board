"""chk_fir.py 점검. 가짜 좌표·항로·Claude만 씀(실제 회사 항로를 넣지 말 것). python3 test_fir.py"""
import datetime as dt, json, os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chk_check as C, chk_fir as F
T = tempfile.mkdtemp(); now = dt.datetime(2026, 12, 24, 22, 0, tzinfo=dt.timezone.utc).timestamp(); bad = []
def ok(c, m): bad.append(m) if not c else None
P = lambda n, la, lo: {n: [((la, lo), "2026-12-24", "x")]}
nav = ({**P("RKPK", 35, 129), **P("RJBB", 35, 141), **P("AAAAA", 35, 132), **P("BBBBB", 35, 138)}, {})
rmap = {("RKPK", "RJBB"): C.fpl_parse("J01 AAAAA Y901 BBBBB"), ("RJBB", "RKPK"): C.fpl_parse("J01 BBBBB Y901 AAAAA")}
def N(no, q, e, d="", f="2026-12-20T00:00", t="2027-01-20T00:00", tail="F)SFC G)UNL"): return {"loc": "RJJJ", "no": no, "from": f, "to": t, "est": False, "seen": "", "full": "(%s NOTAMN\nQ)RJJJ/Q%s/IV/BO/W/000/999/3500N13500E030\nA)RJJJ B)1 C)2\n%sE)%s\n%s)" % (no, q, "D)%s\n" % d if d else "", e, tail)}
BOX = "DANGER AREA 3530N13430E - 3530N13530E - 3430N13530E - 3430N13430E - 3530N13430E"
E = [N("P1/26", "RDCA", BOX, "24-31 1930-2200"), N("P2/26", "RDCA", BOX.replace("353", "453").replace("343", "443")), N("P3/26", "RDCA", BOX, f="2027-01-10T00:00"), N("P4/26", "WPLW", BOX.replace("DANGER AREA", "PJE")),
     N("Z1/26", "PFCA", "FLOW CTL RTE Y901 FL390 NOT AVBL AT AAAAA", "1930-2200"), N("Z2/26", "ARCS", "CDR Y901 AVBL"), N("Z3/26", "ARLC", "Y901 CLSD BTN AAAAA AND BBBBB"), N("Z4/26", "PFCA", "Y555 FL390 NOT AVBL"), N("Z5/26", "PFCA", "AAAAA FL310 NOT AVBL")]
asked, reply = [], [None]
def fake(work, prompt, tools, exe=None):
    asked.append(prompt); ok(tools == "", "Claude에 도구를 줌")
    if reply[0]: raise reply[0]
    ids = {no: i for i, no in enumerate([l.split()[0].strip("(") for l in prompt.split("\n") if l.startswith("(")], 1)}; g = lambda no, kind, r, q: {"id": ids[no], "kind": kind, "routes": r, "quote": q, "text": no + " 설명"}
    return {"items": [x for x in (g("Z1/26", "level", [0], "FL390 NOT  AVBL") if "Z1/26" in ids else 0, g("Z2/26", "", [], "") if "Z2/26" in ids else 0, g("Z3/26", "reroute", [0, 1, 99], "Y901 CLSD") if "Z3/26" in ids else 0, g("Z5/26", "level", [0], "없는 구절") if "Z5/26" in ids else 0, {"id": 77}, {"id": 0, "kind": ""}) if x]}, 0.1
C.ask = fake; J = {"updated": "u1", "stale": [], "entries": E}
r = F.build(rmap, J, {}, now, nav); H = {h["no"]: h for h in r["hits"]}
ok(sorted(H) == ["P1/26", "Z1/26", "Z3/26"], "고른 것 이상 %s" % sorted(H)); ok(r["pending"] == ["RJJJ Z5/26"], "근거 없는 답은 미분류여야 함 %s" % r["pending"])
ok(H["P1/26"]["cat"] == "위험·제한구역" and H["P1/26"]["text"] == "BBBBB~AAAAA, AAAAA~BBBBB 구간, 전 고도" and len(H["P1/26"]["routes"]) == 2, "구역 설명 이상 %s" % H["P1/26"]["text"])
w = H["P1/26"]["win"]; ok(len(w) == 7 and all(b - a == 9000 for a, b in w), "적용 시간 이상 %s" % w); ok(H["Z1/26"]["cat"] == "고도 제한" and H["Z1/26"]["routes"] == ["RJBB-RKPK"] and len(H["Z1/26"]["win"]) == 9 or len(H["Z1/26"]["win"]) == 8, "고도 제한 이상 %s" % H["Z1/26"])
ok(H["Z3/26"]["routes"] == ["RJBB-RKPK", "RKPK-RJBB"], "없는 항로 번호를 받음"); ok("Z4/26" not in asked[0] and "P4/26" not in asked[0] and "P1/26" not in asked[0], "물을 필요 없는 것을 물음")
r2 = F.build(rmap, J, r, now, nav); ok(len(asked) == 2 and "Z1/26" not in asked[1] and "Z5/26" in asked[1] and len(r2["hits"]) == 3, "나눈 것을 다시 물음")
J2 = dict(J, entries=[dict(e, full=e["full"].replace("FL390", "FL370")) for e in E]); F.build(rmap, J2, r, now, nav); ok("Z1/26" in asked[2] and "Z3/26" not in asked[2], "원문이 바뀌면 다시 물어야 함")
reply[0] = C.Fail("한도"); r3 = F.build(rmap, J, {}, now, nav); ok([h["no"] for h in r3["hits"]] == ["P1/26"] and len(r3["pending"]) == 4, "Claude 실패 때 구역만 남아야 함"); reply[0] = None
r4 = F.build(rmap, J, {}, now, None); ok(not r4["nav"] and "P1/26" not in [h["no"] for h in r4["hits"]], "좌표 없을 때")
w = F.windows(N("Z9/26", "XXXX", "X", f="2026-12-26T11:34", t="2026-12-26T12:01"), now); ok([[dt.datetime.fromtimestamp(x, dt.timezone.utc).strftime("%H%M") for x in v] for v in w] == [["1134", "1201"]], "분 단위 시각 이상 %s" % w)
CR = lambda no, seg, d0, d1: dict(N(no, "ARCS", "X"), full="(%s NOTAMN\nA)RKRR B)26122%d2100 C)26122%d2100\nE)CONDITIONAL ROUTE(CDR2) AVBL AS FLW, NEW\nNR ROUTE TIME FM TIME TO LOWER LVL UPPER LVL\n1 CCCCC-DDDDD 122%d2100 122%d2100 FL150 FL600\n2 %s 122%d1300 122%d2100 11,000FT AMSL FL600)" % (no, d0, d1, d0, d1, seg, d1, d1), seen="x")
rm2 = {("RKPK", "RJBB"): C.fpl_parse("J01 AAAAA Y901 BBBBB"), ("RJBB", "RKPK"): C.fpl_parse("J01 BBBBB AAAAA")}
r5 = F.build(rm2, dict(J, entries=[CR("Z6/26", "BBBBB-AAAAA", 4, 5), CR("Z7/26", "AAAAA-BBBBB", 4, 5), CR("Z8/26", "BBBBB-AAAAA", 3, 4)]), {}, now, nav)
ok([(h["no"], h["cat"], h["text"], h["routes"], h["seen"]) for h in r5["hits"]] == [("Z6/26", "조건부 항로", "CDR BBBBB-AAAAA (FL110~FL600) 사용 가능", ["RJBB-RKPK"], "")], "조건부 항로 이상(반대 방향·항공로로 이어진 것·끝난 것은 빠져야 함) %s" % r5["hits"])
ok([[dt.datetime.fromtimestamp(x, dt.timezone.utc).strftime("%d%H%M") for x in v] for v in r5["hits"][0]["win"]] == [["251300", "252100"]], "조건부 항로 시간 이상 %s" % r5["hits"][0]["win"])
# GPS 교란, 화산재, 계획 경로 지정(2026-12-31 사용자 요청)
G = lambda q, e: N("G1/26", q, e)
ok(F.gnss(G("GWXX", "PILOTS HAVE REPORTED THAT GPS SIGNALS ARE UNRELIABLE OR LOST INTERMITTENTLY IN INCHEON FIR.")) and F.gnss(G("XXXX", "GNSS INTERFERENCE REPORTED WI 100NM OF AAAAA")) and F.gnss(G("XXXX", "POSSIBLE JAMMING OF GPS")), "GPS 교란을 못 고름")
ok(not F.gnss(G("XXXX", "ROUTE V301 NA EXCEPT FOR ACFT EQUIPPED WITH SUITABLE RNAV SYSTEM WITH GPS. FYU VOR UNUSABLE BEYOND 15 NM.")) and not F.gnss(G("GAAU", "GPS RAIM OUTAGES PREDICTED FOR RNP APCH")) and not F.gnss(G("PIAU", "RNP APCH GPS NOT AVBL")), "GPS 교란이 아닌 것을 고름")
ok(F.ash(G("WWLW", "ABCD VOLCANO ERUPTED. VOLCANIC ASH CLOUD MOV NE FL300")).startswith("ABCD 화산재 정보") and F.ash(G("WWLW", "VA CLD OBS AT 0100Z SFC/FL200")) and not F.ash(G("WWLW", "ABCD VOLCANO ON ALERT LVL 3. AVOID FLY CLOSE DUE TO PHREATIC ERUPTIONS.")) and not F.ash(G("WWLW", "ABCD VOLCANO NO VOLCANIC ASH OBSERVED")), "화산재 판별 이상")
r8 = F.build(rmap, dict(J, entries=[G("GWXX", "GPS SIGNALS ARE UNRELIABLE IN FUKUOKA FIR"), N("G2/26", "WWLW", "ABCD VOLCANO ERUPTED. ASH PLUME FL250 MOV E"), N("G3/26", "WWLW", "ABCD VOLCANO ON ALERT LVL 2")]), {}, now, nav, fir={"RJJJ": {"RKPK-RJBB", "RJBB-RKPK"}})
ok([(h["no"], h["cat"], h["routes"]) for h in r8["hits"]] == [("G2/26", "화산재", ["RJBB-RKPK", "RKPK-RJBB"]), ("G1/26", "GPS 교란", ["RJBB-RKPK", "RKPK-RJBB"])] or sorted((h["no"], h["cat"]) for h in r8["hits"]) == [("G1/26", "GPS 교란"), ("G2/26", "화산재")], "GPS 교란·화산재 올리기 이상 %s" % [(h["no"], h["cat"]) for h in r8["hits"]])
ok(not F.build(rmap, dict(J, entries=[G("GWXX", "GPS SIGNALS ARE UNRELIABLE IN FUKUOKA FIR")]), {}, now, nav, fir={})["hits"], "경유 FIR이 아닌데 올림")
def fake2(work, prompt, tools, exe=None):
    ids = {l.split()[0].strip("("): i for i, l in enumerate([l for l in prompt.split("\n") if l.startswith("[id ")], 1)} if False else {}
    L = [l for l in prompt.split("\n") if l.startswith("[id ")]; out = []
    for l in L:
        k = int(l.split("]")[0][4:]); body = prompt.split(l + "\n", 1)[1].split("\n")[0]
        out.append({"id": k, "kind": "plan", "routes": [0], "quote": "SHALL FILE FPL AS FLW", "text": "AAAAA 경유 도착편은 AAAAA Y901 BBBBB로 계획"})
    return {"items": out}, 0
keep = C.ask; C.ask = fake2
r9 = F.build(rmap, dict(J, entries=[N("L1/26", "ARXX", "ALL ACFT OVERFLY AAAAA SHALL FILE FPL AS FLW: AAAAA Y901 BBBBB"), N("L2/26", "ARCA", "AIRAC AIP AMDT 10/24 PART ENR 1.10 ALL ACFT VIA AAAAA SHALL FILE FPL AS FLW: AAAAA Y901")]), {}, now, nav)
ok([(h["no"], h["cat"]) for h in r9["hits"]] == [("L1/26", "계획 경로 지정")] and not r9["pending"], "계획 경로 지정 이상(AIP 개정 내용은 빼야 함) %s %s" % ([(h["no"], h["cat"]) for h in r9["hits"]], r9["pending"]))
r10 = F.build(rmap, dict(J, entries=[N("L3/24A02", "ARCA", "AIRAC AIP AMDT 10/24 PART ENR 1.10 FPL PROC AMD AS FLW"), N("L3/24B02", "ARCA", "ALL ACFT VIA AAAAA SHALL FILE FPL AS FLW: AAAAA Y901 BBBBB"), N("L4/24B02", "ARXX", "ALL ACFT OVERFLY AAAAA SHALL FILE FPL AS FLW: AAAAA Y901 BBBBB")]), {}, now, nav)
ok([h["no"] for h in r10["hits"]] == ["L4/24B02"] and not r10["pending"], "여러 쪽 AIP 개정 안내의 뒤쪽이 계획 경로 지정으로 나옴 %s" % [h["no"] for h in r10["hits"]])
ok(F.base("A2839/24B04") == "A2839/24" and F.base("A5125/26") == "A5125/26", "번호 묶기 이상")
C.ask = keep
class Mod:
    row, n, fail = None, 0, False
    def routes(self): return rmap
    def fir_pairs(self): return {}
    def get(self, q): return [{"id": "x", "body": self.row["body"]}] if self.row else []
    def save_row(self, i, d):
        if self.fail: raise RuntimeError("x")
        self.row = d; self.n += 1
m = Mod(); st = T + "/fir.time"; logs = []; F.A.load = lambda: nav; J["entries"] = E[:-1]; go = lambda t: F.tick(m, lambda *a: J, "", "", st, lambda *a: logs.append(" ".join(map(str, a))), t)
def later(k): os.utime(st, (now + k, now + k))
ok(go(now) == 1 and m.row["owner"] == "__firhit__" and m.row["img"] == "-", "저장 안 됨 %s" % logs); later(0); ok(go(now + 60) == 0 and go(now + 1300) == 0 and m.n == 1, "바뀐 것이 없는데 다시 저장")
J["updated"] = "u2"; later(0); k = len(asked); ok(go(now + 1300) == 1 and m.n == 2 and len(asked) == k, "새 수집인데 저장 안 함 또는 다시 물음"); m.fail = True; J["updated"] = "u3"; later(0); ok(go(now + 1300) == 0 and "실패" in logs[-1], "실패가 밖으로 나감")
ok(not any(x in " ".join(logs) for x in ("AAAAA", "Y901")), "로그에 항로가 남음")
# 관제 장애(2026-12-31): 2023-01-01 마닐라 관제센터 정전을 본뜬 것과, 실제 수집분에서 나온 빼야 할 문구
g = lambda q, x, r="999": F.atc({"full": "(A1/26 NOTAMN\nQ)RPHI/Q%s/IV/NBO/E/000/999/1430N12100E%s\nA)RPHI B)1 C)2\nE)%s\nF)SFC G)UNL)" % (q, r, x)})
for q, x, want in (("CEAS", "MANILA ACC RADAR U/S DUE TO POWER FAILURE", "관제 레이더"), ("CAAS", "ALL MANILA CONTROL VHF FREQ U/S", "관제 통신"), ("XXXX", "MANILA ACC RADIO FREQUENCIES AND RADARS UNSERVICEABLE", "관제 레이더"), ("SCAU", "MANILA ACC SERVICE NOT AVBL DUE TO TECHNICAL PROBLEM", "관제 업무"), ("AFLC", "MANILA FIR CLSD DUE TO ATC SYSTEM FAILURE", "공역 전체"), ("XXXX", "DUE TO LOSS OF RADAR AT ATMC, NO TRAFFIC ACCEPTED", "관제 레이더"), ("PFCA", "DUE TO FAILURE OF AIR TRAFFIC MANAGEMENT SYSTEM ALL DEP SUSPENDED", "관제 업무"), ("SCXX", "ATS CONTINGENCY PLAN ACTIVATED", "관제 업무"), ("CEAS", "ATMC RADAR U/S DUE TO MAINT", "관제 레이더")): ok(want in g(q, x), "관제 장애를 놓침 %s %s" % (x, g(q, x)))
for q, x in (("CEAS", "ELUANBI RSR U/S DUE TO MAINT."), ("CSLT", "MSSR DENPASAR 200NM RADIUS CENTRED ON 084502.0S1151020.0E LIMITED CAPABILITY DUE TO SINGLE OPR"), ("CDXX", "CPDLC SER WI DOMESTIC DATA LINK AIRSPACE NOT PROVIDED DUE TO MAINT"), ("CAAS", "NEW CHITOSE INFO(DAIGO A/G 135.65MHZ) U/S DUE TO MAINT"), ("CEXX", "ALL ACFT ADZ CTC BANGKOK ACC PRI FREQ 126.500MHZ AND SRY FREQ 122.000MHZ DUE TO RADIO FREQ INTERFERENCE"), ("NTAS", "VORTAC SOT U/S. REQUEST RADAR VECTOR. RADAR U/S"), ("ARLT", "ATS RTE W18 TEMPORARILY SUSPENDED."), ("RPCA", "EXC INFO/SURVEILLANCE RECONNAISSANCE ACFT(TKOF AND LDG NOT AVBL)"), ("PFCA", "FLOW CTL BY ATC FL390 NOT AVBL"), ("CEAK", "MANILA ACC RADAR U/S RESUMED NORMAL OPS"), ("CAAS", "MANILA ACC FREQ 119.3MHZ U/S, USE 125.7MHZ"), ("SPLT", "APP FREQ 122.4MHZ COVERAGE LTD TO 30NM")): ok(not g(q, x), "관제 장애가 아님 %s %s" % (x, g(q, x)))
FP = {"RJJJ": {"RKPK-RJBB", "RJBB-RKPK", "RKPK-RJOO"}}; X = [N("C1/26", "CEAS", "FUKUOKA ACC RADAR U/S DUE TO POWER FAILURE"), N("C2/26", "CSAS", "MSSR SITE 100NM RADIUS CENTRED ON 3500N13500E U/S"), N("C3/26", "CSAS", "MSSR SITE 100NM RADIUS CENTRED ON 4500N14500E U/S"), dict(N("C4/26", "CEAS", "OTHER ACC RADAR U/S"), loc="WAAF"), N("C5/26", "CEAS", "FUKUOKA ACC RADAR U/S", f="2027-01-10T00:00")]
k = len(asked); H = {h["no"]: h for h in F.build(rmap, dict(J, entries=X), {}, now, nav, fir=FP)["hits"]}
ok({n: h["routes"] for n, h in H.items()} == {"C1/26": ["RJBB-RKPK", "RKPK-RJBB", "RKPK-RJOO"], "C2/26": ["RJBB-RKPK", "RKPK-RJBB", "RKPK-RJOO"], "C3/26": ["RKPK-RJOO"]} and H["C1/26"]["cat"] == "관제 장애" and "관제 레이더" in H["C1/26"]["text"] and len(asked) == k, "관제 장애 구간 %s" % {n: h["routes"] for n, h in H.items()})
print("실패", len(bad)); [print(" -", x) for x in bad]; sys.exit(bool(bad))
