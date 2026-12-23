# Check 탭 자동 검수 (미니PC)
MOD Check 탭에 새 캡처가 올라왔는지 보고, 있으면 오래된 것부터 1건을 검수해 결과를 MOD에 올립니다.

- 위치: `C:\자동화\ops_check` (이 폴더의 파일을 복사. 저장소 사본 안에서 돌리지 않기)
- 로그인: 사용자가 `login.bat`을 한 번 실행. 비밀번호는 저장하지 않고, 로그인 유지 정보는 `session.bin`에 그 Windows 계정에서만 풀리게 암호화해 둠. 저장소에 올리지 않기
- 실행: `pythonw chk_watch.py` (한 번 확인하고 끝남. 1분마다 예약, 이미 돌고 있으면 바로 끝남)
- 종료 코드: 0 정상, 1 검수 실패(MOD에 이유 표시), 2 로그인·접속 문제
- 기록: `logs\YYYY-MM.log`, 알릴 실패는 `alerts\*.json` (텔레그램 전송은 따로)
- 시험: `python chk_watch.py --try 캡처.png --date 20261221_2300` (MOD 로그인 없이, 결과는 `try_result.json`)
- 점검: `python test_watch.py` (가짜 서버와 가짜 Claude)

기준값(기상, EXTRA, EPLD, 커퓨)은 `chk_check.py` 맨 위에 있습니다.
