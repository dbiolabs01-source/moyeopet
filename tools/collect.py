#!/usr/bin/env python3
"""모여펫 수집기: 공공데이터포털에서 반려동물 업체·장소를 받아 화면용 data/*.json 을 만든다.
GitHub Actions 가 매일 새벽 이 파일을 돌려 자료를 새로 고친다(.github/workflows/update-data.yml).

실행:  python3 tools/collect.py            (전부 새로 받고 만들기)
       python3 tools/collect.py hospital   (한 종류만 새로 받고 만들기)
       python3 tools/collect.py rebuild    (받지 않고 원본에서 다시 만들기)
키: 환경변수 DATA_GO_KR_KEY (GitHub 저장소 비밀값) → 없으면 모여펫 폴더의 .env. 키는 화면·기록에 찍지 않는다.
원본 보관: 환경변수 RAW_DIR → 없으면 모여펫/data/raw (내 컴퓨터) → 없으면 저장소 안 .raw (올리지 않음).
외부 패키지 없이 돈다.
"""
import glob, json, math, os, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 저장소(web) 폴더
HOME = os.path.dirname(ROOT)                                          # 모여펫 폴더 (내 컴퓨터에서만 의미 있음)
RAW = os.path.abspath(os.environ.get("RAW_DIR") or (
    os.path.join(HOME, "data", "raw") if os.path.isdir(os.path.join(HOME, "data", "raw")) else os.path.join(ROOT, ".raw")))

# 행정안전부 인허가 서비스: 종류 코드 -> (주소 이름, 화면에 보일 이름)
MOIS = {
    "hospital": ("animal_hospitals", "동물병원"),
    "grooming": ("pet_grooming", "미용"),
    "boarding": ("animal_boarding", "호텔·유치원"),
    "transport": ("animal_transport", "펫택시"),
    "pharmacy": ("animal_pharmacies", "동물약국"),
    "cremation": ("animal_cremation", "장례"),
    "exhibition": ("animal_exhibition", "펫카페·전시"),
}
TOUR_TYPES = {"12": "관광지", "14": "문화시설", "15": "축제·행사", "28": "레포츠",
              "32": "숙박", "38": "쇼핑", "39": "음식점"}


def load_key():
    k = os.environ.get("DATA_GO_KR_KEY", "").strip()
    if k:
        return k
    env = os.path.join(HOME, ".env")
    if os.path.exists(env):
        for line in open(env, encoding="utf-8"):
            if line.startswith("DATA_GO_KR_KEY="):
                return line.split("=", 1)[1].strip()
    sys.exit("공공데이터 키(DATA_GO_KR_KEY)가 없습니다. GitHub 저장소 비밀값에 넣어 주세요.")


def get_json(url, params, tries=5):
    full = url + "?" + urllib.parse.urlencode(params)
    for t in range(tries):
        try:
            with urllib.request.urlopen(full, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # 서버가 자주 늦게 답해서 몇 번 더 시도한다
            err = e
            time.sleep(2 * (t + 1))
    raise RuntimeError(f"{url} 실패: {err}")


# ---- 좌표 변환: 인허가 데이터의 좌표(EPSG:5174, 베셀 타원체 중부원점) -> 지도용 위도·경도(WGS84)
def tm5174_to_wgs84(x, y):
    a, f = 6377397.155, 1 / 299.1528128
    e2 = 2 * f - f * f
    lat0, lon0 = math.radians(38.0), math.radians(127.0028902777778)
    x0, y0, k0 = 200000.0, 500000.0, 1.0

    def meridian(p):
        e4, e6 = e2 * e2, e2 ** 3
        return a * ((1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * p
                    - (3 * e2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * math.sin(2 * p)
                    + (15 * e4 / 256 + 45 * e6 / 1024) * math.sin(4 * p)
                    - (35 * e6 / 3072) * math.sin(6 * p))

    m = meridian(lat0) + (y - y0) / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2 * e2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
          + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
          + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    ep2 = e2 / (1 - e2)
    c1 = ep2 * math.cos(p1) ** 2
    t1 = math.tan(p1) ** 2
    n1 = a / math.sqrt(1 - e2 * math.sin(p1) ** 2)
    r1 = a * (1 - e2) / (1 - e2 * math.sin(p1) ** 2) ** 1.5
    d = (x - x0) / (n1 * k0)
    lat = p1 - (n1 * math.tan(p1) / r1) * (
        d * d / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 * c1 - 9 * ep2) * d ** 4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1 * t1 - 252 * ep2 - 3 * c1 * c1) * d ** 6 / 720)
    lon = lon0 + (d - (1 + 2 * t1 + c1) * d ** 3 / 6
                  + (5 - 2 * c1 + 28 * t1 - 3 * c1 * c1 + 8 * ep2 + 24 * t1 * t1) * d ** 5 / 120) / math.cos(p1)

    # 베셀 -> WGS84 (국내에서 쓰는 7매개변수)
    n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
    X = n * math.cos(lat) * math.cos(lon)
    Y = n * math.cos(lat) * math.sin(lon)
    Z = n * (1 - e2) * math.sin(lat)
    sec = math.pi / (180 * 3600)
    rx, ry, rz, s = 1.16 * sec, -2.31 * sec, -1.63 * sec, 1 - 6.43e-6
    X2 = -115.80 + s * (X - rz * Y + ry * Z)
    Y2 = 474.99 + s * (rz * X + Y - rx * Z)
    Z2 = 674.11 + s * (-ry * X + rx * Y + Z)
    a2, f2 = 6378137.0, 1 / 298.257223563
    e22 = 2 * f2 - f2 * f2
    p = math.hypot(X2, Y2)
    la = math.atan2(Z2, p * (1 - e22))
    for _ in range(6):
        n2 = a2 / math.sqrt(1 - e22 * math.sin(la) ** 2)
        la = math.atan2(Z2 + e22 * n2 * math.sin(la), p)
    return round(math.degrees(la), 6), round(math.degrees(math.atan2(Y2, X2)), 6)


def fetch_mois(key, kind):
    name, _ = MOIS[kind]
    url = f"https://apis.data.go.kr/1741000/{name}/info"
    base = {"serviceKey": key, "numOfRows": 100, "returnType": "json"}
    first = get_json(url, {**base, "pageNo": 1})["response"]["body"]
    total = first["totalCount"]
    pages = range(2, math.ceil(total / 100) + 1)

    def one(p):
        b = get_json(url, {**base, "pageNo": p})["response"]["body"]
        return b["items"]["item"] if b.get("items") else []

    rows = list(first["items"]["item"])
    with ThreadPoolExecutor(4) as ex:
        for part in ex.map(one, pages):
            rows += part
    json.dump(rows, open(os.path.join(RAW, f"{kind}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return rows, total


def norm_mois(kind, r):
    if r.get("SALS_STTS_CD") != "01":  # 영업 중인 곳만 싣는다
        return None
    lat = lng = None
    try:
        lat, lng = tm5174_to_wgs84(float(r["CRD_INFO_X"]), float(r["CRD_INFO_Y"]))
        if not (32.5 < lat < 39.0 and 124.0 < lng < 132.0):
            lat = lng = None
    except (ValueError, TypeError, KeyError):
        pass
    return {"id": f"{kind}-{r['MNG_NO']}", "kind": kind, "label": MOIS[kind][1],
            "name": (r.get("BPLC_NM") or "").strip(),
            "addr": (r.get("ROAD_NM_ADDR") or r.get("LOTNO_ADDR") or "").strip(),
            "tel": (r.get("TELNO") or "").strip(), "lat": lat, "lng": lng,
            "opened": r.get("LCPMT_YMD") or "", "src": "행정안전부 인허가"}


def fetch_tour(key):
    url = "https://apis.data.go.kr/B551011/KorPetTourService2/areaBasedList2"
    base = {"serviceKey": key, "MobileOS": "ETC", "MobileApp": "petapp", "_type": "json", "numOfRows": 500}
    rows, page = [], 1
    while True:
        b = get_json(url, {**base, "pageNo": page})["response"]["body"]
        items = b["items"]["item"] if b.get("items") else []
        rows += items
        if not items or len(rows) >= b["totalCount"]:
            break
        page += 1
    json.dump(rows, open(os.path.join(RAW, "tour.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return rows, len(rows)


def norm_tour(r):
    try:
        lat, lng = round(float(r["mapy"]), 6), round(float(r["mapx"]), 6)
    except (ValueError, TypeError, KeyError):
        lat = lng = None
    return {"id": f"tour-{r['contentid']}", "kind": "tour",
            "label": "동반 " + TOUR_TYPES.get(r.get("contenttypeid"), "장소"),
            "name": r.get("title", "").strip(),
            "addr": (r.get("addr1", "") + " " + r.get("addr2", "")).strip(),
            "tel": r.get("tel", "").strip(), "lat": lat, "lng": lng,
            "img": r.get("firstimage2") or r.get("firstimage") or "",
            "opened": "", "src": "한국관광공사"}


def fetch_culture(key):
    url = "https://api.odcloud.kr/api/15111389/v1/uddi:41944402-8249-4e45-9e9d-a52d0a7db1cc"
    rows, page = [], 1
    while True:
        d = get_json(url, {"serviceKey": key, "page": page, "perPage": 1000, "returnType": "JSON"})
        rows += d.get("data", [])
        if not d.get("data") or len(rows) >= d.get("totalCount", 0):
            break
        page += 1
    json.dump(rows, open(os.path.join(RAW, "culture.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return rows, len(rows)


def load_raw(name):
    path = os.path.join(RAW, name + ".json")
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None


def old_rows(pick):
    """원본이 없을 때(처음 돌리는 서버에서 한 종류만 실패한 경우 등) 지금 화면에 실린 자료를 그대로 다시 쓴다."""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "*.json"))):
        if f.endswith("summary.json") or f.endswith("groups.json"):   # 요약·묶음 기록은 가게 자료가 아니다
            continue
        for p in json.load(open(f, encoding="utf-8")):
            if pick(p["id"]):
                for k in ("gid", "also", "ids"):   # 묶음은 다시 계산한다
                    p.pop(k, None)
                out.append(p)
    return out


def build():
    """data/raw 의 원본만으로 화면용 데이터를 다시 만든다 (다시 받지 않음)."""
    import enrich, link
    prev = link.previous(os.path.join(ROOT, "data"))   # 지난 묶음 기록 [(ids, 마지막으로 본 날)] (덮어쓰기 전에 읽는다)
    places = []
    for kind in MOIS:
        raw = load_raw(kind)
        if raw is None:
            print(f"[원본 없음] {kind}: 지금 실린 자료를 그대로 씁니다", flush=True)
            places += old_rows(lambda i, k=kind: i.startswith(k + "-"))
        else:
            places += [p for p in (norm_mois(kind, r) for r in raw) if p]
    raw = load_raw("tour")
    if raw is None:
        print("[원본 없음] tour: 지금 실린 자료를 그대로 씁니다", flush=True)
        places += old_rows(lambda i: i.startswith("tour-"))
    else:
        places += [norm_tour(r) for r in raw]
    cul = load_raw("culture")
    if cul is None:
        print("[원본 없음] culture: 지금 실린 자료를 그대로 씁니다", flush=True)
        places += old_rows(lambda i: i.startswith("cul-"))
        cul = []
    stat = enrich.enrich(places, cul)
    groups = link.link(places, [ids for ids, _ in prev])
    for p in places:  # 화면에서 안 쓰는 칸은 뺀다
        p.pop("opened", None); p.pop("src", None)
    json.dump(places, open(os.path.join(RAW, "places.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    web = os.path.join(ROOT, "data")
    os.makedirs(web, exist_ok=True)
    counts = {}
    for kind in sorted({p["kind"] for p in places}):
        rows = [p for p in places if p["kind"] == kind and p.get("lat")]
        counts[kind] = len(rows)
        json.dump(rows, open(os.path.join(web, kind + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, separators=(",", ":"))
    kst = time.gmtime(time.time() + 9 * 3600)   # 어디서 돌든 한국 시간으로 적는다
    reg = link.remember(places, prev, time.strftime("%Y-%m-%d", kst))
    tmp = os.path.join(web, link.REG + ".tmp")   # 쓰다 끊겨도 어제 기록이 남게, 다 쓴 뒤에 바꿔 넣는다
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"설명": "가게 묶음 번호 기록(tools/link.py). 줄마다 [마지막으로 본 날, 대표 번호, 같은 가게의 다른 번호...], 최근 것부터. "
                           "오늘 묶음과, 자료에서 빠졌거나 잠깐 갈라진 지난 묶음(1년 동안 기억)을 함께 적어 후기·사장님 정보가 끊기지 않게 한다. "
                           "지난 묶음 줄은 오늘 묶음과 번호가 겹칠 수 있다.",
                   "묶음": reg}, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, os.path.join(web, link.REG))
    now = {tuple(p["ids"]) for p in places if p.get("ids")}
    summary = {"만든시각": time.strftime("%Y-%m-%d %H:%M", kst), "합계": len(places), "지도에_실린_수": counts,
               "겸업묶음": groups, "묶음": len({tuple(p["ids"]) for p in places if p.get("ids") and p.get("lat")}),
               "지난_묶음_기억": len(reg) - len(now), "보강": dict(stat)}
    json.dump(summary, open(os.path.join(web, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


def main():
    os.makedirs(RAW, exist_ok=True)
    args = sys.argv[1:]
    if args != ["rebuild"]:
        key = load_key()
        got = 0
        for kind in args or list(MOIS) + ["tour", "culture"]:
            t = time.time()
            try:
                if kind in MOIS:
                    total = fetch_mois(key, kind)[1]
                elif kind == "tour":
                    total = fetch_tour(key)[1]
                elif kind == "culture":
                    total = fetch_culture(key)[1]
                else:
                    continue
                print(f"[받음] {kind}: {total}건, {round(time.time() - t)}초", flush=True)
                got += 1
            except Exception as e:  # 한 종류가 실패해도 지난번 원본으로 계속 만든다
                msg = str(e).replace(key, "[가림]").replace(urllib.parse.quote(key, safe=""), "[가림]")
                print(f"[실패] {kind}: {msg} -> 지난번 원본을 그대로 씁니다", flush=True)
        if not got:   # 하나도 못 받았으면 자료를 그대로 두고 실패로 알린다 (깃허브가 실패 메일을 보낸다)
            sys.exit("[멈춤] 공공데이터를 하나도 받지 못했어요. 화면 자료는 그대로 둡니다.")
    build()


if __name__ == "__main__":
    main()
