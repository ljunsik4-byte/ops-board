"""MOD Check 탭 감시 (미니PC). 한 번 실행하면 새 캡처가 있는지 보고, 있으면 가장 오래된 1건만 검수하고 끝남.
예약 실행(1분 간격)은 자동화 프로젝트가 등록(위치 C:\\자동화\\ops_check). 로그인은 사용자가 직접 한 번: python chk_watch.py --login
종료 코드: 0 정상(새 캡처 없음 포함), 1 검수 실패(MOD에 이유 기록), 2 감시 자체 오류(로그인 풀림, 접속 실패)
"""
import argparse, base64, ctypes, datetime as dt, getpass, json, os, re, shutil, sys, tempfile, time, traceback, urllib.error, urllib.parse, urllib.request
import chk_backup, chk_check as C, chk_dash, chk_fir, chk_late, chk_map, chk_src, chk_unk

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://ebpwucptelaiarwudrxq.supabase.co"
KEY = "sb_publishable_iM0kXLcS0y3kAMePSdWmVA_CWL2YqOQ"  # 사이트에 공개된 값(비밀 아님)
DATA = "https://ljunsik4-byte.github.io/ops-board/data/"
SESSION, LOCK, STATE, LOGS, ALERTS, FIRT, MAPT, SEEN, SRCT, DASH, LATE, UNKT, ODDT = (os.path.join(HERE, x) for x in ("session.bin", "watch.lock", "state.json", "logs", "alerts", "fir.time", "map.time", "map.seen", "src.seen", "dash.seen", "late", "unk.seen", "odd.seen"))
KST = dt.timezone(dt.timedelta(hours=9))
SETTLE = 60          # 마지막 사진이 올라온 뒤 기다리는 초(여러 장 올리는 중에 시작하지 않게)
STUCK = 15 * 60      # "검수 중"이 이보다 오래되면 중간에 멈춘 것으로 봄
OLD = 24 * 3600      # 이보다 오래된 캡처는 검수하지 않음
KEEP = 3 * 86400     # 올린 지 이보다 오래된 사진은 지움(검수 결과는 남김)


def log(*a):
    os.makedirs(LOGS, exist_ok=True)
    with open(os.path.join(LOGS, logname()), "a", encoding="utf-8") as f: f.write(dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S ") + " ".join(map(str, a)) + "\n")


def logname(): return dt.datetime.now(KST).strftime("%Y-%m") + ".log"


def put_json(path, d):
    with open(path + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def alert(batch, stage, reason):
    """텔레그램 전송은 자동화 프로젝트가 이 파일을 읽어서 함. 캡처 내용·토큰은 넣지 않음"""
    os.makedirs(ALERTS, exist_ok=True); n = dt.datetime.now(KST)
    put_json(os.path.join(ALERTS, "%s_%s.json" % (n.strftime("%Y%m%d_%H%M%S"), re.sub(r"[^\w-]", "", batch or "") or "watch")),
             {"time": n.strftime("%Y-%m-%d %H:%M:%S"), "batch_id": batch, "stage": stage, "reason": " ".join(reason.split())[:200], "log": logname()})


def streak(stage, reason):
    """조회·로그인 실패는 10번 연속일 때 한 번만 알리고, 복구되면 다시 셈. reason이 비면 정상"""
    try:
        with open(STATE, encoding="utf-8") as f: n = json.load(f).get("fails", 0)
    except (OSError, ValueError): n = 0
    if not reason:
        if n: put_json(STATE, {"fails": 0}); log("복구됨, 연속 실패", n)
        return
    put_json(STATE, {"fails": n + 1})
    if n < 1 or n + 1 == 10: log("감시 오류", stage, reason)
    if n + 1 == 10: alert("", stage, reason)


# ---------- 로그인(비밀번호는 저장하지 않음. 토큰은 이 PC의 이 Windows 계정에서만 풀리게 암호화) ----------
class Blob(ctypes.Structure): _fields_ = [("n", ctypes.c_uint32), ("p", ctypes.POINTER(ctypes.c_char))]


def dpapi(name, b):
    src, out = Blob(len(b), ctypes.cast(ctypes.create_string_buffer(b, len(b)), ctypes.POINTER(ctypes.c_char))), Blob()
    if not getattr(ctypes.windll.crypt32, name)(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(out)): raise OSError("DPAPI 실패")
    try: return ctypes.string_at(out.p, out.n)
    finally: ctypes.windll.kernel32.LocalFree(out.p)


def save(s):
    b = dpapi("CryptProtectData", json.dumps(s).encode())
    with open(SESSION + ".tmp", "wb") as f: f.write(b); f.flush(); os.fsync(f.fileno())
    os.replace(SESSION + ".tmp", SESSION)


def load():
    with open(SESSION, "rb") as f: return json.loads(dpapi("CryptUnprotectData", f.read()))


def http(method, url, body=None, token=None, extra=None):
    h = {"apikey": KEY, "Content-Type": "application/json", **(extra or {})}
    if token: h["Authorization"] = "Bearer " + token
    r = urllib.request.Request(url, method=method, headers=h, data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(r, timeout=60) as x: b = x.read()
    return json.loads(b) if b.strip() else None


def grant(kind, body):
    j = http("POST", URL + "/auth/v1/token?grant_type=" + kind, body)
    save({"refresh": j["refresh_token"], "access": j["access_token"], "exp": time.time() + j.get("expires_in", 3600)}); return j["access_token"]


def token():
    s = load()
    return s["access"] if s["exp"] - time.time() > 300 else grant("refresh_token", {"refresh_token": s["refresh"]})


def login():
    print("MOD 로그인(비밀번호는 저장하지 않습니다)")
    try: grant("password", {"email": input("이메일: ").strip(), "password": getpass.getpass("비밀번호(화면에 보이지 않음): ")})
    except urllib.error.HTTPError as e: print("로그인하지 못했습니다(%s). 이메일과 비밀번호를 확인해 주세요." % e.code); return 2
    print("로그인했습니다."); return 0


# ---------- MOD 읽기·쓰기 ----------
class Mod:
    def __init__(self): self.t = token()

    def get(self, q): return http("GET", URL + "/rest/v1/entries?" + urllib.parse.urlencode(q, safe="*,()>-:"), token=self.t)

    def groups(self):
        shots = self.get({"select": "id,created_at,batch:data->>batch", "data->>owner": "eq.__xchk__", "order": "created_at"})
        res = self.get({"select": "id,created_at,batch:data->>batch,state:data->>state,startAt:data->>startAt", "data->>owner": "eq.__xres__"})
        G = {}
        for s in shots: G.setdefault(s["batch"] or s["id"], []).append(s)
        return G, res

    def write(self, batch, shots, state, rid=None, res=None, msg="", start=None):
        now = iso(time.time())
        d = {"owner": "__xres__", "title": "검수 결과", "img": "-", "batch": batch, "shots": len(shots), "upAt": iso(min(ep(s["created_at"]) for s in shots)), "startAt": start or now,
             "state": state, "msg": msg, "res": res or {}, "ack": {}}
        if state != "run": d["doneAt"] = now
        if rid: r = http("PATCH", URL + "/rest/v1/entries?id=eq." + urllib.parse.quote(str(rid)), {"data": d, "updated_at": now}, self.t, {"Prefer": "return=representation"})
        else: r = http("POST", URL + "/rest/v1/entries", {"type": "notice", "data": d}, self.t, {"Prefer": "return=representation"})
        if not r: raise RuntimeError("결과 행을 쓰지 못했습니다")
        return r[0]["id"], d["startAt"]

    def save_row(self, rid, d):
        """공역 NOTAM 대조 결과 한 줄. 계산이 길 수 있어 토큰을 다시 확인"""
        self.t = token(); h = {"Prefer": "return=representation"}
        if rid: r = http("PATCH", URL + "/rest/v1/entries?id=eq." + urllib.parse.quote(str(rid)), {"data": d, "updated_at": iso(time.time())}, self.t, h)
        else: r = http("POST", URL + "/rest/v1/entries", {"type": "notice", "data": d}, self.t, h)
        if not r: raise RuntimeError("결과 행을 쓰지 못했습니다")

    def mails(self):
        L = self.get({"select": "id,type,data", "data->img": "is.null", "type": "in.(notam,notice,altn)", "order": "created_at"})
        return [dict(x["data"], id=x["id"]) for x in L if not x["data"].get("hidden") and not str(x["data"].get("owner") or "").startswith("__") and not str(x["data"].get("sid") or "").startswith("auto-")]

    def comments(self):
        """NOTAM과 메일 항목에 단 코멘트 → {대상: [글]}. 숙지·신규·확인·수정 기록은 뺌. 못 읽으면 None(비교만 빠지고 검수는 계속)"""
        try: L = http("GET", URL + "/rest/v1/comments?select=rec,text&order=created_at", token=self.t)
        except (OSError, ValueError) as e: log("코멘트 조회 실패", type(e).__name__); return None
        out = {}
        for x in L or []:
            r = str(x.get("rec") or "")
            if r and x.get("text") and not re.match(r"(ack|new|chk|edit):", r): out.setdefault(r, []).append(str(x["text"]))
        return out

    def settings(self):
        """Settings에 저장된 노선 → (마지막 저장 시각, {출발·도착·교체공항(갈 때 altns, 올 때 altnsIn)})"""
        r = (http("GET", URL + "/rest/v1/settings?select=routes,updated_at", token=self.t) or [{}])[0]
        return str(r.get("updated_at") or ""), {str(c) for x in r.get("routes") or [] for c in [x.get("dep"), x.get("arr"), *(x.get("altns") or []), *(x.get("altnsIn") or [])] if c}

    def fir_pairs(self):
        """Settings 노선의 경유 FIR → {FIR: {"출발-도착"}} (갈 때와 올 때 모두)"""
        out = {}
        for x in (http("GET", URL + "/rest/v1/settings?select=routes", token=self.t) or [{}])[0].get("routes") or []:
            d, a = str(x.get("dep") or ""), str(x.get("arr") or "")
            for f in (["RKRR", *(x.get("firs") or [])] if d and a and not x.get("off") else []): out.setdefault(str(f).upper().strip(), set()).update(("%s-%s" % (d, a), "%s-%s" % (a, d)))
        return out

    def routes(self):
        """Settings의 노선별 기본 항로 → {(출발, 도착): [{name, rt, note}]}. 회사 자료라 로그나 파일에 남기지 않음"""
        out = {}
        for r in self.get({"select": "no:data->>no,body:data->>body", "data->>owner": "eq.__fpl__"}):
            a, _, b = str(r["no"] or "").partition("-")
            try: j = json.loads(r["body"] or "{}")
            except ValueError: continue
            out.update({p: L for p, k in (((a, b), "out"), ((b, a), "in")) for L in [C.fpl_parse(j.get(k))] if L})
        return out

    def alts(self):
        """Settings의 교체공항 항로(no "ALT-도착공항") → {(도착, 교체공항): {rt, lo, hi}}. 읽지 못하면 None(검수는 계속). 회사 자료라 로그나 파일에 남기지 않음"""
        try: L = self.get({"select": "no:data->>no,body:data->>body", "data->>owner": "eq.__fpl__", "data->>no": "like.ALT-*"})
        except (OSError, ValueError) as e: log("교체공항 항로 조회 실패", type(e).__name__); return None
        out = {}
        for r in L or []:
            try: j = json.loads(r["body"] or "{}").get("alt") or {}
            except (ValueError, AttributeError): continue
            for k, v in j.items() if isinstance(j, dict) else ():
                x = C.alt_parse(v)
                if x["rt"]: out[(str(r["no"])[4:8], k)] = x
        return out

    def rule(self):
        """Check 탭에서 저장한 검수 기준 중 가장 최근 것. 읽지 못하면 기본값으로 검수하고 결과에 적음"""
        try: L = self.get({"select": "id,created_at,body:data->>body", "data->>owner": "eq.__xrule__"})
        except (OSError, ValueError) as e: log("검수 기준 조회 실패", type(e).__name__); return C.chk_rule.default("저장된 검수 기준을 불러오지 못해 기본값으로 검수함")
        if not L: return C.chk_rule.default()
        r = max(L, key=lambda x: ep(x["created_at"])); return C.chk_rule.read(r["body"] or "", ep(r["created_at"]))

    def seen(self):
        """Check 탭에서 확인한 "판단 못 한 NOTAM"(owner "__xunk__"). 못 읽으면 None(모두 다시 보여 주고 결과에 적음)"""
        try: return {str(x["key"]) for x in self.get({"select": "key:data->>key", "data->>owner": "eq.__xunk__"}) or [] if x.get("key")}
        except (OSError, ValueError) as e: log("확인한 NOTAM 조회 실패", type(e).__name__); return None

    def purge(self, G, res, now):
        """KEEP이 지난 캡처 사진만 지움. 검수 중인 묶음은 건드리지 않음"""
        run = {r["batch"] for r in res if r["state"] == "run"}
        ids = [str(s["id"]) for b, L in G.items() if b not in run for s in L if now - ep(s["created_at"]) > KEEP][:50]
        if not ids: return 0
        r = http("DELETE", URL + "/rest/v1/entries?" + urllib.parse.urlencode({"id": "in.(%s)" % ",".join(ids), "data->>owner": "eq.__xchk__", "select": "id"}, safe="*,()>-:"), None, self.t, {"Prefer": "return=representation"})
        if not r: raise RuntimeError("지난 사진을 지우지 못했습니다")
        log("지난 사진 삭제", len(r), "장"); return len(r)

    def image(self, sid):
        m = re.fullmatch(r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)", (self.get({"select": "img:data->>img", "id": "eq." + str(sid)}) or [{}])[0].get("img") or "")
        if not m: raise C.Fail("캡처 원본을 불러오지 못했습니다")
        return m[1].replace("jpeg", "jpg"), base64.b64decode(m[2])


def iso(t): return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
def ep(s): return dt.datetime.fromisoformat(re.sub(r"\.(\d+)", lambda m: "." + (m[1] + "000000")[:6], s.replace("Z", "+00:00"))).timestamp()


def site(name):
    with urllib.request.urlopen(DATA + name + "-notams.json?t=%d" % time.time(), timeout=60) as r: return json.load(r)


def notams():
    out, stale, at, nms = [], [], [], []
    for f in ("night", "day"):
        j, _ = chk_src.take(f, lambda: site(f)); out += j["entries"]; stale += list(j.get("stale") or []); at.append(ep(j["updated"])); nms.append(j.get("faa_updated"))
    t = lambda x: dt.datetime.fromtimestamp(x, KST).strftime("%m.%d %H:%M KST")
    return out, stale, "NOTAM 기준 " + t(min(at)) + " 수집" + (", NMS " + t(min(map(ep, nms))) if all(nms) else "")


def firs():
    """공역(FIR) NOTAM. 못 받으면 None(항로 확인만 빠지고 검수는 계속)"""
    try: j, _ = chk_src.take("fir", lambda: site("fir")); return j["entries"], list(j.get("stale") or [])
    except (OSError, ValueError, KeyError) as e: log("공역 NOTAM 조회 실패", type(e).__name__); return None


def pick(G, res, now):
    """(할 일, 묶음, 결과 행 id). 오래된 것부터 1건"""
    by = {r["batch"]: r for r in res}
    for r in res:  # 멈춘 검수부터 정리
        if r["state"] == "run" and now - ep(r["startAt"] or r["created_at"]) > STUCK: return "stuck", r["batch"], r["id"]
    if any(r["state"] == "run" for r in res): return None, None, None
    for b, L in sorted(G.items(), key=lambda x: min(s["created_at"] for s in x[1])):
        t = [ep(s["created_at"]) for s in L]
        if b in by or now - max(t) < SETTLE: continue
        return ("old" if now - min(t) > OLD else "check"), b, None
    return None, None, None


def once(exe=None, wxdate=""):
    mod = Mod(); G, res = mod.groups(); what, b, rid = pick(G, res, time.time())
    if not what: mod.purge(G, res, time.time())
    streak("", "")
    if not what: chk_late.tick(mod, LATE, site, log); mod.t = token(); chk_map.poke(mod, SEEN, (FIRT, MAPT), log); chk_dash.tick(mod, site, DASH, log); chk_unk.tick(mod, site, UNKT, log); chk_src.fresh(SRCT, (FIRT, MAPT), log); chk_map.tick(mod, http, URL, DATA, MAPT, log); chk_fir.tick(mod, http, URL, DATA, FIRT, log); mod.t = token(); chk_backup.tick(mod, http, URL, log, alert); return 0
    shots = sorted(G.get(b) or [next(r for r in res if r["id"] == rid)], key=lambda s: s["created_at"])
    if what == "stuck": mod.write(b, shots, "fail", rid, msg="검수가 중간에 멈췄습니다. 캡처를 다시 올려 주세요."); log("멈춘 검수 정리", b); alert(b, "검수", "검수가 중간에 멈춤"); return 1
    if what == "old": mod.write(b, shots, "fail", msg="올린 지 24시간이 지나 검수하지 않았습니다. 필요하면 다시 올려 주세요."); log("오래된 캡처", b); return 0
    rid, start = mod.write(b, shots, "run"); t0, stage = time.time(), "검수"; work = tempfile.mkdtemp(prefix="chk-"); log("시작", b, len(shots), "장")
    try:
        names = []
        for i, s in enumerate(shots, 1):
            ext, raw = mod.image(s["id"]); names.append("capture%d.%s" % (i, ext))
            with open(os.path.join(work, names[-1]), "wb") as f: f.write(raw)
        N, stale, at = notams(); R, F = firs(), []
        try: pairs = mod.fir_pairs()
        except (OSError, ValueError) as e: pairs = None; log("경유 FIR 조회 실패", type(e).__name__)
        r, cost = C.run(work, names, N, mod.mails(), dt.datetime.fromtimestamp(ep(shots[0]["created_at"]), dt.timezone.utc), exe, wxdate, stale, at, mod.routes(), R, mod.rule(), mod.comments(), mod.alts(), mod.seen(), F, pairs)
        stage = "저장"; mod.t = token(); mod.write(b, shots, "done", rid, r, start=start)
        log("완료", b, r["flights"], "편", round(time.time() - t0), "초", "환산 $%.2f" % cost); chk_late.start(mod, LATE, b, F, N, R, log); return 0
    except Exception as e:
        msg = str(e) if isinstance(e, C.Fail) else "검수 중 오류가 났습니다(%s)" % type(e).__name__
        log("실패", b, msg, "" if isinstance(e, C.Fail) else traceback.format_exc())
        alert(b, stage, msg); mod.t = token(); mod.write(b, shots, "fail", rid, msg=msg, start=start); return 1
    finally: shutil.rmtree(work, ignore_errors=True)


def lock():
    """이미 돌고 있으면 None. 프로그램이 죽으면 운영체제가 잠금을 풀어 줌"""
    f = open(LOCK, "a+b")
    try:
        if os.name == "nt": import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError: f.close(); return None


def trial(path, when):
    """MOD 로그인 없이 사진 1장만 시험. 메일 항목은 빠짐. 결과는 try_result.json"""
    now = dt.datetime.strptime(when, "%Y%m%d_%H%M").replace(tzinfo=dt.timezone.utc) if when else dt.datetime.now(dt.timezone.utc)
    work = tempfile.mkdtemp(prefix="chk-"); t0 = time.time()
    try:
        shutil.copy(path, os.path.join(work, "capture1.png")); N, stale, at = notams()
        r, cost = C.run(work, ["capture1.png"], N, [], now, None, when, stale, at)
    finally: shutil.rmtree(work, ignore_errors=True)
    put_json(os.path.join(HERE, "try_result.json"), r)
    print("편", r["flights"], {k: len(r[k] or []) for k in ("wx", "first", "notam", "check", "unsure")}, round(time.time() - t0), "초 환산 $%.2f" % cost); return 0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--login", action="store_true"); ap.add_argument("--try", dest="tr"); ap.add_argument("--date", default=""); o = ap.parse_args()
    if o.tr: return trial(o.tr, o.date)
    k = lock()
    if not k:
        if o.login: print("검수가 돌고 있습니다. 잠시 뒤 다시 해 주세요.")
        return 0
    if o.login: return login()
    if not os.path.exists(SESSION): streak("로그인", "로그인 정보 없음(--login 필요)"); return 2
    try: return once()
    except Exception as e:
        code = getattr(e, "code", None); bad = code in (400, 401, 403)
        streak("로그인" if bad else "조회", "로그인이 풀림(--login 필요)" if bad else "%s %s" % (type(e).__name__, code or "")); return 2


if __name__ == "__main__": sys.exit(main())
