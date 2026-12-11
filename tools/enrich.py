"""문화정보원 데이터(전화·운영시간·휴무·주차·홈페이지)를 인허가 업체에 붙이고,
인허가에 없는 종류(용품점·카페·식당·펜션·문화시설)는 새 장소로 싣는다."""
import collections, hashlib, math, re
from link import core, similar

MATCH = {"동물병원": "hospital", "미용": "grooming", "동물약국": "pharmacy", "위탁관리": "boarding"}
EXTRA = {"반려동물용품": ("shop", "용품점"), "카페": ("cafe", "동반 카페·식당"), "식당": ("cafe", "동반 카페·식당"),
         "펜션": ("stay", "동반 펜션·숙소"), "호텔": ("stay", "동반 펜션·숙소"), "여행지": ("culture", "동반 여행지"),
         "박물관": ("culture", "동반 문화시설"), "미술관": ("culture", "동반 문화시설"), "문예회관": ("culture", "동반 문화시설")}

def val(r, k):
    v = str(r.get(k) or "").strip()
    return "" if v in ("", "정보없음", "해당없음", "없음") else v

def road_key(a):
    a = re.sub(r"\([^)]*\)", "", a or "")
    m = re.match(r"^(.*?(?:로|길)\s*\d+(?:-\d+)?)", a)
    return re.sub(r"\s+", "", m.group(1)) if m and "*" not in m.group(1) else None

def stable_id(kind, name, lat, lng):
    """문화정보원 장소의 고정 번호. 예전 'cul-순번'은 자료가 바뀔 때마다 번호가 밀려 후기가 엉뚱한 가게에 붙을 수 있었다."""
    return "cul-" + hashlib.sha1(f"{kind}|{name}|{lat:.4f}|{lng:.4f}".encode("utf-8")).hexdigest()[:12]

def meters(a, b, c, d):
    p = math.pi / 180
    return math.hypot((d - b) * p * math.cos((a + c) * p / 2), (c - a) * p) * 6371000

def enrich(places, culture):
    by_addr, grid = collections.defaultdict(list), collections.defaultdict(list)
    for i, p in enumerate(places):
        if p["kind"] not in MATCH.values(): continue
        k = road_key(p["addr"])
        if k: by_addr[(p["kind"], k)].append(i)
        if p.get("lat"): grid[(p["kind"], round(p["lat"], 3), round(p["lng"], 3))].append(i)
    stat = collections.Counter()
    used = set()
    # 같은 가게가 2022년판·2025년판으로 두 번 들어 있어 최신 것을 먼저 붙인다
    for r in sorted(culture, key=lambda r: str(r.get('최종작성일', '')), reverse=True):
        cat = r.get("카테고리3")
        try: lat, lng = round(float(r["위도"]), 6), round(float(r["경도"]), 6)
        except (ValueError, TypeError, KeyError): lat = lng = None
        if cat in MATCH:
            kind, c = MATCH[cat], core(r.get("시설명", ""))
            cand = list(by_addr.get((kind, road_key(r.get("도로명주소"))), []))
            if lat:
                for dy in (-.001, 0, .001):
                    for dx in (-.001, 0, .001):
                        for i in grid.get((kind, round(lat + dy, 3), round(lng + dx, 3)), []):
                            if meters(lat, lng, places[i]["lat"], places[i]["lng"]) < 80: cand.append(i)
            ok = [i for i in cand if similar(c, core(places[i]["name"])) or (not c and not core(places[i]["name"]))]
            if not ok:
                stat[cat + " 못붙임(폐업·이름변경 추정)"] += 1; continue
            hit = next((i for i in ok if i not in used), None)
            if hit is None:
                stat[cat + " 중복(이미 최신판으로 붙임)"] += 1; continue
            used.add(hit); p = places[hit]; stat[cat + " 붙임"] += 1
            tel = val(r, "전화번호")
            if tel and not p["tel"]: p["tel"] = tel; stat["전화 채움"] += 1
            for src, dst in (("운영시간", "hours"), ("휴무일", "closed"), ("홈페이지", "web")):
                if val(r, src): p[dst] = val(r, src)
            if r.get("주차 가능여부") in ("Y", "N"): p["parking"] = r["주차 가능여부"]
            p["info_date"] = str(r.get("최종작성일", ""))[:10]
        elif cat in EXTRA and lat:
            kind, label = EXTRA[cat]
            sid = stable_id(kind, val(r, "시설명"), lat, lng)
            if sid in used:
                stat[label + " 중복 뺌"] += 1; continue
            used.add(sid)
            q = {"id": sid, "kind": kind, "label": label, "name": val(r, "시설명"),
                 "addr": val(r, "도로명주소") or val(r, "지번주소"), "tel": val(r, "전화번호"), "lat": lat, "lng": lng,
                 "opened": "", "src": "한국문화정보원", "info_date": str(r.get("최종작성일", ""))[:10]}
            for src, dst in (("운영시간", "hours"), ("휴무일", "closed"), ("홈페이지", "web"), ("기본 정보_장소설명", "desc"),
                             ("반려동물 제한사항", "rule"), ("입장 가능 동물 크기", "size"), ("애견 동반 추가 요금", "petfee")):
                if val(r, src): q[dst] = val(r, src)
            if r.get("주차 가능여부") in ("Y", "N"): q["parking"] = r["주차 가능여부"]
            places.append(q); stat[label + " 새로 실음"] += 1
    return stat
