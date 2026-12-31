"""chk_backup.py 점검. 가짜 서버와 가짜 자료만 씀. python3 test_backup.py"""
import base64, copy, datetime as dt, json, os, sys, tempfile, urllib.error, urllib.parse
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chk_backup as B
B.DIR = os.path.join(tempfile.mkdtemp(), "ops_backup"); bad = []; logs = []; al = []; reqs = []; fail = [None]
def ok(c, m): bad.append(m) if not c else None
TOK = "h." + base64.urlsafe_b64encode(b'{"sub":"me"}').decode().rstrip("=") + ".s"; NOW = dt.datetime(2026, 12, 31, 14, 0, tzinfo=B.KST).timestamp()
E = lambda i, typ, **d: {"id": "e%04d" % i, "owner": "me", "type": typ, "data": d, "created_at": "2026-12-01T00:00:00Z", "updated_at": "2026-12-01T00:00:00Z"}
DB = {"entries": [E(i, "notice", title="공지 %d" % i) for i in range(230)] + [E(900, "notice", owner="__fpl__", no="RKPK-RJBB", body="가짜 항로"), E(901, "guide", title="절차"), E(902, "notice", owner="__xchk__", img="큰 사진"), E(903, "notice", owner="__firmap__", body="{}"), E(904, "notice", owner="__irr__", no="__tpl__")],
      "comments": [{"id": "c%d" % i, "owner": "me", "rec": r, "text": "글", "created_at": "2026-12-01T00:00:00Z"} for i, r in enumerate(["e0001", "ack:e0001", "auto:RKPK:A1/26"])], "settings": [{"owner": "me", "routes": [{"dep": "RKPK"}] * 3, "updated_at": "2026-12-01T00:00:00Z"}]}
def http(method, url, body=None, token=None, extra=None):
    u = urllib.parse.urlparse(url); t = u.path.split("/")[-1]; q = dict(urllib.parse.parse_qsl(u.query)); reqs.append(method)
    if fail[0]: raise fail[0]
    assert token == TOK
    if method == "GET":
        L = sorted(DB[t], key=lambda r: r.get("id") or "")
        if "or" in q: skip = q["or"].split("in.(")[1].rstrip(")").split(","); L = [r for r in L if r["data"].get("owner") not in skip]
        return copy.deepcopy([r for r in L if r.get("id", "") > q.get("id", "gt.")[3:]][:100] if t != "settings" else L)   # 서버가 요청(500)보다 적게 자르는 경우
    k = q["on_conflict"]; assert method == "POST" and "merge-duplicates" in extra["Prefer"] and all(r["owner"] == "me" for r in body)
    for r in body: DB[t] = [x for x in DB[t] if x[k] != r[k]] + [r]
    return body
class Mod: t = TOK
go = lambda now=NOW: B.tick(Mod, http, "http://x", lambda *a: logs.append(" ".join(map(str, a))), lambda *a: al.append(a), now); D1 = 86400
f = lambda d: "ais-desk_%s.json.gz" % d

ok(go() == 1 and B.files() == [f("2026-12-31")], "첫 백업 %s" % logs); b = B.read(os.path.join(B.DIR, B.files()[0])); ids = {r["id"] for r in b["tables"]["entries"]}
ok(len(ids) == 233 and not ids & {"e0902", "e0903"} and b["count"] == {"entries": 233, "comments": 3, "settings": 1}, "빠진 줄 %s" % b["count"]); ok(not any("공지" in x or "항로" in x for x in logs), "기록에 내용이 들어감")
reqs.clear(); ok(go(NOW + 3600) == 0 and go(NOW + 13 * 3600) == 0 and not reqs, "같은 날(다음 날 04시 전) 다시 받음"); ok(go(NOW + 14.1 * 3600) == 1 and B.files()[-1] == f("2027-01-01"), "다음 날 04시 뒤 백업")
# 실패: 30분 뒤 다시, 3번째에만 알림, 옛 백업은 그대로
fail[0] = urllib.error.URLError("x"); t = NOW + 2 * D1; ok(go(t) == 0, "실패인데 성공으로 봄")
n = len(reqs); go(t + 120); ok(len(reqs) == n, "30분 안에 다시 시도함"); go(t + 1801); ok(not al, "너무 일찍 알림"); go(t + 3700); go(t + 5600); ok(len(al) == 1 and "3번" in al[0][2] and len(B.files()) == 2, "실패 알림 %s" % al)
fail[0] = None; ok(go(t + 7500) == 1 and len(B.files()) == 3, "복구 뒤 백업")
# 빈 답이면 저장하지 않음, 크게 줄면 알리고 지우지 않음
full = copy.deepcopy(DB); DB["entries"] = []; al.clear(); ok(go(NOW + 3 * D1) == 0 and len(B.files()) == 3, "빈 자료를 백업함")
DB.update(copy.deepcopy(full)); DB["entries"] = DB["entries"][:50]; ok(go(NOW + 4 * D1) == 1 and len(al) == 1 and "줄었" in al[0][2], "줄어든 것 알림 없음"); DB.update(copy.deepcopy(full))
# 보관: 최근 30개 + 매달 첫 백업
open(os.path.join(B.DIR, "before-restore_x.json.gz"), "w").close()
for i in range(5, 100): go(NOW + i * D1)
L = B.files(); ok(len(L) == 30 + 4 and L[0] == f("2026-12-31") and f("2027-01-01") in L and f("2027-02-01") in L and f("2027-01-15") not in L, "보관 %s" % L[:5]); ok(os.path.exists(os.path.join(B.DIR, "before-restore_x.json.gz")), "다른 파일을 지움")
# 되살리기
def run(*a): it = iter(a); out = []; r = B.restore(http, "http://x", lambda: TOK, lambda q: next(it), lambda *x: out.append(" ".join(map(str, x)))); return r, "\n".join(out)
ok("지워지거나 바뀐 것이 없습니다" in run("1")[1], "같은데 다르다고 함")
DB["entries"] = [r for r in DB["entries"] if r["id"] not in ("e0001", "e0901")]; DB["comments"] = DB["comments"][1:]; next(r for r in DB["entries"] if r["id"] == "e0900")["data"]["body"] = "바뀜"; DB["settings"][0]["routes"] = []; DB["entries"].append(E(999, "notice", title="백업 뒤 새 공지"))
before = copy.deepcopy(DB); reqs.clear(); r, out = run("1", ""); ok("POST" not in reqs and DB == before and all(x in out for x in ("공지: 지워진 것 1, 바뀐 것 0", "대응 절차: 지워진 것 1", "항로: 지워진 것 0, 바뀐 것 1", "노선: 지워진 것 0, 바뀐 것 1", "코멘트: 지워진 것 1")) and "숙지" not in out, "비교 %s" % out)
for a in (("",), ("99",), ("1", "1", ""), ("1", "1,2", "1", "no")): run(*a); ok(DB == before, "그만뒀는데 바뀜 %s" % (a,))
r, out = run("1", "1,2,3,4,5", "1", "yes"); g = {x["id"]: x for x in DB["entries"]}; ok(r == 0 and "e0001" in g and "e0901" in g and g["e0900"]["data"]["body"] == "바뀜" and DB["settings"][0]["routes"] == [] and len(DB["comments"]) == 3, "지워진 것만 되살리기 %s" % out)
r, out = run("1", "1,2", "2", "yes"); g = {x["id"]: x for x in DB["entries"]}; ok(r == 0 and g["e0900"]["data"]["body"] == "가짜 항로" and len(DB["settings"][0]["routes"]) == 3 and "e0999" in g and "e0902" in g, "바뀐 것 되돌리기 %s" % out)
s = lambda d: {k: sorted(v, key=lambda r: r.get("id", "")) for k, v in d.items()}; full["entries"].append(E(999, "notice", title="백업 뒤 새 공지")); ok(s(DB) == s(full), "되살린 뒤 원래와 다름"); ok(len([x for x in os.listdir(B.DIR) if x.startswith("before-restore_2")]) >= 1, "직전 자료 저장 안 됨")
# 깨진 파일
p = os.path.join(B.DIR, B.files()[-1]); open(p, "r+b").truncate(200)
try: B.read(p); ok(False, "깨진 파일을 읽음")
except (OSError, EOFError, ValueError): pass
print("실패", len(bad)); [print(" -", x) for x in bad]; sys.exit(bool(bad))
