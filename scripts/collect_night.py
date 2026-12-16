"""야간 노선 특이 NOTAM 자동 수집 (국토부 항공정보통합관리 AIM 공개 검색).
- 대상: data/night-locations.json 의 locations (야간 노선의 출발·도착·교체공항, FIR 제외)
- 특이 NOTAM 4종만(night_filter.py) data/night-notams.json 에 저장 → 사이트가 직접 읽어 대시보드 공항 칸 아래에 보라색 '자동'으로 표시
  (메일 NOTAM 저장소(Supabase)에는 넣지 않음)
- 공식 Open API가 아니므로 호출 최소화: 6시간마다, 공항 사이 5초, 페이지 사이 3초
운항 판단은 반드시 공식 채널(담당자 공지·브리핑)로 재확인.
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from night_filter import category

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOC_FILE = os.path.join(ROOT, "data", "night-locations.json")
OUT_FILE = os.path.join(ROOT, "data", "night-notams.json")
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
    body, rows, page = form(loc, now), [], 1
    while page <= 20:
        for attempt in range(2):
            try:
                req = urllib.request.Request(URL.format(page), data=body, headers=HEADERS, method="POST")
                with urllib.request.urlopen(req, timeout=30) as r:
                    j = json.loads(r.read().decode("utf-8", "replace"))
                break
            except Exception:
                if attempt == 1:
                    raise
                time.sleep(6)
        data = j.get("DATA") or []
        rows += data
        total = int(j.get("Total") or len(rows))
        if not data or len(rows) >= total:
            break
        page += 1
        time.sleep(3)
    return [x for x in rows if str(x.get("LOCATION", "")).upper() in (loc, "")] or rows


def ts(v):
    m = re.match(r"(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})", str(v or ""))
    return "" if not m else "20%s-%s-%sT%s:%s" % m.groups()


def clean(full):
    lines = [l.strip() for l in str(full or "").replace("\r", "").split("\n")]
    while lines and (re.match(r"^(GG|FF|DD|SS)\s+[A-Z]{8}", lines[0]) or re.match(r"^\d{6}\s+[A-Z]{8}$", lines[0])):
        lines.pop(0)
    return "\n".join(l for l in lines if l)


def entry(x, loc):
    full = clean(x.get("FULL_TEXT"))
    cat = category(full or ("E)" + str(x.get("ECODE") or "")))
    if not cat:
        return None
    no = str(x.get("NOTAM_NO") or "").strip()
    e = re.sub(r"\s+", " ", str(x.get("ECODE") or full.split("E)", 1)[-1])).strip()
    return {"loc": loc, "no": no, "cat": cat, "from": ts(x.get("EFFECTIVESTART")), "to": ts(x.get("EFFECTIVEEND")),
            "est": "EST" in str(x.get("EFFECTIVEEND") or ""), "d": str(x.get("DCODE") or "").strip()[:200],
            "e": e[:300], "full": full[:3000]}


def main():
    if os.environ.get("PROBE"):
        loc = os.environ["PROBE"].upper()
        now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        rows = fetch(loc, now)
        got = [entry(x, loc) for x in rows]
        print("PROBE", loc, "rows", len(rows), "special", len([g for g in got if g]))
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
    got, ok, fail, t0 = [], [], [], time.time()
    for loc in (only or locs):
        if time.time() - t0 > 20 * 60:
            fail.append("%s: 시간 부족으로 이번엔 건너뜀" % loc)
            continue
        try:
            got += [e for e in (entry(x, loc) for x in fetch(loc, now)) if e and e["no"]]
            ok.append(loc)
        except Exception as ex:
            fail.append("%s: %s" % (loc, str(ex)[:120]))
        time.sleep(5)
    # 조회 실패한 공항은 이전 결과 유지
    got += [e for e in prev.get("entries", []) if e.get("loc") in locs and e.get("loc") not in ok]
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
    out = {"source": "국토교통부 항공정보통합관리(aim.koca.go.kr) 공개 검색", "updated": (nowiso + "Z") if ok else prev.get("updated", ""),
           "locations": locs, "ok": ok, "failed": fail, "entries": uniq}
    strip = lambda d: json.dumps({k: v for k, v in d.items() if k != "updated"}, sort_keys=True, ensure_ascii=False)
    # 수집에 성공하면 내용이 같아도 updated(최근 수집 시각)를 갱신 → 대시보드 시각 정확, 47분 예비 실행이 건너뜀(AIM 연속 호출 차단 방지)
    if strip(out) != strip(prev) or not os.path.exists(OUT_FILE) or (ok and prev.get("updated", "") != out["updated"]):
        json.dump(out, open(OUT_FILE, "w"), ensure_ascii=False, indent=1)
    print("ok", len(ok), "failed", len(fail), "entries", len(uniq))
    for f in fail:
        print("FAIL", f)
    if locs and not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
