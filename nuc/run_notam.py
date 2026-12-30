"""미니PC(NUC) 노선 공항 NOTAM 주 수집기 (2026-12-20, 2026-12-21부터 전체 NOTAM 저장).
2026-12-22: 노선 경유 FIR(공역)도 수집. 하루 2번(05:07·16:07)만, 공항 결과를 먼저 올린 뒤 따로 돌려 공항 수집에 영향 없음.
작업 스케줄러가 pythonw로 실행: KST 05:07·16:07 본 실행(2026-12-30부터 하루 2번. 그 사이는 notam_api가 NMS 자료를 합쳐 올림), 각 :37에 재시도(--skip-if-recent 60).
1) 이 저장소 사본을 main 최신으로 맞춤(수집 전용 사본이라 로컬 변경은 버림)
2) scripts/collect_night.py 실행
3) data/night-notams.json이 바뀌면 커밋·푸시(밀리면 최신 main 위에 다시 올림) → 푸시되면 사이트 검사·배포 자동
4) 전체 실패, 15시간 넘게 못 받은 공항, 푸시 실패가 있으면 텔레그램 '저장된 메시지'로 알림
   (같은 문제는 한 번만 알리고, 풀리면 '정상화' 알림)
비밀값(GitHub 토큰, 텔레그램 api)은 저장소 밖 설정 파일에만 둠: 기본 C:\\자동화\\notam\\config.ini
"""
import argparse, base64, configparser, datetime as dt, json, os, subprocess, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
# (이름, 목록 파일, 결과 파일). 주간은 크로스체크용(대시보드 미표시), 목록 파일이 있을 때만 수집
SETS = [("야간", "data/night-locations.json", "data/night-notams.json"),
        ("주간", "data/day-locations.json", "data/day-notams.json")]
# 공역(FIR): AIM 차단 방지로 하루 2번만(3시간 안에 받았으면 건너뜀 → :37 재시도는 건너뜀, 05:07·16:07에 돎), 간격 8초, 공항 수집이 되는 날만
FIR_SET = ("공역", "data/fir-locations.json", "data/fir-notams.json")
FIR_SKIP_MIN = 180
FIR_REST_SEC = 60  # 공항 수집 뒤 쉬는 시간
AIRPORT_STALE_HOURS = 15  # 하루 2번(간격 11·13시간)이라 13시간보다 길게
FIR_ENV = {"LOC_WAIT": "8", "PAGE_WAIT": "8", "MAX_MINUTES": "15", "STALE_HOURS": "20"}
KST = dt.timezone(dt.timedelta(hours=9))


def now_kst():
    return dt.datetime.now(KST)


class Runner:
    def __init__(self, cfg_path):
        self.cfg_path = cfg_path
        self.base = os.path.dirname(cfg_path)
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(cfg_path, encoding="utf-8")
        self.cfg = cp
        self.token = cp.get("github", "token", fallback="").strip()
        self.branch = cp.get("github", "branch", fallback="main").strip() or "main"
        logs = os.path.join(self.base, "logs")
        os.makedirs(logs, exist_ok=True)
        self.log_path = os.path.join(logs, now_kst().strftime("%Y-%m") + ".log")
        self.state_path = os.path.join(self.base, "state.json")

    def log(self, *a):
        line = now_kst().strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a)
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        try:
            print(line)
        except Exception:
            pass

    def git(self, *args, auth=False, check=True):
        cmd = ["git"]
        if auth and self.token:
            b = base64.b64encode(("x-access-token:" + self.token).encode()).decode()
            cmd += ["-c", "http.https://github.com/.extraheader=AUTHORIZATION: basic " + b]
        cmd += list(args)
        r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        out = (r.stdout + r.stderr).strip()
        if self.token:
            out = out.replace(self.token, "***")
        if check and r.returncode != 0:
            raise RuntimeError("git %s 실패: %s" % (args[0], out[-300:]))
        return r.returncode, out

    def sync(self):
        for i in range(3):
            try:
                self.git("fetch", "-q", "origin", self.branch)
                self.git("reset", "-q", "--hard", "origin/" + self.branch)
                return
            except Exception as ex:
                self.log("동기화 재시도", i + 1, ex)
                time.sleep(20)
        raise RuntimeError("GitHub에서 최신본을 받지 못함(인터넷 연결 확인)")

    def collect(self, skip_recent, loc_file, out_file, extra_env=None):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", MAX_MINUTES="30", LOC_FILE=loc_file, OUT_FILE=out_file)
        env.update(extra_env or {})
        if skip_recent:
            env["SKIP_IF_RECENT"] = str(skip_recent)
        py = sys.executable.replace("pythonw.exe", "python.exe")
        r = subprocess.run([py, os.path.join(REPO, "scripts", "collect_night.py")], cwd=REPO, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45 * 60,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        out = (r.stdout + r.stderr).strip()
        self.log("수집 종료 코드", r.returncode, "|", out[-1500:].replace("\n", " / "))
        return r.returncode, out

    def recent(self, out_file, minutes):
        """최근 N분 안에 수집한 결과가 있는지(있으면 조회도 대기도 하지 않음)"""
        try:
            upd = json.load(open(os.path.join(REPO, out_file), encoding="utf-8")).get("updated", "")
            upd = dt.datetime.strptime(upd, "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
            return dt.datetime.now(dt.timezone.utc) - upd < dt.timedelta(minutes=minutes)
        except Exception:
            return False

    def collect_fir(self, airports_ok, rested):
        """공역(FIR) 수집. 여기서 무엇이 실패해도 공항 결과(이미 올라감)에는 영향이 없음. 돌았으면 종료 코드, 아니면 None"""
        name, loc_file, out_file = FIR_SET
        if not os.path.exists(os.path.join(REPO, loc_file)) or self.recent(out_file, FIR_SKIP_MIN):
            return None
        if not airports_ok:
            self.log("공항 수집이 실패해 공역은 이번엔 건너뜀(AIM 추가 호출 방지)")
            return None
        if not rested:
            time.sleep(FIR_REST_SEC)
        code, _ = self.collect(0, loc_file, out_file, FIR_ENV)
        self.push([out_file])
        return code

    def push(self, files):
        code, st = self.git("status", "--porcelain", "--", *files)
        if not st.strip():
            self.log("변경 없음, 커밋 안 함")
            return
        if not self.token:
            raise RuntimeError("config.ini에 GitHub 토큰이 없어 사이트에 올리지 못함")
        content = {f: open(os.path.join(REPO, f), "rb").read() for f in files if os.path.exists(os.path.join(REPO, f))}
        self.git("config", "user.name", "notam-bot (NUC)")
        self.git("config", "user.email", "notam-bot@users.noreply.github.com")
        last = ""
        for i in range(4):
            self.git("add", "--", *content)
            self.git("commit", "-q", "-m", "Update night route NOTAMs (NUC)", check=False)
            code, out = self.git("-c", "push.negotiate=true", "push", "-q", "origin", "HEAD:" + self.branch, auth=True, check=False)
            if code == 0:
                self.log("푸시 완료")
                return
            last = out
            self.log("푸시 실패", i + 1, out[-300:])
            if "403" in out or "401" in out or "Authentication" in out or "denied" in out.lower():
                raise RuntimeError("GitHub 토큰이 만료됐거나 권한이 없어 푸시 실패. 새 토큰을 config.ini에 넣어 주세요.")
            time.sleep(15)
            # 다른 곳(예비 Actions)에서 먼저 올렸으면 최신 main 위에 이번 결과를 다시 올림
            self.sync()
            for f, b in content.items():
                open(os.path.join(REPO, f), "wb").write(b)
        raise RuntimeError("푸시 4번 실패: " + last[-200:])

    # ---- 알림 ----
    def problems(self, results, extra):
        p = list(extra)
        for name, out_file, code in results:
            hours = int(FIR_ENV["STALE_HOURS"]) if name == FIR_SET[0] else AIRPORT_STALE_HOURS
            p += ["[%s] %s" % (name, x) for x in self.problems_one(os.path.join(REPO, out_file), code, hours)]
        return p

    def problems_one(self, path, code, hours=AIRPORT_STALE_HOURS):
        p = []
        try:
            j = json.load(open(path, encoding="utf-8"))
        except Exception:
            j = {}
        if code not in (0, None) and not j.get("ok"):
            p.append("전체 수집 실패(AIM 응답 없음 등). 이전 결과를 그대로 보여 주는 중")
        # 한 번 실패한 공항은 다음 수집에서 보통 다시 받으므로, 15시간 넘게 못 받았을 때만 알림
        stale = j.get("stale") or []
        if stale:
            p.append("%d시간 넘게 새로 못 받은 곳: %s" % (hours, ", ".join(stale)))
        if j.get("partial"):
            p.append("건수가 많아 일부만 받은 곳: " + ", ".join("%s(%s)" % x for x in j["partial"].items()))
        try:
            upd = dt.datetime.strptime(j.get("updated", ""), "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
            hrs = (dt.datetime.now(dt.timezone.utc) - upd).total_seconds() / 3600
            if hrs > hours:
                p.append("마지막 수집이 %.0f시간 전" % hrs)
        except Exception:
            pass
        return p

    def notify(self, probs):
        try:
            st = json.load(open(self.state_path, encoding="utf-8"))
        except Exception:
            st = {}
        sig = " | ".join(probs)
        msg = None
        if probs and sig != st.get("sig"):
            msg = "⚠️ [노탐 자동수집] 문제 발생 (%s)\n- %s\n사이트: https://ljunsik4-byte.github.io/ops-board/" % (
                now_kst().strftime("%m/%d %H:%M"), "\n- ".join(probs))
        elif not probs and st.get("sig"):
            msg = "✅ [노탐 자동수집] 정상화 (%s)" % now_kst().strftime("%m/%d %H:%M")
        st.update(sig=sig, last_run=now_kst().isoformat(timespec="minutes"), ok=not probs)
        json.dump(st, open(self.state_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if msg:
            self.log("알림:", msg.replace("\n", " / "))
            self.telegram(msg)

    def telegram(self, text):
        c = self.cfg
        if not c.getboolean("telegram", "enabled", fallback=False):
            return
        try:
            from telethon.sync import TelegramClient
            sess = os.path.join(self.base, c.get("telegram", "session", fallback="notam_alert"))
            cl = TelegramClient(sess, int(c.get("telegram", "api_id")), c.get("telegram", "api_hash"))
            cl.connect()  # start()는 로그인 안 됐을 때 입력을 기다리므로 쓰지 않음
            try:
                if not cl.is_user_authorized():
                    self.log("텔레그램 로그인 안 됨: 3_텔레그램_로그인.bat 실행 필요")
                    return
                cl.send_message(c.get("telegram", "to", fallback="me") or "me", text)
            finally:
                cl.disconnect()
        except Exception as ex:
            self.log("텔레그램 전송 실패", ex)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=r"C:\자동화\notam\config.ini")
    ap.add_argument("--skip-if-recent", type=int, default=0, help="최근 N분 안에 수집했으면 건너뜀(재시도 실행용)")
    ap.add_argument("--test-alert", action="store_true", help="텔레그램 알림만 시험")
    a = ap.parse_args()
    r = Runner(a.config)
    if a.test_alert:
        r.telegram("🔔 [노탐 자동수집] 알림 시험입니다. 문제가 생기면 여기로 알려 드려요.")
        return
    lock = os.path.join(r.base, "run.lock")
    if os.path.exists(lock) and time.time() - os.path.getmtime(lock) < 60 * 60:
        r.log("이미 실행 중이라 건너뜀")
        return
    open(lock, "w").write(str(os.getpid()))
    extra, results, ran = [], [], False
    try:
        r.log("=== 시작", "(재시도)" if a.skip_if_recent else "")
        r.sync()
        for name, loc_file, out_file in SETS:
            if not os.path.exists(os.path.join(REPO, loc_file)):
                continue
            code, out = r.collect(a.skip_if_recent, loc_file, out_file)
            results.append((name, out_file, code))
            if code == 0 and "최근 수집" in out:
                continue
            ran = True
        if ran:
            r.push([s[2] for s in SETS])
        try:
            code = r.collect_fir(all(c == 0 for _, _, c in results), not ran)
            if code is not None:
                ran = True
        except Exception as ex:
            r.log("공역 오류", traceback.format_exc()[-800:])
            extra.append("[공역] " + str(ex)[:300])
            code, ran = None, True
        # 이번에 건너뛰었어도 마지막 결과 상태로 알림 판단(문제가 남았는데 "정상화"로 바뀌지 않게)
        if os.path.exists(os.path.join(REPO, FIR_SET[2])):
            results.append((FIR_SET[0], FIR_SET[2], code))
    except Exception as ex:
        r.log("오류", traceback.format_exc()[-800:])
        extra.append(str(ex)[:300])
        ran = True
    finally:
        try:
            if ran:
                r.notify(r.problems(results, extra))
        finally:
            os.remove(lock)
            r.log("=== 끝")


if __name__ == "__main__":
    main()
