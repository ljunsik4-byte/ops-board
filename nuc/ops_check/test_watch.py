"""가짜 MOD 서버와 가짜 Claude로 하는 점검. python3 test_watch.py"""
import base64, datetime as dt, glob, http.server, json, os, re, sys, tempfile, threading, time, urllib.parse
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chk_area as G, chk_check as C, chk_watch as W
T = tempfile.mkdtemp(); now = time.time(); I = W.iso
for n, v in dict(HERE=T, SESSION=T + "/session.bin", LOCK=T + "/lock", STATE=T + "/state.json", LOGS=T + "/logs", ALERTS=T + "/alerts", FIRT=T + "/fir.time", MAPT=T + "/map.time", SEEN=T + "/map.seen", LATE=T + "/late", UNKT=T + "/unk.seen").items(): setattr(W, n, v)
W.chk_fir.tick = W.chk_map.tick = W.chk_map.poke = W.chk_backup.tick = lambda *a: 0  # 백업은 test_backup.py, 공역 NOTAM 대조와 지도 자료는 test_fir.py, test_map.py에서 점검
W.dpapi = lambda n, b: bytes(x ^ 7 for x in b)
DB, SEQ, REQ, DEL = [], [0], [], [True]
PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNGx").decode()
def day(h): return dt.datetime.fromtimestamp(now, dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(hours=h)
def add(typ, d, at=None): SEQ[0] += 1; DB.append({"id": "id%d" % SEQ[0], "type": typ, "data": d, "created_at": I(at or now)}); return DB[-1]
def shot(b, age): return add("notice", {"owner": "__xchk__", "batch": b, "img": PNG}, now - age)
REFRESH = ["r0"]; CMT = [{"rec": "auto:RPSP:B1/26", "text": "확인"}, {"rec": "ack:auto:RPSP:B1/26", "text": "숙지함"}, {"rec": "edit:x", "text": "{}"}]
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, j, code=200): b = json.dumps(j).encode(); self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def body(self): return json.loads(self.rfile.read(int(self.headers["Content-Length"])))
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        if "notams.json" in u.path: return self.out({"updated": "2026-12-23T07:07Z", "stale": ["RKSS"] if "night" in u.path else [], "entries": NOTAMS if "night" in u.path else []})
        if self.headers.get("Authorization") != "Bearer a-" + REFRESH[0]: return self.out({}, 401)
        if u.path.endswith("/comments"): return self.out(CMT) if CMT is not None else self.out({}, 500)
        if u.path.endswith("/settings"): return self.out([{"routes": [{"dep": "RKPK", "arr": "RPVM", "firs": ["RKRR", "RPHI"]}, {"dep": "RKPK", "arr": "RJBB", "firs": ["RKRR", "RPHI"], "off": True}]}])
        L = DB
        if "data->>owner" in q: L = [x for x in L if x["data"].get("owner") == q["data->>owner"][3:]]
        if q.get("data->img") == "is.null": L = [x for x in L if "img" not in x["data"] and x["type"] in ("notam", "notice", "altn")]
        if "id" in q: L = [x for x in L if x["id"] == q["id"][3:]]
        o = []
        for x in L:
            r = {}
            for c in q["select"].split(","):
                k, _, src = c.partition(":"); r[k] = x["data"].get(src[7:]) if src else x[k]
            o.append(r)
        self.out(o)
    def do_POST(self):
        b = self.body()
        if "/token" in self.path:
            if b.get("refresh_token") != REFRESH[0]: return self.out({}, 400)
            REFRESH[0] = "r%d" % (int(REFRESH[0][1:]) + 1); return self.out({"refresh_token": REFRESH[0], "access_token": "a-" + REFRESH[0], "expires_in": 3600})
        self.out([add(b["type"], b["data"])], 201)
    def do_DELETE(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query)); ids = q["id"][4:-1].split(",")
        L = [x for x in DB if x["id"] in ids and x["data"].get("owner") == q["data->>owner"][3:]] if DEL[0] and self.headers.get("Authorization") == "Bearer a-" + REFRESH[0] else []
        for x in L: DB.remove(x)
        self.out([{"id": x["id"]} for x in L])
    def do_PATCH(self):
        b, i = self.body(), self.path.split("id=eq.")[1]; x = next(x for x in DB if x["id"] == i); x["data"] = b["data"]; self.out([x])
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["NO_PROXY"] = "*"; W.URL = "http://127.0.0.1:%d" % srv.server_port; W.DATA = W.URL + "/data/"
d = day(0).day; hm = lambda h, m=0: "%02d%02d%02d" % (d, h, m); f0, f9 = day(-240).strftime("%Y-%m-%dT%H:%M"), day(240).strftime("%Y-%m-%dT%H:%M")
NOTAMS = [{"loc": "RKPK", "no": "A1572/26", "from": f0, "to": f9, "full": "(A1572/26 NOTAMN\nE)ILS RWY 36R U/S\nDUE TO REPLACEMENT)"}, {"loc": "RJFF", "no": "1262/26", "from": f0, "to": f9, "full": "(1262/26 E)RCLL FOR RWY 16L U/S)"},
          {"loc": "RKPK", "no": "A7777/26", "from": f0, "to": f9, "full": "(A7777/26 E)AD CLSD)"}, {"loc": "RKPK", "no": "A0001/26", "from": f0, "to": day(-100).strftime("%Y-%m-%dT%H:%M"), "full": "(A0001/26 지난 것)"}]
READ = {"flights": [
    {"flt": "101", "dep": "PUS", "arr": "FUK", "std": hm(5), "etd": None, "sta": hm(6), "eta": hm(7), "rte": "J01RKPK", "altn": "RKPK", "extra": 1500, "cd": "EP", "pax": 180, "epld": 34000},
    {"flt": "102", "dep": "ICN", "arr": "FUK", "std": hm(5), "etd": None, "sta": hm(6), "eta": None, "rte": "DCT ABC", "altn": "RKSS", "extra": None, "cd": "EP", "pax": 100, "epld": 30000},
    {"flt": "103", "dep": "FUK", "arr": "PUS", "std": hm(12), "etd": None, "sta": hm(13, 45), "eta": None, "rte": "J01RJFF", "altn": "", "extra": 3000, "cd": "EC", "pax": 200, "epld": 37000}],
    "unplanned": ["9727"], "unsure": ["102 EXTRA", "704 줄 잘림"], "unread": ["편명 모름"], "cut_off": "783"}
JUDGE = {"notam": [{"flt": ["101", "999"], "apt": "RKPK", "no": "A1572/26", "quote": "ILS RWY 36R U/S DUE", "text": "ILS 36R 불가"}, {"flt": ["101"], "apt": "RJFF", "no": "1262/26", "quote": "GP U/S", "text": "등화"},
                   {"flt": ["102"], "apt": "RKSS", "no": "M1", "quote": "ILS RWY 32L U/S", "text": "GMP 32L a@b.com"}, {"flt": ["999"], "apt": "RKPK", "no": "A1572/26", "text": "없는 편"}, {"flt": ["103"], "apt": "RKPK", "no": "A9999/26", "quote": "x", "text": "없는 번호"}, {"flt": ["103"], "apt": "RKPK", "no": "A7777/26", "quote": "AD CLSD", "text": "공항 폐쇄", "stop": True}], "check": [], "maybe": ["M2", "M3"]}
FAKE = T + "/fake.py"
def fake(read=READ, judge=JUDGE, err=None, raw=None):
    open(FAKE, "w", encoding="utf-8").write("import sys,json,os,re\np=sys.stdin.read()\nopen(%r,'a').write(json.dumps([sys.argv[1:],p,os.listdir('.')])+'\\n')\nr=%r\nerr=%r\nraw=%r\n"
        "if raw is not None: print(raw); sys.exit(0)\nif err: print(json.dumps({'is_error':True,'result':err})); sys.exit(1)\nprint(json.dumps({'result':json.dumps({'items':[{'item':i,'verdict':'ok'} for i in re.findall(r'(?m)^((?:first|wx|notam|check|maybe):\\d+) ',p)]} if '화면에 띄우려는' in p[:90] else r[0] if 'capture' in p[:60] else r[1]),'total_cost_usd':0.4}))" % (T + "/calls", [read, judge], err, raw))
EXE = [sys.executable, "-I", FAKE]
C.get = lambda k, ids, date, extra="": [{"icaoId": "RKPK", "rawTAF": "TAF RKPK", "fcsts": [{"timeFrom": day(-12).timestamp(), "timeTo": day(30).timestamp(), "visib": 0.5, "clouds": []}]}] if k == "taf" else []
bad = []
def ok(c, m): bad.append(m) if not c else None
def res(b): L = [x["data"] for x in DB if x["data"].get("owner") == "__xres__" and x["data"]["batch"] == b]; ok(len(L) <= 1, "결과 행 중복 " + b); return L[0] if L else None
def alerts(): return [json.load(open(x, encoding="utf-8")) for x in sorted(glob.glob(T + "/alerts/*.json"))]

W.save({"refresh": "r0", "access": "x", "exp": 0}); fake()
add("notam", {"title": "GMP 32L", "no": "A1492/26", "apts": ["RKSS"], "body": "ILS RWY 32L U/S 02-123-4567", "to": "2099-01-01"}); add("notice", {"title": "공통 공지", "apts": [], "body": ""}); add("notam", {"title": "다른 공항", "apts": ["VMMC"], "body": ""}); add("notice", {"title": "가짜 커퓨 변경", "apts": [], "body": ""})
add("notam", {"title": "숨김", "apts": ["RKSS"], "hidden": True}); add("notice", {"title": "메모", "owner": "__memo__", "apts": []})
ok(W.once(EXE) == 0 and not os.path.exists(T + "/calls"), "캡처가 없는데 Claude를 부름"); ok(W.load()["refresh"] == "r1", "바뀐 토큰 저장 안 됨")
shot("new", 10); W.once(EXE); ok(res("new") is None, "올리는 중에 시작함")
shot("b2", 300); shot("b1", 600); shot("b1", 590); shot("old", 90000)
W.once(EXE); r = res("old"); ok(r and r["state"] == "fail" and "24시간" in r["msg"], "오래된 캡처 처리 이상")
ok(W.once(EXE) == 0, "검수 실패"); r = res("b1"); ok(r and res("b2") is None, "올린 순서대로 1건이 아님")
q = r["res"]; ok(r["state"] == "done" and r["shots"] == 2 and r["img"] == "-" and r["doneAt"] and r["startAt"], "결과 행 이상"); ok(q["flights"] == 3 and [x["flt"] for x in q["list"]] == ["101", "102", "103"] and all(" → " in x["rt"] for x in q["list"]) and q["skip"] == "악기상이지만 EXTRA가 충분해 생략 RKPK 103편" and "수집" in q["ok"], "요약 이상")
F = [(x["flt"][0], x["text"][:14]) for x in q["first"]]; ok(sorted(x[0] for x in F) == ["102", "103", "103"], "먼저 볼 것 이상 %s" % F)
ok(any("DCT" in x["text"] for x in q["first"]) and any("분 이내" in x["text"] for x in q["check"]) and any("A7777/26" == x.get("no") and x["raw"] for x in q["first"]) and not any("A7777/26" == x.get("no") for x in q["notam"]) and any("교체공항 빈칸" in x["text"] for x in q["first"]), "먼저 볼 것 내용 이상")
ck = " ".join(x["text"] for x in q["check"]); ok("EPLD" not in ck and "미만" not in ck and "교체공항 다름: 101 RKPK, 102 RKSS" in ck, "확인만 이상 " + ck)
n = q["notam"]; ok(len(n) == 4 and n[0]["flt"] == ["101"] and "확인" not in n[0]["text"] and n[0]["raw"].startswith("(A1572"), "NOTAM 원문 이상"); ok("근거 구절" in n[1]["text"] and n[1]["raw"], "근거 구절 검사 이상")
ok(n[2]["eid"] and "raw" not in n[2] and n[2]["no"] == "A1492/26" and "a@b" not in n[2]["text"], "메일 연결 이상 %s" % n[2]); ok("이 번호가 없음" in n[3]["text"], "없는 번호 표시 안 됨")
ok("검수하지 않은 편 704" in q["miss"] and "편명 모름" not in q["miss"], "못 읽은 편을 알리지 않음"); ok("이어짐" not in q["miss"] and "9727" not in q["miss"], "캡처에 없는 편이나 계획 전 편을 언급함"); ok("102 EXTRA" in q["miss"] and "공통 공지" not in q["miss"] and "가짜 커퓨 변경" in q["miss"] and "RKSS" in q["miss"] and "RKSI" in q["miss"], "못 본 것 이상 " + q["miss"]); ok([(x["rt"], x["flt"]) for x in q["wx"]] == [("교체공항 RKPK", ["101"]), ("출발공항 RKPK", ["101"])] and "시정 800m" in q["wx"][0]["text"], "기상 이상 %s" % q["wx"])
ok(not any(str(x.get("rt")).startswith("목적공항 RKPK") for x in q["check"]) and "악기상이지만 EXTRA가 충분해 생략 RKPK 103편" in q["skip"], "EXTRA가 충분한 목적공항 기상이 확인에 나옴 " + q["skip"]); ok("기본 항로 미입력" in q["miss"], "항로 미입력 표시 없음")
vl = q["verify"]; ok(vl["items"] == vl["ok"] + 1 and vl["unsure"] == 1 and vl["calls"] == 1 and not vl["lost"] and not vl["drop"] and not vl["fix"] and "sec" in vl, "사전 검수 기록 이상 %s" % vl); calls = [json.loads(x) for x in open(T + "/calls")]; ok(len(calls) == 3 and sorted(calls[0][2]) == ["capture1.png", "capture2.png"], "캡처 전달 이상 %d" % len(calls))
ok("재확인" not in q["miss"] and "재확인" not in q["skip"] and calls[2][0][calls[2][0].index("--tools") + 1] == "Read" and "다시 읽어" in calls[2][1] and "ILS RWY 36R U/S\nDUE" in calls[2][1] and "TAF RKPK" in calls[2][1], "재확인에 보내는 자료 이상")
p = calls[1][1]; ok("지난 것" not in p and "다른 공항" not in p and "숨김" not in p and "메모" not in p and "123-4567" not in p and "GMP 32L" in p and "1262/26" in p, "NOTAM 입력 이상"); ok(calls[1][0][calls[1][0].index("--tools") + 1] == "", "두 번째 호출에 도구가 있음")
ok(not any("dangerously" in a for c in calls for a in c[0]), "권한 건너뛰기 사용"); ok(not glob.glob(tempfile.gettempdir() + "/chk-*"), "임시 캡처가 남음"); ok(not alerts(), "정상인데 알림")
for args, want in ((dict(err="You've hit your usage limit"), "한도"), (dict(err="Not logged in · Please run /login"), "로그인"), (dict(raw="{}"), "형식"), (dict(read={"error": "다른 화면"}), "다른 화면"), (dict(read={"flights": []}), "계획")):
    fake(**args); b = "e%d" % SEQ[0]; res("b2") or shot; [DB.remove(x) for x in list(DB) if x["data"].get("owner") == "__xchk__"]; shot(b, 300); k = len(alerts()); ok(W.once(EXE) == 1, "실패인데 정상 종료 " + want)
    r = res(b); ok(r["state"] == "fail" and want in r["msg"], "실패 이유 이상 %s: %s" % (want, r["msg"])); a = alerts(); ok(len(a) == len(set(map(str, a))) and a[-1]["batch_id"] == b or any(x["batch_id"] == b and x["stage"] == "검수" for x in a), "실패 알림 없음"); ok(W.once(EXE) == 0, "실패한 건을 다시 검수함")
fake(); shot("c1", 300); s = add("notice", {"owner": "__xres__", "batch": "run1", "state": "run", "startAt": I(now - 60), "img": "-"}); W.once(EXE); ok(res("c1") is None, "검수 중인데 다른 건 시작")
s["data"]["startAt"] = I(now - 1000); ok(W.once(EXE) == 1 and res("run1")["state"] == "fail", "멈춘 검수 정리 안 됨"); W.once(EXE); ok(res("c1")["state"] == "done", "정리 뒤 다음 건 진행 안 됨")
DB[:] = [x for x in DB if x["data"].get("owner") not in ("__xchk__", "__xres__")]; other = len(DB)
a, b1, b2, c = shot("p7", 3 * 86400 + 60), shot("p6", 3 * 86400 - 600), shot("prun", 4 * 86400), shot("pnew", 5)
for b in ("p7", "p6"): add("notice", {"owner": "__xres__", "batch": b, "state": "done", "img": "-"})
r = add("notice", {"owner": "__xres__", "batch": "prun", "state": "run", "startAt": I(now - 60), "img": "-"})
ok(W.once(EXE) == 0 and [x["data"]["batch"] for x in DB if x["data"].get("owner") == "__xchk__"] == ["p6", "prun", "pnew"], "3일 지난 사진만 지우지 않음"); ok(res("p7") and len(DB) == other + 6, "사진 말고 다른 것이 지워짐")
r["data"]["state"] = "done"; DEL[0] = False; k = len(alerts()); [W.main() for _ in range(10)]; ok(len(alerts()) == k + 1 and b2 in DB, "삭제 실패 알림 이상"); DEL[0] = True; ok(W.main() == 0 and b2 not in DB and json.load(open(W.STATE))["fails"] == 0, "삭제 복구 안 됨")
time.sleep(1.1)  # 알림 파일 이름이 초 단위라 겹치지 않게
k = W.lock(); ok(k is not None and W.lock() is None, "잠금 안 됨"); k.close()
REFRESH[0] = "r50"; k = len(alerts()); sys.argv = ["x"]; [W.main() for _ in range(12)]; a = alerts(); ok(len(a) == k + 1 and a[-1]["stage"] == "로그인", "연속 실패 알림 이상 %d" % (len(a) - k))
W.save({"refresh": "r50", "access": "x", "exp": 0}); ok(W.main() == 0 and json.load(open(W.STATE))["fails"] == 0, "복구 안 됨")
t = "".join(open(x, encoding="utf-8").read() for x in glob.glob(T + "/logs/*") + glob.glob(T + "/alerts/*")); ok(not re.search(r"a-r\d|\br\d+\b", t), "로그에 토큰이 있음")
cu = lambda a, b: C.in_curfew("RKPK", day(a).timestamp(), day(b).timestamp()); ok([cu(13, 13), cu(13.6, 13.6), cu(14, 14), cu(20.9, 20.9), cu(21, 21), cu(21.6, 21.6), cu(12, 14.5), cu(0, 0)] == ["", "가까움", "걸림", "걸림", "가까움", "", "걸림", ""], "커퓨 계산 이상")
TF = lambda a, v, e=30: {"icaoId": a, "rawTAF": "TAF " + a, "fcsts": [{"timeFrom": day(-12).timestamp(), "timeTo": day(e).timestamp(), "visib": v, "clouds": []}]}
MT = lambda a, h, v: {"icaoId": a, "lat": 35.18, "lon": 128.94, "obsTime": day(h).timestamp(), "visib": v, "clouds": [], "rawOb": "METAR %s %s" % (a, v)}
def wxt(ex, tafs, mets=()):
    C.get = lambda k, ids, date, extra="": list(tafs) if k == "taf" else list(mets)
    f = lambda n, x: {"flt": n, "dep": "RKSI", "arr": "RJFF", "altn": ["RKPK"], "t0": day(5).timestamp(), "t1": day(7).timestamp(), "extra": x, "cd": "EP"}
    return C.weather([f(str(i), x) for i, x in enumerate(ex)], "")
OKT = [TF("RKSI", "6+"), TF("RKPK", "6+")]
a, b, m, g = wxt([2000, 2001, None], OKT + [TF("RJFF", 1.98)]); ok([x["flt"] for x in a] == [["0"], ["2"]] and "DISC 부족: EXTRA 2000(CD EP 기본)" in a[0]["text"] and "DISC 확인: EXTRA 못 읽음" in a[1]["text"] and [x["flt"] for x in b] == [["1"]] and "DISC" not in b[0]["text"], "EXTRA 2000 경계 이상 %s %s" % (a, b))
a, b, m, g = wxt([5000], OKT + [TF("RJFF", "6+")], [MT("RKSI", 3, 0.5)]); ok([x["rt"] for x in a] == ["출발공항 RKSI"] and "최근 관측" in a[0]["text"] and not b and "RKPK METAR 없음" in m[0], "출발공항 현천 이상 %s" % a)
a, b, m, g = wxt([5000], [TF("RKSI", "6+", 6), TF("RKPK", "6+", 6)], [MT("RKPK", 1, "6+"), MT("RKPK", 3, 2.8)]); ok(not a and len(b) == 1 and "낮아지는 중" in b[0]["text"] and "RJFF TAF·METAR 없음" in m[0] and "RKPK 예보 기간 밖(0)" in m[1], "자료 없음·낮아지는 시정 이상 %s %s" % (b, m))
ok([C.night(35.18, 128.94, dt.datetime(2026, 12, 23, h, m, tzinfo=dt.timezone.utc).timestamp()) for h, m in ((22, 15), (22, 45), (3, 0), (8, 5), (8, 30), (15, 0))] == [True, False, False, False, True, True] and C.night(None, None, 0), "낮밤 계산 이상")
ALL = [TF(x, "6+") for x in ("RKSI", "RKPK", "RJFF")]; MA = [MT(x, 3, "6+") for x in ("RKSI", "RKPK", "RJFF")]
g = wxt([5000], ALL, MA)[3]; ok(g == {("0", "RJFF"): "낮", ("0", "RKPK"): "밤", ("0", "RKSI"): "낮"}, "좋은 기상 판정 이상 %s" % g)
for w, tf, mt in (("관측 없음", ALL, MA[:2]), ("예보 없음", ALL[:2], MA), ("예보가 짧음", ALL[:2] + [TF("RJFF", "6+", 7.5)], MA), ("예보 나쁨", ALL[:2] + [TF("RJFF", 1.5)], MA), ("관측 나쁨", ALL, MA[:2] + [MT("RJFF", 3, 1)]), ("나빠지는 중", ALL, MA[:2] + [MT("RJFF", 1, "6+"), MT("RJFF", 3, 3)]), ("시정 값 없음", ALL, MA[:2] + [MT("RJFF", 3, None)])):
    g = wxt([5000], tf, mt)[3]; ok(g[("0", "RJFF")] == "" and g[("0", "RKSI")] == "낮", "좋지 않은데 좋음으로 봄: " + w)
# 운고: 알림은 500ft 미만, NOTAM 생략은 1000ft 이상. 그 사이는 알리지 않지만 좋음도 아님
CL = lambda x, ft: dict(x, clouds=[{"cover": "BKN", "base": ft}])
def tcl(ft): x = TF("RJFF", "6+"); x["fcsts"][0] = CL(x["fcsts"][0], ft); return x
for ft, low, fine in ((400, 1, ""), (500, 0, ""), (700, 0, ""), (900, 0, ""), (1000, 0, "낮")):
    for w, tf, mt in (("예보", ALL[:2] + [tcl(ft)], MA), ("관측", ALL, MA[:2] + [CL(MA[2], ft)])):
        a, b, m, g = wxt([1500], tf, mt); ok(len(a) == low and not b and g[("0", "RJFF")] == fine, "운고 기준 이상: %s %dft %s %s" % (w, ft, a, g))
# 바람·돌풍만 강하면 기상에는 그대로 알리고 NOTAM은 생략. 시정·운고·현천이 함께 나쁘면 생략하지 않음(사용자 요청 2027-01-02)
WD = {"wspd": 28, "wgst": 40}
for name, ch, fine in (("돌풍", {}, "낮"), ("바람", {"wgst": None}, "낮"), ("돌풍과 시정", {"visib": 1.5}, ""), ("돌풍과 운고 900ft", {"clouds": [{"cover": "BKN", "base": 900}]}, ""), ("돌풍과 뇌우", {"wxString": "TSRA"}, ""), ("돌풍과 눈", {"wxString": "-SN"}, "")):
    x = TF("RJFF", "6+"); x["fcsts"][0].update(dict(WD, **ch)); y = TF("RJFF", "6+"); y["fcsts"].append(dict({"fcstChange": "TEMPO", "timeFrom": day(6).timestamp(), "timeTo": day(9).timestamp(), "visib": "6+", "clouds": []}, **dict(WD, **ch)))
    for w, tf, mt in (("예보", ALL[:2] + [x], MA), ("TEMPO", ALL[:2] + [y], MA), ("관측", ALL, MA[:2] + [dict(MA[2], **dict(WD, **ch))])):
        a, b, m, g = wxt([1500], tf, mt); ok(len(a) == 1 and re.search("돌풍|바람", a[0]["text"]) and g[("0", "RJFF")] == fine, "강풍 판단 이상: %s %s %s %s" % (w, name, a, g))
C.use(C.chk_rule.read('{"num": {"CEIL_FT": 1500}}')); a, b, m, g = wxt([1500], ALL[:2] + [tcl(1200)], MA); ok(len(a) == 1 and g[("0", "RJFF")] == "", "알림 기준이 더 높을 때 좋음으로 봄"); C.use(C.chk_rule.default())
ok([C.high_minima("E)MDA %dFT" % x) for x in (700, 1000)] == [False, True], "바뀐 최저치 기준 이상")
for w, t in ((False, "RNAV (GPS) RWY 7, AMDT 1... LNAV MDA 580/HAT 366 ALL CATS, VIS ALL CATS 1. TOWER/ANTENNA 329 MSL 1800FT LEFT OF RWY CENTERLINE"), (True, "LNAV MDA 580/HAT 366 ALL CATS, VIS ALL CATS 2 1/2."), (True, "CIRCLING VIS CAT C 1 1/2, CAT D 3."), (False, "CIRCLING VIS CAT C 1 1/2, CAT D 1 3/4."),
             (False, "LNAV MDA 5580/HAT 366 ALL CATS"), (True, "LNAV MDA 1580/HAT 1366 ALL CATS"), (True, "MDA(H) 280M(236M) VIS 3,800M"), (True, "MDA(H) 380M(336M) VIS 2000M"), (False, "CAT A/B/C/D OCA(H) CHANGED TO 460 (446)FT VISIBILITY NO ALS CHANGED TO 2500M"), (True, "OCA/H READ 1660(1653) INSTEAD OF 590(583)"), (True, "VIS CHANGED TO 3800M FROM 3200M"), (True, "VIS 5KM"),
             (False, "RWY 06 3000FT DISTANCE REMAINING SIGN LGT U/S"), (False, "CRANE 319/5,800 69.6 LGT WITHIN A RADIUS OF 15KM OF ARP"), (False, "ILS CAT 3 MINIMA NOT AVBL. RVR 4000FT"), (True, "CEILING 1000FT, VIS 3 SM")):
    ok(C.high_minima("E)" + t) == w, "최저치 읽기 이상: " + t)
import precheck
AA = {("AAAA", "A1/26"): "E)TWY-CL-LGT FOR A U/S)", ("AAAA", "A2/26"): "E)TRIGGER NOTAM - AIRAC AIP AMDT 1/26. ILS RWY 01 PROCEDURE REVISED. LOC RWY 01 U/S)", ("AAAA", "A3/26"): "E)RWY 01/19 CLSD DUE TO WIP)"}
OLD = precheck.load(C.__file__); OLD.high_minima = lambda s: "CLSD" in s
n, d, r = precheck.check(AA, OLD); ok(n["무관한 등화라 뺌"] == 1 and n["누락 점검: 폐쇄"] == 1 and [x[1:4] for x in d] == [("이제 안 걸림", "AAAA", "A3/26")], "사전 점검 이상 %s %s" % (n, d))
OLD.trigger_info = C.trigger_info; keep = C.trigger_info; C.trigger_info = lambda f: "TRIGGER" in f; ok([x[2] for x in precheck.check(AA)[2]] == ["A2/26"], "잘못 뺀 것을 사전 점검이 못 잡음"); C.trigger_info = keep
# 출발공항: 시정 800m 이하와 뇌우·CB·눈·어는 비만 알림. 알리지 않아도 목적공항 기준으로 나쁘면 NOTAM은 생략하지 않음
for name, ch, low, fine in (("시정 800m", {"visib": 0.5}, 1, ""), ("시정 900m", {"visib": 0.56}, 0, ""), ("시정 3200m", {"visib": 2}, 0, ""), ("운고 300ft", {"clouds": [{"cover": "OVC", "base": 300}]}, 0, ""), ("돌풍", {"wspd": 30, "wgst": 45}, 0, "낮"), ("돌풍과 시정 3200m", {"wspd": 30, "wgst": 45, "visib": 2}, 0, ""), ("뇌우", {"wxString": "TSRA"}, 1, ""), ("적란운", {"clouds": [{"cover": "FEW", "base": 3000, "type": "CB"}]}, 1, ""), ("눈", {"wxString": "-SN"}, 1, ""), ("어는 비", {"wxString": "FZRA"}, 1, ""), ("맑음", {}, 0, "낮")):
    x = TF("RKSI", "6+"); x["fcsts"][0].update(ch)
    for w, tf, mt in (("예보", [x] + ALL[1:], MA), ("관측", ALL, [dict(MA[0], **ch)] + MA[1:])):
        a, b, m, g = wxt([1500], tf, mt); ok([y["rt"] for y in a] == ["출발공항 RKSI"] * low and not b and g[("0", "RKSI")] == fine, "출발공항 기준 이상: %s %s %s %s %s" % (w, name, a, b, g))
a, b, m, g = wxt([1500], ALL, [MT("RKSI", 1, "6+"), MT("RKSI", 3, 2.8)] + MA[1:]); ok(not a and not b and g[("0", "RKSI")] == "", "출발공항의 낮아지는 시정을 알리거나 좋음으로 봄 %s" % b)
# 출발공항 특이기상 예보가 출발(05시) 30분 전까지 끝나고 관측에도 없으면 알리지 않음. 30분 안이거나 출발 뒤 1시간 안에 시작하거나 관측이 없으면 알림
def snow(h0, h1): x = TF("RKSI", "6+"); x["fcsts"].append({"fcstChange": "TEMPO", "timeFrom": day(h0).timestamp(), "timeTo": day(h1).timestamp(), "visib": 1.5, "wxString": "-SN", "clouds": []}); return x
for w, h0, h1, mt, low in (("30분 전 끝남", 1, 4.5, MA, 0), ("20분 전 끝남", 1, 4.67, MA, 1), ("관측 없음", 1, 4.5, MA[1:], 1), ("관측에 눈", 1, 4.5, [dict(MA[0], wxString="-SN")] + MA[1:], 1), ("출발 50분 뒤 시작", 5.83, 9, MA, 1)):
    a, b, m, g = wxt([1500], [snow(h0, h1)] + ALL[1:], mt); ok([y["rt"] for y in a] == ["출발공항 RKSI"] * low and (h1 < 4.1 or g[("0", "RKSI")] == ""), "출발 전 끝난 눈 처리 이상: %s %s %s" % (w, a, g))
# CAT-3 → CAT-2 하향: 시정 1600m, 운고 500ft 이상이면 영향이 없음
C2 = "(C1/26 NOTAMN\nQ)RJJJ/QIUCG\nA)RJFF B)1 C)2\nE)ILS CAT-3 FOR RWY 19R DOWNGRADED TO CAT-2 DUE TO SN)"
ok(C.cat2_only(C2) and not any(C.cat2_only(t) for t in (C2.replace("CAT-2", "CAT-1"), C2.replace("CAT-2 DUE TO SN)", "CAT-2.\nRWY 19R CLSD)"), C2 + "\n\n" + C2.replace("CAT-2", "CAT-1"), C2.replace("SN)", "SN\nRMK/RVR U/S)"), "(A1/26 E)ILS CAT II RWY 36L DOWNGRADED TO CAT I DUE TO WIP)", "", None)), "CAT-2 하향 구분 이상")
def abl(ch, mt=MA, e=30):
    x = TF("RJFF", "6+", e); x["fcsts"][0].update(ch); C.get = lambda k, ids, date, extra="": ALL[:2] + [x] if k == "taf" else list(mt); s = set(); C.weather([{"flt": "0", "dep": "RKSI", "arr": "RJFF", "altn": ["RKPK"], "t0": day(5).timestamp(), "t1": day(7).timestamp(), "extra": 1500, "cd": "EP"}], "", None, s); return ("0", "RJFF") in s
for w, k, y in (("눈 3000m", dict(ch={"visib": 1.86, "wxString": "-SN"}), True), ("1600m", dict(ch={"visib": 1}), True), ("1500m", dict(ch={"visib": 0.93}), False), ("운고 400ft", dict(ch={"clouds": [{"cover": "OVC", "base": 400}]}), False), ("강한 눈", dict(ch={"wxString": "+SN"}), False), ("안개", dict(ch={"wxString": "FZFG"}), False), ("얕은 안개", dict(ch={"wxString": "MIFG"}), True),
                ("관측 안개", dict(ch={}, mt=MA[:2] + [MT("RJFF", 3, 0.5)]), False), ("관측 없음", dict(ch={}, mt=MA[:2]), False), ("예보가 짧음", dict(ch={}, e=7.5), False)): ok(abl(**k) == y, "CAT-2 하향을 뺄 기상 판단 이상: " + w)
r = C.drop_cat2([{"flt": ["1", "2"], "apt": "RJCC", "no": "C1/26", "raw": C2}, {"flt": ["1"], "apt": "RJCC", "no": "C2/26", "raw": C2.replace("CAT-2", "CAT-1")}, {"flt": ["1"], "apt": "RJCC", "eid": "7"}], {("1", "RJCC")}); ok([x["flt"] for x in r[0]] == [["2"], ["1"], ["1"]] and not r[1], "CAT-2 하향 빼기 이상 %s" % (r,)); ok(C.drop_cat2([{"flt": ["1"], "apt": "RJCC", "no": "C1/26", "raw": C2}], {("1", "RJCC")}) == ([], ["RJCC C1/26"]), "뺀 번호가 없음")
NN = {("RJBB", "B0001/26"): "E)RTZL FOR RWY 06L/24R U/S", ("RJBB", "B0002/26"): "E)REDL FOR RWY 06L U/S", ("RJBB", "B0003/26"): "E)ILS RWY 06L U/S", ("RJBB", "B0004/26"): "E)ILS CAT II RWY 06L DOWNGRADED TO CAT I DUE TO WIP", ("RJBB", "B0005/26"): "E)TKOF WX MINIMA CHANGED: CEILLING 200FT / RVR 550M", ("RJBB", "B0006/26"): "E)GP INOP MDA(H) 280M(236M) VIS 3,800M", ("RJBB", "B0007/26"): "E)RWY 06L CLSD", ("RJBB", "B0008/26"): "E)DUE TO VOR/DME U/S, FLW SID PROCEDURE U/S: 1.SID RWY06L"}
FF = [{"flt": str(i), "dn": "PUS", "an": "KIX"} for i in (1, 2, 3)]; GD = {("1", "RJBB"): "낮", ("2", "RJBB"): "밤", ("3", "RJBB"): ""}
def wxn(no, kind, **k):
    h = []; r = C.tidy([{"flt": ["1", "2", "3"][:k.pop("n", 3)], "apt": "RJBB", "no": "B000%d/26" % no, "text": "x", "kind": kind, **k}], FF, NN, {}, False, None, [], GD, h); return (r[0]["flt"] if r else [], len(h))
ok([wxn(1, "light"), wxn(1, "light", n=2), wxn(2, "edge", n=2), wxn(2, "light", n=2), wxn(2, "edge", n=1), wxn(4, "minima", n=2), wxn(5, "minima", n=2), wxn(3, "navaid", n=2), wxn(3, "navaid")] == [(["3"], 0), ([], 1), (["2"], 0), (["2"], 0), ([], 1), ([], 1), ([], 1), ([], 1), (["3"], 0)], "기상 좋은 편 생략 이상")
ok([wxn(8, "navaid", n=2), wxn(7, "navaid", n=2), wxn(6, "minima", n=2), wxn(7, "light", n=2), wxn(1, "other", n=2), wxn(1, None, n=2)] == [(["1", "2"], 0)] * 6, "남겨야 할 NOTAM을 생략함")
# 항로는 가짜 이름만 씀(실제 회사 항로를 이 파일에 넣지 말 것)
RT = {("RKPK", "RJBB"): C.fpl_parse("J01 AAAAA Y901 BBBBB\n Y902 CCCCC\n# NDB PUSKIXJ01\nJ02: ddddd DCT PSN\n# NDB 미등재 · 우회\n# 0100-0200Z"), ("RJBB", "RKPK"): C.fpl_parse("J01R EEEEE")}
ok(RT[("RKPK", "RJBB")] == [{"name": "J01", "rt": "AAAAA Y901 BBBBB Y902 CCCCC", "note": "NDB PUSKIXJ01"}, {"name": "J02", "rt": "DDDDD DCT PSN", "note": "NDB 미등재 · 우회 · 0100-0200Z"}] and C.fpl_parse("PUSKIX1 AAAAA\nJ60 Y1")[0]["name"] == "PUSKIX1", "항로 읽기 이상 %s" % RT)
def RF(flt, r, t0=1000000, a="PUS", b="KIX"): return {"flt": flt, "dn": a, "an": b, "dep": C.icao(a), "arr": C.icao(b), "rte": r, "t0": t0, "t1": t0 + 7200}
FR = [RF("1", "J01RKPK"), RF("2", "JO2RKPK"), RF("3", "J01R", a="KIX", b="PUS"), RF("4", "J01RKPK", b="FUK"), RF("5", "J09RKPK")]
m = C.route_memo(FR, RT); ok(len(m) == 1 and m[0]["flt"] == ["2"] and "매뉴얼 입력" in m[0]["text"] and "비고: 우회 · 0100-0200Z" in m[0]["text"], "NDB 미등재 표시 이상 %s" % m)
ok(C.on_route("AAAAA Y901 PSN", "E)RTE Y901 CLSD") and C.on_route("PSN", "E)PSN VOR U/S") and not any(C.on_route("AAAAA Y901 A1 PSN", x) for x in ("E)OBST LGT U/S Y901", "E)CRANE PSN: 3512N12858E", "E)Y9012 CLSD", "E)XAAAAA", "E)UNMANNED ACFT A1")), "항로 이름 찾기 이상")
iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
FN = [{"loc": "RKRR", "no": "Z%04d/26" % i, "from": iso(a), "to": iso(b), "full": "(Z%04d/26 E)%s)" % (i, x)} for i, a, b, x in ((1, 0, 2000000, "Y902 BBBBB-CCCCC CLSD"), (2, 0, 2000000, "FL390 NOT AVBL AT EEEEE"), (3, 0, 900000, "Y901 CLSD"), (4, 0, 2000000, "Y555 CLSD"))]
LOAD = G.load; G.load = lambda *a: None  # 좌표 파일이 있는 PC에서도 같은 결과가 나오게
SENT = []; ask0 = C.ask
C.ask = lambda w, p, t, e=None: (SENT.append(p), ({"route": [{"flt": ["1", "99"], "apt": "RKRR", "no": "Z0001/26", "quote": "BBBBB-CCCCC CLSD", "level": "stop", "text": "구간 폐쇄"}, {"flt": ["3"], "apt": "RKRR", "no": "Z0002/26", "quote": "FL390 NOT AVBL", "level": "check", "text": "고도 제한"}]}, 0.1))[1]
a, b, m, c = C.route_check("", FR, RT, (FN, ["RCAA"])); ok([(x["flt"], x["no"], bool(x["raw"])) for x in a + b] == [(["1"], "Z0001/26", True), (["3"], "Z0002/26", True)] and len(a) == 1 and c == 0.1, "항로 대조 이상 %s %s" % (a, b))
ok("Z0002/26" in SENT[0] and "[RKRR Z0003/26]" not in SENT[0] and "[RKRR Z0004/26]" not in SENT[0], "시간·항로와 무관한 공역 NOTAM을 보냄")
m = " / ".join(m); ok("미입력) PUS/FUK" in m and "시각 없음) 5" in m and "RCAA" in m and "좌표로만" in m, "항로 못 본 것 안내 이상 " + m)
ok("조회 실패" in " ".join(C.route_check("", FR, RT, None)[2]) and "기본 항로 미입력" in C.route_check("", FR, {}, None)[2][0] and len(SENT) == 1, "항로 자료 없음 처리 이상")
FC = [{"loc": "RKRR", "no": "Z0005/26", "from": iso(0), "to": iso(2000000), "full": "(Z0005/26 E)VORTAC EEEEE U/S\n1. USE 3500N12800E INSTEAD OF EEEEE)"}, {"loc": "RKRR", "no": "Z0006/26", "from": iso(0), "to": iso(2000000), "full": "(Z0006/26 E)VORTAC EEEEE 3500N12800E U/S)"}]
C.ask = lambda w, p, t, e=None: ({"route": [{"flt": ["3"], "apt": "RKRR", "no": n, "quote": "VORTAC EEEEE", "level": "crew", "text": "EEEEE 중단"} for n in ("Z0005/26", "Z0006/26")]}, 0.1)
a, b, m, c = C.route_check("", FR, RT, (FC, [])); ok(not a and [x["text"] for x in b] == ["승무원 좌표 입력: EEEEE 중단", "항로: EEEEE 중단"], "대체 좌표 항행시설 표시 이상 %s" % b)
# 좌표로 적힌 구역 NOTAM(이름과 좌표는 모두 지어낸 것)
os.makedirs(T + "/nav"); put = lambda n, s: open(T + "/nav/" + n, "w", encoding="utf-8").write(s)
put("fixes_a.csv", "name,lat,lon,src,date\nRKPK,35,129,t,2026-12-24\nRJBB,35,139,t,2026-12-24\nAAAAA,35,131,t,2026-12-24\nCCCCC,35,137,t,2013-10-17\nAAAAA,35.1,131,t,2013-10-17\nXXXXX,bad,1,t,2026-01-01\n")
put("fixes_b.csv", "name,lat,lon,src,date\nBBBBB,36,134,t,2026-12-24\nMMMMM,37,132.5,t,2026-12-24\nAAAAA,-30,20,t,2026-12-24\n"); put("airways_a.csv", "awy,a,b,date\nY901,AAAAA,MMMMM,2026\nY901,MMMMM,BBBBB,2026\n")
FAR = ({"RKPK": [((35.2, 129), "2026", "")], "VTCC": [((18.8, 99), "2026", "")], "GOOOD": [((29, 113), "2026", "")], "PK": [((14, 108), "2013", "")]}, {}); far = G.track("GOOOD DCT PK", "VTCC", "RKPK", FAR)
ok([x[0] for x in far[0]] == ["VTCC", "GOOOD", "RKPK"] and far[1] == ["PK"], "이름만 같은 먼 지점을 거름 %s" % (far,))
os.makedirs(T + "/nav2", exist_ok=True); open(T + "/nav2/fixes_a.csv", "w").write("name,lat,lon,src,date\nBAKER,21.2,114.6,HK,2026-12-24\nBAKER,25.6,121.9,TW,2026-12-23\nBAKER,25.7,121.9,FG,2013-10-17\n")
ok([x[1] for x in LOAD(T + "/nav2")[0]["BAKER"]] == ["2026-12-24", "2026-12-23"], "이름이 같은 이웃 나라 지점을 버림")
NAV = LOAD(T + "/nav"); tr, lack = G.track("AAAAA Y901 BBBBB Y902 CCCCC DCT QQQQQ", "RKPK", "RJBB", NAV)
ok([x[0] for x in tr] == ["RKPK", "AAAAA", "MMMMM", "BBBBB", "CCCCC", "RJBB"] and lack == ["QQQQQ"] and tr[1][1] == (35, 131) and LOAD(T + "/none") is None, "항로 좌표 잇기 이상 %s %s" % (tr, lack))
put("fixes_company.csv", "name,lat,lon,src,date\nCCCCC,35.5,137,c,2020-01-01\n"); ok(LOAD(T + "/nav")[0]["CCCCC"][0][0] == (35.5, 137), "회사 좌표를 먼저 쓰지 않음"); os.remove(T + "/nav/fixes_company.csv")
def AN(no, e, q="QRDCA", lv="000/999", a=0, b=2000000, tail=""): return {"loc": "RJJJ", "no": no, "from": iso(a), "to": iso(b), "full": "(%s NOTAMN\nQ)RJJJ/%s/IV/BO/W/%s/3500N13500E010\nA)RJJJ B)1 C)2\nE)%s%s)" % (no, q, lv, e, tail)}
BOX = "TEMPO DANGER AREA BOUNDED BY: N352000E1351000-N362000E1351000-N362000E1354\n000-N352000E1354000-N352000E1351000."
ok([s[0] for s in G.shapes(AN("A", BOX)["full"])] == ["면"] and len(G.shapes(AN("A", BOX)["full"])[0][1]) == 5, "면 읽기 이상")
s = G.shapes(AN("A", "AREA 1: A CIRCLE RADIUS 10KM CENTERED ON 353000N1360000E AREA 2: 5NM EITHER SIDE OF LINE 340000N1300000E-340000N1310000E")["full"]); ok([x[0] for x in s] == ["원", "띠"] and abs(s[0][2] - 5.4) < 0.01 and s[1][2] == 5 and G.inside((34.05, 130.5), s[1]) and not G.inside((34.2, 130.5), s[1]), "원·띠 읽기 이상 %s" % s)
g = lambda t: [(x[0], round(x[2], 2)) if x[0] == "원" else x[0] for x in G.shapes(AN("A", t)["full"])]; ok([g("WITHIN A CIRCLE CENTERED AT\nN353000.00E1360000.35 WITH %s." % x) for x in ("RADIUS OF 10KM", "A RADIUS OF 1,852M", "RADIUS 5NM")] == [[("원", 5.4)], [("원", 1.0)], [("원", 5.0)]], "WITH RADIUS 원 못 읽음")
ok(g("AREA 353000N1360000E WITH 5 TOWERS RADIUS OF 3NM") == [] and g("CRANE AT 353000N1360000E ELEV 1,200M") == [], "원이 아닌 것을 원으로 읽음"); s = G.shapes(AN("A", BOX + " THE LINE CONNECTING 352000N1351000E TO 362000N1351000E IS THE MINOR ARC WITH A RADIUS OF 50NM FM 355000N1343000E. RMK: X")["full"]); ok([x[0] for x in s] == ["면"], "호의 중심을 원으로 읽음 %s" % s)
ok(abs(G.deg("1828.5", 2) - 18.475) < 1e-9 and abs(G.deg("1420102.10", 3) - 142.017250) < 1e-6 and G.levels("Q)A/B/C/D/E/000/999/X F)SFC G)4922FT AMSL)") == (0, 50) and G.levels("Q)A/B/C/D/E/050/260/X") == (50, 260), "좌표·고도 읽기 이상")
AP = [(RF("1", "J01RKPK"), {"rt": "AAAAA Y901 BBBBB Y902 CCCCC"})]; AC = lambda *L, P=AP: G.area_check(P, L, NAV, C.active, C.z)
o, m = AC(AN("A0001/26", BOX), AN("A0002/26", BOX, a=0, b=1000000 + 1200), AN("A0003/26", BOX, lv="000/150"), AN("A0004/26", BOX, "QWULW"), AN("A0005/26", BOX.replace("DANGER ", ""), "QWULW"), AN("A0006/26", BOX, "QWLLW"), AN("A0007/26", BOX.replace("N35", "N45").replace("N36", "N46")), AN("A0008/26", "DANGER AREA NEAR 350000N1350000E"))
ok([(x["no"], x["level"]) for x in o] == [("A0001/26", "stop"), ("A0004/26", "stop"), ("A0005/26", "check")] and "BBBBB~CCCCC" in o[0]["text"] and "2013년" in o[0]["text"] and "지상~무제한" in o[0]["text"] and m == ["구역 모양을 읽지 못한 공역 NOTAM RJJJ A0008/26"], "좌표 구역 대조 이상 %s %s" % (o, m))
o, m = AC(AN("A0001/26", BOX), P=[(AP[0][0], {"rt": "AAAAA Y901 BBBBB QQQQQ CCCCC"})]); ok([x["level"] for x in o] == ["check"] and "QQQQQ 좌표가 없어" in o[0]["text"] and "PUS/KIX 1곳" in m[0], "좌표 없는 지점 처리 이상 %s %s" % (o, m))
ask1 = C.ask; G.load = lambda *a: NAV; C.ask = lambda w, p, t, e=None: ({"route": []}, 0.1)
a, b, m, c = C.route_check("", FR[:1], RT, ([AN("A0001/26", BOX), AN("A0005/26", BOX.replace("DANGER ", ""), "QWULW")], [])); ok([(x["no"], x["src"], bool(x["raw"])) for x in a] == [("A0001/26", "자동 수집", True)] and [x["no"] for x in b] == ["A0005/26"] and a[0]["text"].startswith("항로가 위험") and "좌표로만" not in " ".join(m), "위험구역이 주의에 없음 %s %s %s" % (a, b, m))
# 교체공항 항로(이름과 좌표는 모두 지어낸 것): 도착 뒤 교체공항을 보는 시간에 유효한 것만, 지나갈 수 없는 구역과 폐쇄 구간만
ok(C.alt_parse("A01 AAAAA Y901 BBBBB\n# 81NM,FL100") == {"rt": "AAAAA Y901 BBBBB", "lo": 100, "hi": 100} and C.alt_parse("a01: ccccc\n# 146NM · FL100-240") == {"rt": "CCCCC", "lo": 100, "hi": 240} and C.alt_parse("BBBBB\n# 75NM") == {"rt": "BBBBB", "lo": None, "hi": None} and C.alt_parse("A01\n# 1NM")["rt"] == "", "교체공항 항로 읽기 이상")
XF = [dict(RF("1", "J01RKPK", 992800), altn=["RKPK"]), dict(RF("2", "J01RKPK", 1892800), altn=["RKPK"]), dict(RF("3", "J01RKPK", 992800), altn=["RJGG"])]; XA = {("RJBB", "RKPK"): C.alt_parse("A01 CCCCC Y902 BBBBB Y901 AAAAA\n# 490NM · FL100-240")}; G.load = lambda *a: NAV; ASK = []
C.ask = lambda w, p, t, e=None: (ASK.append(p), ({"alt": [{"leg": "KIX→PUS", "apt": "RJJJ", "no": "A0014/26", "quote": "Y902 BBBBB-CCCCC CLSD", "level": "stop", "text": "BBBBB~CCCCC 폐쇄"}, {"leg": "KIX→XXX", "apt": "RJJJ", "no": "A0014/26", "text": "없는 구간"}, {"leg": "KIX→PUS", "apt": "RJJJ", "no": "A0015/26", "text": "보내지 않은 번호"}]}, 0.1))[1]
XE = [AN("A0001/26", BOX), AN("A0011/26", BOX, b=1000000 - 60), AN("A0012/26", BOX, lv="250/400"), AN("A0013/26", BOX.replace("DANGER ", ""), "QWULW"), AN("A0014/26", "RTE Y902 BBBBB-CCCCC CLSD", "QARLC", b=1500000), AN("A0015/26", "FLOW CTL RTE Y902 FL390 NOT AVBL", "QARXX"), AN("A0016/26", BOX, a=1000000 + 3600, b=1000000 + 7200)]
a, b, m, c = C.alt_check("", XF, XA, (XE, []))
ok([(x["no"], x["flt"]) for x in a] == [("A0001/26", ["1", "2"]), ("A0016/26", ["1"]), ("A0014/26", ["1"])] and not b and not m and c == 0.1 and a[0]["text"].startswith("교체공항 항로 KIX→PUS: 위험·제한구역 통과, CCCCC~BBBBB 구간") and a[2]["text"] == "교체공항 항로 KIX→PUS: BBBBB~CCCCC 폐쇄" and all(x["raw"] and x["_alt"] == "KIX→PUS" for x in a), "교체공항 항로 대조 이상 %s %s %s" % (a, b, m))
ok(len(ASK) == 1 and "A0014/26" in ASK[0] and "A0015/26" not in ASK[0] and "A0001/26" not in ASK[0], "교체공항 항로와 무관한 NOTAM을 보냄")
ok([(x["no"], x["flt"]) for x in C.alt_check("", XF, XA, (XE[:1], []), had=[{"flt": ["1"], "apt": "RJJJ", "no": "A0001/26"}])[0]] == [("A0001/26", ["2"])], "주 항로에 나온 것을 또 적음")
ok([C.alt_check("", XF, *v)[2] for v in ((None, (XE, [])), ({}, (XE, [])), (XA, None))] == [["교체공항 항로를 불러오지 못해 공역 NOTAM과 대조하지 못함"], [], []] and len(ASK) == 1, "교체공항 항로 자료 없음 처리 이상")
def boom(*a): raise C.Fail("혼잡")
C.ask = boom; a, b, m, c = C.alt_check("", XF, XA, (XE, [])); ok([x["no"] for x in a] == ["A0001/26", "A0016/26"] and "혼잡" in m[0], "교체공항 항로 질문 실패가 좌표 결과를 지움"); ASK = []
for v, want in (({"verdict": "fix", "quote": "DANGER AREA", "text": "교체공항 항로 KIX→PUS: BBBBB 근처 위험구역"}, "교체공항 항로 KIX→PUS: BBBBB 근처 위험구역"), ({"verdict": "drop", "why": "time", "quote": "DANGER AREA"}, a[0]["text"]), ({"verdict": "drop", "why": "none", "quote": "DANGER AREA"}, a[0]["text"])):
    C.ask = lambda w, p, t, e=None: (ASK.append(p), ({"items": [dict({"item": "first:0", "note": "x"}, **v)]}, 0))[1]; R = {"first": [dict(a[0])], "wx": [], "notam": [], "check": []}; C.verify("", [], [dict(f, extra=1, cd="") for f in XF], R, {}, {}, {}); ok([x["text"] for x in R["first"]] == [want] and "회항 시간대로 판단: 1편" in ASK[-1], "교체공항 항로 재확인 이상 %s" % R["first"])
C.ask = lambda w, p, t, e=None: ({"route": []}, 0.1)
G.load = lambda *a: 1 / 0; ok("대조 못 함(ZeroDivisionError)" in " ".join(C.route_check("", FR[:1], RT, (FC, []))[2]), "좌표 대조 오류가 검수를 멈춤"); G.load = lambda *a: None; C.ask = ask1
YR = {("RKPK", "ZYYJ"): C.fpl_parse("J01 AAAAA")}; YF = [RF("9", "J01RKPK", b="YNJ")]
ok(["ZYSH" in " ".join(C.route_check("", YF, YR, (L, []))[2]) for L in (FN, FN + [{"loc": "ZYSH", "no": "A1/26", "full": ""}])] == [True, False], "수집하지 않는 공역 안내 이상")
# 누락 점검
Z = lambda s: dt.datetime.fromisoformat("2026-12-" + s).replace(tzinfo=dt.timezone.utc).timestamp()
def NT(no, e, d="", loc="RJBB", b="2026-12-20T00:00", c="2027-01-20T00:00"): return {"loc": loc, "no": no, "from": b, "to": c, "est": False, "full": "(%s NOTAMN\nA)%s B)x C)x\n%sE)%s)" % (no, loc, "D)" + d + "\n" if d else "", e)}
def act(d, *t, **k): return [C.active(NT("A1/26", "X", d, **k), Z(x)) for x in t]
ok(act("1300/2100", "24T13:00", "24T21:00", "24T12:59") == [True, False, False] and act("DLY 2200-0100", "24T00:30", "24T02:00") == [True, False], "매일 시간대 읽기 이상")
ok(act("NOV 30-DEC 03 06-10 24 2142/2330", "24T22:00", "23T22:00", "02T22:00", b="2026-11-30T00:00") == [True, False, True] and act("23 1500/2100 26 27 1400/2030", "26T14:30", "23T14:30") == [True, False], "날짜 시간대 읽기 이상")
ok(act("WED FRI 1000-1100, THU 0100-0200", "24T01:30", "24T10:30", "25T10:30") == [True, False, True] and act("1800-2200 ON DEC 23 25", "25T19:00", "24T19:00") == [True, False] and act("SR-SS", "24T10:00") == [True] and act("24 2027 JAN 04 1530/2020", "24T16:00", "26T16:00") == [True, False], "요일·뒤 날짜 읽기 이상")
MF = [{"flt": "1", "dn": "PUS", "an": "KIX", "dep": "RKPK", "arr": "RJBB", "altn": ["RJGG"], "t0": Z("24T01:00"), "t1": Z("24T02:30")}, {"flt": "2", "dn": "KIX", "an": "PUS", "dep": "RJBB", "arr": "RKPK", "altn": [], "t0": Z("24T03:30"), "t1": Z("24T05:00")}]
def ms(L, res=(), done=(), good=None): return [(x["no"], x["flt"]) for x in C.missed(MF, L, list(res), list(done), good or {})]
ML = [NT("B1/26", "RWY 06L/24R CLSD DUE TO WIP"), NT("B2/26", "RWY 06R/24L CLSD", "1300/2100"), NT("B3/26", "ILS RWY 24L U/S DUE TO MAINT"), NT("B4/26", "TWY A (BTN P AND RWY 06R/24L) CLSD"), NT("B5/26", "RWY 06L/24R NOT AVBL FOR ACFT ICAO CODE LETTER E"), NT("B6/26", "RWY 18/36 CLSD", "0400-0430", loc="RJGG"), NT("B7/26", "WITHDRAWAL OF MISSED\nAPPROACH PROCEDURES."), NT("B8/26", "PAR RWY 24L U/S"), NT("B9/26", "AIP SUP 1/26 WEF 09 JAN 2027, IAP VOR RWY 24L NOT AVAILABLE.")]
ML = [dict(e, no="B000%s/26" % e["no"][1]) for e in ML]
ok(ms(ML) == [("B0001/26", ["1", "2"]), ("B0006/26", ["1"]), ("B0003/26", ["1"]), ("B0007/26", ["1"])], "누락 찾기 이상 %s" % ms(ML))
ok(ms(ML, [{"apt": "RJBB", "no": "B0001/26", "flt": ["1"], "text": "RWY 06L 폐쇄"}, {"apt": "RJBB", "no": "A9999/26", "flt": ["1"], "text": "RWY 24L ILS 사용 불가"}], ["RJBB B0007/26"]) == [("B0006/26", ["1"])], "결과에 있거나 일부러 뺀 것을 누락으로 봄")
ok(ms(ML[2:3] + [NT("C1/26", "ILS-GP RWY 06L U/S"), ML[0], dict(ML[0], no="0123/26")]) == [("B0001/26", ["1", "2"]), ("B0003/26", ["1"])], "같은 활주로를 여러 번 적음")
ok(ms(ML, good={("1", "RJBB"): "낮"}) == [("B0001/26", ["1", "2"]), ("B0006/26", ["1"])], "기상 좋은 공항의 접근 중단을 누락으로 봄")
HF = {"flt": "7", "dep": "PUS", "arr": "KIX", "rte": None, "altn": None}
ok([len(C.norm({"flights": [f], "unsure": u}, dt.datetime.now(dt.timezone.utc))[0]) for f, u in ((HF, []), (HF, ["7 RTE"]), (dict(HF, dep=None), ["7 RTE"]), (dict(HF, rte="", altn=""), ["7 EXTRA"]))] == [0, 1, 0, 0], "못 읽은 편과 미계획 편 구분 이상")
HOLD, U0 = C.chk_rule.HOLD, C.chk_rule.default
ok("epld" in C.OFF and HOLD == {"epld", "memo"}, "EPLD·항로 비고 점검이 꺼져 있지 않음"); C.chk_rule.HOLD = set(); C.use(U0())  # 쉬는 동안에도 계산은 시험함
def ep(pax, epld, chd=None): return " ".join(x["text"] for x in C.rules([{"flt": "1", "dn": "PUS", "an": "KIX", "dep": "RKPK", "arr": "RJBB", "altn": ["RJGG"], "altn_null": False, "rte": None, "extra": 5000, "cd": "", "pax": pax, "chd": chd, "epld": epld, "t0": None, "t1": None}])[1])
ok("EPLD 35000, 승객 무게 38200(PAX 200×191, 모두 성인으로 계산)보다 3200 작음. 아이" in ep(200, 35000) and "큼" in ep(200, 41000) and not ep(200, 36500), "EPLD 계산 이상 " + ep(200, 35000))
ok(not ep(200, 35000, 30) and "성인 170×191 + 아이 30×112)보다" in ep(200, 33000, 30) and "아이 승객" not in ep(200, 33000, 30), "아이 수를 나눈 EPLD 계산 이상 " + ep(200, 33000, 30))
# 요일이 있는 활주로 정기 폐쇄(기본값의 WBKK 화수 1845-2115Z). 2026-12-22가 화요일
AT = lambda d, h: dt.datetime(2026, 12, d, h // 100, h % 100, tzinfo=dt.timezone.utc).timestamp()
ok([C.in_curfew("WBKK", AT(d, h), AT(d, h)) for d, h in ((22, 1845), (22, 2114), (23, 2000), (22, 1830), (22, 2130), (21, 2000), (24, 2000), (22, 1200))] == ["걸림", "걸림", "걸림", "가까움", "가까움", "", "", ""], "요일 폐쇄 계산 이상")
bk = lambda dep, arr, a, b, alt: C.rules([{"flt": "1", "dep": dep, "arr": arr, "dn": dep, "an": arr, "t0": a, "t1": b, "altn": alt, "altn_null": False, "rte": None, "extra": None, "pax": None, "epld": None, "cd": ""}])
f1, c1 = bk("WBKK", "RKPK", AT(23, 1900), AT(23, 2300), ["RKSI"]); ok([x["text"] for x in f1] == ["WBKK 출발 시각 활주로 정기 폐쇄(매주 UTC 화·수 1845~2115Z) 걸림"] and not c1, "정기 폐쇄 표시 이상 %s" % f1)
f1, c1 = bk("WBKK", "RKPK", AT(24, 1900), AT(24, 2300), ["RKSI"]); ok(not f1 and not c1, "폐쇄 없는 요일에 표시함 %s" % f1)
f1, c1 = bk("RKPK", "RCTP", AT(22, 1130), AT(22, 1400), ["RCSS"]); ok(["RCSS" in x["text"] and "커퓨(1500~2200Z)" in x["text"] for x in f1] == [True] and not c1, "교체공항 커퓨 표시 이상 %s" % f1)
# 사용자가 고친 검수 기준
ok([C.short(x) for x in ("RWY 16L 폐쇄됩니다.", "ILS가 고장입니다. 원문 확인 필요", "쓸 수 없습니다", "시간이 다릅니다(원문 확인 필요)", "RWY 02 폐쇄", "제한합니다, 고도 FL290", None)] == ["RWY 16L 폐쇄됨", "ILS가 고장임. 원문 확인 필요", "쓸 수 없음", "시간이 다릅니다(원문 확인 필요)".replace("다릅니다", "다름"), "RWY 02 폐쇄", "제한함, 고도 FL290", ""], "짧은 말투로 바꾸기 이상")
TN = lambda t: C.trigger_info("(Z0001/26 NOTAMN\nQ)RKRR/QFATT/IV/BO/A/000/999/3643N12730E005\nA)RKTU B)2612231600 C)2701061600\nE)TRIGGER NOTAM - " + t + ")")
AM = "PERM AIRAC AIP AMDT 12/26 WEF 1600 UTC 23 DEC 2026\n- "
ok(all(TN(x) for x in (AM + "INFORMATION OF AIRPORT REGULATIONS AND WITHDRAWAL OF MISSED\nAPPROACH PROCEDURES.", AM + "INFORMATION OF SPEED RESTRICTIONS AND INITIAL RADIO CALL\nPROCEDURES", AM + "WITHDRAWAL OF ACFT STAND\nNR 711.", AM + "REVISION TO INSTR APCH CHART RWY 02 (CAT A, B, C, D)", "AIRAC AIP SUP 084/26 WEF 24 DEC 2026.\nOBST ERECTED WI THE VCY OF AP.", "AIRAC AIP SUP A02/26 EFFECTIVE DATE 24 DEC 2026.")), "AIP 개정을 알리기만 하는 NOTAM을 빼지 않음")
ok(not any(TN(x) for x in (AM + "ILS OPERATION CATEGORY(CAT II CHG TO CAT I)", "AIRAC AIP SUP 068/26 WEF 24 DEC 2026. ILS CAT I RWY 04R U/S.", AM + "RWY 18/36 CLSD", AM + "CHANGE OF AD OPERATIONAL HOURS", AM + "UPDATES OF LDA", AM + "WITHDRAWAL OF ILS RWY 24", "AIRAC AIP SUP 9/26 PERIOD EXTENDED UNTIL 14 JAN 2027")) and not C.trigger_info("(Z1/26 NOTAMN\nA)RKTU\nE)MISSED APPROACH PROCEDURES WITHDRAWN)"), "운항에 영향이 있는 TRIGGER NOTAM을 뺌")
TX = [NT("Z0002/26", "TRIGGER NOTAM - " + AM + "WITHDRAWAL OF MISSED\nAPPROACH PROCEDURES.")]
ok(ms(TX) == [] and "Z0002/26" not in C.notam_input(MF, TX, [])[0], "AIP 개정 안내가 결과나 누락 확인에 들어감")
# 회사 공지는 비행계획 값과 다를 때만(가짜 공지)
NF = [{"flt": a, "dep": "RKPK", "arr": "ZGGG", "altn": [b], "extra": e, "cd": c} for a, b, e, c in (("1", "VVCR", 4000, "EP"), ("2", "VVPB", 5000, "TC"), ("3", "VVCR", None, ""))]
NM = {"M1": {"id": "n1", "title": "기상 양호할 경우 교체공항 HUI 사용", "body": ""}, "M2": {"id": "n2", "title": "기본 DISC 5000 탑재", "body": "탱커링 없이 계획"}, "M3": {"id": "n3", "title": "결항 지양", "body": "보항편 투입 필요"}}
def NC(no, field, want, quote, M=NM): return [(x["flt"], x["text"]) for x in C.notice_check([{"flt": ["1", "2", "3", "9"], "no": no, "field": field, "want": want, "quote": quote, "text": "공지 내용"}], NF, M)]
ok(NC("M1", "altn", "HUI", "교체공항 HUI 사용") == [], "계획할 때 이미 보는 교체공항 공지가 확인에 나옴")
CAN = {"M1": {"id": "n4", "title": "PUS/CAN 정기편 조기 도착, 기본 DISC 5,000 탑재", "body": ""}}
ok(NC("M1", "extra", "5000", "기본 DISC 5,000", CAN) == [(["1"], "EXTRA 4000, 공지와 다름: PUS/CAN 최소 DISC 5000")] and not C.notice_check([], [dict(NF[0], dep="ZGGG", arr="RKPK"), dict(NF[0], extra=5000)], CAN), "구간 최소 DISC 비교 이상")
ok(NC("M2", "extra", "5,000", "기본 DISC 5000") == [(["1"], "EXTRA 4000, 공지와 다름: 공지 내용")] and NC("M2", "notc", "", "탱커링 없이") == [(["2"], "EXTRA 사유 TC(탱커링), 공지와 다름: 공지 내용")] and [x[0] for x in NC("M1", "noaltn", "CXR", "교체공항 HUI")] == [["1", "3"]], "공지와 다른 값을 놓침")
ok([C.notice_only({"no": n, "text": t}, {"M1": {"no": ""}, "M2": {"no": "A0001/26"}}) for n, t in (("M1", "운영시간 외에도 교체공항 사용 가능, 사전 통보 필요"), ("M1", "결항 지양"), ("M1", "1900-2300Z 비상 항공편만 운항 가능"), ("M1", "RWY 32L ILS 사용 불가"), ("M1", "RWY 09 이륙 제한, 다른 활주로 사용 가능"), ("M2", "사용 가능"), ("A0002/26", "사용 가능"))] == [True, True, False, False, False, False, False], "안내성 공지가 NOTAM 칸에 나옴")
ok(NC("M3", None, "", "보항편 투입 필요") == [] and NC("M2", "extra", "5000", "없는 구절입니다") == [] and NC("M9", "extra", "5000", "기본 DISC 5000") == [] and NC("M2", "extra", "3000", "기본 DISC 5000") == [], "안내성 공지가 확인에 나옴")
RP = lambda t: C.rep_only("(A0001/26 NOTAMN\nQ) RCAA/QAPTT/IV/BO/E/000/999/2502N12039E299\nA) RCAA B) 2612240000 C) 2701062359\nE) " + t + ")")
ok([RP(x) for x in ("TRIGGER NOTAM-PERM AIRAC AIP AMDT 06/26,\nWEF 24 DEC 2026, 0000UTC.\nCRP AAAAA ON ROUTE Y901 IS CHANGED TO\nAN ON-REQUEST REPORTING POINT.", "AAAAA CHANGED TO COMPULSORY REPORTING POINT")] == [True, True], "보고 방식만 바뀐 NOTAM을 빼지 않음")
ok(not any(RP(x) for x in ("CRP AAAAA CHANGED TO ON-REQUEST REPORTING POINT. Y901 CLSD BTN AAAAA AND BBBBB", "CRP AAAAA CHANGED TO BBBBB 352000N1351000E", "TEMPORARY CHANGE OF REPORTING POINT", "CRP AAAAA IS CHANGED, FL390 NOT AVBL", "RTE Y901 CHANGED")), "다른 내용이 있는 NOTAM을 뺌")
CR = lambda t: C.cdr_only("(Z0001/26 NOTAMN\nQ)RKRR/QARCS/I/NBO/E/000/999/3535N12700E999\nA)RKRR B)2612242100 C)2612252100\nE)" + t + ")")
ok([CR(x) for x in ("CONDITIONAL ROUTE(CDR2) AVBL AS FLW, NEW\n1 AAAAA-BBBBB 12242100 12252100 FL150 FL600", "CDR ARE ESTABLISHED AS FLW, 1) Y901 2612251500/2612252100 MEA", "CDR Y901 (RNAV 2) AVBL FOR FLIGHT PLANNING", "Y901 CLSD BTN AAAAA AND BBBBB. CDR Y902 AVBL", "FL390 NOT AVBL AT AAAAA")] == [True, True, True, False, False], "조건부 항로 NOTAM 구분 이상")
DT = lambda d, h, m=0: dt.datetime(2026, 12, d, h, m, tzinfo=dt.timezone.utc).timestamp()
def CN(no, d0, h0, d1, h1, *rows): return {"loc": "RKRR", "no": no, "from": iso(DT(d0, h0)), "to": iso(DT(d1, h1)), "full": "(%s NOTAMN\nQ)RKRR/QARCS/I/NBO/E/000/999/3535N12700E999\nA)RKRR B)2612%02d%02d00 C)2612%02d%02d00\nE)CONDITIONAL ROUTE(CDR2) AVBL AS FLW, NEW\nNR ROUTE        TIME FM    TIME TO     LOWER LVL      UPPER LVL\n%s ))" % (no, d0, h0, d1, h1, "\n".join(rows))}
C1 = CN("Z0101/26", 28, 13, 28, 21, "1 AAAAA-CCCCC   12281300   12281500    6,000FT AMSL   FL600\n12281600   12282100", "2 BBBBB-CCCCC   12281300   12282100    11,000FT AMSL  FL600")
ok([(k, [(x[0], x[2], x[3]) for x in v]) for k, v in C.cdr_rows(C1["full"]).items()] == [(("AAAAA", "CCCCC"), [(DT(28, 13), 60, 600), (DT(28, 16), 60, 600)]), (("BBBBB", "CCCCC"), [(DT(28, 13), 110, 600)])], "CDR 표 읽기 이상")
CP = lambda t0, rt="AAAAA Y901 BBBBB CCCCC": [(dict(RF("1", "J01RKPK", t0)), {"rt": rt})]; CK = lambda t0, L, rt="AAAAA Y901 BBBBB CCCCC", now=0: C.cdr_check(CP(t0, rt), L, NAV, now)
C2 = CN("Z0102/26", 28, 21, 29, 21, "2 BBBBB-CCCCC   12282100   12292100    11,000FT AMSL  FL600"); C3 = CN("Z0103/26", 28, 13, 28, 21, "2 BBBBB-CCCCC   12281300   12282100    FL150          FL280")
ok(CK(DT(28, 15), [C1]) == ([], []) and CK(DT(28, 20), [C1, C2]) == ([], []) and CK(DT(28, 9), [C1], "AAAAA Y901 BBBBB Y902 CCCCC") == ([], []) and CK(DT(28, 9), [C1], now=DT(28, 12)) == ([], []), "쓸 수 있거나 CDR이 아닌 편을 알림")
o, m = CK(DT(28, 9), [C1]); ok(not m and [(x["no"], x["level"]) for x in o] == [("Z0101/26", "check")] and "사용 시간 밖" in o[0]["text"] and "28일 1300Z~28일 2100Z" in o[0]["text"], "CDR 사용 시간 밖을 놓침 %s %s" % (o, m))
o, m = CK(DT(28, 15), [C3]); ok(not m and "고도 제한" in o[0]["text"] and "FL150~FL280" in o[0]["text"], "CDR 고도 제한을 놓침 %s" % o)
o, m = CK(DT(28, 22), [C1]); ok(not o and "28일 2100Z까지만" in m[0] and C.cdr_check(CP(DT(28, 9)), [C1], None, 0)[1][0].startswith("CDR BBBBB-CCCCC 통과 시각을"), "CDR 확인하지 못함 이상 %s %s" % (o, m))
# 메일 공지·코멘트와 비교(가짜 공지)
ask2 = C.ask
ok(W.Mod().comments() == {"auto:RPSP:B1/26": ["확인"]}, "코멘트 읽기 이상"); CMT = None; ok(W.Mod().comments() is None, "코멘트 조회 실패가 검수를 멈춤"); CMT = []
HB = "(B0101/26 NOTAMN\nE)AD OPR HR 2200-1900)"; NM1 = {"id": "m1", "title": "TAG 교체공항 사용", "apts": ["TAG"], "body": "운영시간 외에도 교체공항으로 사용 가능, 회항 시 통보", "from": "2026-12-01", "to": "2026-12-31"}
def NT(verdict="ok", quote="교체공항으로 사용 가능", raw=HB, text="운영시간 밖", t=DT(28, 15), M=NM1, com=None, no="B0101/26", note="K1", flt=(), extra=()):
    r = {"first": [{"flt": ["1", "2"], "apt": "RPSP", "no": no, "raw": raw, "text": text}, {"flt": ["1"], "text": "RTE 빈칸"}], "wx": [], "notam": [], "check": [{"flt": ["1", "2"], "eid": "m1", "text": "TAG 공지"}]}
    C.ask = lambda w, p, x, e=None: (SENT.append(p), ({"match": [{"item": "first:0", "note": note, "flt": list(flt), "verdict": verdict, "quote": quote}, *extra]}, 0.1))[1]; del SENT[:]
    q = C.notes("", [RF("1", "J01RKPK", t), RF("2", "J01RKPK", t)], r, {"M1": M} if M else {}, com); return r, q[0]
r, q = NT(); ok([x["text"] for x in r["first"]] == ["RTE 빈칸"] and not r["check"] and len(q) == 1 and "1·2편 RPSP B0101/26 운영시간 밖 (메일 공지: TAG 교체공항 사용)" in q[0] and "RTE 빈칸" not in SENT[0], "해결된 항목을 빼지 않음 %s %s" % (r, q))
r, q = NT(flt=["2"]); ok(r["first"][0]["flt"] == ["1"] and r["check"][0]["flt"] == ["1"] and q[0].count("2편") == 1, "일부 편만 빼지 않음 %s" % r)
r, q = NT("see"); ok(r["first"][0]["flt"] == ["1", "2"] and r["first"][0]["text"] == "운영시간 밖 (관련 메일 공지: TAG 교체공항 사용)" and r["check"] and not q, "애매한 항목 처리 이상 %s" % r)
r, q = NT(note="K1", quote="사용 가능 확인", com={"auto:RPSP:B0101/26": ["교체공항 사용 가능 확인"]}, extra=[{"item": "first:0", "note": "K2", "flt": [], "verdict": "ok", "quote": "교체공항으로 사용 가능"}]); ok(len(r["first"]) == 1 and not r["check"] and q[0].count("편 RPSP") == 1 and "(코멘트: 교체공항 사용 가능 확인)" in q[0], "코멘트와 공지가 모두 맞을 때 이상 %s %s" % (r, q))
for w, k in (("근거 구절 없음", dict(quote="언제나 사용 가능")), ("공지 기간 뒤", dict(t=DT(31, 15) + 86400)), ("공지 기간 전", dict(M=dict(NM1, **{"from": "2026-12-30"}))), ("없는 기록", dict(note="K9"))):
    r, q = NT(**k); ok(r["first"][0]["flt"] == ["1", "2"] and r["first"][0]["text"] == "운영시간 밖" and r["check"] and not q, "빼면 안 되는데 뺌: %s %s" % (w, r))
for w, k in (("활주로 폐쇄", dict(raw="(B0101/26 E)RWY 05/23 CLSD)", text="활주로 사용 불가")), ("공항 폐쇄", dict(raw="", text="공항 폐쇄"))):
    r, q = NT(**k); ok(r["first"][0]["flt"] == ["1", "2"] and "관련 메일 공지" in r["first"][0]["text"] and not q, "폐쇄를 뺌: %s %s" % (w, r))
r, q = NT(M=dict(NM1, apts=["CEB"])); ok(not SENT and r["first"][0]["text"] == "운영시간 밖", "다른 공항 공지와 비교함")
r, q = NT(M=None, quote="회사 확인 완료", raw="(B0101/26 NOTAMR B0100/26\nE)AD OPR HR)", com={"link:auto:RPSP:B0100/26": ["B0099/26"], "auto:RPSP:B0099/26": ["회사 확인 완료, 사용 가능 010-1234-5678"], "auto:RPSP:B0555/26": ["다른 것"]}); ok(len(r["first"]) == 1 and "(코멘트: 회사 확인 완료, 사용 가능 (생략))" in q[0] and "다른 것" not in SENT[0], "코멘트 비교 이상 %s %s" % (r, q))
C.ask = ask2
U = C.chk_rule; J = lambda **k: json.dumps(k, ensure_ascii=False)
u = U.read(J(num={"VIS_M": 1500, "CEIL_FT": -5, "WIND_KT": "20", "LBS": True, "ZZZ": 1}, off=["epld", "없는것"], curfew="VTCC 1900-2300 교체가능\nRJAA 2200-0300", add=[{"k": "check", "t": "  가\n나 "}, {"k": "x", "t": "다"}, {"k": "wx", "t": ""}, 5]), 0)
ok(u["num"]["VIS_M"] == 1500 and u["num"]["CEIL_FT"] == 500 and u["num"]["CEIL_OK"] == 1000 and u["num"]["WIND_KT"] == 25 and u["num"]["LBS"] == 191 and len(u["note"]) == 3 and u["off"] == {"epld"} and u["curfew"] == {"VTCC": (1900, 2300), "RJAA": (2200, 300)} and u["curfew_alt"] == {"VTCC"} and u["add"] == [("check", "가 나")], "검수 기준 읽기 이상 %s" % u)
ok(all(U.read(x)["num"] == U.default()["num"] and U.read(x)["note"] for x in ("", "{", "[1]", "3", J(curfew="RKPK 25"))) and U.read(None)["note"] == [] and U.read(None)["at"] == "기본값" and "09:00 KST" in U.read("{}", 0)["at"], "이상한 기준을 기본값으로 하지 않음")
v = U.curfew("WBKK 1845-2115 화수 폐쇄\nRJAA 1500-2100 일 교체 가능"); ok(v == ({"WBKK": (1845, 2115), "RJAA": (1500, 2100)}, {"RJAA"}, {"WBKK": {1, 2}, "RJAA": {6}}, {"WBKK"}), "요일·폐쇄 읽기 이상 %s" % (v,))
C.use(u); ok([C.in_curfew("RJAA", day(h).timestamp(), day(h).timestamp()) for h in (22.5, 26, 27.6, 21.6)] == ["걸림", "걸림", "", "가까움"] and not C.faults({"visib": 1.2}) and not ep(200, 1000) and C.chk_area.MARGIN == 1800, "고친 기준이 쓰이지 않음")
C.use(U.read(J(num={"EPLD_LOW": 0, "EPLD_GAP": 9000, "MARGIN_MIN": 10}))); ok("작음" in ep(200, 38190) and not ep(200, 45000) and C.chk_area.MARGIN == 600, "EPLD 기준을 따로 쓰지 않음"); C.use(U.default()); ok(C.VIS_M == 3200 and "RKPK" in C.CURFEW and not C.OFF and C.chk_area.MARGIN == 1800, "기본값으로 돌아가지 않음")
VOK = lambda p: {"items": [{"item": i, "verdict": "ok"} for i in re.findall(r"(?m)^((?:first|wx|notam|check|maybe):\d+) ", p)]}
GN = C.get; C.get = lambda k, ids, date, extra="": []; ask2 = C.ask; SEEN = []
MINE = {"add": [{"rule": 1, "to": "", "flt": ["101", "999"], "text": "EXTRA 1500"}, {"rule": 1, "to": "first", "flt": ["102"], "apt": "RKPK", "no": "A1572/26", "quote": "ILS RWY 36R U/S", "text": "나"}, {"rule": 9, "flt": ["101"], "text": "없는 기준"}],
        "hide": [{"rule": 2, "item": "first:0", "flt": ["102"]}, {"rule": 2, "item": "check:99"}, {"rule": 2, "item": "check:0"}, {"rule": 2, "item": "first:1", "flt": ["777"]}], "cannot": [{"rule": 2, "why": "자료 없음"}]}
def asks(w, p, t, e=None):
    if p.startswith(C.VERIFY_PROMPT): return VOK(p), 0.1
    SEEN.append((p, t)); return (READ if "capture" in p[:60] else MINE if p.startswith(C.MINE_PROMPT) else {"notam": [], "check": [], "maybe": []}), 0.1
C.ask = asks; go = lambda rule: C.run("", ["capture1.png"], NOTAMS, [], dt.datetime.now(dt.timezone.utc), rule=rule)
r0, c0 = go(None); r1, c1 = go(U.read(J(add=[{"k": "check", "t": "EXTRA 2500 미만이면"}, {"k": "first", "t": "102편 RTE는 빼"}]), 0))
ok(len(SEEN) == 5 and c0 < c1 and r0["rule"] == "기본값" and "저장한 기준" in r1["rule"] and SEEN[-1][1] == "" and "1. [확인] EXTRA 2500 미만이면" in SEEN[-1][0] and "EXTRA 1500" in SEEN[-1][0] and "ILS RWY 36R" in SEEN[-1][0], "추가한 기준을 보내는 방식 이상 %d" % len(SEEN))
ok(r1["check"][0]["text"] == "내 기준 1번: EXTRA 1500" and r1["check"][0]["flt"] == ["101"] and r1["first"][0]["no"] == "A1572/26" and r1["first"][0]["raw"] and "직접 확인" not in r1["first"][0]["text"] and len(r1["check"]) == len(r0["check"]), "추가한 기준 결과 이상 %s" % r1)
ok(len(r1["first"]) == len(r0["first"]) and "내 기준 2번으로 뺀 주의: 102" in r1["miss"] and "내 기준 2번으로 뺀 확인" in r1["skip"] and "내 기준 2번 확인 못 함(자료 없음)" in r1["miss"], "뺀 것을 알리지 않음 %s / %s" % (r1["miss"], r1["skip"]))
def asks(w, p, t, e=None):
    if p.startswith(C.MINE_PROMPT): raise C.Fail("혼잡")
    return (VOK(p) if p.startswith(C.VERIFY_PROMPT) else READ if "capture" in p[:60] else {"notam": []}), 0.1
C.ask = asks; r2 = go(U.read(J(add=[{"k": "check", "t": "가"}]), 0))[0]; ok("1개를 적용하지 못함(혼잡)" in r2["miss"] and r2["check"] == r0["check"], "추가한 기준 실패가 검수를 바꿈")
r3 = go(U.read(J(off=list(U.SWITCH))))[0]; ok(not any(re.search("EPLD|교체공항 다름|미만|이내", x["text"]) for x in r3["check"]) and r3["first"], "끈 기준이 나옴 %s" % r3["check"]); C.get, C.ask = GN, ask2; C.use(U.default())
# 올리기 전 재확인
ask3 = C.ask; T1 = day(6).timestamp(); GOOD = {("1", "PGSN"): "낮", ("2", "PGSN"): ""}
VF = [{"flt": "1", "dep": "RKSI", "arr": "PGSN", "dn": "ICN", "an": "SPN", "t0": T1 - 9000, "t1": T1, "altn": ["PGUM"], "rte": "J01RKSI", "extra": 3000, "cd": "EP"}]; VF.append(dict(VF[0], flt="2"))
RAWN = "(A0040/26 NOTAMN\nE)LNAV MDA 580/HAT 366 ALL CATS)"; on, off = (f0, f9, None), (f0, day(-100).strftime("%Y-%m-%dT%H:%M"), None)
LG = {}
def vf(ans, items=None, fails=0, **kw):
    n = [0]; R = {"first": [], "wx": [], "check": [], "notam": items or [dict({"flt": ["1", "2"], "apt": "PGSN", "no": "A0040/26", "text": "RWY 7 최저치 변경", "raw": RAWN, "src": "자동 수집", "_when": on}, **kw)]}
    def a(w, p, t, e=None):
        n[0] += 1; SEEN.append((p, t))
        if n[0] <= fails: raise C.Fail("혼잡")
        return {"items": ans}, 0.1
    C.ask = a; m, k, c = C.verify("", ["capture1.png"], VF, R, {"PGSN": "TAF PGSN P6SM"}, GOOD, {}, None, (), LG); return R["notam"], " ".join(m), " ".join(k), n[0]
V = lambda **k: [dict({"item": "notam:0", "verdict": "drop", "why": "wrong", "quote": "MDA 580/HAT 366", "note": "이유"}, **k)]
r = vf(V()); ok(r[0] == [] and "재확인에서 뺌 1·2편 PGSN A0040/26" in r[2] and r[3] == 1 and SEEN[-1][1] == "", "재확인에서 빼지 못함 %s" % (r,)); ok(LG["drop"][0]["note"] == "이유" and LG["drop"][0]["flt"] == ["1", "2"] and LG["items"] == 1 and not LG["fix"], "뺀 기록 이상 %s" % LG)
r = vf(V(why="wx")); ok(r[0][0]["flt"] == ["2"], "기상이 나쁜 편까지 뺌")
r = vf(V(flt=["1"])); ok(r[0][0]["flt"] == ["2"], "일부 편만 빼지 못함")
for w, k in (("근거 없음", dict(quote="없는 구절")), ("이유 없음", dict(why="")), ("애매함", dict(verdict="unsure")), ("맞음", dict(verdict="ok"))): r = vf(V(**k)); ok(r[0][0]["flt"] == ["1", "2"] and not r[2] and "재확인" not in r[0][0]["text"], "빼면 안 되는데 뺌: " + w)
CL1 = dict(text="RWY 7/25 폐쇄", raw="(A1/26 E)RWY 07/25 CLSD)")
for y in ("time", "wx", "wrong", "none"): r = vf(V(why=y, quote="RWY 07/25 CLSD"), **CL1); ok(r[0][0]["flt"] == ["1", "2"], "시간에 걸리는 폐쇄를 뺌: " + y)
r = vf(V(why="none", quote="ILS RWY 07 U/S"), text="ILS 불가", raw="(A1/26 E)ILS RWY 07 U/S)"); ok(len(r[0]) == 1, "접근시설 불가를 영향 없다고 뺌"); r = vf(V(why="none", quote="PALS FOR RWY 07"), text="진입등 고장", raw="(A1/26 E)PALS FOR RWY 07 PARTLY U/S)"); ok(len(r[0]) == 1, "진입등 고장을 영향 없다고 뺌")
r = vf(V(why="time", quote="RWY 07/25 CLSD"), _when=off, **CL1); ok(r[0] == [], "시간이 지난 폐쇄가 남음")
r = vf(V(verdict="fix", text="RWY 7 LNAV MDA 580ft로 변경됨")); ok(r[0][0]["text"].startswith("RWY 7 LNAV MDA 580ft"), "문구를 고치지 못함"); r = vf(V(verdict="fix", text="틀린 문구", quote="없는 구절")); ok(r[0][0]["text"] == "RWY 7 최저치 변경", "근거 없이 문구를 고침")
r = vf(V(why="wx", quote="THRESHOLD RWY 21 ON ALTN"), text="시단등 ALTN", raw="(A0980/26 E)THRESHOLD RWY 21 ON ALTN)"); ok(r[0][0]["flt"] == ["1", "2"] if GOOD[("1", "PGSN")] == "밤" else r[0][0]["flt"] == ["2"], "시단등 처리 이상")
GOOD[("1", "PGSN")] = "밤"; r = vf(V(why="wx", quote="THRESHOLD RWY 21 ON ALTN"), text="시단등 ALTN", raw="(A0980/26 E)THRESHOLD RWY 21 ON ALTN)"); ok(r[0][0]["flt"] == ["1", "2"] and len(LG["kept"]) == 1 and not LG["unsure"], "밤의 시단등을 뺌 %s" % LG); GOOD[("1", "PGSN")] = "낮"
ok(not C.EDGE.search("E)STOP-BAR-LGT FOR B1 THRU B9 U/S") and not C.LIGHT_YES.search("Q)RJJJ/QLTAS/IV E)TAXIING-GUIDANCE-SIGN FOR TWY E9 U/S"), "무관한 등화를 시단등으로 봄")
r = vf(V(verdict="fix", text="PGSN A0040/26 RWY 7 LNAV MDA 580ft")); ok(r[0][0]["text"] == "RWY 7 LNAV MDA 580ft", "고친 문구에 번호가 되풀이됨 " + r[0][0]["text"])
def near(x, N, W):
    C.ask = lambda w, p, t, e=None: (SEEN.append((p, t)), ({"items": []}, 0))[1]; C.verify("", [], VF, {"first": [], "wx": [], "notam": [x], "check": []}, {}, {}, {}, None, (), None, N, W); return SEEN[-1][0]
p1 = near({"flt": ["1"], "apt": "PGSN", "no": "A0378/26", "text": "RWY 06/24 폐쇄, 07/25 사용 가능(A0379/26)", "raw": "(A0378/26 E)RWY 06/24 CLSD)"}, {("PGSN", "A0379/26"): "RWY 07/25 OPEN FOR LDG"}, {}); ok("함께 볼 NOTAM: RWY 07/25 OPEN" in p1, "함께 볼 NOTAM을 보내지 않음")
p1 = near({"flt": ["1"], "apt": "RJJJ", "no": "Z1/26", "text": "항로: AAAAA FL390 불가", "raw": "(Z1/26 E)AAAAA FL390 NOT AVBL)", "src": "자동 수집"}, {}, {"1": {"AAAAA": T1, "BBBBB": T1}}); ok("지점 통과 예상: 1편 AAAAA" in p1 and "BBBBB" not in p1, "통과 예상 시각을 보내지 않음")
RW = {"flt": ["1"], "apt": "PGSN", "no": "A0378/26", "text": "RWY 06/24 폐쇄, 07/25 사용 가능", "raw": "(A0378/26 E)RWY 06/24 CLSD)"}; RN = {("PGSN", "A0379/26"): "(A0379/26 E)RWY 07/25 OPEN FOR LDG)", ("PGSN", "A0380/26"): "(A0380/26 E)RWY 06/24 PAPI U/S)", ("RJFF", "A1/26"): "(A1/26 E)RWY 07/25 OPEN)"}
p1 = near(dict(RW), RN, {}); ok(p1.count("함께 볼 NOTAM") == 1 and "RWY 07/25 OPEN FOR LDG" in p1, "번호 없이 말한 활주로의 NOTAM을 보내지 않음"); ok("함께 볼 NOTAM" not in near(dict(RW, text="RWY 06/24 폐쇄"), RN, {}), "상관없는 활주로 NOTAM을 보냄")
AW = {"flt": ["1"], "apt": "ZYSH", "no": "A9/26", "text": "항로: AAA VOR/DME 중단, Q12·FL390 경유 확인", "raw": "(A9/26 E)AAA VOR/DME U/S. FL390 NOT AVBL)", "src": "자동 수집"}; ok("원문에 없는 표기: Q12\n" in near(AW, {}, {}) and "원문에 없는 표기: " not in near(dict(AW, text="AAA 중단, FL390 불가, FL050~FL240"), {}, {}), "덧붙인 항공로 이름을 알려 주지 않음")
def rv(full, W, wn=on, why="time"):   # 항로 NOTAM: 지점 통과 예상이 적용 시간 밖일 때만 뺌
    C.ask = lambda w, p, t, e=None: ({"items": [{"item": "check:0", "verdict": "drop", "why": why, "quote": "RKRR", "note": "x"}]}, 0); R = {"first": [], "wx": [], "notam": [], "check": [{"flt": ["1", "2"], "apt": "RJJJ", "no": "Z1/26", "text": "항로: 제한", "raw": "(Z1/26 E)RKRR " + full + ")", "src": "자동 수집", "_when": wn}]}
    C.verify("", [], VF, R, {}, {}, {}, None, (), None, {}, W); return [n for x in R["check"] for n in x["flt"]]
w2 = (day(5).strftime("%Y-%m-%dT%H:%M"), day(8).strftime("%Y-%m-%dT%H:%M"), None); hr = lambda h: day(h).timestamp()
ok(rv("AAAAA FL390 NOT AVBL", {"1": {"AAAAA": hr(4)}, "2": {"AAAAA": hr(6)}}, w2) == ["2"], "통과 전 편만 빼지 못함"); ok(rv("AAAAA FL390 NOT AVBL", {"1": {"AAAAA": hr(4.7)}, "2": {"AAAAA": hr(8.3)}}, w2) == ["1", "2"], "30분 안에 지나는 편을 뺌")
ok(rv("FLOW CTL FOR RKSI", {"1": {"AAAAA": hr(1)}}, w2) == ["1", "2"] and rv("AAAAA FL390 NOT AVBL", {"1": {"AAAAA": hr(4)}, "2": {"AAAAA": hr(4)}}, w2, "none") == ["1", "2"], "지점이 없는 흐름 통제를 뺌")
NV = C.chk_area.track; C.chk_area.track = lambda *a: ([("RKSI", (37, 126), 0), ("AAAAA", (30, 135), 0), ("PGSN", (15, 145), 0)], 0); PL = C.plan; C.plan = lambda f, r: {"rt": "AAAAA", "name": "J01"}
pp = C.passing(VF, {1: 1}, {1: 1}); C.chk_area.track, C.plan = NV, PL; ok(list(pp["1"]) == ["AAAAA"] and VF[0]["t0"] < pp["1"]["AAAAA"] < VF[0]["t1"], "통과 예상에 공항이 들어감 %s" % pp)
one = [{"flt": ["1"], "rt": "ICN → SPN", "text": "RTE DCT, 정해진 항로명과 다름"}]; r = vf(V(quote="J01RKSI"), items=one); ok(r[0] and "값이 다르게 보임" in r[0][0]["text"] and SEEN[-1][1] == "Read", "캡처 값 항목 처리 이상 %s" % (r,))
r = vf(V(), fails=1); ok(r[0] == [] and r[3] == 2 and not r[1], "실패한 뒤 다시 묻지 않음")
r = vf([], fails=9); ok(r[0][0]["text"].startswith("[재확인 못 함]") and "하지 못한 항목 1건(혼잡)" in r[1] and r[3] == 2, "재확인 실패를 표시하지 않음 %s" % (r,)); ok(LG["lost"] == 1 and LG["fail"] == ["혼잡", "혼잡"] and LG["calls"] == 2, "실패 기록 이상 %s" % LG)
r = vf([]); ok("하지 못한 항목 1건" in r[1] and r[3] == 2, "답이 빠진 항목을 그냥 올림"); 
def mb(a):
    C.ask = lambda w, p, t, e=None: (a if isinstance(a, dict) else {"items": a}, 0.1); R = {"first": [], "wx": [], "notam": [], "check": []}
    m = C.verify("", [], VF, R, {}, {}, {"M1": {"id": 7, "title": "CNX 커퓨", "body": "1900-2300Z 운항 불가"}}, None, [{"flt": ["1", "2"], "apt": "VTCC", "no": "메일 공지", "eid": "7", "text": "편에 걸리는지 판단하지 못한 공지: CNX 커퓨 : 1900-2300Z 비상·의료 항공편만 운항 가능 (교체공항 사용 불가)"}])[0]; return R["notam"], " ".join(m)
r = mb([{"item": "maybe:0", "verdict": "fix", "flt": ["2"], "text": "커퓨 1900~2300Z 걸림", "quote": "1900-2300Z"}]); ok(r[0][0]["flt"] == ["2"] and r[0][0]["eid"] == "7" and not r[1], "걸리는 공지를 올리지 않음 %s" % (r,))
r = mb([{"item": "maybe:0", "verdict": "drop", "why": "time", "quote": "1900-2300Z"}]); ok(not r[0] and not r[1], "안 걸리는 공지가 남음 %s" % (r,))
for a in ([], [{"item": "maybe:0", "verdict": "unsure"}], [{"item": "maybe:0", "verdict": "drop", "why": "time", "quote": "없는 구절"}]): r = mb(a); ok(not r[0] and r[1].endswith("(교체공항 사용 불가)"), "판단하지 못한 공지가 사라지거나 잘림 %s" % (r,))
HF = {"dep": "VTCC", "arr": "RKPK", "t0": dt.datetime(2026, 12, 26, 17, 10, tzinfo=dt.timezone.utc).timestamp(), "t1": dt.datetime(2026, 12, 26, 22, 0, tzinfo=dt.timezone.utc).timestamp()}
ok([C.in_hours(s, HF, a) for s, a in (("1700-1759Z: 하루 4편", "VTCC"), ("1900-2300Z 비상만", "VTCC"), ("1900~2300Z", "RKPK"), ("1900-2300Z", ""), ("2300-1800Z", "VTCC"), ("1700-1759 KST", "VTCC"), ("", "VTCC"))] == [True, False, True, True, True, False, False], "공지 시간 읽기 이상")
r = VF[0]["t0"]; VF[0]["t0"] = VF[1]["t0"] = None; keep = VF[1]["arr"]; VF[1]["arr"] = "VTCC"; VF[1]["t1"] = HF["t0"]
def mh(a):
    C.ask = lambda w, p, t, e=None: ({"items": a}, 0.1); R = {"first": [], "wx": [], "notam": [], "check": []}; m = C.verify("", [], VF, R, {}, {}, {"M1": {"id": 7, "title": "CNX 제한", "body": "1700-1759Z: 하루 4편. 1900-2300Z: 비상만"}}, None, [{"flt": ["1", "2"], "apt": "VTCC", "no": "메일 공지", "eid": "7", "text": "편에 걸리는지 판단하지 못한 공지: CNX 제한"}])[0]; return R["notam"], m
q = mh([{"item": "maybe:0", "verdict": "drop", "why": "time", "quote": "1900-2300Z"}]); ok([(x["flt"], x["text"]) for x in q[0]] == [(["2"], "CNX 제한")] and not q[1], "편수 제한 시간에 걸리는 편을 뺌 %s" % (q,)); VF[0]["t0"] = VF[1]["t0"] = r; VF[1]["arr"], VF[1]["t1"] = keep, T1
ML = {"M1": {"id": 9, "title": "RKSS ILS 고장", "body": "RWY 32L ILS U/S", "no": "A1492/26", "apts": ["GMP"]}}; r = C.tidy([{"flt": ["1"], "apt": "RKSS", "no": "A1492/26", "text": "ILS 불가", "quote": "RWY 32L ILS U/S"}, {"flt": ["1"], "apt": "RKPK", "no": "A1492/26", "text": "ILS 불가", "quote": "x"}], VF, {}, ML, True); ok(r[0].get("eid") == "9" and r[0]["text"] == "ILS 불가" and "번호가 없음" in r[1]["text"], "메일에만 있는 NOTAM 번호를 잇지 못함 %s" % r)
C.ask = lambda *a: 1 / 0; ok(C.verify("", [], VF, {"first": [], "wx": [], "notam": [], "check": []}, {}, {}, {}) == ([], [], 0), "항목이 없는데 부름"); C.ask = ask3
LN = [dict(loc="PGSN", no=n, **{"from": f0, "to": f9, "full": "(%s E)%s)" % (n, t)}) for n, t in (("A1/26", "RCLL FOR RWY 07/25 U/S"), ("A2/26", "RTZL FOR RWY 07/25 U/S"), ("A3/26", "SEQUENCED-FLG-LGT FOR RWY 07 U/S"), ("A4/26", "RCLL FOR RWY 07/25 U/S"))]
m = C.missed(VF, LN, [], [], {}); ok([x["no"] for x in m] == ["A1/26", "A2/26"] and "등화" in m[0]["text"], "등화 고장 누락 점검 이상 %s" % [x["no"] for x in m]); ok(not C.missed(VF, LN, [], [], {("1", "PGSN"): "밤", ("2", "PGSN"): "낮"}), "기상이 좋은데 등화 누락을 알림")
GN = C.get; C.get = lambda k, ids, date, extra="": []; m = " ".join(C.weather([dict(VF[0], arr="RPVM", altn=["RPSP"])], "")[2]); ok("RPVM TAF·METAR 없음" in m and "RPSP" not in m, "기상 자료가 원래 없는 공항을 알림 " + m); C.get = GN
REFRESH[0] = "r80"; W.save({"refresh": "r80", "access": "x", "exp": 0}); md = W.Mod(); ok(md.rule()["at"] == "기본값" and not md.rule()["note"], "저장한 기준이 없을 때 이상")
for t, v in ((-50, 2222), (-10, 1111), (-90, 3333)): add("notice", {"owner": "__xrule__", "img": "-", "body": J(num={"VIS_M": v})}, now + t)
ok(md.rule()["num"]["VIS_M"] == 1111, "가장 최근 기준을 쓰지 않음"); g0 = md.get; md.get = lambda q: 1 / 0 if False else (_ for _ in ()).throw(OSError()); ok("불러오지 못해" in md.rule()["note"][0], "기준 조회 실패 처리 이상")
KN = C.KNOWN; C.KNOWN = {("3", "RKRR"): re.sub(r"\s+", " ", next(e["full"] for e in FC if e["no"] == "Z0005/26").split("E)", 1)[1]).strip().removesuffix(")").strip()}; ok([x["no"] for x in C.route_check("", FR, RT, (FC, []))[1]] == ["Z0006/26"], "알리지 않기로 한 편과 NOTAM이 나옴"); C.KNOWN = KN
SOT = "(%s NOTAMR Z0764/26\nQ)RKRR/QNTAS/IV/BO/E/000/999/\nA)RKRR B)2612280437 C)2702271600\nE)" + KN[("*", "RKRR")].replace(" 1. ", "\n1. ") + ")"
CHI = "(A9/27 NOTAMR A6304/26 E) CHANGHAI VOR/DME 'CHI' 116.8MHZ/CH115X U/S DUE TO MAINT.%s\n)"; ok([C.known(*a) for a in (("691", "ZYSH", CHI % ""), ("1", "ZYSH", CHI % ""), ("691", "RKRR", CHI % ""), ("691", "ZYSH", CHI % " RTE Y901 CLSD."), ("691", "ZYSH", CHI.replace("CHANGHAI", "EEEEE") % ""))] == [True, True, False, False, False], "알리지 않기로 한 CHI 판별 이상")
ok([C.known(*a) for a in (("684", "RKRR", SOT % "Z0967/26"), (684, "RKRR", SOT % "Z1/27"), ("692", "RKRR", SOT), ("684", "RJJJ", SOT), ("684", "RKRR", SOT.replace("3705N", "3706N")), ("684", "RKRR", SOT[:-1] + "\nRMK: X)"), ("684", "RKRR", SOT[:-1] + "\nF)SFC G)UNL)"), ("684", "RKRR", ""), ("684", "RKRR", None))] == [True] * 3 + [False] * 6, "번호만 바뀐 SOT NOTAM 판단 이상")
def boom(*a): raise C.Fail("혼잡")
C.ask = boom; ok("못 함(혼잡)" in " ".join(C.route_check("", FR, RT, (FN, []))[2]), "항로 대조 실패가 검수를 멈춤"); C.ask = ask0
add("notice", {"owner": "__fpl__", "no": "RKPK-RJBB", "body": json.dumps({"out": "J01 AAAAA", "in": " "}), "img": ""}); ok(W.Mod().routes() == {("RKPK", "RJBB"): [{"name": "J01", "rt": "AAAAA", "note": ""}]}, "기본 항로 읽기 이상"); HT = W.http; W.http = lambda *a, **k: [{"updated_at": "t", "routes": [{"dep": "RKSI", "arr": "RJBB", "altns": ["RJOT"], "altnsIn": ["RKSS"]}, {"dep": "RKPK", "arr": "RJBB"}]}]; ok(W.Mod().settings() == ("t", {"RKSI", "RJBB", "RJOT", "RKSS", "RKPK"}), "올 때 교체공항을 모으지 않음"); W.http = HT; add("notice", {"owner": "__fpl__", "no": "ALT-RJBB", "body": json.dumps({"alt": {"RKPK": "A01 BBBBB\n# 9NM · FL100", "RJGG": " "}}), "img": ""}); ok(W.Mod().alts() == {("RJBB", "RKPK"): {"rt": "BBBBB", "lo": 100, "hi": 100}} and list(W.Mod().routes()) == [("RKPK", "RJBB")], "교체공항 항로 저장값 읽기 이상 %s" % W.Mod().alts()); ok(isinstance(W.firs(), tuple), "공역 NOTAM 읽기 이상")
J = "(J1/26 NOTAMN\nA)RJTT B)2612231500 C)2701201500\nE)"
ok(all(map(C.light_only, [J + "SEQUENCED-FLG-LGT FOR RWY 16L U/S\nRMK: (1)REF AIP SUP 1/26)", J + "RWY-THR-ID-LGT FOR RWY 16L U/S\nTWY-CL-LGT FOR TWY E2 U/S)", J + "ALL STOP-BAR-LGT U/S)".replace("ALL ", ""), J + "TWY-CL-LGT FOR TWY A(BTN E8 AND E9) U/S DUE TO CONST)"])), "무관한 등화를 못 거름")
ok(C.par_only(J + "PAR RWY 36L, 36R U/S DUE TO MAINT)") and C.par_only(J + "MISSED APCH TO RWY 06/24 FOR RADAR PROC NOT AVBL FOR CIV\nACFT. REF TO AIP RKTU AD 2.22)") and not any(map(C.par_only, [J + "ILS RWY 36R U/S)", J + "PAR RWY 36L U/S\nILS RWY 36L U/S)", J + "PARTLY CLSD RWY 36L)", J + "PARKING STAND 1 CLSD)", J + "PRIMARY RADAR U/S)", "", None])), "PAR NOTAM 거르기 이상")
ok(not any(map(C.light_only, [J + "RCLL FOR RWY 16L U/S)", J + "PALS FOR RWY 16L PARTLY U/S)", J + "SEQUENCED-FLG-LGT FOR RWY 34L U/S\nREDL FOR RWY 16L/34R PARTLY U/S)", J + "TWY-CL-LGT FOR TWY A U/S DUE TO RWY 16L CLSD\nRWY 16L CLSD)", "", None])), "봐야 할 NOTAM을 거름")
LN = {("RJTT", "J0001/26"): "E)RCLL U/S", ("RJTT", "J0002/26"): "E)RWY 24 WINDCONE LGT U/S"}; LM = {"M1": {"id": "x", "title": "유도로 등화", "body": "TWY LGT U/S"}, "M2": {"id": "y", "title": "활주로 중심선등 불가", "body": ""}}; cut = []
lt = lambda no, v: len(C.tidy([{"flt": ["101"], "apt": "RJTT", "no": no, "text": "등", "light": v}], [{"flt": "101", "dn": "PUS", "an": "HND"}], LN, LM, False, cut))
ok([lt("J0001/26", "no"), lt("J0002/26", "no"), lt("J0002/26", "unsure"), lt("J0002/26", "yes"), lt("M1", "no"), lt("M2", "no"), lt("J0003/26", "no")] == [1, 0, 1, 1, 0, 1, 1] and len(cut) == 2, "등화 거르기 이상 %s" % cut)
def rte(dep, arr, r, t=C.RTE_NEW, routes=None): return C.rte_ok({"dep": C.icao(dep), "arr": C.icao(arr), "dn": dep, "an": arr, "t0": t}, r, routes)
ok(all([rte("PUS", "FUK", "J01RKPK"), rte("NRT", "ICN", "J01RJAA"), rte("CXR", "PUS", "J01RVVCR"), rte("PUS", "CEB", "J11V"), rte("CEB", "PUS", "J11RRPVM"), rte("ICN", "FUK", "ICNFUK1", C.RTE_NEW - 1), rte("ICN", "FUK", "J01RKSI", None)]), "정상 RTE를 표시함")
ok(not any([rte("ICN", "FUK", "ICNFUK1"), rte("ICN", "FUK", "ICNFUK1", None), rte("PUS", "FUK", "DCT ABC", C.RTE_NEW - 1), rte("PUS", "KIX", "J03RKPK", routes=RT), rte("KIX", "PUS", "J01RJBB", routes=RT)]), "틀린 RTE를 놓침")
ok(all([rte("PUS", "KIX", "J02RKPK", routes=RT), rte("KIX", "PUS", "J01RRJBB", routes=RT), rte("PUS", "FUK", "J02RKPK", routes=RT)]), "저장된 항로명을 틀렸다고 함")
RB = {("RJBB", "RKPK"): C.fpl_parse("J01R EEEEE\nJ02 FFFFF"), ("RKPK", "RJBB"): C.fpl_parse("J01 EEEEE\nJ02 FFFFF")}
RQ = lambda r, a="KIX", b="PUS": [[x["text"] for x in L if "RTE" in x["text"]] for L in C.rules([dict(RF("1", r, C.RTE_NEW + 86400, a, b), altn=["RKSS"], altn_null=False, extra=None, cd="", pax=None, epld=None)], RB)]
ok(RQ("J01RRJBB") == [[], []] and RQ("J02RKPK", "PUS", "KIX") == [[], []] and RQ("J02RJBB") == [[], ["RTE J02RJBB, 이 구간 기본 항로(J01R)가 아님"]] and RQ("J01RJBB") == [["RTE J01RJBB, 이 구간 기본 항로는 J01R. 정해진 항로명(J01R, J02)과 다름"], []] and RQ("J09RKPK", "PUS", "KIX")[0] == ["RTE J09RKPK, 정해진 항로명(J01, J02)과 다름"], "기본 항로 대조 이상 %s" % [RQ("J02RJBB"), RQ("J01RJBB")])
NM = lambda r, a="PUS", L=(): C.rte_name(RF("1", r, a=a), L)
ok([NM(x) for x in ("J11VRKPK", "J11VRKP", "J11VRK", "J11V", "J01RKPK", "J01RKP", "J01", "J01R")] == ["J11V"] * 4 + ["J01"] * 3 + ["J01R"] and NM("J11VRJB", L=("J11V", "J02")) == "J11V" and [NM(x, "KIX") for x in ("J01RJBB", "J01RRJB", "J01RRJBB")] == ["J01", "J01R", "J01R"] and [NM("J01RJFF", L=x) for x in ((), ("J01", "J02"), ("J01R", "J02"))] == ["J01", "J01", "J01R"] and [NM(x) for x in ("ICNFUK1", "DCT ABC", "", "J1RKPK")] == [""] * 4 and RQ("J01RRJB") == [[], []] and RQ("J01RJB")[0], "RTE 앞 항로명 읽기 이상")
NOW = C.time.time(); CZ = lambda h: dt.datetime.fromtimestamp(NOW + h * 3600, dt.timezone.utc); CB, CE = CZ(8), CZ(20)
CX = {"loc": "RKRR", "no": "Z0104/26", "from": CB.strftime("%Y-%m-%dT%H:%M"), "to": CE.strftime("%Y-%m-%dT%H:%M"), "full": "(Z0104/26 NOTAMN\nA)RKRR B)%s C)%s\nE)CONDITIONAL ROUTE(CDR2) AVBL AS FLW\n2 BBBBB-CCCCC %s %s 11,000FT AMSL FL600)" % (CB.strftime("%y%m%d%H%M"), CE.strftime("%y%m%d%H%M"), CB.strftime("%m%d%H%M"), CE.strftime("%m%d%H%M"))}
G.load = lambda *a: NAV; a, b, m, c = C.route_check("", [RF("1", "J01RKPK", NOW + 7200)], {("RKPK", "RJBB"): C.fpl_parse("J01 AAAAA Y901 BBBBB CCCCC")}, ([CX], [])); G.load = lambda *a: None
ok("대조 못 함" not in " ".join(m) and [x["no"] for x in b] == ["Z0104/26"] and "CDR BBBBB-CCCCC 사용 시간 밖" in b[0]["text"], "검수 흐름에서 CDR 대조가 돌지 않음 %s %s" % (b, m))
# AIP SUP·AMDT 번호만 적힌 NOTAM(2026-12-29)
SX = lambda e, q="MRXX", no="A5108/26": {"loc": "RJBB", "no": no, "full": "(%s NOTAMN\nQ)XXXX/Q%s/IV/BO/A/000/999/\nA)RJBB\nE) %s)" % (no, q, e)}
S1 = SX("REF AIP SUP 68/26 WEF 03 DEC 2026, ADJUSTMENT OF THE EFFECTIVE PERIOD (ITEM 2.1): CONT UNTIL TO 2359 ON 14 JAN 2027.")
sm = lambda M, L=(S1,), good=None: [(x["flt"], x["text"]) for x in C.missed(MF, list(L), [], [], good or {}, M)]
MA = lambda to, apts=("KIX",), no="SUP 068/26": {"M1": {"id": 1, "title": "RWY 폐쇄", "no": no, "apts": list(apts), "to": to, "body": ""}}
ok(sm({}, good={("1", "RJBB"): "낮", ("2", "RJBB"): "낮"}) == [(["1", "2"], "SUP 원문 확인: 무엇이 바뀌는지 적히지 않음(SUP 68/26), 바뀐 종료일 2027-01-14")], "번호만 적힌 SUP를 놓침 %s" % sm({}))
ok(sm(MA("2026-12-31"))[0][1].endswith("종료일 변경 2026-12-31 → 2027-01-14") and not sm(MA("2027-01-14")) and not sm(MA("2027-01-15")), "MOD 항목의 종료일 비교 이상")
ok("종료일 변경" not in sm(MA("2026-12-31", ("CEB",)))[0][1] and "종료일 변경" not in sm(MA("2026-12-31", no="SUP 8/26"))[0][1], "공항이나 번호가 다른데 연결함")
ok(not sm({}, [SX("REF AIP SUP 147/26 ITEM TWY:2 (CHANGE TO READ) TWY-CL-LGT FOR E10 U/S", "XXXX")]) and not sm({}, [SX("AIP SUP 5/26 EXTENDED", "MXXX")]), "유도로 SUP를 띄움")
ok("활주로·공항 폐쇄" in sm({}, [SX("REF AIP SUP 1/26 ITEM RWY:1 (CHANGE TO READ) RWY 06L/24R CLSD END OF VALIDITY CHANGE TO READ JAN 2027", "XXXX")])[0][1], "SUP 변경 안내의 활주로 폐쇄를 놓침")
def sv(v):
    x = {"flt": ["1"], "apt": "PGSN", "no": "A1/26", "text": "SUP 원문 확인: 무엇이 바뀌는지 적히지 않음", "raw": S1["full"], "src": "자동 수집"}; R = {"first": [], "wx": [], "notam": [], "check": [x]}
    C.ask = lambda *a: ({"items": [dict({"item": "check:0", "quote": "REF AIP SUP 68/26", "text": "활주로 폐쇄", "note": ""}, **v)]}, 0); C.verify("", [], VF, R, {}, {}, {}); C.ask = ask3; return [(y["flt"], y["text"]) for y in R["check"]]
ok(all(sv(v) == [(["1"], "SUP 원문 확인: 무엇이 바뀌는지 적히지 않음")] for v in ({"verdict": "fix"}, {"verdict": "drop", "why": "none"}, {"verdict": "drop", "why": "wrong"})), "재확인이 SUP 원문 확인을 고치거나 뺌")
# 판단 못 한 NOTAM(2026-12-30): 알릴 것·빼도 되는 것·모르는 것을 가르고, 확인한 것과 이미 나온 것은 빼고, 내용이 바뀌면 다시 나옴
def un(e, q="", no="A1/26", **k): return dict(loc="PGSN", no=no, full="(%s NOTAMN\n%sA) PGSN\nE) %s)" % (no, "Q) PGZU/Q%s/IV/NBO/A/000/999/\n" % q if q else "", e), **{"from": I(VF[0]["t0"] - 9e4)[:16], "to": I(VF[0]["t0"] + 9e5)[:16], "est": False}, **k)
uu = lambda *L, **k: [(x["no"], x["flt"]) for x in C.unsure(VF, list(L), k.get("res", []), k.get("done", []), k.get("M"), k.get("seen", ()))]
U1 = un("EXER CTN DRG LDG/TKOF RWY 07/25 DUE MEASURED FRICTION LVL BLW MNM LVL", no="A111/26"); UK = C.chk_sort.key("PGSN", C.body(U1["full"]))
ok([x[0] for x in uu(U1)] == ["A111/26"], "모르는 NOTAM이 안 나옴"); ok(not uu(U1, seen={UK}) and not uu(U1, done=["PGSN A111/26"]) and not uu(U1, res=[{"apt": "PGSN", "no": "A111/26"}]) and not uu(U1, M={"M1": {"apts": ["SPN"], "no": "A111/26"}}), "확인했거나 이미 나온 NOTAM이 다시 나옴")
ok(not uu(dict(U1, no="A9/26", full=U1["full"].replace("A111/26", "A9/26")), seen={UK}) and uu(un("EXER CTN DRG LDG/TKOF RWY 06/24 DUE MEASURED FRICTION LVL BLW MNM LVL"), seen={UK}), "번호만 바뀐 것이 다시 나오거나 활주로가 바뀐 것이 안 나옴")
ok(not uu(dict(U1, to=I(VF[0]["t0"] - 8e4)[:16])), "편 시간에 안 걸리는 것이 나옴")
# 검수 전체를 돌려도 확인한 것이 빠지는지(2026-12-30: run 안에서 seen이 편명으로 덮여 확인한 것이 다시 나왔음)
def asks(w, p, t, e=None): return (VOK(p) if p.startswith(C.VERIFY_PROMPT) else READ if "capture" in p[:60] else {"notam": [], "check": [], "maybe": []}), 0.1
C.ask, C.get = asks, lambda k, ids, date, extra="": []; UR = [dict(U1, loc="RKPK", full=U1["full"].replace("PGSN", "RKPK"), to="2099-01-01T00:00", **{"from": "2020-01-01T00:00"})]
ur = lambda s: [x["key"] for x in C.run("", ["capture1.png"], NOTAMS + UR, [], dt.datetime.now(dt.timezone.utc), seen=s)[0]["unk"]]; uk = C.chk_sort.key("RKPK", C.body(UR[0]["full"]))
ok(uk in ur(()) and uk in ur(None) and uk not in ur({uk}), "검수 전체에서 확인한 NOTAM이 다시 나옴"); C.ask, C.get = ask2, GN
TA = "(A1/26 NOTAMN\nE) TRIGGER NOTAM%s)"; ok([C.amdt_trigger(TA % s) for s in ("\nAIP CHINA AMENDMENT NR.13/2026 WILL BE EFFECTIVE. ATS ROUTES A581 ADJUSTED. MINIMA", "-PERM AIRAC AIP AMDT NR15/2026 REVISION OF ATS ROUTES", " - PERM AIRAC AMDT 05/26", "-AIRAC AIP SUP 286/26 UNSERVICEABILITY OF AAA TACAN", " - AIRAC AIP SUP 65/26 ADJUSTMENT OF ATS ROUTES")] + [C.amdt_trigger("(A1/26\nE) ROUTE A581 CLSD)"), C.amdt_trigger(None)] == [True] * 3 + [False] * 4, "AIP 개정 안내 판단 이상")
for s in ("TWY A3,A5 CLSD DUE TO SN", "UNMANNED ACFT: AREA: RADIUS 404M", "TOWER CRANE ERECTED HGT 36FT AGL", "AD DEP/ARR ACFT WILL BE DLA DUE TO VIP MOV", "PAR RWY 18R U/S", "TRIGGER NOTAM - PERM AIRAC AIP AMDT 12/26 WEF 23 DEC 2026 NEW TWY NAMES", "RWY 07 WINDCONE LGT U/S", "LILING VOR/DME 'LIG' 112.4MHZ/CH71X U/S DUE TO TROUBLE", C.KNOWN[("*", "RKRR")]): ok(not uu(un(s)), "빼기로 한 것이 나옴: " + s[:40])
for s in ("TWY A CLSD. RWY 07/25 SUSPENDED DUE TO WIP", "CRANE ERECTED. DISPLACED THR RWY 07 300M", "TWY B WIP, BACKTRACK ON RWY REQUIRED", "WIP ON AREAS NEAR TWY E1: THE BEGINNING OF RWY 09"): ok(uu(un(s)), "빼면 안 되는 것이 빠짐: " + s[:40])
ok(uu(un("CONST ON TWY A", "MRLC")) and not uu(un("CONST ON TWY A", "MXLC")) and not uu(un("STOP-BAR-LGT FOR A1 U/S", "LRAS")), "Q코드 대조 이상")
kd = lambda s: C.kind_of("(A1/26\nE) %s)" % s)
ok([kd(s) for s in ("ILS-LOC,GP,DME FOR RWY 16L ON TEST, DO NOT USE DUE TO MAINT", "LGT SYSTEM ON RWY 25R/07L U/S.", "RWY 07 RAI LGT U/S", "DUE TO VOR U/S,FLW SID PROCEDURE U/S: 1.SID RWY01L", "AP HR OF OPS CHANGED TO: 2200-1900.", "RWY34R RVR EQPT E U/S.", "TWY A CLSD")] == ["접근", "등화 ", "등화 ", "절차", "운영시간", "최저치", ""], "빠진 표현을 못 알아봄 %s" % [kd("LGT SYSTEM ON RWY 25R/07L U/S.")])
ok(not uu(un("RWY 06R/24L NOT AVBL FOR ACFT ICAO CODE LETTER E AND ABOVE DUE TO TWY PAVEMENT STRENGTH LIMITATION", "MRLH")), "큰 항공기만 해당하는 제한이 나옴")
D1, D2 = [un("AD CHARTS CHANGED ALT OCA/H LNAV: READ 660(653) INSTEAD OF 590(583)", no=n) for n in ("A375/26", "C550/26")]
ok(len(ms([D1, D2])) <= 1 and not C.missed(VF, [D2], [{"flt": ["1", "2"], "apt": "PGSN", "no": "A375/26", "text": "최저치 변경", "raw": D1["full"]}], [], {}) and len(C.missed(VF, [D1, D2], [], [], {})) == 1, "번호만 다른 같은 NOTAM이 두 번 나옴")
R9 = un("TRANSMISSOMETER RWY 07 U/S.", no="B654/26"); q9 = C.NO_WX; a9 = [x["no"] for x in C.missed(VF, [R9], [], [], {})]; C.NO_WX = {"PGSN"}
ok(a9 == ["B654/26"] and not C.missed(VF, [R9], [], [], {}) and [x[0] for x in uu(R9)] == ["B654/26"], "기상 자료 없는 공항의 RVR 장비 고장 처리 이상"); C.NO_WX = q9
h9 = C.MISS_HRS.search("AP HR OF OPS CHANGED TO: 2200-1900."); ok(C.open_at(h9, 17 * 3600) and C.open_at(h9, 23 * 3600) and not C.open_at(h9, 20 * 3600), "운영시간 안팎 판단 이상")
# 관제 장애(2026-12-31)
ok(W.Mod().fir_pairs() == {k: {"RKPK-RPVM", "RPVM-RKPK"} for k in ("RKRR", "RPHI")}, "경유 FIR 읽기 이상")
OT = C.time.time(); od = lambda h: dt.datetime.fromtimestamp(OT + h * 3600, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
ON = lambda no, e, a, b, loc="RPHI", q="CEAS": {"loc": loc, "no": no, "from": od(a), "to": od(b), "est": False, "full": "(%s NOTAMN\nQ)%s/Q%s/IV/NBO/E/000/999/1430N12100E999\nA)%s B)1 C)2\nE)%s\nF)SFC G)UNL)" % (no, loc, q, loc, e)}
OX, OF = "MANILA ACC RADAR AND VHF COMMUNICATIONS U/S DUE TO POWER FAILURE", [dict(RF("1", "J01RKPK", OT + 7200), dep="RKPK", arr="RPVM", t1=OT + 7200 + 4 * 3600), dict(RF("2", "J01RPVM", OT + 40 * 3600), dep="RPVM", arr="RKPK", t1=OT + 44 * 3600), dict(RF("3", "J01RKPK", OT + 7200), dep="RKPK", arr="RJBB", t1=OT + 10800)]
OP = {"RPHI": {"RKPK-RPVM", "RPVM-RKPK"}}; oz = lambda L, p=OP: [(x["flt"], x["apt"], x["no"], x["text"]) for x in C.outage(OF, L, p, {}, None)]
ok(oz([ON("B1/26", OX, 0, 24), ON("B2/26", OX, 5.5, 45), ON("B3/26", OX, 7, 20), ON("B4/26", OX, 0, 24, "RJJJ"), ON("B5/26", "TAGAYTAY RADAR U/S DUE TO MAINT", 0, 24), ON("B6/26", OX, 0, 24, q="NVAS")]) == [(["1"], "RPHI", "B1/26", "관제 레이더·관제 통신·관제 업무 중단 또는 장애"), (["1", "2"], "RPHI", "B2/26", "관제 레이더·관제 통신·관제 업무 중단 또는 장애")], "관제 장애 편 고르기 이상 %s" % oz([ON("B1/26", OX, 0, 24), ON("B2/26", OX, 5.5, 45)]))
C.ask = asks; del SEEN[:]; ov = []; vk = VOK; VOK = lambda p: (ov.append(p), vk(p))[1]
of = [f for f in C.norm(READ, dt.datetime.now(dt.timezone.utc))[0] if f["t0"] and f["dep"] and f["arr"]]; op = {"RPHI": {"%s-%s" % (f["dep"], f["arr"]) for f in of}}; og = lambda p, L: C.run("", ["capture1.png"], NOTAMS, [], dt.datetime.now(dt.timezone.utc), firs=(L, []), pairs=p)[0]
r = og(op, [ON("B1/26", OX, -72, 96)]); h = [x for x in r["first"] if x.get("no") == "B1/26"]
ok(len(h) == 1 and set(h[0]["flt"]) == {f["flt"] for f in of} and h[0]["apt"] == "RPHI" and not any(k.startswith("_") for k in h[0]) and "경유 FIR로 이미 확인함" in "".join(ov) and "관제 장애" not in r["miss"], "검수에서 관제 장애를 놓침 %s %s" % (h, r["miss"]))
r = og(None, []); ok("관제 장애 NOTAM 확인 못 함" in r["miss"], "경유 FIR을 못 읽었는데 알리지 않음"); r = og(op, [ON("B1/26", OX, 200, 300)]); ok(not any(x.get("no") == "B1/26" for x in r["first"]), "편 시간 밖의 관제 장애가 나옴"); C.ask = ask0; VOK = vk
print("실패", len(bad)); [print(" ✗", x) for x in bad]; sys.exit(bool(bad))
