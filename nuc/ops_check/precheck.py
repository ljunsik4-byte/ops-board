"""검수 기준을 바꾸기 전에 돌리는 사전 점검. 수집된 NOTAM 전체에 예전 코드와 새 코드의 판단을 돌려 달라지는 것을 모두 보여 줌.

python precheck.py <자료 폴더(night-notams.json, day-notams.json)> [예전 chk_check.py]
달라진 줄은 원문과 하나씩 대조하고, 잘못 뜨거나 잘못 빠지는 것이 없을 때만 적용함"""
import json, os, re, sys, types
import chk_check as C

VIEW = {  # 이름: (판단, True일 때의 뜻)
    "최저치가 높아 기상이 좋아도 띄움": lambda M, f: M.high_minima(f),
    "폐쇄·절차라 기상이 좋아도 띄움": lambda M, f: bool(M.WX_KEEP.search(f)),
    "무관한 등화라 뺌": lambda M, f: M.light_only(f),
    "PAR라 뺌": lambda M, f: M.par_only(f),
    "AIP 개정 안내라 뺌": lambda M, f: M.trigger_info(f),
    "누락 점검: 폐쇄": lambda M, f: bool(M.MISS_CLOSE.search(M.body(f))),
    "누락 점검: 등화": lambda M, f: bool(M.MISS_LGT.search(M.body(f))) if hasattr(M, "MISS_LGT") else False,
    "밤에는 기상이 좋아도 띄움": lambda M, f: bool(M.EDGE.search(f)),
    "최저치에 영향이 있는 등화": lambda M, f: bool(M.LIGHT_YES.search(f)),
    "AIP 번호만 적혀 원문 확인": lambda M, f: bool(M.sup_only(f)) if hasattr(M, "sup_only") else False,
    "CAT-2 하향이라 시정·운고로 뺌": lambda M, f: M.cat2_only(f) if hasattr(M, "cat2_only") else False,
    "누락 점검: 절차·운영시간·최저치": lambda M, f: M.kind_of(f) in ("절차", "운영시간", "최저치") if hasattr(M, "kind_of") else False,
    "누락 점검: 접근 중단": lambda M, f: bool(M.MISS_APP.search(M.body(f))),
}
HIDE = ("무관한 등화라 뺌", "PAR라 뺌", "AIP 개정 안내라 뺌")
# 빼는 판단에 걸렸는데 원문에 이런 말이 있으면 잘못 뺐는지 확인
RISK = re.compile(r"\b(?:AD|AP|RWYS?|RUNWAYS?)\b[^.\n]{0,40}\b(?:CLSD|CLOSED|NOT AVBL|NOT AVAILABLE)\b|\bCURFEW\b|\b(?:ILS|LOC|GP)\b[^.\n]{0,40}\bU/S\b|\bMINIM(?:A|UM)\b[^.\n]{0,30}\bCHANGED\b")


def rows(folder):
    A = {}
    def walk(o):
        if isinstance(o, dict) and "no" in o and "loc" in o: A[(o["loc"], o["no"])] = o.get("full") or ""
        elif isinstance(o, (dict, list)):
            for v in o.values() if isinstance(o, dict) else o: walk(v)
    for f in ("night-notams.json", "day-notams.json"):
        with open(os.path.join(folder, f), encoding="utf-8") as r: walk(json.load(r))
    return A


def load(path):
    M = types.ModuleType("chk_old"); M.__file__ = C.__file__
    with open(path, encoding="utf-8") as r: exec(compile(r.read(), path, "exec"), M.__dict__)
    return M


def check(A, old=None):
    """(판단별 건수, 달라진 것, 위험 신호가 있는데 뺀 것)"""
    count, diff, risk = {}, [], []
    for name, fn in VIEW.items():
        for (loc, no), f in sorted(A.items()):
            v = fn(C, f); count[name] = count.get(name, 0) + v
            if old and fn(old, f) != v: diff.append((name, "새로 걸림" if v else "이제 안 걸림", loc, no, C.body(f)))
            if v and name in HIDE and name != "PAR라 뺌" and RISK.search(C.body(f)): risk.append((name, loc, no, C.body(f)))
    return count, diff, risk


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    one = lambda s: re.sub(r"\s+", " ", s)[:300]
    A = rows(sys.argv[1]); count, diff, risk = check(A, load(sys.argv[2]) if len(sys.argv) > 2 else None)
    print("NOTAM %d건" % len(A)); [print("  %s %d" % x) for x in count.items()]
    print("달라진 것 %d건" % len(diff)); [print("  [%s] %s %s %s | %s" % (*x[:4], one(x[4]))) for x in diff]
    print("잘못 뺐는지 확인할 것 %d건" % len(risk)); [print("  [%s] %s %s | %s" % (*x[:3], one(x[3]))) for x in risk]
    raise SystemExit(1 if risk else 0)
