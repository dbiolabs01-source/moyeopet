"""같은 가게가 여러 업종 허가를 가진 경우(병원+미용+호텔 등)를 하나로 묶는다.
같은 건물 주소(없으면 같은 좌표)에 있고 상호가 같은 가게로 보일 때만 묶는다.
묶음은 두 곳에 쓴다: 지도·목록에서 한 번만 보이기(gid·also)와, 후기·사장님 정보를 한 번호로 모으기(ids, 맨 앞이 대표 번호).
다른 가게를 묶으면 후기와 사장님 권한이 섞이므로 애매하면 묶지 않는다."""
import re, collections, datetime, glob, json, os

GENERIC = ["주식회사", "(주)", "㈜", "유한회사", "동물메디컬센터", "동물의료센터", "동물의료원", "동물병원", "동물약국", "약국",
           "반려동물", "애견", "애묘", "미용실", "미용", "호텔", "유치원", "놀이터", "살롱", "그루밍", "스파", "카페", "샵", "펫", "24시", "점"]

def core(name):
    s = re.sub(r"\([^)]*\)", "", name)
    for g in GENERIC:
        s = s.replace(g, "")
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s).lower()

def keys(p):
    """주소 열쇠와 좌표 열쇠를 둘 다 낸다. 업종마다 주소가 가려진 정도가 달라서 좌표로도 맞춰야 한다."""
    out = []
    a = re.sub(r"\([^)]*\)", "", p["addr"])
    m = re.match(r"^(.*?(?:로|길)\s*\d+(?:-\d+)?)", a)
    if m and "*" not in m.group(1):
        out.append("A" + re.sub(r"\s+", "", m.group(1)))
    if p.get("lat"):
        out.append("C%.4f,%.4f" % (p["lat"], p["lng"]))
    return out

def similar(a, b):
    """느슨한 비교: 문화정보원 자료를 같은 종류·같은 자리의 가게에 덧붙일 때만 쓴다(enrich.py). 묶음에는 same()."""
    if not a or not b:
        return False
    if a == b or (len(a) >= 2 and a in b) or (len(b) >= 2 and b in a):
        return True
    n = 0
    for x, y in zip(a, b):
        if x != y: break
        n += 1
    return n >= 3

MART = re.compile(r"(?<!스)마트")   # '스마트'는 마트가 아니다

def same(p, q, a, b):
    """같은 가게인가 (a, b 는 core 를 거친 상호).
    - 동물약국은 약사가 여는 약국이라 같은 건물 동물병원·미용실과 이름이 닮아도 다른 가게다. 약국끼리도 이름이 똑같을 때만.
    - 그 밖에는 핵심이 같거나, 세 글자 이상인 핵심 뒤에 지점·업종 이름만 붙은 경우(스마트 → 스마트강동암사, 핑크언니 → 핑크언니펫샵).
      '강남'(동물병원)과 '강남백화'(애견백화점)처럼 짧은 동네 이름만 겹치거나, '롯데마트영통'과 '다이소롯데마트영통'처럼
      앞에 다른 말이 붙은 것은 다른 가게로 본다 (2026-12-11 실제 자료 5만 8천 곳으로 비교해 고른 기준).
    - 다만 큰 시설 안의 다른 곳은 뒤에 말만 붙어도 다른 가게라, 아래 둘은 이름이 똑같을 때만 묶는다.
      문화정보원 문화시설(예술의전당·박물관·공원 등: '부산시민공원'과 '부산시민공원역사관', '충북대학교박물관'과 '충북대학교 동물병원'),
      짧은 쪽이 문화정보원의 마트인 경우('롯데마트 안성점'과 '롯데마트 안성점 쿨펫'). '마트'가 긴 쪽 업종 이름에만 있거나
      ('아마존'과 '아마존 애견용품할인마트') '스마트'의 일부면 해당하지 않는다. 문화정보원 장소를 모두 막으면
      '핑크언니PET샵'과 '핑크언니펫샵'처럼 표기만 다른 같은 가게 30곳이 갈라진다(12-11 밤 검증 두 명이 같은 자료로 셈)."""
    ph = p["kind"] == "pharmacy"
    if ph != (q["kind"] == "pharmacy") or len(a) < 2 or len(b) < 2:
        return False
    if a == b:
        return True
    if ph or any(x["id"].startswith("cul-") and x["kind"] == "culture" for x in (p, q)):
        return False
    s, l, sp = (a, b, p) if len(a) <= len(b) else (b, a, q)
    if sp["id"].startswith("cul-") and MART.search(s):
        return False
    return len(s) >= 3 and l.startswith(s)

LASTING = ["hospital", "grooming", "boarding"]   # 12-03 → 12-11 사이 사라진 허가 비율: 병원 0.21% < 미용 0.32% < 위탁관리 0.42% (운송 1.46%)

def rank(pid):
    """대표 번호를 고르는 순서: 오래 가는 허가부터 (병원 → 미용 → 위탁관리 → 다른 인허가 → 문화정보원)."""
    k = pid.split("-")[0]
    return (LASTING.index(k) if k in LASTING else 4 if k == "cul" else 3, pid)

REG = "groups.json"   # data/ 안의 묶음 기록 (가게 자료 파일이 아니다)

def _day(s):
    """'2026-12-11' 모양의 진짜 날짜면 그대로, 아니면 None."""
    try:
        return s if isinstance(s, str) and datetime.date.fromisoformat(s).isoformat() == s else None
    except ValueError:
        return None

def previous(data_dir):
    """지난 묶음 기록 [(ids, 마지막으로 본 날 또는 None)], 최근 것부터. 허가 하나가 사라지거나 가게가 며칠 빠져도
    그 번호로 쓴 후기·사장님 정보를 잃지 않게 이어받는다. 묶음 기록(groups.json)에 지난 화면 자료(data/*.json)의 묶음을 더해 읽어,
    기록 파일이 없거나 깨졌거나 비어 있어도 어제 지도에 있던 묶음은 이어진다. 모양이 이상한 줄(날짜가 아니거나 번호가 둘 미만·겹침)은 건너뛴다."""
    out, seen = [], set()
    try:
        rows = json.load(open(os.path.join(data_dir, REG), encoding="utf-8"))["묶음"]
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        rows = []
    for g in rows if isinstance(rows, list) else []:
        if not isinstance(g, list) or len(g) < 3 or not _day(g[0]):
            continue
        t = tuple(g[1:])
        if all(isinstance(i, str) and i for i in t) and len(set(t)) == len(t) and t not in seen:
            seen.add(t)
            out.append((list(t), g[0]))
    for f in sorted(glob.glob(os.path.join(data_dir, "*.json"))):
        if f.endswith("summary.json") or f.endswith(REG):
            continue
        try:
            rows = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for p in rows if isinstance(rows, list) else []:
            t = tuple(p.get("ids") or ()) if isinstance(p, dict) else ()
            if len(t) >= 2 and t not in seen:
                seen.add(t)
                out.append((list(t), None))
    out.sort(key=lambda e: e[1] or "9999-99-99", reverse=True)   # 최근 것부터(어제 화면 자료에만 있던 묶음이 맨 앞)
    return out

def remember(places, prev, today, keep_days=365):
    """다음번에 이어받을 묶음 기록 [[마지막으로 본 날, 대표 번호, ...]], 최근 것부터: 오늘 묶음과, 오늘 묶음 하나에 통째로
    들어 있지 않은 지난 묶음(휴업·좌표 빠짐·일부만 받은 날, 이름이 잠깐 바뀌어 갈라진 날). 지난 묶음은 keep_days 동안 기억했다가
    가게가 돌아오거나 다시 합쳐지면 같은 대표 번호로 다시 묶는다. 그래서 지난 묶음 줄은 오늘 묶음과 번호가 겹칠 수 있다."""
    groups = sorted({tuple(p["ids"]) for p in places if p.get("ids")})
    home = collections.defaultdict(set)
    for t in groups:
        for i in t:
            home[i].add(t)
    out = [[today, *t] for t in groups]
    limit = (datetime.date.fromisoformat(today) - datetime.timedelta(days=keep_days)).isoformat()
    for ids, seen in prev:
        if not ids or set.intersection(*(home[i] for i in ids)):
            continue   # 오늘 묶음 하나에 통째로 들어 있음
        if (seen or today) >= limit:
            out.append([seen or today, *ids])
    out.sort(key=lambda g: g[0], reverse=True)
    return out

def link(places, prev=()):
    buckets = collections.defaultdict(list)
    for i, p in enumerate(places):
        if p["kind"] == "tour": continue
        for k in keys(p): buckets[k].append(i)
    parent = list(range(len(places)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for idx in buckets.values():
        if len(idx) < 2: continue
        cs = [core(places[i]["name"]) for i in idx]
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                if same(places[idx[a]], places[idx[b]], cs[a], cs[b]):
                    parent[find(idx[a])] = find(idx[b])
    comps = collections.defaultdict(list)
    for i in range(len(places)):
        comps[find(i)].append(i)
    comps = list(comps.values())
    # 화면에서 열 수 있는 건 지도에 실리는(좌표 있는) 기록뿐이라 후기 번호도 그 기록들로 정한다
    lat = [sorted(places[i]["id"] for i in mem if places[i].get("lat")) for mem in comps]
    where = {pid: c for c, ids in enumerate(lat) for pid in ids}   # 지도에 실린 번호 → 묶음
    near = {places[i]["id"]: c for c, mem in enumerate(comps) if lat[c] for i in mem}   # 지도에 실린 묶음의 좌표 없는 기록까지
    alias, olds, taken = collections.defaultdict(set), collections.defaultdict(set), set()
    for S in prev:   # 최근 기록부터. 지난 묶음에서 지도에 없는 번호는, 남은 기록이 가장 많이 간 묶음에 별칭으로 붙인다
        hit = collections.Counter(near[i] for i in S if i in near)   # 좌표 없는 기록도 고리가 된다(그 기록만 남은 날에도 이어지게)
        if not hit:
            continue   # 지도에 실린 묶음과 닿지 않음: 묶음 기록(remember)이 1년 동안 기억한다
        gone = {i for i in S if i not in where and i not in taken}   # 한 번호는 한 묶음에만(먼저 본 최근 기록이 이긴다)
        alias[min(hit, key=lambda c: (-hit[c], lat[c][0]))].update(gone)
        taken |= gone
        for c in hit:
            olds[c].add(S[0])
    n = 0
    for c, mem in enumerate(comps):
        kinds = sorted({places[i]["kind"] for i in mem})
        if len(kinds) >= 2:
            n += 1
            for i in mem:
                places[i]["also"] = [k for k in kinds if k != places[i]["kind"]]
        if len(mem) >= 2:   # 같은 가게의 다른 허가에 적힌 전화번호를 빌려 쓴다
            tel = next((places[i]["tel"] for i in mem if places[i]["tel"]), "")
            for i in mem:
                if not places[i]["tel"] and tel:
                    places[i]["tel"] = tel
        pool = set(lat[c]) | alias.get(c, set())
        if len(pool) < 2:
            continue
        keep = [a for a in olds.get(c, ()) if a in pool]   # 대표 번호는 한 번 정하면 바꾸지 않는다 (그 번호로 후기·사장님 정보가 쌓여 있다)
        head = min(keep or lat[c], key=rank)
        ids = [head] + sorted(pool - {head})
        for i in mem:
            places[i]["ids"] = ids
            if len(lat[c]) >= 2:
                places[i]["gid"] = "g" + head
    return n
