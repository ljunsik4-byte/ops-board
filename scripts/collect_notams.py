"""노선 공항·FIR NOTAM 자동 수집 (국토부 항공정보통합관리 AIM 공개 검색).
- 대상: data/notam-locations.json 의 locations
- 비행계획·RLS 영향 NOTAM만(notam_impact.py) data/auto-notams.json 에 저장
- 사이트가 열릴 때 repoSync 가 src "auto" 로 병합(보라색 '자동' 표시)
출처: 국토교통부 항공정보통합관리(aim.koca.go.kr). 공식 Open API가 아니므로 호출은 최소한으로(3시간마다, 공항당 몇 번).
운항 판단은 반드시 공식 채널(담당자 공지·브리핑)로 재확인.
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from notam_impact import impact

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOC_FILE = os.path.join(ROOT, "data", "notam-locations.json")
OUT_FILE = os.path.join(ROOT, "data", "auto-notams.json")
URL = "https://aim.koca.go.kr/xNotam/searchValidNotam.do?ibpage={}"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ops-board-notam/1.0)",
    "Referer": "https://aim.koca.go.kr/xNotam/index.do?type=search2&language=ko_KR",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}
IATA = {"RKPK": "PUS", "RKSI": "ICN", "RKSS": "GMP", "RKPC": "CJU", "RKPU": "USN"}


def fetch(loc, now):
    end = now + timedelta(days=3)
    form = [("sch_series", ""), ("search_type", "V"), ("sch_snow_series", ""), ("sch_select", ""),
            ("sch_inorout", "D" if loc.startswith("RK") else "I"),
            ("sch_from_date", now.strftime("%Y-%m-%d")), ("sch_from_time", now.strftime("%H%M")),
            ("sch_to_date", end.strftime("%Y-%m-%d")), ("sch_to_time", end.strftime("%H%M")),
            ("sch_series", ""), ("sch_notam_no", ""), ("sch_elevation_min", ""), ("sch_elevation_max", ""),
            ("sch_airport", loc), ("sch_full_text", "")]
    body = urllib.parse.urlencode(form).encode()
    rows, page = [], 1
    while page <= 20:
        for attempt in range(2):  # 시간 초과·인증서 체인 오류가 가끔 있어 재시도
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
    """YYMMDDHHMM(EST) -> 'YYYY-MM-DDTHH:MM', PERM -> ''"""
    m = re.match(r"(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})", str(v or ""))
    return "" if not m else "20%s-%s-%sT%s:%s" % m.groups()


def clean(full):
    """AFTN 헤더(GG ..., 시각+발신처) 줄과 \r 제거"""
    lines = [l.strip() for l in str(full or "").replace("\r", "").split("\n")]
    while lines and (re.match(r"^(GG|FF|DD|SS)\s+[A-Z]{8}", lines[0]) or re.match(r"^\d{6}\s+[A-Z]{8}$", lines[0])):
        lines.pop(0)
    return "\n".join(l for l in lines if l)


def entry(x, loc, fir):
    full = clean(x.get("FULL_TEXT"))
    ok, why = impact(full or ("E)" + str(x.get("ECODE") or "")), fir)
    if not ok:
        return None
    no = str(x.get("NOTAM_NO") or "").strip()
    e = re.sub(r"\s+", " ", str(x.get("ECODE") or full.split("E)", 1)[-1])).strip()
    est = "EST" in str(x.get("EFFECTIVEEND") or "")
    return {
        "type": "notam", "src": "auto", "sid": "auto-%s-%s" % (loc, no), "no": no, "apts": [loc],
        "from": ts(x.get("EFFECTIVESTART")), "to": ts(x.get("EFFECTIVEEND")),
        "title": ("%s %s" % (IATA.get(loc, loc), e))[:110],
        "body": full + ("\n(C) EST)" if est else "") + "\n\n[자동 수집: 국토부 AIM · 영향: %s]" % why,
    }


def probe(loc):
    """접속 확인용: 한 공항, 한 번만 요청하고 결과만 출력(파일은 안 바꿈)"""
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    end = now + timedelta(days=3)
    form = [("sch_series", ""), ("search_type", "V"), ("sch_snow_series", ""), ("sch_select", ""),
            ("sch_inorout", "D" if loc.startswith("RK") else "I"),
            ("sch_from_date", now.strftime("%Y-%m-%d")), ("sch_from_time", now.strftime("%H%M")),
            ("sch_to_date", end.strftime("%Y-%m-%d")), ("sch_to_time", end.strftime("%H%M")),
            ("sch_series", ""), ("sch_notam_no", ""), ("sch_elevation_min", ""), ("sch_elevation_max", ""),
            ("sch_airport", loc), ("sch_full_text", "")]
    t = time.time()
    try:
        req = urllib.request.Request(URL.format(1), data=urllib.parse.urlencode(form).encode(), headers=HEADERS, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            j = json.loads(r.read().decode("utf-8", "replace"))
        print("PROBE OK", loc, "total", j.get("Total"), "rows", len(j.get("DATA") or []), "%.1fs" % (time.time() - t))
    except Exception as ex:
        print("PROBE FAIL", loc, str(ex)[:150], "%.1fs" % (time.time() - t))
        sys.exit(1)


def main():
    if os.environ.get("PROBE"):
        return probe(os.environ["PROBE"].upper())
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    cfg = json.load(open(LOC_FILE))
    locs, firs = [x.upper().strip() for x in cfg["locations"]], set(cfg.get("firs", []))
    try:
        prev = json.load(open(OUT_FILE)).get("entries", [])
    except Exception:
        prev = []
    got, ok_locs, fail = {}, set(), []
    t0 = time.time()
    for loc in locs:
        if time.time() - t0 > 25 * 60:  # 전체 25분 넘으면 나머지는 이전 데이터 유지
            fail.append("%s: 시간 부족으로 이번엔 건너뜀" % loc)
            continue
        try:
            for x in fetch(loc, now):
                e = entry(x, loc, loc in firs)
                if e and e["no"]:
                    got[e["sid"]] = e
            ok_locs.add(loc)
        except Exception as ex:
            fail.append("%s: %s" % (loc, str(ex)[:120]))
        time.sleep(5)  # 공항 사이 5초: 서버 부담 최소화(12/14 접속 차단 재발 방지)
    nowiso = now.strftime("%Y-%m-%dT%H:%M")
    for p in prev:  # 이번에 성공한 공항인데 목록에서 빠진 NOTAM은 취소·만료로 보고 종료 처리
        if p["sid"] in got:
            continue
        loc0 = (p.get("apts") or [""])[0]
        if loc0 not in locs or not impact(clean(p["body"].split("\n\n[자동 수집")[0]), loc0 in firs)[0]:
            # 수집 대상·기준에서 빠진 것(공역 NOTAM 등)은 종료 처리 → 이미 사이트에 들어간 것도 종료로 바뀜. 3일 뒤 삭제
            if not p.get("to") or p["to"] > nowiso:
                p = dict(p, to=nowiso, body=p["body"] + "\n(수집 대상에서 제외됨)")
            if p["to"] >= (now - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M"):
                got[p["sid"]] = p
            continue
        loc = (p.get("apts") or [""])[0]
        if loc not in ok_locs:
            got[p["sid"]] = p  # 조회 실패한 공항은 그대로 유지
            continue
        if not p.get("to") or p["to"] > nowiso:
            p = dict(p, to=nowiso, body=p["body"] + "\n(%sZ 수집 시 목록에서 빠짐: 취소·만료 추정)" % nowiso.replace("T", " "))
        if p["to"] >= (now - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M"):
            got[p["sid"]] = p
    prev_upd = ""
    try:
        prev_upd = json.load(open(OUT_FILE)).get("updated", "")
    except Exception:
        pass
    out = {"source": "국토교통부 항공정보통합관리(aim.koca.go.kr) 공개 검색", "updated": (nowiso + "Z") if ok_locs else prev_upd,  # 한 곳도 못 받았으면 최근 수집 시각 유지
           "ok": sorted(ok_locs), "failed": fail,
           "entries": sorted(got.values(), key=lambda e: (e["apts"][0], e["no"]))}
    old = json.dumps({k: v for k, v in (json.load(open(OUT_FILE)) if os.path.exists(OUT_FILE) else {}).items() if k != "updated"}, sort_keys=True, ensure_ascii=False)
    new = json.dumps({k: v for k, v in out.items() if k != "updated"}, sort_keys=True, ensure_ascii=False)
    if old != new or not os.path.exists(OUT_FILE):
        json.dump(out, open(OUT_FILE, "w"), ensure_ascii=False, indent=1)
    print("ok", len(ok_locs), "failed", len(fail), "entries", len(out["entries"]))
    for f in fail:
        print("FAIL", f)
    if not ok_locs:
        sys.exit(1)


if __name__ == "__main__":
    main()
