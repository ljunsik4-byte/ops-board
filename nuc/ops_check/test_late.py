"""검수 뒤에 나온 NOTAM 대조 점검(가짜 MOD, 가짜 Claude, 가짜 항로). python3 test_late.py"""
import copy, datetime as dt, json, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chk_check as C, chk_late as L, chk_src as N
bad = []; ok = lambda c, m: None if c else bad.append(m)
now = 1798700000 // 3600 * 3600; at = lambda h: dt.datetime.fromtimestamp(now + h * 3600, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
def nt(loc, no, e, a=-48, b=96, d="", q=""): return {"loc": loc, "no": no, "from": at(a), "to": at(b), "est": False, "full": "(%s NOTAMN\n%sA)%s B)1 C)2\n%sE)%s)" % (no, "Q)%s/Q%s/IV/\n" % (loc, q) if q else "", loc, "D)%s\n" % d if d else "", e)}
def fl(n, dep, arr, t0, t1, altn=()): return {"flt": n, "dep": dep, "arr": arr, "dn": dep, "an": arr, "rte": "J01" + dep, "cd": "EP", "t0": now + t0 * 3600, "t1": now + t1 * 3600, "altn": list(altn), "altn_null": False, "extra": 3000, "pax": 100, "epld": 1}
F = [fl("101", "RKPK", "RJFF", 3, 4, ["RKPK"]), fl("102", "RKPK", "RJBB", -1, 1, ["RJFF"]), fl("103", "RKSI", "RJBB", 5, 7)]
OLD = [nt("RKPK", "A0001/26", "RWY 18L CLSD"), nt("RJFF", "A0002/26", "RWY 16 CLSD DUE TO WIP", a=-48, b=2), nt("RJBB", "A0003/26", "TWY A CLSD")]; OLDF = [nt("RKRR", "Z0001/26", "AAAAA CLSD")]
RT = {("RKPK", "RJFF"): C.fpl_parse("J01 AAAAA Y901 BBBBB"), ("RKSI", "RJBB"): C.fpl_parse("J01 CCCCC DCT DDDDD")}
CALL, MODE = [], ["ok"]; L.A.load = lambda *a: None
C.get = lambda kind, ids, date, extra="": []   # 기상 자료 없음 → 기상이 좋다고 보지 않음
def ask(work, p, tools, exe=None):
    CALL.append(p)
    if MODE[0] == "fail": raise C.Fail("Claude 사용 한도")
    if p.startswith(C.VERIFY_PROMPT): return {"items": [{"item": i, "verdict": "drop", "why": "none", "quote": "NO MATTER"} if "NO MATTER" in p and "드롭" in p else {"item": i, "verdict": "ok"} for i in C.re.findall(r"^((?:first|notam|check):\d+) ", p, C.re.M)]}, 0.1
    if p.startswith(C.ROUTE_PROMPT): return {"route": [{"flt": ["101"], "apt": "RKRR", "no": n, "quote": "AAAAA", "level": "stop", "text": "AAAAA 폐쇄"} for n in ("Z0002/26", "Z0003/26") if n in p]}, 0.1
    if p.startswith(C.NOTAM_PROMPT): return {"notam": [{"flt": ["101", "103"], "apt": "RJFF", "no": "A0009/26", "quote": "RWY 16 CLSD", "text": "RWY 16 폐쇄"}] if "A0009/26" in p else [{"flt": ["101"], "apt": "RJFF", "no": "M1", "quote": "x", "text": "공지"}]}, 0.1
    return {}, 0
C.ask = ask
class Mod:
    rows, mail, n = [], [], 0
    def get(self, q): return [{"id": r["id"], "body": r["data"]["body"]} for r in self.rows]
    def save_row(self, rid, d):
        json.dumps(d); Mod.n += 1
        if rid: self.rows[0]["data"] = d
        else: self.rows.append({"id": "L1", "data": d})
    def mails(self): return self.mail
    def comments(self): return {}
    def routes(self): return RT
    def alts(self): return {}
    def rule(self): return C.chk_rule.default()
    def fir_pairs(self): return {"RKRR": {"RKPK-RJFF", "RJFF-RKPK"}, "RPHI": {"RKSI-RJBB"}}
T = tempfile.mkdtemp(); D = os.path.join(T, "late"); N.DIR = os.path.join(T, "merged"); os.makedirs(N.DIR); LOG = []; log = lambda *a: LOG.append(" ".join(map(str, a)))
stamp = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"); k9 = [0]
def data(apt, fir, t):
    k9[0] += 1
    for n, E in (("night", apt), ("day", [nt("ZZZZ", "X0001/26", "x")]), ("fir", fir)):
        p = os.path.join(N.DIR, n + "-notams.json"); json.dump({"updated": stamp(t), "faa_updated": stamp(t), "entries": E}, open(p, "w")); os.utime(p, ns=(k9[0] * 10**9,) * 2)
def boom(*a): raise AssertionError("사이트를 읽음")
def items(): return [(x["apt"], x["no"], x["flt"], x["k"], x["text"]) for x in json.loads(m.rows[0]["data"]["body"])["items"]]
def go(t): return L.tick(m, D, boom, log, now + t)
m = Mod(); data(OLD, OLDF, now)
ok(go(0) == 0 and not CALL, "검수한 것이 없는데 돎")
ok(L.start(m, D, "b1", F, OLD, (OLDF, []), log, now) == 2, "출발 전인 편만 남기지 않음 %s" % LOG)
ok(m.rows[0]["data"]["owner"] == "__firhit__" and m.rows[0]["data"]["kind"] == "late" and [f["flt"] for f in json.loads(m.rows[0]["data"]["body"])["runs"][0]["F"]] == ["101", "103"], "저장 모양")
ok(not any(w in open(os.path.join(D, f)).read() for f in os.listdir(D) for w in ("101", "J01")), "편 자료가 파일에 남음")
ok(go(60) == 1 and not items() and not CALL, "바뀐 것이 없는데 알림 %s %s" % (items(), LOG)); ok(go(120) == 0, "자료가 그대로인데 다시 봄")
# 새것이 아니거나 관계없는 것: 번호만 바뀐 대체본, 표기만 바뀐 같은 번호, 유도로, 이미 출발한 편의 시간, 다른 공항, 조건부 항로, 아는 것
SAME = [nt("RKPK", "A0011/26", "RWY  18L CLSD"), nt("RKPK", "A0001/26", "RWY 18L CLSD."), nt("RKPK", "A0012/26", "TWY B CLSD"), nt("RJBB", "A0013/26", "RWY 06L CLSD", b=2), nt("RCTP", "A0014/26", "RWY 05L CLSD"), nt("RKPK", "A0015/26", "PAPI RWY 18L U/S")]
SAMEF = [nt("RKRR", "Z0011/26", "AAAAA CLSD"), dict(nt("RKRR", "Z0012/26", C.KNOWN[("*", "RKRR")])), nt("RKRR", "Z0013/26", "TRIGGER NOTAM - PERM AIRAC AIP AMDT 1/27 AAAAA CLSD"), nt("RKRR", "Z0014/26", "ZZZZZ CLSD"), nt("RKRR", "Z0015/26", "FLOW CTL AS FLWS, RTE: Y901 VIA AAAAA PROC: EXP DEP CLR TIME WILL BE ISSUED")]
data(OLD + SAME, OLDF + SAMEF, now); ok(go(180) == 1 and not items() and not CALL, "알리지 않을 것을 알림 %s %d %s" % (items(), len(CALL), LOG))
# 새 폐쇄: 기간이 늘어 편 시간에 새로 걸린 대체본, 새 항로 폐쇄, 관제 장애. 재확인을 거침
NEW = [nt("RJFF", "A0009/26", "RWY 16 CLSD DUE TO WIP", b=20), nt("RKSI", "A0010/26", "RWY 15L CLSD")]; NEWF = [nt("RKRR", "Z0002/26", "RTE Y901 AAAAA CLSD"), nt("RPHI", "B0001/26", "MANILA ACC RADAR AND VHF COMMUNICATIONS OUT OF SERVICE DUE TO POWER FAILURE")]
data(OLD + SAME + NEW, OLDF + SAMEF + NEWF, now); ok(go(240) == 1, "대조 안 함 %s" % LOG); I = items()
ok(("RJFF", "A0009/26", ["101"], "notam", "RWY 16 폐쇄") in I and ("RKRR", "Z0002/26", ["101"], "first", "항로: AAAAA 폐쇄") in I, "새 NOTAM을 놓침 %s" % I)
ok(any(x[:3] == ("RKSI", "A0010/26", ["103"]) and "결과에 없음" not in x[4] and "폐쇄" in x[4] for x in I), "Claude가 고르지 않은 폐쇄를 놓침 %s" % I); ok(any(x[:3] == ("RPHI", "B0001/26", ["103"]) and "관제" in x[4] for x in I), "관제 장애를 놓침 %s" % I)
ok(sum(p.startswith(C.VERIFY_PROMPT) for p in CALL) == 1 and len(I) == 4, "재확인을 거치지 않음 %s" % I); ok(not any("M1" in str(x) or "Y901" in " ".join(LOG) for x in I), "항로가 로그에 남음")
n = len(CALL); data(OLD + SAME + NEW, OLDF + SAMEF + NEWF + [nt("RKRR", "Z0003/26", "AAAAA NOT AVBL")], now); ok(go(260) == 0 and len(CALL) == n, "Claude를 잇달아 부름")
ok(go(600) == 1 and len(items()) == 5 and [x for x in items() if x[1] == "Z0003/26"], "다음 새 NOTAM %s" % items()); n = len(CALL)
data(OLD + SAME + NEW[1:], OLDF + SAMEF + NEWF + [nt("RKRR", "Z0003/26", "AAAAA NOT AVBL")], now + 900); ok(go(960) == 1 and "A0009/26" not in [x[1] for x in items()] and len(items()) == 4 and len(CALL) == n, "취소된 알림이 남거나 본 것을 다시 물음 %s" % items())
data([], OLDF, now + 900); go(1300); ok("A0010/26" in [x[1] for x in items()], "수집이 통째로 빠졌는데 알림을 지움")
# 메일로 이미 받은 번호, Claude 실패
Mod.mail = [{"id": 1, "title": "공지", "no": "A0020/26", "apts": ["ICN"], "body": ""}]; X = OLD + SAME + NEW + [nt("RKSI", "A0020/26", "RWY 33R CLSD")]; FF = OLDF + SAMEF + NEWF; data(X, FF, now + 1500); go(1500); ok("A0020/26" not in [x[1] for x in items()], "메일로 받은 것을 알림")
MODE[0] = "fail"; X = X + [nt("RKSI", "A0021/26", "AD CLSD")]; data(X, FF, now + 2000); r = [go(2000), go(2060), go(2700)]; ok(r == [0, 0, 0] and "A0021/26" not in [x[1] for x in items()], "재확인 없이 알림 %s" % items())
data(X, FF, now + 4000); ok(go(4000) == 1 and [x for x in items() if x[1] == "A0021/26" and x[4].startswith("[재확인 못 함]")], "세 번 실패하면 표시하고 알려야 함 %s %s" % (items(), LOG[-3:])); MODE[0] = "ok"
# 새 검수: 같은 편은 새 검수가 기준, 나머지 편은 계속 봄
ok(L.start(m, D, "b2", [fl("103", "RKSI", "RJBB", 5.5, 7.5)], X, (FF, []), log, now + 4100) == 1 and all(x[2] == ["101"] for x in items()) and {f[:-5] for f in os.listdir(D)} == {"b1", "b2", "state"}, "새 검수 뒤 정리 %s %s" % (items(), os.listdir(D)))
data(X, FF, now + 5000); ok(go(5000) == 1 and all(x[2] == ["101"] for x in items()), "새 검수에 있던 것을 다시 알림 %s" % items())
data(X + [nt("RKSI", "A0030/26", "RWY 34 CLSD")], FF, now + 4 * 3600); go(4 * 3600); ok([x[2] for x in items() if x[1] == "A0030/26"] == [["103"]] and not os.path.exists(os.path.join(D, "b1.json")), "출발한 편 정리 %s %s" % (items(), LOG[-2:]))
ok(go(6 * 3600) == 0, "모두 출발했는데 돎")
# 합친 자료가 없으면 사이트 자료를 10분마다
L.start(m, D, "b3", [fl("105", "RKPK", "RJFF", 9, 10)], OLD, (OLDF, []), log, now + 7 * 3600); S = [0]
def site(k): S[0] += 1; return {"updated": stamp(now), "entries": {"night": OLD + [nt("RKPK", "A0040/26", "AD CLSD")], "day": [], "fir": OLDF}[k]}
r = [L.tick(m, D, site, log, now + 7 * 3600 + s) for s in (60, 120, 700)]; ok(r[0] == 1 and r[1] == 0 and S[0] == 6 and "A0040/26" in [x[1] for x in items()], "사이트 자료로 대조 %s %s %s" % (r, S, LOG[-2:]))
# 공역 자료를 못 받은 검수는 공역을 새것으로 보지 않음. 저장이 안 되면 다음에 다시
L.start(m, D, "b4", [fl("106", "RKPK", "RJFF", 9, 10)], OLD, None, log, now + 7 * 3600); ok(not L.Base(L.read(L.path(D, "b4"))).has["fir"] and L.find([fl("106", "RKPK", "RJFF", 9, 10)], L.Base({"apt": OLD, "fir": []}), OLD, OLDF) == ([], []), "공역 자료가 없는 검수")
m.save_row = boom; ok(L.start(m, D, "b5", [fl("107", "RKPK", "RJFF", 9, 10)], OLD, None, log, now + 7 * 3600) == 0, "저장 실패가 검수로 번짐")
shutil.rmtree(T); print("실패", len(bad)); [print(" ✗", x) for x in bad]; sys.exit(bool(bad))
