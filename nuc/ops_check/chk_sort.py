"""편 시간에 걸리는 NOTAM 중 무엇인지 판단하지 못한 것을 가려냄(사용자 요청 2026-12-30). 표준 라이브러리만.
아는 내용이라 빼도 되는 것(DROP)만 빼고, 모르는 것은 버리지 않음. 뺄 내용이어도 RISK나 Q코드가 폐쇄·중단이면 빼지 않음"""
import re

DROP = [(n, re.compile(p)) for n, p in [
    ("무관한 등화", r"INCURSION WARNING|RUNWAY STATUS LIGHTS|STOP[- ]?BAR|RWY-ENTRANCE-LGT|TKOF-HOLD-LGT|SEQUENCED-FLG|APCH-LGT-BEACON|\bPAPI\b"),
    ("드론·기구 등 활동", r"UNMANNED|\bUA[VS]\b|\bUA VEHICLE|DRONE|BALLOON|\bKITES?\b|FIREWORK|PYROTECH|LASER|SEARCHLIGHT|PARA-?GLD|HANG-?GLD|PARACHUT|\bPJE\b|MODEL ACFT|GLIDER|FOUNTAIN|AERIAL (?:SURVEY|PHOTO)|SMALL VFR ACFT"),
    ("장애물·크레인", r"\bOBST(?:RUCTIONS?|ACLES?)?\b|\bCRANES?\b|SCAFFOLD|HVY EQPT|BUILDING EXIST"),
    ("유도로·주기장", r"\b(?:TWYS?|TAXIWAYS?|TXL|TAXILANES?|APN|APRON|RAMP|STANDS?|SPOTS?|BAY|PARKING|PRKG|GATES?|COMPASS AREA|MOV AREA|MOVEMENT AREA|PUSH-?BACK|TAXI?|TAXIING|GROUND MANEUVERING)\b"),
    ("큰 항공기만 해당", r"NOT AVBL FOR ACFT ICAO CODE LETTER [D-F]\b"),
    ("표지·풍향등", r"MARKING|\bSIGNS?\b|WIND ?SOCK|WIND ?CONE|\bWDI\b"),
    ("조류", r"\bBIRDS?\b"),
    ("SNOWTAM", r"^SNOWTAM"),
    ("취소·목록", r"^CNL|^CHECKLIST|NOTAM CNL|NO LONGER IN FORCE|WILL BE ACTIVATED BY NOTAM"),
    ("VIP 지연 안내", r"\bDLA DUE TO V+IP"),
    ("데이터 출발 허가", r"DATA LINK \(DCL\)"),
    ("VOR·NDB 단독 중단", r"^(?!.*(?:\bIAC\b|PROCEDURE)).*\b(?:VOR|DVOR|VORTAC|NDB)\b.*(?:U/S|LIMITED TO USE|ON TEST|NOT MNT|DATA UNUSABLE)"),
    ("HUD 특별 등급", r"\bHUD\b"),
    ("차트·표기 정정", r"ADDITIONAL INFORMATION|DATABASE CODING|MOCA CHANGED|ADD NEW (?:WAYPOINT|FIX)|HAND AMENDMENT|SHOULD READ|WGS-84|SPEED RESTRICTIONS? CHG|DATE OF CERTIFICATION"),
    ("소방 등급·구조", r"FIRE FIGHTING|\bRFFS?\b|RESCUE"),
    ("정상 안내", r"NML OPS DUE TO NO|OPEN FOR LDG AND TKOF|WHEN THERE ARE NO FLT OPS|\bCHANGED TO: H24"),
]]
# 뺄 내용이어도 이런 말이 있으면 빼지 않음
RISK = re.compile(r"\b(?:AD|AP|ARPT|AERODROME|AIRPORT) (?:IS |WILL BE |TEMPO )*(?:CLSD|CLOSED|NOT AVBL)\b|\b(?:RWYS?|RUNWAYS?) ?(?:\d\d[LRC]?(?:/\d\d[LRC]?)?)?[ ,](?:IS |WILL BE |TEMPO )*(?:CLSD|CLOSED|NOT AVBL|U/S|SUSPEN\w*|NOT USABLE|UNUSABLE)\b(?! FOR (?:ACFT|HUD))"
                  r"|\bDISPLACED THR|\bTHR\w* DISPLACED|\b(?:TORA|TODA|ASDA|LDA)\b.*\d{3,4} ?M?\b|\bNO FUEL|\bFUEL\b[^.]*(?:NOT|U/S|LIMIT|SHORT)|NOT AVBL FOR (?:ALTN|DIVER)|\bCTN (?:WHEN |DRG )?(?:LDG|TKOF|LANDING)|BEGINNING OF RWY|BACKTRACK")
# 원문과 별개로, 활주로·공항·접근시설·절차의 폐쇄·중단으로 분류된 Q코드. 등화(QL..)는 일본이 다른 뜻으로도 써서 보지 않음
QBAD = re.compile(r"Q\)\s*[A-Z]{4}/Q(?:M[RTDS]|FA|I.|P[ADIKMU])(?:LC|LH|AH|AS|AU|AW|LI|LP|LR|LS)(?![A-Z])")


def why(full, b):
    """빼도 되는 이유. 모르겠으면 빈칸. b는 정리한 본문"""
    n = next((n for n, p in DROP if p.search(b)), "")
    if n in ("무관한 등화", "큰 항공기만 해당", "표지·풍향등") and not re.search(r"\b(?:CLSD|CLOSED)\b", b): return n
    return "" if RISK.search(b) or QBAD.search(full or "") else n


def key(loc, b):
    """확인한 NOTAM을 알아보는 이름. 번호가 바뀌어도 내용이 같으면 같고, 활주로나 숫자가 하나라도 다르면 다름"""
    import hashlib
    return "%s:%s" % (loc, hashlib.sha256(re.sub(r"[\s)]+", "", b).encode()).hexdigest()[:20])
