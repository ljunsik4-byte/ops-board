"""chk_unk.py 점검. 가짜 NOTAM만 씀. python3 test_unk.py"""
import json, os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chk_src as N, chk_unk as U
T = tempfile.mkdtemp(); N.DIR = T; bad = []; now = N.ep("2026-12-30T13:00Z"); mk = T + "/unk.seen"; logs = []; reads = []
def ok(c, m): bad.append(m) if not c else None
def E(no, text, loc="RKPK", q="XXXX", **k): return dict({"loc": loc, "no": no, "from": "2026-12-20T00:00", "to": "", "est": False, "d": "", "seen": "", "e": text[:300], "full": "(%s NOTAMN\nQ) RKRR/Q%s/IV/NBO/A/000/999/3511N12856E005\nA) %s B) 2612200000 C) PERM\nE) %s)" % (no, q, loc, text)}, **k)
J = lambda upd, faa, *L: {"updated": upd, "stale": [], "entries": list(L), **({"faa_updated": faa} if faa else {})}
air = lambda t, **k: U.airport(E("A1/26", t, **k)); fir = lambda t, rt="AAAAA B1 CCCCC", **k: U.fir(E("A1/26", t, loc="RKRR", **k), rt)
# 공항: 모르는 것만 빈칸
ok(air("STRANGE NEW THING HAS HAPPENED") == "" and air("SOMETHING ODD", q="FAXX") == "", "모르는 공항 NOTAM을 뺌")
ok(air("TWY A CLSD") == "유도로·주기장" and air("CRANE ERECTED 500M FM ARP") == "장애물·크레인", "아는 내용을 남김")
ok(air("DUE TO FIREWORK DISPLAY ACT, DO NOT USE THE FLT PROCEDURES AS FLW: SID RWY 17L") == "", "불꽃놀이 때문에 못 쓰는 절차가 불꽃놀이로 빠짐")
ok(not any(map(air, ("SID NOT AVBL DUE TO PSN VORTAC U/S", "DUE TO VOR/DME U/S, FLW PROCEDURES U/S: STAR RWY19L:KEXAT-2", "DUE TO CRANE, SID RWY 36 NOT AVBL", "STAR RWY 07 SUSPENDED DUE TO DRONE ACT", "IAP VOR RWY10 NOT AVAILABLE", "LGT SYSTEM ON RWY 25R/07L U/S", "RWY 01 CLSD"))), "절차·접근·폐쇄는 화면이 가리게 보냄")
ok(air("RVR RWY 03 U/S") == "RVR 장비" and air("ADD NEW OBST: CRANE. FLIGHT PROCEDURE AFFECTED: NONE") == "장애물·크레인", "RVR 장비나 장애물 표를 남김")
ok(air("STRANGE THING", q="OBCE") == "" and fir("STRANGE THING", q="OBCE") == "" and fir("DO NOT ENTER X FIR", q="AFXX") == "", "Q코드만 보고 뺌")
ok(U.airport({"loc": "RKPK", "no": "A1/26", "full": "본문 표시 없는 글"}) == "", "본문을 못 읽은 것을 뺌")
ok(all(g("TRIGGER NOTAM - " + t) == "TRIGGER" for g in (air, fir) for t in ("PERM AIRAC AIP AMDT NR14/2026 WEF 24 DEC 2026 UPDATES OF LDA", "AIRAC AIP SUP 69/26 WEF 24 DEC 2026", "AIRAC AMDT")), "TRIGGER NOTAM은 넣지 않음")
# 공역
ok(fir("SOMETHING NEW WI THE FIR") == "" and fir("RTE Z99 CLSD BTN DDDDD AND EEEEE", q="ARLC") == "다른 항공로" and fir("AAAAA NOT AVBL FOR FPL") == "항로 대조에서 다룸", "공역 이름 대조")
ok(fir("DANGER AREA RK D118 ACT", q="RDCA") == "이름만 적힌 구역", "이름만 적힌 구역은 넣지 않음")
ok(fir("TEMPO DANGER AREA ACT WI 350000N1280000E 351000N1280000E 351000N1281000E 350000N1280000E", q="WMLW") == "좌표 대조", "좌표 구역")
ok(fir("GPS SIGNALS ARE UNRELIABLE IN INCHEON FIR") == "항로 대조에서 다룸", "GPS 교란은 항로 대조에서 다룸")
# 저장
n = [0]
def put(name, j):
    n[0] += 1; p = os.path.join(T, name + "-notams.json"); open(p, "w", encoding="utf-8").write(json.dumps(j)); os.utime(p, ns=(n[0] * 10**9,) * 2)
S = {k: J("2026-12-30T12:07Z", "", E("S1/26", "ODD FROM SITE", loc="RKRR" if k == "fir" else "RKPK")) for k in U.SETS}
def site(k): reads.append(k); return S[k]
class Mod:
    rows, fail, r = [{"id": "hit", "data": {"owner": "__firhit__", "body": "{}"}}, {"id": "ntm", "data": {"kind": "ntm"}}], False, {("RKPK", "RJBB"): [{"name": "J01", "rt": "AAAAA B1 CCCCC"}]}
    def get(self, q): return [{"id": r["id"], "kind": r["data"].get("kind")} for r in self.rows]
    def routes(self): return self.r
    def save_row(self, i, d):
        if self.fail: raise RuntimeError("x")
        if i: next(r for r in self.rows if r["id"] == i)["data"] = d
        else: self.rows.append({"id": "unk", "data": d})
m = Mod(); go = lambda t=now: U.tick(m, site, mk, lambda *a: logs.append(" ".join(map(str, a))), t); body = lambda: json.loads(m.rows[2]["data"]["body"])
F = "2026-12-30T12:58Z"
put("night", J("2026-12-30T12:07Z", F, E("A1/26", "ODD ONE"), E("A2/26", "TWY A CLSD"), E("A3/26", "ENDED THING", to="2026-12-29T00:00"), E("A4/26", "TRIGGER NOTAM - AIRAC AIP SUP 069/26 WEF 24 DEC 2026"))); put("day", J("2026-12-30T12:09Z", F, E("B1/26", "ODD ONE", loc="RJBB"))); put("fir", J("2026-12-30T12:09Z", F, E("Z1/26", "ODD AIRSPACE", loc="RKRR"), E("Z1/26", "ODD AIRSPACE", loc="RJJJ")))
ok(go() == 1 and [(x["loc"], x["no"], x["fir"]) for x in body()["items"]] == [("RJBB", "B1/26", False), ("RJJJ", "Z1/26", True), ("RKPK", "A1/26", False), ("RKRR", "Z1/26", True)] and body()["items"][1]["key"] == body()["items"][3]["key"] and not reads and m.rows[2]["data"]["kind"] == "unk" and m.rows[2]["data"]["at"] == str(int(now)), "고른 것이 다름 %s" % logs)
ok(all("AAAAA" not in x for x in (json.dumps(m.rows[2]), open(mk).read(), " ".join(logs))), "저장 항로가 결과·파일·기록에 남음")
k1 = body()["items"][2]["key"]; ok(go(now + 60) == 0 and len(m.rows) == 3, "그대로인데 다시 저장")
put("night", J("2026-12-30T12:07Z", F, E("A9/26", "ODD  ONE"))); ok(go(now + 120) == 1 and next(x for x in body()["items"] if x["loc"] == "RKPK")["key"] == k1, "번호만 바뀌면 key가 같아야 함")
put("night", J("2026-12-30T12:07Z", F, E("A9/26", "ODD TWO"))); m.fail = True; ok(go(now + 180) == 0 and go(now + 240) == 0 and sum("실패" in x for x in logs) == 1, "실패는 한 번만 기록"); m.fail = False; ok(go(now + 300) == 1 and any("ODD TWO" in x["full"] for x in body()["items"]), "다음에 다시 저장")
ok(go(now + 300 + U.EVERY) == 0, "내용이 같으면 저장하지 않음"); ok(go(now + 3600 * 7) == 1 and "S1/26" in {x["no"] for x in body()["items"]} and set(reads) == set(U.SETS), "합친 파일이 오래되면 사이트 파일, 6시간마다 다시 저장")
m.r = {}; at = body()["at"]; ok(go(now + 3600 * 14) == 0 and body()["at"] == at and any("항로 없음" in x for x in logs), "항로를 못 읽으면 저장하지 않음")
print("분류 못 한 NOTAM 점검: 실패", len(bad)); [print(" x", b) for b in bad]; sys.exit(1 if bad else 0)
