"""노탐 알림용 텔레그램 로그인(한 번만). 기존 telegram_summary·x_summary 세션과 따로 씀."""
import configparser, os, sys
cfg = sys.argv[1] if len(sys.argv) > 1 else r"C:\자동화\notam\config.ini"
c = configparser.ConfigParser(interpolation=None)
c.read(cfg, encoding="utf-8")
from telethon.sync import TelegramClient
sess = os.path.join(os.path.dirname(cfg), c.get("telegram", "session", fallback="notam_alert"))
with TelegramClient(sess, int(c.get("telegram", "api_id")), c.get("telegram", "api_hash")) as cl:
    me = cl.get_me()
    print("로그인 완료:", me.first_name)
    cl.send_message("me", "🔔 [노탐 자동수집] 알림 연결 완료")
input("엔터를 누르면 닫힙니다")
