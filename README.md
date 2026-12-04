# ops-board

My Ops Desk 웹사이트. 화면 코드와 공개 운항 정보(AIRAC 정리, data/entries.json)만 들어 있습니다.

- data/entries.json: 정리된 NOTAM·공지·교체공항 항목. 로그인하면 계정 저장소로 자동 병합됩니다(이미 있거나 지운 항목은 건너뜀).
- 연락처·이메일은 넣지 않고, 이름은 가운데 글자를 X로 가립니다.
- 코멘트와 직접 등록한 내용은 로그인한 본인만 읽을 수 있는 Supabase 저장소에 저장됩니다.
