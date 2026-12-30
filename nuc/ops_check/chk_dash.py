"""대시보드의 공항 특이 NOTAM을 사이트 배포 전에 보이게 하는 자료(2026-12-30 사용자 요청).
NUC의 합친 공항 자료(chk_src.DIR의 night, day)와 배포된 사이트 파일을 비교해, 사이트에 없거나 내용이 다른 NOTAM과 사이트에만 남은(취소된) 번호를 Supabase 한 줄에 저장함. 화면은 사이트 파일 위에 이것을 덧붙임(index.html fastMix).
행은 owner "__firhit__"에 kind "ntm"으로 둠. 팀 공용 계정의 읽기 규칙이 owner별이라 같은 owner를 쓰고, 항로 대조 결과(kind 없음)와는 kind로 구분함. 내용은 공개된 NOTAM뿐"""
import json, os, time
import chk_src as N

SETS, AGAIN, MAX = ("night", "day"), 3600, 400   # AGAIN: 덧붙일 것이 남아 있으면 이 간격으로 다시 저장(화면은 2시간 지난 것을 쓰지 않음)
SAME = ("full", "from", "to", "est", "d")


def diff(mine, site):
    """사이트 파일에 덧붙일 것 {add, gone}. 사이트가 더 새것이면 None"""
    if not mine or any((mine.get(k) or "") < (site.get(k) or "") for k in ("updated", "faa_updated")): return None
    key = lambda e: (e["loc"], e["no"]); old = {key(e): e for e in site["entries"]}; new = {key(e) for e in mine["entries"]}
    add = [e for e in mine["entries"] if key(e) not in old or any((old[key(e)].get(k) or "") != (e.get(k) or "") for k in SAME)]
    return {"updated": mine["updated"], "faa": mine["faa_updated"], "add": add, "gone": ["%s:%s" % k for k in old if k not in new]}


def tick(mod, site, mark, log, now=None):
    """1분마다 부름. 파일이 그대로면 아무것도 읽지 않음. 실패하면 다음 1분에 다시 하고, 기록은 처음 한 번만"""
    now = now or time.time(); st = {}
    try:
        with open(mark, encoding="utf-8") as f: st = json.load(f)
    except (OSError, ValueError): pass
    def save(**k):
        st.update(k)
        with open(mark, "w", encoding="utf-8") as f: json.dump(st, f)
    try:
        def mt(k):
            try: return os.stat(os.path.join(N.DIR, k + "-notams.json")).st_mtime_ns
            except OSError: return 0
        t = [mt(k) for k in SETS]; again = st.get("n") and now - st.get("at", 0) >= AGAIN
        if t == st.get("t") and not again and not st.get("fail"): return 0
        J = {k: N.local(k, now) for k in SETS}; sig = [J[k] and N.sig(J[k]) + J[k]["updated"] for k in SETS]
        if sig == st.get("sig") and not again and not st.get("fail"): save(t=t); return 0
        if not any(J.values()) and not st.get("n"): save(t=t, sig=sig, fail=0); return 0   # 합친 자료도, 전에 덧붙인 것도 없음
        D = {k: diff(J[k], site(k)) if J[k] else None for k in SETS}; n = sum(len(d["add"]) + len(d["gone"]) for d in D.values() if d)
        if n > MAX: log("대시보드 NOTAM: 사이트와 다른 것이", n, "건이라 덧붙이지 않음"); D, n = dict.fromkeys(SETS), 0
        rows = mod.get({"select": "id,kind:data->>kind", "data->>owner": "eq.__firhit__", "order": "created_at"}); rid = next((r["id"] for r in rows if r.get("kind") == "ntm"), None)
        if n or st.get("n") or st.get("fail"):
            mod.save_row(rid, {"owner": "__firhit__", "kind": "ntm", "title": "사이트에 올라가기 전의 공항 NOTAM", "img": "-", "at": str(int(now)), "body": json.dumps({"at": int(now), "sets": D}, ensure_ascii=False, separators=(",", ":"))})
            log("대시보드 NOTAM", n, "건 먼저 표시")
        save(t=t, sig=sig, n=n, at=now, fail=0); return 1
    except Exception as e:
        if not st.get("fail"): log("대시보드 NOTAM 저장 실패", type(e).__name__, getattr(e, "code", "") or "")
        save(fail=1); return 0
