"""노선 공항 NOTAM 자동 수집 (국토부 항공정보통합관리 AIM 공개 검색).
- 대상: data/night-locations.json 의 locations (야간 노선의 출발·도착·교체공항, FIR 제외)
  (LOC_FILE/OUT_FILE로 주간 목록 data/day-locations.json → data/day-notams.json도 같은 방식)
- 2026-12-21 사용자 요청: 특이 4종 필터를 없애고 조회된 유효 NOTAM 전체를 저장.
  night_filter.py는 분류 표시(cat)로만 씀: 특이 4종이면 그 이름, 아니면 "".
  결과는 Claude 크로스체크용(대시보드 미표시), 메일 NOTAM 저장소(Supabase)에는 넣지 않음.
  조회 방식(공항 수·페이지·간격)은 그대로라 AIM 호출 수는 늘지 않음.
- 2026-12-22 사용자 요청: 노선 경유 FIR(공역)도 같은 방식으로 수집(data/fir-locations.json → data/fir-notams.json).
  AIM 차단 방지로 하루 2번만, 간격을 늘리고(LOC_WAIT·PAGE_WAIT), 오래됨 기준(STALE_HOURS)도 따로 둠.
- 공식 Open API가 아니므로 호출 최소화: 하루 2번(2026-12-30부터), 공항 사이 5초, 페이지 사이 3초
- 2026-12-20: 미니PC(NUC)가 주 수집기(nuc/run_notam.py), GitHub Actions는 예비.
  누락 방지: 요청 3번까지 재시도, 실패 공항은 끝에서 한 번 더 조회, AIM이 아예 응답하지 않으면 일찍 멈추고 이전 결과 유지,
  공항별 마지막 성공 시각(last_ok)과 오래된 공항(stale) 기록.
운항 판단은 반드시 공식 채널(담당자 공지·브리핑)로 재확인.
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from night_filter import category

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 2026-12-21: 같은 수집기로 주간 노선(크로스체크용, 대시보드 미표시)도 수집 → LOC_FILE/OUT_FILE로 목록·결과 파일 지정
LOC_FILE = os.path.join(ROOT, os.environ.get("LOC_FILE") or "data/night-locations.json")
OUT_FILE = os.path.join(ROOT, os.environ.get("OUT_FILE") or "data/night-notams.json")
# 조회 간격(초)과 "오래 못 받음" 기준(시간). 공역(FIR) 수집은 호출 측에서 더 길게 지정
LOC_WAIT = int(os.environ.get("LOC_WAIT") or 5)
PAGE_WAIT = int(os.environ.get("PAGE_WAIT") or 3)
STALE_HOURS = int(os.environ.get("STALE_HOURS") or 15)
MAX_PAGES = 20
# 다 못 받은 곳: {공항·FIR: "받은 건수/전체 건수"} → 말없이 빠지지 않도록 결과 파일에 남기고 NUC가 알림
PARTIAL = {}
URL = "https://aim.koca.go.kr/xNotam/searchValidNotam.do?ibpage={}"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ops-board-notam/1.0)",
    "Referer": "https://aim.koca.go.kr/xNotam/index.do?type=search2&language=ko_KR",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}


def form(loc, now):
    end = now + timedelta(days=3)
    return urllib.parse.urlencode([
        ("sch_series", ""), ("search_type", "V"), ("sch_snow_series", ""), ("sch_select", ""),
        ("sch_inorout", "D" if loc.startswith("RK") else "I"),
        ("sch_from_date", now.strftime("%Y-%m-%d")), ("sch_from_time", now.strftime("%H%M")),
        ("sch_to_date", end.strftime("%Y-%m-%d")), ("sch_to_time", end.strftime("%H%M")),
        ("sch_series", ""), ("sch_notam_no", ""), ("sch_elevation_min", ""), ("sch_elevation_max", ""),
        ("sch_airport", loc), ("sch_full_text", "")]).encode()


def fetch(loc, now):
    body, rows, page, total = form(loc, now), [], 1, 0
    PARTIAL.pop(loc, None)
    while page <= MAX_PAGES:
        for attempt in range(3):
            try:
                req = urllib.request.Request(URL.format(page), data=body, headers=HEADERS, method="POST")
                with urllib.request.urlopen(req, timeout=30) as r:
                    j = json.loads(r.read().decode("utf-8", "replace"))
                break
            except Exception:
                if attempt == 2:
                    raise
                time.sleep((6, 20)[attempt])
        data = j.get("DATA") or []
        rows += data
        total = int(j.get("Total") or len(rows))
        if not data or len(rows) >= total:
            break
        page += 1
        time.sleep(PAGE_WAIT)
    # 조회 중에 NOTAM이 취소돼 몇 건 줄어드는 것은 정상이라 5건 넘게 모자랄 때만 기록
    if total - len(rows) > 5:
        PARTIAL[loc] = "%d/%d" % (len(rows), total)
    return [x for x in rows if str(x.get("LOCATION", "")).upper() in (loc, "")] or rows


def ts(v):
    m = re.match(r"(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})", str(v or ""))
    return "" if not m else "20%s-%s-%sT%s:%s" % m.groups()


def clean(full):
    lines = [l.strip() for l in str(full or "").replace("\r", "").split("\n")]
    while lines and (re.match(r"^(GG|FF|DD|SS)\s+[A-Z]{8}", lines[0]) or re.match(r"^\d{6}\s+[A-Z]{8}$", lines[0])):
        lines.pop(0)
    return "\n".join(l for l in lines if l)


def is_est(full):
    """예정 종료(EST)인지. AIM의 종료 시각 칸에는 EST가 없어 원문 C)항에서 읽음(2027-01-01)"""
    return bool(re.search(r"(?:^|\s)C\)\s*\d+\s*EST", re.split(r"(?:^|\s)E\)", str(full or ""), maxsplit=1)[0]))


def entry(x, loc):
    full = clean(x.get("FULL_TEXT"))
    # 2026-12-21: 전체 NOTAM 저장. cat은 특이 4종 분류(해당 없으면 "")
    cat = category(full or ("E)" + str(x.get("ECODE") or ""))) or ""
    no = str(x.get("NOTAM_NO") or "").strip()
    e = re.sub(r"\s+", " ", str(x.get("ECODE") or full.split("E)", 1)[-1])).strip()
    return {"loc": loc, "no": no, "cat": cat, "from": ts(x.get("EFFECTIVESTART")), "to": ts(x.get("EFFECTIVEEND")),
            "est": is_est(full) or "EST" in str(x.get("EFFECTIVEEND") or ""), "d": str(x.get("DCODE") or "").strip()[:200],
            "e": e[:300], "full": full[:3000]}


# 2026-12-31 사용자 요청: AIM으로 새로 받을 때 NUC가 합쳐 둔 NMS 노탐(src:"faa")이 다시 합칠 때까지 빠지지 않게 남김.
KEEP_FAA_HOURS = 6  # NMS 반영 시각(faa_updated)이 이보다 오래됐으면 취소 여부를 알 수 없어 남기지 않음


def base_no(no):
    m = re.match(r"^([A-Z]*\d{4}/\d\d)", no)
    return m.group(1) if m else no


def same_key(e):
    """번호가 달라도 같은 내용인지(위치·기간·E)항). notam_api/publish.py의 tkey와 같은 기준"""
    s = re.split(r"(?:^|\s)E\)", str(e.get("full") or ""), maxsplit=1)[-1]
    s = re.sub(r"[^A-Z0-9]", "", re.split(r"\n\s*F\)", s)[0].upper())[:2500]
    return (e.get("loc"), e.get("from"), e.get("to"), s)


def keep_faa(prev, aim, locs, now):
    """이전 파일의 NMS 노탐 중 남길 것과 faa_updated. aim = 이번 결과의 AIM 노탐.
    AIM에 같은 번호·같은 내용이 있거나, AIM이 교체·취소했거나, 기간이 끝난 것은 뺌"""
    upd = prev.get("faa_updated")
    try:
        age = now - datetime.strptime(upd, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return [], None
    if age > timedelta(hours=KEEP_FAA_HOURS):
        return [], None
    have, texts = {(e["loc"], base_no(e["no"])) for e in aim}, {same_key(e) for e in aim}
    for e in aim:
        m = re.search(r"NOTAM[CR]\s+([A-Z]?\d{4}/\d\d)", e.get("full") or "")
        if m and e.get("from", "") <= now.strftime("%Y-%m-%dT%H:%M"):
            have.add((e["loc"], m.group(1)))
    out = []
    for e in prev.get("entries", []):
        if e.get("src") != "faa" or e.get("loc") not in locs:
            continue
        est = e.get("est") or is_est(e.get("full"))
        if e.get("to") and not est and e["to"] <= now.strftime("%Y-%m-%dT%H:%M"):
            continue
        if (e["loc"], base_no(e["no"])) not in have and same_key(e) not in texts:
            out.append(e)
    return out, upd


def main():
    if os.environ.get("PROBE"):
        loc = os.environ["PROBE"].upper()
        now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        rows = fetch(loc, now)
        got = [entry(x, loc) for x in rows]
        print("PROBE", loc, "rows", len(rows), "special", len([g for g in got if g and g["cat"]]))
        return
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    if os.environ.get("SKIP_IF_RECENT"):
        try:
            last = datetime.strptime(json.load(open(OUT_FILE)).get("updated", ""), "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
            if now - last < timedelta(minutes=int(os.environ["SKIP_IF_RECENT"])):
                print("최근 수집(%s)이 있어 건너뜀" % last.isoformat())
                return
        except Exception:
            pass
    locs = [x.upper().strip() for x in json.load(open(LOC_FILE)).get("locations", []) if x.strip()]
    # ONLY: 새로 추가한 공항만 수집(나머지는 이전 결과 유지) → AIM 연속 호출 최소화
    only = [x.strip().upper() for x in os.environ.get("ONLY", "").split(",") if x.strip()]
    try:
        prev = json.load(open(OUT_FILE))
    except Exception:
        prev = {}
    got, ok, t0 = [], [], time.time()
    errs = {}
    max_sec = int(os.environ.get("MAX_MINUTES") or 20) * 60

    def run(loc):
        try:
            rows = fetch(loc, now)
        except Exception as ex:
            errs[loc] = str(ex)[:120]
            return False
        got.extend(e for e in (entry(x, loc) for x in rows) if e and e["no"])
        ok.append(loc)
        errs.pop(loc, None)
        return True

    todo = only or locs
    for i, loc in enumerate(todo):
        if time.time() - t0 > max_sec:
            errs.setdefault(loc, "시간 부족으로 이번엔 건너뜀")
            continue
        run(loc)
        # 처음 3곳이 모두 실패하면 AIM 자체 장애로 보고 1분 뒤 한 번 더 확인, 그래도 안 되면 일찍 멈춤(이전 결과 유지)
        if i == 2 and not ok:
            time.sleep(60)
            if not run(todo[0]):
                for rest in todo[3:]:
                    errs.setdefault(rest, "AIM 응답 없음으로 이번엔 건너뜀")
                break
        time.sleep(LOC_WAIT)
    # 실패한 공항은 잠시 쉬었다가 한 번 더 조회
    if ok:
        for wait in (60, 120):
            retry = [l for l in todo if l in errs and l not in ok]
            if not retry or time.time() - t0 > max_sec:
                break
            time.sleep(wait)
            for loc in retry:
                if time.time() - t0 > max_sec:
                    break
                run(loc)
                time.sleep(LOC_WAIT)
    fail = ["%s: %s" % (l, errs[l]) for l in todo if l in errs and l not in ok]
    # 조회 실패한 공항은 이전 결과 유지(NMS 노탐은 아래에서 따로)
    got += [e for e in prev.get("entries", []) if e.get("loc") in locs and e.get("loc") not in ok and e.get("src") != "faa"]
    faa, faa_upd = keep_faa(prev, got, locs, now)
    got += faa
    nowiso = now.strftime("%Y-%m-%dT%H:%M")
    # 처음 수집된 시각(seen): 이전에 있던 NOTAM은 그대로, 새로 잡힌 것만 이번 시각 → 사이트가 신규를 위로 올림
    pm = {e.get("loc", "") + "|" + e.get("no", ""): e for e in prev.get("entries", [])}
    seen, uniq = set(), []
    for e in sorted(got, key=lambda e: (e["loc"], e["no"])):
        k = e["loc"] + "|" + e["no"]
        if k not in seen:
            seen.add(k)
            e["seen"] = pm[k].get("seen", "") if k in pm else (nowiso + "Z" if prev.get("entries") is not None else "")
            uniq.append(e)
    # 공항별 마지막 성공 시각과, 15시간(STALE_HOURS) 넘게 새로 못 받은 공항(stale) → NUC 실행기가 텔레그램으로 알림
    last_ok = {l: v for l, v in (prev.get("last_ok") or {}).items() if l in locs}
    for l in ok:
        last_ok[l] = nowiso + "Z"
    def age_h(v):
        try:
            return (now - datetime.strptime(v, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)).total_seconds() / 3600
        except Exception:
            return 999
    stale = [l for l in locs if age_h(last_ok.get(l, "")) > STALE_HOURS]
    out = {"source": "국토교통부 항공정보통합관리(aim.koca.go.kr) 공개 검색", "updated": (nowiso + "Z") if ok else prev.get("updated", ""),
           "locations": locs, "ok": ok, "failed": fail, "last_ok": last_ok, "stale": stale, "entries": uniq}
    if faa_upd:
        out["faa_updated"] = faa_upd  # NMS 반영 시각은 이전 값 그대로. 새 AIM 자료인지는 updated·last_ok로 구분함
    partial = {l: v for l, v in PARTIAL.items() if l in ok}
    if partial:
        out["partial"] = partial
    strip = lambda d: json.dumps({k: v for k, v in d.items() if k not in ("updated", "last_ok")}, sort_keys=True, ensure_ascii=False)
    # 수집에 성공하면 내용이 같아도 updated(최근 수집 시각)를 갱신 → 대시보드 시각 정확, 47분 예비 실행이 건너뜀(AIM 연속 호출 차단 방지)
    if strip(out) != strip(prev) or not os.path.exists(OUT_FILE) or (ok and prev.get("updated", "") != out["updated"]):
        json.dump(out, open(OUT_FILE, "w"), ensure_ascii=False, indent=1)
    print("ok", len(ok), "failed", len(fail), "entries", len(uniq), "special", len([e for e in uniq if e.get("cat")]))
    for f in fail:
        print("FAIL", f)
    if locs and not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
