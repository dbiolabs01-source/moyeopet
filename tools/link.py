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
      '핑크언니PET샵'과 '핑크언니펫샵'처럼 표기만 다른 같은 가게까지 갈라진다(12-11 밤 검증 두 명 지적. 이 기준으로 바꾸자
      같은 자료에서 31묶음이 다시 묶였고, 2차 기준과 비교해 갈라진 것은 시설 단지·마트 안 가게 11묶음뿐)."""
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

EXTRA = ("본점", "종합", "반려견")   # 붙거나 빠져도 같은 가게로 보는 낱말(자비스가 정한 값: renamed 설명)
SAME_WORD = (("pet", "펫"), ("팻", "펫"), ("샾", "샵"), ("센타", "센터"), ("가축병원", "동물병원"))   # 같은 뜻의 다른 표기·흔한 오타

def renamed(p, old):
    """기록 p 의 상호가 마지막으로 본 상호 old 에서 바뀌어(팔림·다른 가게) 옛 이름의 자기와 같은 가게로 안 보이나.
    같은 가게로 보는 것은 업종 낱말을 뺀 핵심(core, 두 글자 이상)이 같거나 표기만 바뀐 것뿐이다: 띄어쓰기·대소문자, 펫↔PET·팻(오타),
    샵↔샾(오타), 센타↔센터, 가축병원↔동물병원, '본점·종합·반려견'이 붙거나 빠짐. 동물약국은 핵심이 같거나 띄어쓰기·대소문자만 다를 때.
    핵심이 이 낱말뿐인 상호('종합애견미용 → 종합펫살롱')와 한 글자 핵심('솔동물약국 → 솔약국')은 표기만 같을 때만 같은 가게로 본다
    (그 낱말·글자 하나 같은 것은 근거가 약하다: 12-12 8차 충돌·품질 검증).
    낱말은 자비스가 정한 값: 12-12 실제 같은 자리 후속 허가 짝(가축병원·종합·팻·샾)과 6차 품질 검증 목록(본점·반려견)에서 골랐고,
    '지점'은 '명지점'처럼 지명에 섞여 뺐다. 약국의 '온누리'(실제 짝 전화 같음 4·다름 2)·'365'(같음 2·다름 1)는 새 주인일 수 있어 안 넣었다.
    묶음 기준(same)과 달리 앞부분만 같은 새 상호는 바뀐 것으로 본다(대학로동물병원 → 대학로멍멍살롱, 해피애견미용 → 해피독,
    냥춘기 캣카페 → 냥춘기 캣카페 해운대본점). 같은 가게가 지점 이름을 붙인 경우가 더 많지만(실제 후속 허가 짝 43),
    새 주인에게 문 닫은 옛 대표 번호를 붙이는 것보다 번호를 잃는 쪽이 덜 해롭다(12-12 7차 품질 검증)."""
    if p["name"] == old:
        return False
    def tidy(name):
        t = re.sub(r"\s+", "", name).lower()
        if p["kind"] == "pharmacy":
            return t
        for x, y in SAME_WORD:
            t = t.replace(x, y)
        for w in EXTRA:
            t = t.replace(w, "")
        return t
    a, b = tidy(p["name"]), tidy(old)
    if a == b:
        return False
    a, b = core(a), core(b)
    return not (len(a) >= 2 and a == b)

def _apart(ids, was, rec, last=None):
    """갈라진 묶음 줄(번호 ids, 바뀌기 전 상호 was)에서 한 묶음에 넣지 않을 짝 [(x, y)]: x 는 아직 옛 상호로 안 돌아온(팔린) 기록
    (오늘 자료에 없으면 아래처럼 마지막으로 본 상호로 판단), y 는 그 줄의 나머지 번호(문 닫은 번호까지)와, 이름이 바뀐 다른 기록 가운데 지금 상호가 x 와 같은 가게로 안 보이는 것
    (핵심이 같거나 표기만 다른 것만 같은 가게: 함께 팔린 허가끼리는 새 상호가 같다. 앞부분만 닮은 새 상호는 날을 달리해 팔렸거나 다른 주인일 수 있다:
    12-12 9차 모의 — '퍼피살롱 365'와 '퍼피365봄내테라스펫호텔', 같은 날 다른 주인에게 팔린 '도그캠프펫호텔'과 '도그캠프창문애견미용').
    오늘 자료에 없는(문 닫은·빠진) 기록은 마지막으로 본 상호(last)로 견준다: 팔린 뒤 문 닫아도 팔린 쪽에 두어, 그 번호가 옛 짝 쪽 묶음에는
    별칭으로도 안 붙고 함께 팔린 짝(지금 상호가 같은 가게)의 묶음에는 붙는다(12-12 9차 모의: 가게째 팔린 뒤 함께 팔린 미용실이 문 닫으면
    옛 짝 쪽으로 셈해 같은 새 주인의 호텔에도 못 붙었고, 새 주인의 다른 허가가 앞부분 규칙으로 옛 병원과 묶이면 그 번호가 병원 묶음에 붙었다).
    link 는 짝을 한 묶음에 넣지 않고(나머지 번호를 팔린 기록의 묶음에 붙이지도 않는다), remember 는 짝의 어느 한쪽이라도 오늘 있는(자료나 오늘 묶음에)
    동안 그 줄의 날을 새로 적는다."""
    last = last or {}
    now = {x: rec[x] if x in rec else {"kind": x.split("-")[0], "name": last[x]} for x in was if x in rec or x in last}
    sold = [x for x, n in was.items() if x in now and renamed(now[x], n)]
    out = [(x, y) for x in sold for y in ids if y not in sold]
    out += [(x, y) for x in sold for y in sold if x != y and (renamed(now[x], now[y]["name"]) or renamed(now[y], now[x]["name"]))]
    return out

LASTING = ["hospital", "grooming", "boarding"]   # 12-03 → 12-11 사이 사라진 허가 비율: 병원 0.21% < 미용 0.32% < 위탁관리 0.42% (운송 1.46%)

def rank(pid):
    """대표 번호를 고르는 순서: 오래 가는 허가부터 (병원 → 미용 → 위탁관리 → 다른 인허가 → 문화정보원)."""
    k = pid.split("-")[0]
    return (LASTING.index(k) if k in LASTING else 4 if k == "cul" else 3, pid)

REG = "groups.json"   # data/ 안의 묶음 기록 (가게 자료 파일이 아니다)
NOTE = ("가게 묶음 번호 기록(tools/link.py). 줄마다 [마지막으로 본 날, 대표 번호, 같은 가게의 다른 번호...], 최근 것부터. "
        "'묶음'은 오늘 묶음과 자료에서 빠진 지난 묶음: 가게가 돌아오면 같은 대표 번호로 다시 묶고, 허가 하나가 사라지면 남은 묶음에 별칭으로 붙인다. "
        "'갈라진_묶음'은 남은 기록이 서로 다른 가게로 갈라졌거나 남은 기록의 전부나 일부가 마지막으로 본 상호와 달라진 지난 묶음(이름이 바뀌거나 팔리거나 옮긴 가게). "
        "줄 끝 목록은 갈라질 때 이미 자료에서 빠져 있던 번호(그 기록이 나중에 옛 상호가 아닌 이름으로, 또는 상호를 모른 채 나타나면 뺀다), 그 뒤 사전은 그 줄의 기록 이름이 바뀌었을 때(갈라진 날이나 그 뒤) 바뀌기 전 상호"
        "(그 기록은 옛 상호로 돌아오기 전에는 같은 줄의 다른 번호와 이름이 닮아도 한 묶음에 넣지 않고(이름이 바뀐 기록끼리는 지금 상호가 같은 가게로 보일 때만 묶고, 다른 기록이 떼어 둔 양쪽과 똑같이 닮으면 그 양쪽과는 바로 잇지 않으며, 같은 기록과 떼어 둔 두 묶음도 지난 줄('묶음'·'갈라진_묶음')에 함께 든 적이 없으면 바로 잇지 않는다), "
        "문 닫은 뒤에도 마지막으로 본 상호로 그렇게 보며, 떼어 둔 짝의 어느 한쪽이라도 남아 있는 동안은 줄의 날을 새로 적는다): "
        "갈라진 동안은 지도에 없는 번호를 어느 가게에도 붙이지 않고(대표 번호를 되찾는 데만 쓴다. 갈라진 날 상호 그대로 남은 가게가 있고 다른 쪽마다 이름이 바뀐 기록이 있거나 모두 상호 그대로면 "
        "그 가게(여럿이면 기록이 가장 많은 가게)에 그날 빠져 있던 번호를 붙여, 그 가게의 '묶음' 줄이 이어 간다), 갈라질 때 있던 기록이 모두 돌아와 "
        "다시 한 가게가 되면(이름이 바뀌어 갈라졌으면 옛 상호로 돌아오면) 아물어 그 번호들을 다시 붙인다. 지난 묶음은 1년 동안 기억하고(1년이 지나도 번호가 하나라도 오늘 있으면 잊지 않고 날을 새로 적음), 오늘 묶음과 번호가 겹칠 수 있다. "
        "'상호'는 기록에 든 번호마다 마지막으로 본 상호(자료에서 빠지거나 좌표를 잃은 날에도 이어 적음): 그사이 이름이 바뀐(팔린) 기록을 알아보는 데 쓴다.")

def _day(s):
    """'2026-12-11' 모양의 진짜 날짜면 그대로, 아니면 None."""
    try:
        return s if isinstance(s, str) and datetime.date.fromisoformat(s).isoformat() == s else None
    except ValueError:
        return None

def _entry(e):
    """지난 기록 한 줄을 (ids, 마지막으로 본 날, 갈라짐, 갈라질 때 이미 빠져 있던 번호, 이름이 바뀌어 갈라졌을 때 바뀌기 전 상호)로.
    번호 목록만, (번호, 날), (번호, 날, 갈라짐), 그 뒤에 빠져 있던 번호·바뀌기 전 상호를 단 것 모두 받는다."""
    if isinstance(e, tuple) and e and isinstance(e[0], (list, tuple)):
        cut = bool(len(e) > 2 and e[2])
        gone = tuple(e[3]) if cut and len(e) > 3 and e[3] else ()
        was = dict(e[4]) if cut and len(e) > 4 and e[4] else {}
        return list(e[0]), (e[1] if len(e) > 1 else None), cut, gone, was
    return list(e), None, False, (), {}

def entries(d):
    """묶음 기록(groups.json 내용) → [(ids, 마지막으로 본 날, 갈라짐, 갈라질 때 빠져 있던 번호, 바뀌기 전 상호)], 최근 것부터. 모양이 이상한 줄
    (날짜가 아니거나 번호가 둘 미만·같은 번호 두 번·빠져 있던 번호나 상호의 번호가 그 줄에 없음)은 건너뛴다. 같은 줄이 또 있으면 하나로 합쳐
    최근 날을 쓰고, 한 번이라도 갈라졌으면 갈라진 것으로 본다(빠져 있던 번호는 양쪽에 다 있는 것만, 바뀌기 전 상호는 양쪽 것을 다: 덜 아무는 쪽)."""
    got = {}
    for key, cut in (("묶음", False), ("갈라진_묶음", True)):
        rows = d.get(key) if isinstance(d, dict) else None
        for g in rows if isinstance(rows, list) else []:
            if not isinstance(g, list) or len(g) < 3 or not _day(g[0]):
                continue
            body, was = (g[:-1], g[-1]) if cut and isinstance(g[-1], dict) else (g, {})   # 갈라진 줄 끝: [빠져 있던 번호], {바뀌기 전 상호}
            body, gone = (body[1:-1], body[-1]) if cut and isinstance(body[-1], list) else (body[1:], [])
            t = tuple(body)
            if (len(t) < 2 or not all(isinstance(i, str) and i for i in t) or len(set(t)) != len(t)
                    or not all(isinstance(i, str) and i in t for i in gone)
                    or not all(k in t and isinstance(v, str) for k, v in was.items())):
                continue
            gone = frozenset(gone)
            if t in got:
                d0, c0, g0, w0 = got[t]
                got[t] = (max(d0, g[0]), c0 or cut, (g0 & gone) if c0 and cut else g0 if c0 else gone, {**was, **w0})
            else:
                got[t] = (g[0], cut, gone, dict(was))
    out = [(list(t), day, cut, tuple(sorted(gone)), was) for t, (day, cut, gone, was) in got.items()]
    out.sort(key=lambda e: e[1], reverse=True)
    return out

def previous(data_dir):
    """지난 묶음 기록 [(ids, 마지막으로 본 날 또는 None, 갈라짐, 갈라질 때 빠져 있던 번호, 바뀌기 전 상호)], 최근 것부터. 허가 하나가 사라지거나 가게가 며칠 빠져도
    그 번호로 쓴 후기·사장님 정보를 잃지 않게 이어받는다. 묶음 기록(groups.json)에 지난 화면 자료(data/*.json)의 묶음을 더해 읽어,
    기록 파일이 없거나 깨졌거나 비어 있어도 어제 지도에 있던 묶음은 이어진다."""
    try:
        out = entries(json.load(open(os.path.join(data_dir, REG), encoding="utf-8")))
    except (OSError, ValueError):
        out = []
    seen = {tuple(e[0]) for e in out}
    for f in sorted(glob.glob(os.path.join(data_dir, "*.json"))):
        if f.endswith("summary.json") or f.endswith(REG):
            continue
        try:
            rows = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for p in rows if isinstance(rows, list) else []:
            t = p.get("ids") if isinstance(p, dict) else None   # 모양이 이상한 칸(번호 목록이 아님·같은 번호 두 번)은 건너뛴다
            t = tuple(t) if isinstance(t, list) and all(isinstance(i, str) and i for i in t) else ()
            if len(t) >= 2 and len(set(t)) == len(t) and t not in seen:
                seen.add(t)
                out.append((list(t), None, False, (), {}))
    out.sort(key=lambda e: e[1] or "9999-99-99", reverse=True)   # 최근 것부터(어제 화면 자료에만 있던 묶음이 맨 앞)
    return out

def names(data_dir):
    """번호 → 마지막으로 본 상호: 묶음 기록(groups.json)의 '상호'(기록에 든 번호, 자료에서 빠지거나 좌표를 잃은 날에도 이어 적은 것)에
    지난 화면 자료(data/*.json, 어제 지도에 실린 기록)의 상호를 덮어 읽는다. 오늘 이름과 견줘 그사이 이름이 바뀐(팔리거나 간판을 바꾼) 기록을
    알아본다(며칠 빠졌다 돌아오거나 좌표 없이 남은 기록도). 파일이 없거나 깨졌으면 그 파일은 건너뛴다(이름을 모르는 기록은 바뀌었다고 보지 않는다)."""
    out = {}
    try:
        got = json.load(open(os.path.join(data_dir, REG), encoding="utf-8")).get("상호")
    except (OSError, ValueError, AttributeError):
        got = None
    if isinstance(got, dict):
        out.update((k, v) for k, v in got.items() if isinstance(k, str) and isinstance(v, str))
    for f in sorted(glob.glob(os.path.join(data_dir, "*.json"))):
        if f.endswith("summary.json") or f.endswith(REG):
            continue
        try:
            rows = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for p in rows if isinstance(rows, list) else []:
            if isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("name"), str):
                out[p["id"]] = p["name"]
    return out

def save(data_dir, reg):
    """묶음 기록(remember)을 data/groups.json 에 쓴다. 다 쓴 뒤에 바꿔 넣어, 쓰다 끊겨도 어제 기록이 남는다."""
    path = os.path.join(data_dir, REG)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump({"설명": NOTE, **reg}, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)

def remember(places, prev, today, keep_days=365, split=(), names=None):
    """다음번에 이어받을 묶음 기록 {'묶음': [...], '갈라진_묶음': [...]}, 줄마다 [마지막으로 본 날, 대표 번호, ...], 최근 것부터.
    '묶음'은 오늘 묶음과, 오늘 묶음 하나에 통째로 들어 있지 않은 지난 묶음(휴업·좌표 빠짐·일부만 받은 날).
    '갈라진_묶음'은 그 가운데 남은 기록이 서로 다른 가게로 갈라진 묶음(이름이 바뀌거나 팔리거나 옮긴 가게: link 가 split 에 넣어 준 것과,
    지도에 실린 기록이 오늘 서로 다른 가게에 든 것), 줄 끝에 갈라질 때 이미 자료에서 빠져 있던 번호 목록과, 이름이 바뀌어 갈라졌으면
    바뀌기 전 상호(link 가 split 사전에 넣어 준 것)를 단다. 한 번 갈라지면 오늘 묶음 하나에 통째로 다시 들어가거나 잊을 때까지 그대로 둔다
    (바뀌기 전 상호는 처음 적은 것 그대로 두고, 갈라진 뒤 다른 기록의 이름이 바뀌면 그 기록의 것을 더한다. 빠져 있던 번호는 그 기록이 마지막으로 본 상호가 아닌 이름으로(상호를 모르면 그대로) 나타나면 뺀다:
    다른 가게일 수 있어 그다음부터는 아물 때 그 기록도 있어야 한다. 옛 상호 그대로 돌아왔으면 두어, 돌아왔다가 다시 문 닫아도 아문다).
    바뀌기 전 상호를 단 줄은 떼어 둘 짝(_apart: 이름이 바뀐 기록은 오늘 자료에 없어도 마지막으로 본 상호로 판단) 가운데 어느 한쪽이라도
    오늘 자료나 오늘 묶음(별칭 포함)에 있으면 날을 오늘로 새로 적는다(link 가 둘을 떼어 두는 근거라, 한쪽이 1년 넘게 쉬었다 돌아와도
    잊지 않게: 12-12 9차 품질 검증 — 옛 짝이 1년 넘게 빠졌다 돌아오면 잊고 다시 묶었고, 팔린 쪽이 쉬는 동안의 날 새로 적기는 시험이 안 지켰다).
    '상호'는 기록에 든 번호마다 마지막으로 본 상호: 오늘 자료에 있으면 오늘 상호, 없으면 names(어제까지 마지막으로 본 상호)에서 이어 적는다.
    지난 묶음은 keep_days 동안 기억하고, 그 뒤에도 번호가 하나라도 오늘 자료나 오늘 묶음(별칭 포함)에 있으면 잊지 않고 날을 오늘로 새로 적는다
    (12-12 10차 작은 세계: 이름이 다시 같아져 떼어 둘 짝이 없어진 갈라진 줄을 1년 뒤 잊어, 남은 쪽이 팔린 날 돌아온 옛 짝과 다시 묶었다.
    11차는 날을 그대로 두어 그 뒤 번호가 모두 하루만 빠져도 잊었다: 11차 품질 재검증). 그래서 오늘 묶음과 번호가 겹칠 수 있다.
    이 조항이 날을 새로 적는 것은 1년이 지난 줄뿐이다(1년 안의 줄은 위의 떼어 둘 짝 조항으로만 날이 바뀐다). 날을 새로 적은 줄은
    최근 것부터의 줄 순서에서 앞으로 와, 다음 날 대표 번호를 고를 때 먼저 쓰일 수 있다(12차 품질 재검증 퍼저 722: 그날 새로 생긴 묶음의 대표만 달라짐).
    남은 약점: 번호가 모두 1년이 지난 뒤 첫 실행일에 빠지면 잊는다(실행이 며칠 멈추면 그날이 뒤로 밀린다: 12차 품질 재검증 anniv)."""
    groups = sorted({tuple(p["ids"]) for p in places if p.get("ids")})
    home = collections.defaultdict(set)
    for t in groups:
        for i in t:
            home[i].add(t)
    shop = {p["id"]: tuple(p.get("ids") or (p["id"],)) for p in places if p.get("lat")}   # 지도에 실린 번호 → 오늘 그 가게
    rec = {p["id"]: p for p in places}   # 오늘 자료에 있는 기록
    here = set(rec)
    out, cut_out = [[today, *t] for t in groups], []
    limit = (datetime.date.fromisoformat(today) - datetime.timedelta(days=keep_days)).isoformat()
    for e in prev:
        ids, seen, cut, gone, was = _entry(e)
        if not ids or set.intersection(*(home[i] for i in ids)):
            continue   # 오늘 묶음 하나에 통째로 들어 있음(갈라졌던 묶음도 다시 합쳐지면 여기서 끝난다)
        add = split.get(tuple(ids)) if isinstance(split, dict) else None   # 오늘 이름이 바뀐 기록의 바뀌기 전 상호(link)
        if not cut and (tuple(ids) in split or len({shop[i] for i in ids if i in shop}) >= 2):
            cut, gone = True, tuple(i for i in ids if i not in here)   # 오늘 갈라짐: 지금 자료에 없는 번호를 적어 둔다(아물 때 다시 붙일 번호)
            was = add or {}
        elif cut:
            # 갈라질 때 빠져 있던 번호가 오늘 마지막으로 본 상호가 아닌 이름으로(상호를 모르면 그대로) 나타났으면 다른 가게일 수 있어 뺀다.
            # 옛 상호 그대로 돌아왔으면 둔다(12-11 밤 6차 품질 검증: 돌아왔다가 다시 문 닫으면 영영 안 아물었다)
            gone = tuple(i for i in gone if i not in rec or (i in (names or {}) and not renamed(rec[i], names[i])))
            if add:
                was = {**add, **was}   # 갈라진 뒤 이름이 바뀐 기록도 바뀌기 전 상호를 적는다(먼저 적은 것은 그대로)
        if cut and was:
            if any(i in rec or home.get(i) for pair in _apart(ids, was, rec, names) for i in pair):
                seen = today   # 떼어 둘 짝 가운데 한쪽이라도 오늘 있는(자료나 오늘 묶음에) 동안은 떼어 둔 것을 잊지 않게 날을 새로 적는다
        if (seen or today) < limit:
            if not any(i in rec or home.get(i) for i in ids):
                continue   # 1년 넘게 못 본 묶음은 잊는다(번호가 하나도 오늘 자료나 오늘 묶음에 없을 때)
            seen = today   # 번호가 하나라도 오늘 있으면 잊지 않고 날을 새로 적어, 그 뒤 번호가 모두 하루 빠져도 다시 1년을 기억한다
        if cut:
            cut_out.append([seen or today, *ids, list(gone), dict(was)])
        else:
            out.append([seen or today, *ids])
    out.sort(key=lambda g: g[0], reverse=True)
    cut_out.sort(key=lambda g: g[0], reverse=True)
    now = {p["id"]: p["name"] for p in places if isinstance(p.get("name"), str) and p["name"]}
    last = {}
    for g in out + cut_out:
        for i in g[1:]:
            if isinstance(i, str) and (now.get(i) or (names or {}).get(i)):
                last[i] = now.get(i) or names[i]
    return {"묶음": out, "갈라진_묶음": cut_out, "상호": dict(sorted(last.items()))}

def link(places, prev=(), split=None, before=None):
    """같은 가게의 기록끼리 묶어 겸업 표시(also)·목록 묶음(gid)·후기 번호(ids, 맨 앞이 대표 번호)를 달고, 겸업 묶음 수를 돌려준다.
    prev 는 지난 묶음 기록(previous), 최근 것부터. 번호 목록만 줘도 된다(날·갈라짐 없이).
    split 에 사전을 주면 오늘 갈라진 것으로 본 지난 묶음 → 이름이 바뀌어 갈라졌으면 바뀌기 전 상호({} 면 서로 다른 가게로 갈라짐)를
    넣어 준다(remember 가 기억하게, 집합을 주면 묶음만). 아문 묶음은 넣지 않는다.
    before 는 번호마다 마지막으로 본 상호(names): 지난 묶음에서 오늘 자료에 남은 기록 가운데 하나라도 그사이 이름이 바뀌었으면(팔림. 팔린 가게만 남고
    나머지가 빠진 날, 며칠 빠졌다가 새 이름으로 돌아온 날, 좌표 없이 남은 채 팔린 날도) 그 묶음은 갈라진 것으로 본다(아래 떼어 두기).
    또 오늘 처음 갈라진 묶음에서 남은 기록이 모두 상호 그대로인 가게(이름 그대로인 쪽 가운데 기록이 가장 많은 쪽, 같으면 오래 가는 허가가 있는 쪽)가
    이어 가는 것으로 보고 지금 빠져 있는 번호(문 닫은 대표 등)를 그 가게에 붙인다. 이름이 바뀐 기록이 든 쪽(팔린 가게)에는 안 붙인다
    (대표 병원이 먼저 문을 닫고 남은 호텔 하나만 팔린 경우: 12-11 밤 5차 충돌 검증 재현).
    지난 묶음의 기록 가운데 하나라도 마지막으로 본 상호와 달라졌으면(팔림) 그 묶음은 오늘 갈라진 것으로 보고, 이름이 바뀐 기록은 오늘 같은 가게로
    보여도(세 글자 이상 앞부분이 같음) 그 묶음의 나머지 기록과 한 묶음에 넣지 않는다(둘 다와 닮은 세 번째 기록을 거쳐도). 옛 상호로 돌아오기 전에는
    다음 날부터도 그렇고(바뀌기 전 상호를 갈라진 묶음에 적어 둠), 그 묶음의 문 닫은 번호도 이름이 바뀐 기록이 든 묶음에는 안 붙인다.
    이미 갈라진 묶음에서 다른 기록의 이름이 바뀌어도 같다(하루 이름이 깜빡여 갈라진 다음 날 다른 기록이 팔린 경우). 이름이 바뀐 기록끼리는
    지금 상호가 같은 가게로 보일 때만(핵심이 같거나 표기만 다름) 한 묶음에 넣는다(함께 팔린 허가).
    묶여 있는 동안 마지막으로 본 상호가 새 이름으로 덮여, 옛 기록이 문 닫으면 새 주인이 그 번호를 읽었다(12-12 8차 품질 검증: 병원이 열린 채 미용실만 팔린 순서).
    떼어 둔 양쪽과 똑같이 닮은 기록(양쪽과 다 앞부분만 닮았거나 양쪽과 다 핵심이 같음)은 그 양쪽과 바로 잇지 않고(어느 가게 것인지 모른다.
    바로 닿은 잇기만 끊어, 한쪽과만 닮은 다른 기록을 거치면 그쪽에 든다: 12-12 10차 품질 재검증 — 이름 넷이 가지를 친 드문 모양),
    같은 기록과 따로 떼어 둔 두 묶음은(그 기록이 오늘 없거나 이름이 딴판으로 바뀌었어도) 지난 묶음 줄에 함께 든 적이 없으면 바로 잇지 않고
    (서로 다른 팔림으로 같은 기록에서 떨어진 둘은 같은 주인인지 모른다: 12-12 11차 품질 재검증 — 택시가 팔린 뒤 옛 가게가 낸 호텔이,
    옛 미용실이 팔린 것으로 보인 날 새 주인 택시와 묶였다. 12차 첫판은 그 미용실이 오늘 닮은 기록으로 있을 때만 봐서, 미용실이 문 닫거나
    딴판 이름으로 팔리면 묶었다. 알려진 한계 — 12차 품질 재검증: 이 떼기는 join 이 막는 짝이 아니라 바로 닿은 잇기만 끊어, 둘 다와 닮은
    세 번째 기록이 하루만 있어도 두 묶음이 이어지고, 그날 적힌 줄 때문에 다음 날부터는 함께 든 적이 있는 것으로 보아 계속 잇는다.
    핵심이 같은 잇기도 끊어, 떨어진 기록이 그날 앞부분만 닮은 다른 가게 묶음에 들 수 있다(퍼저 2928. 핵심 잇기에서 이 떼기를 빼면
    퍼저에서 남의 번호가 더 늘어 그대로 둔다: 시험 160). 택시가 팔린 뒤 옛 가게가 낸 미용실이 병원과 한 줄에 들었다가 병원이 문 닫은 날처럼
    가운데 기록이 두 단계로 떨어진 사슬은 11차처럼 묶는다),
    잇기는 번호 순서로 해 자료 순서와 상관없이 같은 결과를 낸다(12-12 9차 품질 검증: 자료 순서에 따라 앞에 온 쪽에 붙었다)."""
    prev = [_entry(e) for e in prev]
    rec = {p["id"]: p for p in places}
    # 떼어 둘 짝(_apart): 이름이 바뀐(팔린) 기록 ↔ 같은 지난 묶음의 나머지 번호(문 닫은 번호·상호를 모르는 기록까지)와, 새 상호가 다른 가게로
    # 보이는 다른 팔린 기록. 갈라진 묶음은 바뀌기 전 상호로
    # 돌아오기 전까지, 아직 안 갈라진 묶음은 오늘 마지막으로 본 상호와 달라진 기록이 있을 때(그 묶음은 오늘 갈라짐: fresh 에 바뀌기 전 상호)
    apart_pairs, fresh = set(), {}
    for S, day, cut, gone0, was in prev:
        # 이미 갈라진 묶음도 바뀌기 전 상호가 안 적힌 기록의 이름이 오늘 바뀌었으면 똑같이 본다(하루 이름이 깜빡여 갈라진 다음 날
        # 다른 기록이 팔리면, 바뀌기 전 상호에 깜빡인 기록만 적혀 있어 팔린 기록을 옛 짝과 묶었다: 12-12 9차 모의)
        new = {x: before[x] for x in S if x not in was and x in rec and x in before and renamed(rec[x], before[x])} if before else {}
        if new:
            fresh[tuple(S)] = new
        pairs = _apart(S, {**new, **was}, rec, before)
        apart_pairs.update(pairs)
        apart_pairs.update((y, x) for x, y in pairs)
    rows_of = collections.defaultdict(set)   # 번호 → 그 번호가 든 지난 묶음 줄(한 줄에 함께 든 기록은 그때 한 가게였다)
    for k, e in enumerate(prev):
        for i in e[0]:
            rows_of[i].add(k)
    no = collections.defaultdict(set)   # 번호 → 같은 묶음에 넣지 않을 번호
    for x, y in apart_pairs:
        no[x].add(y)
    buckets = collections.defaultdict(list)
    for i, p in enumerate(places):
        if p["kind"] == "tour": continue
        for k in keys(p): buckets[k].append(i)
    parent = list(range(len(places)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    ban = {i: {p["id"]} for i, p in enumerate(places) if p["id"] in no}   # 묶음 뿌리 → 그 묶음에 든, 떼어 둘 짝이 있는 번호
    def join(a, b):   # 떼어 둘 짝이 한 묶음에 들게 되는 잇기는 하지 않는다(둘 다와 닮은 세 번째 기록을 거쳐도)
        a, b = find(a), find(b)
        if a == b:
            return
        A, B = ban.get(a), ban.get(b)
        if A and B and any(y in B for x in A for y in no[x]):
            return
        if A:
            ban[b] = A | B if B else A
        parent[a] = b
    strong, weak = [], []
    for idx in buckets.values():
        if len(idx) < 2: continue
        cs = [core(places[i]["name"]) for i in idx]
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                if same(places[idx[a]], places[idx[b]], cs[a], cs[b]):
                    (strong if cs[a] == cs[b] else weak).append((idx[a], idx[b]))
    def clash(r, s):   # 두 묶음을 합치면 떼어 둘 짝이 한 묶음에 든다
        A, B = ban.get(r), ban.get(s)
        return bool(A and B and any(y in B for x in A for y in no[x]))
    def tear(edges):   # 떼어 둔 양쪽과 다 닮은 기록의 잇기: 어느 가게 것인지 모르니 어느 쪽에도 잇지 않는다(애매하면 묶지 않는다)
        out = set()
        if not ban:
            return out
        nb = collections.defaultdict(set)
        for a, b in edges:
            nb[a].add(b); nb[b].add(a)
        # 함께 든 줄은 묶음째 센다: 핵심 잇기로 합친 묶음의 기록이 든 줄을 모두 보고, 그래서 부를 때마다 다시 센다(12차 품질 재검증 변이
        # X1: 한 번만 세면 뿌리가 된 기록의 줄만 봐 자료 순서에 따라 갈렸다, 시험 158. X3: 맞닿은 두 기록끼리만 보면 주소가 가려져
        # 좌표로만 이어진 같은 주인 호텔을 뗐다, 시험 159)
        rows_in = collections.defaultdict(set)   # 묶음 뿌리 → 그 묶음 기록이 든 지난 묶음 줄
        for i, p in enumerate(places):
            if p["id"] in rows_of:
                rows_in[find(i)] |= rows_of[p["id"]]
        for a, bs in nb.items():
            ra = find(a)
            roots = {find(b) for b in bs} - {ra}
            tops = [r for r in roots if not clash(ra, r)]
            both = {r for r in tops for t in tops if r != t and clash(r, t)}
            # 제 묶음과 떼어 둔 번호(s)와 따로 떼어 둔 번호가 든 묶음(t)도, 지난 묶음 줄에 함께 든 적이 없으면 잇지 않는다: 서로 다른
            # 팔림으로 s 와 떨어진 둘은 같은 주인인지 모른다(12-12 11차 품질 재검증: 택시가 팔린 뒤 옛 가게가 낸 호텔이, 옛 미용실이 팔린
            # 것으로 보인 날 새 주인 택시와 묶였다). s 는 오늘 없거나 딴판 이름이어도 본다(12차 첫판은 s 가 오늘 닮은 기록일 때만 봐서
            # 미용실이 문 닫거나 딴판 이름으로 팔리면 묶었다: 시험 155). 함께 든 적이 있으면(갈라진 줄도 셈) 그 줄에서 같은 쪽에 있던
            # 짝이라 잇는다(시험 135·150·153)
            mine = {s for x in ban.get(ra, ()) for s in no[x]}
            both |= {t for t in tops if not rows_in[ra] & rows_in[t] and any(mine & no[x] for x in ban.get(t, ()))}
            out.update(e for b in bs if find(b) in both for e in ((a, b), (b, a)))
        return out
    # 잇기는 번호 순서로 한다: 떼어 둘 짝이 있으면 먼저 이은 쪽이 이겨, 자료 순서가 바뀌면 결과가 갈렸다(12-12 9차 품질 검증)
    order = lambda e: sorted((places[e[0]]["id"], places[e[1]]["id"]))
    torn = tear(strong)
    for a, b in sorted(strong, key=order):
        if (a, b) not in torn:
            join(a, b)
    torn = tear(weak)   # 앞부분만 같은 잇기는 핵심이 같은 잇기 뒤에: 한쪽과만 핵심이 같은 기록은 그쪽에 든다(그 핵심 잇기를 새 떼기가 끊었으면 앞부분 잇기로 다른 쪽에 들 수 있다: 위 설명의 알려진 한계, 퍼저 2928)
    for a, b in sorted(weak, key=order):
        if (a, b) not in torn:
            join(a, b)
    comps = collections.defaultdict(list)
    for i in range(len(places)):
        comps[find(i)].append(i)
    comps = list(comps.values())
    # 화면에서 열 수 있는 건 지도에 실리는(좌표 있는) 기록뿐이라 후기 번호도 그 기록들로 정한다
    lat = [sorted(places[i]["id"] for i in mem if places[i].get("lat")) for mem in comps]
    where = {pid: c for c, ids in enumerate(lat) for pid in ids}   # 지도에 실린 번호 → 묶음
    near = {places[i]["id"]: c for c, mem in enumerate(comps) if lat[c] for i in mem}   # 지도에 실린 묶음의 좌표 없는 기록까지
    alias, saw, taken = collections.defaultdict(set), collections.defaultdict(list), set()
    def lumps(xs):   # 이름이 서로 이어지는(같은 가게로 보이는) 덩어리 수
        left, n = list(xs), 0
        while left:
            n += 1
            todo = [left.pop()]
            while todo:
                x = todo.pop()
                for y in [y for y in left if alike(x, y)]:
                    left.remove(y)
                    todo.append(y)
        return n
    def alike(x, y):   # 떼어 둔 짝은 지도 밖 기록끼리도 같은 가게가 아니다
        return (x, y) not in apart_pairs and same(rec[x], rec[y], core(rec[x]["name"]), core(rec[y]["name"]))
    def stay(on, here):
        """오늘 처음 갈라진 묶음에서 이어 가는 쪽 {번호}: 남은 기록이 모두 마지막으로 본 상호 그대로인 가게 가운데 기록이 가장 많은 쪽
        (같으면 오래 가는 허가가 있는 쪽). 이름이 바뀐 기록이 든 쪽(팔린 가게)은 안 고른다. 다른 쪽에 이름을 모르는 기록만 있거나,
        지도 묶음 밖에 남은 기록이 어느 쪽과도 이름이 다른데 바뀐 것인지 모르면 빈 집합(누가 이어받았는지 모른다)."""
        if not before:
            return set()
        def kept(x):   # True 마지막으로 본 상호 그대로, False 그사이 바뀜, None 이름을 모름
            return None if x not in before else not renamed(rec[x], before[x])
        side = collections.defaultdict(list)
        for x in on:
            side[near[x]].append(x)
        calm = [c for c, xs in side.items() if all(kept(x) is True for x in xs)]
        if not calm or any(not any(kept(x) is False for x in xs) for c, xs in side.items() if c not in calm):
            return set()
        k = min(calm, key=lambda c: (-len(side[c]), min(rank(x) for x in side[c])))   # 이름 그대로인 쪽이 둘 이상(옮김·표기만 바뀜)이면 기록이 많은 쪽
        out = set(side[k])
        for x in here:
            if x in near:
                continue
            if any(alike(x, y) for y in side[k]):
                out.add(x)   # 좌표 없이 남은 같은 이름의 기록도 이어 가는 쪽
            elif not any(alike(x, y) for y in on) and kept(x) is not False:
                return set()
        return out
    for S, day, cut, gone0, was in prev:   # 최근 기록부터
        here = [i for i in S if i in rec]   # 오늘 자료에 있는 기록
        on = [x for x in here if x in near]   # 지도에 실린 묶음에 든 기록(좌표 없는 기록도 고리가 된다: 그 기록만 남은 날에도 이어지게)
        hit = {near[x] for x in on}
        # 오늘 갈라져 있음: 남은 기록이 서로 다른 가게에 들었거나, 지도 묶음 밖에 남은 기록(좌표를 잃어 주소로 안 이어짐 등)이
        # 지도 쪽 기록과 이름까지 달라졌으면(이름이 바뀌거나 팔린 가게). 좌표만 잃고 이름이 같으면 갈라진 것이 아니다.
        # 지도에 실린 기록이 하나도 없는 날은 남은 기록끼리 이름이 서로 다른 가게로 나뉘었으면(좌표 없이 남은 채 하나만 팔림)
        # 갈라진 것으로 본다(12-11 밤 6차 작은 세계 탐색: 그날 넘어가면 마지막 상호가 새 이름으로 적혀 다음 날 옛 짝 번호가 붙었다).
        # 오늘 마지막으로 본 상호와 달라진 기록이 든 묶음(fresh)도 갈라진 것이다(팔린 가게: 이름 그대로인 쪽이 있으면 그쪽이 이어 간다).
        apart = tuple(S) in fresh or len(hit) >= 2 or any(
            not any(alike(x, y) for y in on)
            for x in here if hit and x not in near) or (not hit and lumps(here) >= 2)
        back = all(i in rec for i in S if i not in gone0)   # 갈라질 때 있던 기록이 모두 오늘 자료에 있음
        keep = set()
        if cut:   # 갈라졌던 묶음은 다시 한 가게가 되면 아문다(하루 이름이 깜빡였던 경우 등). 갈라질 때 있던 기록 가운데 하나라도 아직 없으면
            # (문 닫음·빠짐) 떠난 쪽이 닫은 것일 수 있어 아물지 않는다
            if was:   # 이름이 바뀌어 갈라졌으면: 바뀌었던 기록이 모두 옛 상호로 돌아왔을 때만(새 이름 그대로인 팔린 가게 하나에는 안 붙인다).
                # 지도에 실린 기록이 없으면 아물어도 붙일 곳이 없다(아래 if not hit)
                cut = not (not apart and back and all(x in rec and not renamed(rec[x], n) for x, n in was.items()))
            else:     # 서로 다른 가게로 갈라졌으면: 지도에 남은 기록 둘 이상이 다시 한 가게가 됐을 때만
                cut = not (not apart and back and len(on) >= 2)
        elif apart:   # 팔린 가게만 남고 나머지가 빠진 날, 며칠 빠졌다 새 이름으로 돌아온 날, 좌표 없이 남은 채 팔린 날도 여기(fresh)
            cut, keep = True, stay(on, here)
        if cut and isinstance(split, dict):   # 이름이 바뀌어 갈라졌으면 그 기록의 바뀌기 전 상호
            split[tuple(S)] = fresh.get(tuple(S), {})
        elif cut and split is not None:
            split.add(tuple(S))
        if not hit:
            continue   # 지도에 실린 묶음과 닿지 않음: 묶음 기록(remember)이 기억한다(1년, 그 뒤에도 번호가 하나라도 오늘 있으면)
        for c in hit:
            saw[c].append(S)
        if cut and not keep:
            continue   # 갈라진 묶음: 지도에 없는 번호를 어느 쪽에도 붙이지 않는다(누가 이어받았는지 모른다). 대표 번호를 되찾는 데만 쓴다
        if keep:   # 오늘 처음 갈라졌고 상호 그대로 남은 가게가 이어 감(stay): 그 가게에 지금 빠져 있는 번호(문 닫은 대표 등)와 그쪽의 좌표 없는 기록만
            # 붙인다(팔려 나간 쪽 번호는 안 붙인다). 다음 날부터는 그 가게의 '묶음' 줄이 이어 간다
            (c,) = {near[x] for x in keep if x in near}
            gone = {i for i in S if i not in where and i not in taken and (i not in rec or i in keep)}
        else:
            (c,) = hit
            gone = {i for i in S if i not in where and i not in taken}   # 지도에 없는 번호는 남은 묶음에 별칭으로. 한 번호는 한 묶음에만(먼저 본 최근 기록이 이긴다)
        if any(i in no for i in gone):   # 떼어 둔 짝(팔린 기록)이 든 묶음에는 그 짝의 옛 번호를 안 붙인다(다른 기록을 거쳐 이어진 묶음이라도)
            mine = {places[j]["id"] for j in comps[c]}
            gone = {i for i in gone if not no[i] & mine}
        alias[c].update(gone)
        taken |= gone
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
        # 대표 번호는 한 번 정하면 바꾸지 않는다(그 번호로 후기·사장님 정보가 쌓인다). 지난 기록의 대표 가운데 이 묶음에 든 번호를 고르되,
        # 그 기록의 번호가 오늘 이 묶음에 가장 많이 남은 쪽이 먼저(갈라졌다 다시 합쳐진 원래 묶음의 대표가, 갈라진 동안 임시로 선 대표보다 먼저),
        # 같으면 오래 가는 허가 순. 지난 대표가 없으면 오래 가는 허가 순.
        best = {}
        for S in saw.get(c, ()):
            if S[0] in pool:
                best[S[0]] = max(best.get(S[0], 0), len(pool.intersection(S)))
        top = max(best.values(), default=None)
        head = min([a for a, v in best.items() if v == top] or lat[c], key=rank)
        ids = [head] + sorted(pool - {head})
        for i in mem:
            places[i]["ids"] = ids
            if len(lat[c]) >= 2:
                places[i]["gid"] = "g" + head
    return n
