"""GitHub 예비 수집(night-notams.yml)이 지금 돌아야 하는지 정함. AIM에는 접속하지 않음.
- NUC의 본 수집은 KST 05:07·16:07, 재시도는 :37. 재시도까지 끝났을 시각(GRACE)이 지났는데도
  그 회차의 결과가 사이트 파일에 없을 때만 돎.
- 예약은 실제로 몇 시간씩 늦게 시작하므로(2~8시간) "몇 분 안에 결과가 있으면 건너뜀"으로는 NUC가 정상이어도 돌게 됨(2026-12-31 00:34, 04:55).
출력(GITHUB_OUTPUT 형식): night=true|false, day=…, fir=…
"""
import json, os, sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ("night", "day", "fir")
SLOTS = ((20, 7), (7, 7))        # UTC. KST 05:07, 16:07
GRACE = timedelta(minutes=70)    # 본 실행과 재시도가 끝나기를 기다리는 시간 → KST 06:17, 17:17부터 판단
EARLY = timedelta(hours=3)       # 회차 직전에 받은 것도 그 회차로 인정


def slot(now):
    """결과가 이미 있어야 하는 가장 최근 회차"""
    days = [now.date() - timedelta(days=d) for d in (0, 1)]
    c = [datetime(d.year, d.month, d.day, h, m, tzinfo=timezone.utc) for d in days for h, m in SLOTS]
    return max(t for t in c if t + GRACE <= now)


def due(updated, now):
    try:
        t = datetime.strptime(updated, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return True  # 결과가 없거나 시각을 모르면 받음
    return t < slot(now) - EARLY


def main():
    now = datetime.now(timezone.utc)
    # 직접 실행(workflow_dispatch)이면 공항은 늘 받음. 공역은 AIM 차단 방지로 늘 기준을 따름
    force = os.environ.get("FORCE") == "true"
    for f in FILES:
        try:
            with open(os.path.join(ROOT, "data", f + "-notams.json"), encoding="utf-8") as fp:
                upd = json.load(fp).get("updated")
        except (OSError, ValueError, AttributeError):
            upd = None
        go = (force and f != "fir") or due(upd, now)
        print("%s=%s" % (f, "true" if go else "false"))
        print("%s: 최근 수집 %s, 기준 회차 %s → %s" % (f, upd, slot(now).strftime("%Y-%m-%dT%H:%MZ"), "수집" if go else "건너뜀"), file=sys.stderr)


if __name__ == "__main__":
    main()
