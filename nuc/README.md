# 미니PC(NUC) 노탐 자동수집

NUC가 노선 공항 NOTAM의 **주 수집기**입니다(2026-12-21부터 특이 4종이 아니라 전체 NOTAM 저장). GitHub Actions는 NUC가 꺼졌을 때만 도는 예비 실행입니다.

| 작업(작업 스케줄러) | 시각(KST) | 하는 일 |
|---|---|---|
| NOTAM_Collect | 05:07 · 16:07 | 최신 main 받기 → 야간(night-notams.json)·주간(day-notams.json, 크로스체크 전용) 수집 → 바뀌면 커밋·푸시 |
| NOTAM_Collect_Retry | 05:37 · 16:37 | 최근 60분 안에 성공한 수집이 없을 때만 다시 수집 |

- 공역(FIR, `data/fir-locations.json` → `fir-notams.json`): 공항 결과를 올린 뒤 60초 쉬고 따로 수집. 10시간 안에 받았으면 건너뛰므로 보통 05:07·16:07 두 번만 돎. 공항 수집이 실패한 때는 돌지 않고, 공역이 실패해도 공항 결과에는 영향 없음.
- 2026-12-30부터 `C:\자동화\notam_api`(저장소 밖)가 NMS 노탐을 약 3분마다 받아 이 세 파일에 합쳐 올림(바뀐 때만, 30분에 한 번까지). NMS에만 있던 것은 항목에 `src:"faa"`, 합친 시각은 맨 위 `faa_updated`. `updated`·`last_ok`·`stale`은 AIM 수집 기준 그대로. AIM 수집이 파일을 새로 쓰면 곧바로 다시 합침.
- 폴더: `C:\자동화\notam\` (설정 `config.ini`, 로그 `logs\YYYY-MM.log`, 상태 `state.json`, 텔레그램 세션 `notam_alert.session`), 저장소 사본 `C:\자동화\notam\ops-board\`
- 비밀값(GitHub 토큰, 텔레그램 api)은 `config.ini`에만. 저장소에 올리지 않음.
- 알림(텔레그램 저장된 메시지): 전체 수집 실패, 15시간 넘게 못 받은 공항, 마지막 수집 15시간 초과, 푸시 실패(토큰 만료 등). 같은 문제는 한 번만, 풀리면 "정상화".
- 수동 실행: `py nuc\run_notam.py` / 알림 시험: `py nuc\run_notam.py --test-alert`
