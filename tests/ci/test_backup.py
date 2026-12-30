"""예비 수집 실행 기준 시험: python3 tests/ci/test_backup.py"""
import os, sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import backup_due as B

bad = 0


def ok(name, got, want):
    global bad
    if got != want:
        bad += 1
        print("실패", name, got, want)


def K(s):  # KST "12-31 04:55" → UTC
    return datetime.strptime("2026-" + s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc) - timedelta(hours=9)


U = lambda s: K(s).strftime("%Y-%m-%dT%H:%MZ")
# NUC가 정상이면 언제 시작해도 돌지 않음
t = K("12-20 00:00")
while t < K("12-22 00:00"):
    runs = [K("12-%02d %s" % (d, h)) for d in (18, 19, 20, 21) for h in ("05:13", "16:13")]
    last = max(r for r in runs if r + timedelta(minutes=5) <= t)
    ok("정상 " + str(t), B.due(last.strftime("%Y-%m-%dT%H:%MZ"), t), False)
    t += timedelta(minutes=1)
# 12/31 실제 실행 두 번(NUC 정상): 공항 21:07, 공역 16:13 수집분
ok("00:34 공항", B.due(U("12-30 21:07"), K("12-31 00:34")), False)
ok("00:34 공역", B.due(U("12-30 16:13"), K("12-31 00:34")), False)
ok("04:55 공역", B.due(U("12-30 16:13"), K("12-31 04:55")), False)
# 05:07 회차 실패: 재시도가 끝난 뒤부터 돎
ok("아침 실패 05:47", B.due(U("12-30 16:07"), K("12-31 05:47")), False)
ok("아침 실패 06:17", B.due(U("12-30 16:07"), K("12-31 06:17")), True)
# 16:07 회차 실패
ok("오후 실패 16:47", B.due(U("12-30 05:07"), K("12-30 16:47")), False)
ok("오후 실패 17:17", B.due(U("12-30 05:07"), K("12-30 17:17")), True)
# 예비로 오전에 받은 공역 때문에 NUC 16:07이 공역을 건너뛰면(10시간 기준) 저녁에 다시 받음
ok("공역 건너뜀", B.due(U("12-30 10:41"), K("12-30 18:55")), True)
ok("회차 직전 수집", B.due(U("12-31 04:56"), K("12-31 10:00")), False)
ok("시각 없음", [B.due(None, K("12-31 01:00")), B.due("", K("12-31 01:00")), B.due("x", K("12-31 01:00"))], [True] * 3)
print("실패", bad)
sys.exit(1 if bad else 0)
