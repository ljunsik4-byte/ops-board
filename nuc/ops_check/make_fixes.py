"""받아 둔 공개 자료(fixsrc 폴더)로 fixes_*.csv, airways_*.csv를 만듦. 좌표 파일은 이 PC에만 두고 저장소에 올리지 않음.
  fixes_open.csv, airways_open.csv  각국 공식 AIP와 FAA 자료에서 옮긴 것 (name,lat,lon,src,date / awy,seq,name,lat,lon,src,date)
  waypoints_jp_YYYY-MM-DD.csv       github.com/tmkcfadc19140305/waypoints-db 의 그 날짜 waypoints.csv (일본 AIP ENR 4.3)
  fix.dat, awy.dat            FlightGear fgdata Navaids의 압축 안 된 원문 (2013.10, 다른 자료에 없는 지점만 쓰임)
  airports.csv                      OurAirports
python make_fixes.py [자료 폴더] [출력 폴더]"""
import csv, glob, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
FG = "2013-10-17"


def near(la, lo): return -15 < la < 55 and 90 < lo < 160


def save(out, name, head, rows):
    rows = sorted(set(rows)); p = os.path.join(out, name)
    with open(p + ".new", "w", encoding="utf-8", newline="") as f: w = csv.writer(f); w.writerow(head.split(",")); w.writerows(rows)
    os.replace(p + ".new", p); print(name, len(rows))


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f: yield from csv.DictReader(f)


def dat(p):
    with open(p, encoding="latin-1") as f: yield from (l.split() for l in f)


def main(src, out):
    F, A, has = "name,lat,lon,src,date", "awy,a,b,date", lambda n: os.path.exists(os.path.join(src, n))
    if has("fixes_open.csv"):
        save(out, "fixes_open.csv", F, [(r["name"], r["lat"], r["lon"], r["src"], r["date"]) for r in read(os.path.join(src, "fixes_open.csv")) if near(float(r["lat"]), float(r["lon"]))])
    if has("airways_open.csv"):  # 번호가 이어진 지점끼리만 이웃으로 봄
        L, old = [], None
        for r in read(os.path.join(src, "airways_open.csv")):
            if old and (old["awy"], old["src"]) == (r["awy"], r["src"]) and int(r["seq"]) == int(old["seq"]) + 1: L.append((r["awy"], old["name"], r["name"], r["date"]))
            old = r
        save(out, "airways_open.csv", A, L)
    jp = sorted(glob.glob(os.path.join(src, "waypoints_jp_*.csv")))
    if jp:
        d = jp[-1][-14:-4]
        save(out, "fixes_jp.csv", F, [(r["code"], r["lat_dd"], r["lon_dd"], "AIP JP(waypoints-db)", d) for r in read(jp[-1]) if re.fullmatch("[A-Z]{5}", r["code"] or "") and r["lat_dd"]])
    old = set()
    if has("fix.dat"):
        for t in dat(os.path.join(src, "fix.dat")):
            if len(t) == 3 and re.fullmatch("[A-Z]{5}", t[2]) and re.match(r"-?\d", t[0]) and near(float(t[0]), float(t[1])): old.add((t[2], t[0], t[1], "FlightGear 2013.10", FG))
    if has("awy.dat"):
        L = []
        for t in dat(os.path.join(src, "awy.dat")):
            if len(t) != 10 or not all(near(float(t[i]), float(t[i + 1])) for i in (1, 4)): continue
            for i in (0, 3):
                if re.fullmatch("[A-Z]{5}|[A-Z]{2,3}", t[i]): old.add((t[i], t[i + 1], t[i + 2], "FlightGear 2013.10", FG))
            L += [(n, t[0], t[3], FG) for n in t[9].split("-")]
        save(out, "airways_fg2013.csv", A, L)
    if old: save(out, "fixes_fg2013.csv", F, old)
    if has("airports.csv"):
        p = os.path.join(src, "airports.csv"); d = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(p)))
        save(out, "fixes_airports.csv", F, [(c, r["latitude_deg"], r["longitude_deg"], "OurAirports", d) for r in read(p) for c in [r["icao_code"] or r["ident"]] if re.fullmatch("[A-Z]{4}", c) and r["type"] in ("large_airport", "medium_airport") and near(float(r["latitude_deg"]), float(r["longitude_deg"]))])


if __name__ == "__main__": main(*(sys.argv[1:] + [os.path.join(HERE, "fixsrc"), HERE][len(sys.argv) - 1:]))
