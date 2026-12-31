# Check 탭 자동 검수 (미니PC)
MOD Check 탭에 새 캡처가 올라왔는지 보고, 있으면 오래된 것부터 1건을 검수해 결과를 MOD에 올립니다.

- 위치: `C:\자동화\ops_check` (이 폴더의 파일을 복사. 저장소 사본 안에서 돌리지 않기)
- 로그인: 사용자가 `login.bat`을 한 번 실행. 비밀번호는 저장하지 않고, 로그인 유지 정보는 `session.bin`에 그 Windows 계정에서만 풀리게 암호화해 둠. 저장소에 올리지 않기
- 실행: `pythonw chk_watch.py` (한 번 확인하고 끝남. 1분마다 예약, 이미 돌고 있으면 바로 끝남)
- 종료 코드: 0 정상, 1 검수 실패(MOD에 이유 표시), 2 로그인·접속 문제
- 기록: `logs\YYYY-MM.log`, 알릴 실패는 `alerts\*.json` (텔레그램 전송은 따로)
- 시험: `python chk_watch.py --try 캡처.png --date 20261221_2300` (MOD 로그인 없이, 결과는 `try_result.json`)
- 점검: `python test_watch.py` (가짜 서버와 가짜 Claude)

## 항로에 걸리는 공역 NOTAM
`chk_fir.py`는 검수할 캡처가 없을 때 20분마다 새 공역 수집(`data/fir-notams.json`)이나 바뀐 저장 항로가 있는지 보고, 있으면 항로에 걸리는 위험구역·우회·고도 제한을 골라 MOD(entries owner `__firhit__`)에 저장합니다. 대시보드 "항로 · FIR"이 이것을 읽습니다. 구역은 코드가, 항로 이름이 나온 NOTAM은 Claude가 한 번만 나눕니다. 항로는 로그나 파일에 남기지 않습니다. 점검은 `python test_fir.py`.

## Map 화면 자료
`chk_map.py`는 같은 때(20분마다 확인, 수집이나 항로가 바뀌었을 때만) 좌표로 적힌 공역 NOTAM의 구역 모양과 저장 항로의 지점 좌표를 MOD(entries owner `__firmap__`)에 저장합니다. 사이트의 Map이 이것을 그립니다. 항로와 좌표는 로그나 파일에 남기지 않습니다. Settings 노선에 저장된 공항이 구역에 드는지, 본문에 언급되는지와 SODO 연락 NOTAM도 같이 넣습니다. Settings에서 노선이나 기본 항로가 저장되면(`map.seen`에 마지막 저장 시각) 20분을 기다리지 않고 바로 다시 대조합니다. 점검은 `python test_map.py`.

## NOTAM 자료 고르기
`chk_src.py`는 `C:\자동화\notam_api\merged`의 합친 파일(NMS + AIM, 자동화 프로젝트의 수집기가 약 3분마다 저장)이 있으면 그것을, 없거나 30분 넘게 지났거나 사이트보다 이르면 배포된 사이트 파일을 고릅니다. `chk_fir.py`, `chk_map.py`, `chk_watch.py`가 모두 이것을 씁니다. 공역 파일의 내용이 바뀌면(`src.seen`에 마지막으로 본 값) 20분을 기다리지 않고 바로 다시 대조합니다. 점검은 `python test_src.py`.

## 대시보드에 먼저 보일 공항 NOTAM
`chk_dash.py`는 합친 공항 자료와 배포된 사이트 파일을 비교해, 다른 것만 MOD(entries owner `__firhit__`, kind `ntm`)에 저장합니다. 대시보드가 사이트 파일 위에 덧붙입니다. `dash.seen`에 마지막으로 본 값을 둡니다. 점검은 `python test_dash.py`.

## 검수 뒤에 나온 NOTAM
`chk_late.py`는 검수가 끝나면 그때의 NOTAM(공개 자료)을 `late` 폴더에 두고, 합친 NOTAM 파일이 바뀔 때마다 새로 나온 것만 아직 출발 전인 편과 대조합니다. 편과 알림은 MOD(entries owner `__firhit__`, kind `late`)에만 저장하고 파일이나 로그에 남기지 않습니다. 모두 출발하면 폴더의 자료를 지웁니다. `late` 폴더를 지우면 다음 검수부터 다시 시작합니다. 점검은 `python test_late.py`.

## 분류 못 한 NOTAM과 자료 없음
`chk_unk.py`는 합친 공항·공역 NOTAM이 바뀔 때마다(그대로면 20분마다) 빼도 되는 내용인지 판단하지 못한 것과, 새 SUP·AMDT의 시행을 알리는 TRIGGER NOTAM을 골라 AIS Desk(entries owner `__firhit__`, kind `unk`)에 저장합니다. 기준은 LOGIC_RULES 4-12. 저장된 항로는 대조에만 쓰고 결과·파일·로그에 남기지 않습니다. `unk.seen`에 마지막으로 본 값을 둡니다. 점검은 `python test_unk.py`.

## 자료 백업
`chk_backup.py`는 하루 한 번(04시가 지난 뒤 검수할 캡처가 없을 때) Supabase의 entries, comments, settings를 `C:\자동화\ops_backup\ais-desk_날짜.json.gz`에 저장합니다. 같은 1분 예약과 로그인을 씁니다. 최근 30개와 매달 첫 백업 12개를 남깁니다. 캡처 사진과 미니PC가 다시 만드는 자료(`__firhit__`, `__firmap__`)는 뺍니다. 3번 연속 실패하거나 자료가 절반 넘게 줄면 `alerts`로 알립니다.
되살리기는 `restore.bat`을 실행해 백업, 항목, 방법을 고르고 `yes`를 입력합니다. 직전 자료를 `before-restore_*.json.gz`로 먼저 저장하고, 백업 뒤에 새로 생긴 것은 지우지 않습니다. 사내 자료이니 `ops_backup` 폴더를 저장소나 밖으로 올리지 않습니다. 점검은 `python test_backup.py`.

## 항로 지점 좌표
좌표로 적힌 공역 NOTAM을 항로와 대조할 때 `chk_area.py`가 이 폴더의 아래 파일을 읽습니다. 파일은 미니PC에만 두고 저장소에 올리지 않습니다. 파일이 없으면 이 대조만 빠집니다.

- `fixes_*.csv`: `name,lat,lon,src,date` (십진수 도, 출처, 기준 날짜). 지점, VOR, 공항(ICAO)을 모두 넣음. 같은 지점이 여러 파일에 있으면 기준 날짜가 새로운 것을 씀
- `fixes_company.csv`: 회사 좌표 목록을 받으면 이 이름으로 넣기. 날짜와 관계없이 먼저 씀
- 다시 만들기: 받은 공개 자료를 `fixsrc`에 두고 `python make_fixes.py` (필요한 파일은 스크립트 맨 위). 한국 AIP 등은 배포가 금지되거나 이용 조건이 있으니 이 PC 밖으로 내보내지 않기
- `airways_*.csv`: `awy,a,b,date` (항공로에서 이웃한 두 지점). 없으면 항로에 적힌 지점끼리 직선으로 이음

`chk_sort.py`는 편 시간에 걸리지만 무엇인지 판단하지 못한 NOTAM을 가려냅니다(2026-12-30). 빼도 되는 내용은 `DROP`, 빼면 안 되는 말은 `RISK`, Q코드 대조는 `QBAD`입니다. 결과의 `unk`에 담고, 사용자가 확인한 것은 owner `__xunk__` 줄로 읽어 뺍니다. 미니PC에 올릴 때 이 파일도 함께 올려야 합니다.

기준값(기상, DISC 부족, 커퓨, 구역 대조. EPLD는 2026-12-27부터 쉼, `HOLD`)의 기본값과 범위는 `chk_rule.py`에 있습니다. 사용자가 Check 탭 "검수 기준"에서 저장한 값이 있으면 검수할 때마다 그것을 읽어 씁니다. 기본값을 바꾸면 `index.html`의 `XR_NUM`도 같이 바꿔야 하며 `tests/ci/t_xrule.js`가 둘을 비교합니다.
