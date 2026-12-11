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
SAME_WORD = (("pet", "펫"), ("센타", "센터"), ("가축병원", "동물병원"))   # 같은 뜻의 다른 표기

def renamed(p, old):
    """기록 p 의 상호가 마지막으로 본 상호 old 에서 바뀌어(팔림·다른 가게) 옛 이름의 자기와 같은 가게로 안 보이나.
    같은 가게로 보는 것은 업종 낱말을 뺀 핵심(core, 두 글자 이상)이 같거나 표기만 바뀐 것뿐이다: 띄어쓰기·대소문자, 펫↔PET, 센타↔센터,
    가축병원↔동물병원, '본점·종합·반려견'이 붙거나 빠짐. 핵심은 이 낱말을 지우기 전 상호로도 견준다(지우면 핵심이 너무 짧아지는 상호).
    낱말은 자비스가 정한 값: 12-12 실제 같은 자리 후속 허가 짝(가축병원·종합)과 6차 품질 검증 목록(본점·반려견)에서 골랐고,
    '지점'은 '명지점'처럼 지명에 섞여 뺐다. 동물약국은 핵심이 같거나 띄어쓰기·대소문자만 다를 때.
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
    return not any(len(x) >= 2 and x == y for x, y in ((core(a), core(b)), (core(p["name"]), core(old))))

LASTING = ["hospital", "grooming", "boarding"]   # 12-03 → 12-11 사이 사라진 허가 비율: 병원 0.21% < 미용 0.32% < 위탁관리 0.42% (운송 1.46%)

def rank(pid):
    """대표 번호를 고르는 순서: 오래 가는 허가부터 (병원 → 미용 → 위탁관리 → 다른 인허가 → 문화정보원)."""
    k = pid.split("-")[0]
    return (LASTING.index(k) if k in LASTING else 4 if k == "cul" else 3, pid)

REG = "groups.json"   # data/ 안의 묶음 기록 (가게 자료 파일이 아니다)
NOTE = ("가게 묶음 번호 기록(tools/link.py). 줄마다 [마지막으로 본 날, 대표 번호, 같은 가게의 다른 번호...], 최근 것부터. "
        "'묶음'은 오늘 묶음과 자료에서 빠진 지난 묶음: 가게가 돌아오면 같은 대표 번호로 다시 묶고, 허가 하나가 사라지면 남은 묶음에 별칭으로 붙인다. "
        "'갈라진_묶음'은 남은 기록이 서로 다른 가게로 갈라졌거나 남은 기록이 모두 마지막으로 본 상호와 달라진 지난 묶음(이름이 바뀌거나 팔리거나 옮긴 가게). "
        "줄 끝 목록은 갈라질 때 이미 자료에서 빠져 있던 번호(그 기록이 나중에 옛 상호가 아닌 이름으로, 또는 상호를 모른 채 나타나면 뺀다), 그 뒤 사전은 이름이 바뀌어 갈라졌을 때 바뀌기 전 상호: "
        "갈라진 동안은 지도에 없는 번호를 어느 가게에도 붙이지 않고(대표 번호를 되찾는 데만 쓴다. 갈라진 날 상호 그대로 남은 가게가 있고 다른 쪽마다 이름이 바뀐 기록이 있거나 모두 상호 그대로면 "
        "그 가게(여럿이면 기록이 가장 많은 가게)에 그날 빠져 있던 번호를 붙여, 그 가게의 '묶음' 줄이 이어 간다), 갈라질 때 있던 기록이 모두 돌아와 "
        "다시 한 가게가 되면(이름이 바뀌어 갈라졌으면 옛 상호로 돌아오면) 아물어 그 번호들을 다시 붙인다. 지난 묶음은 1년 동안 기억하고, 오늘 묶음과 번호가 겹칠 수 있다. "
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
    (바뀌기 전 상호는 처음 갈라진 날 것 그대로. 빠져 있던 번호는 그 기록이 마지막으로 본 상호가 아닌 이름으로(상호를 모르면 그대로) 나타나면 뺀다:
    다른 가게일 수 있어 그다음부터는 아물 때 그 기록도 있어야 한다. 옛 상호 그대로 돌아왔으면 두어, 돌아왔다가 다시 문 닫아도 아문다).
    '상호'는 기록에 든 번호마다 마지막으로 본 상호: 오늘 자료에 있으면 오늘 상호, 없으면 names(어제까지 마지막으로 본 상호)에서 이어 적는다.
    지난 묶음은 keep_days 동안 기억하고, 그래서 오늘 묶음과 번호가 겹칠 수 있다."""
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
        if (seen or today) < limit:
            continue   # 1년 넘게 못 본 묶음은 잊는다
        if not cut and (tuple(ids) in split or len({shop[i] for i in ids if i in shop}) >= 2):
            cut, gone = True, tuple(i for i in ids if i not in here)   # 오늘 갈라짐: 지금 자료에 없는 번호를 적어 둔다(아물 때 다시 붙일 번호)
            was = split.get(tuple(ids)) or {} if isinstance(split, dict) else {}
        elif cut:
            # 갈라질 때 빠져 있던 번호가 오늘 마지막으로 본 상호가 아닌 이름으로(상호를 모르면 그대로) 나타났으면 다른 가게일 수 있어 뺀다.
            # 옛 상호 그대로 돌아왔으면 둔다(12-11 밤 6차 품질 검증: 돌아왔다가 다시 문 닫으면 영영 안 아물었다)
            gone = tuple(i for i in gone if i not in rec or (i in (names or {}) and not renamed(rec[i], names[i])))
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
    before 는 번호마다 마지막으로 본 상호(names): 지난 묶음에서 오늘 자료에 남은 기록이 모두 그사이 이름이 바뀌었으면
    (팔린 가게만 남고 나머지가 빠진 날, 며칠 빠졌다가 새 이름으로 돌아온 날, 좌표 없이 남은 채 팔린 날) 같은 가게인지 알 수 없어 갈라진 것으로 본다.
    또 오늘 처음 갈라진 묶음에서 남은 기록이 모두 상호 그대로인 가게(이름 그대로인 쪽 가운데 기록이 가장 많은 쪽, 같으면 오래 가는 허가가 있는 쪽)가
    이어 가는 것으로 보고 지금 빠져 있는 번호(문 닫은 대표 등)를 그 가게에 붙인다. 이름이 바뀐 기록이 든 쪽(팔린 가게)에는 안 붙인다
    (대표 병원이 먼저 문을 닫고 남은 호텔 하나만 팔린 경우: 12-11 밤 5차 충돌 검증 재현)."""
    prev = [_entry(e) for e in prev]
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
    rec = {p["id"]: p for p in places}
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
    def alike(x, y):
        return same(rec[x], rec[y], core(rec[x]["name"]), core(rec[y]["name"]))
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
        apart = len(hit) >= 2 or any(
            not any(alike(x, y) for y in on)
            for x in here if hit and x not in near) or (not hit and lumps(here) >= 2)
        back = all(i in rec for i in S if i not in gone0)   # 갈라질 때 있던 기록이 모두 오늘 자료에 있음
        moved, keep = {}, set()
        if cut:   # 갈라졌던 묶음은 다시 한 가게가 되면 아문다(하루 이름이 깜빡였던 경우 등). 갈라질 때 있던 기록 가운데 하나라도 아직 없으면
            # (문 닫음·빠짐) 떠난 쪽이 닫은 것일 수 있어 아물지 않는다
            if was:   # 이름이 바뀌어 갈라졌으면: 바뀌었던 기록이 모두 옛 상호로 돌아왔을 때만(새 이름 그대로인 팔린 가게 하나에는 안 붙인다)
                cut = not (not apart and back and hit and all(x in rec and not renamed(rec[x], n) for x, n in was.items()))
            else:     # 서로 다른 가게로 갈라졌으면: 지도에 남은 기록 둘 이상이 다시 한 가게가 됐을 때만
                cut = not (not apart and back and len(on) >= 2)
        elif apart:
            cut, keep = True, stay(on, here)
        elif before and here:   # 남은 기록(지도 밖 포함)이 모두 마지막으로 본 상호와 달라졌으면(팔린 가게만 남고 나머지가 빠진 날,
            # 며칠 빠졌다 새 이름으로 돌아온 날, 좌표 없이 남은 채 팔린 날) 같은 가게인지 모른다
            moved = {x: before[x] for x in here if x in before and renamed(rec[x], before[x])}
            cut = len(moved) == len(here)
        if cut and isinstance(split, dict):
            split[tuple(S)] = moved if moved and len(moved) == len(here) else {}
        elif cut and split is not None:
            split.add(tuple(S))
        if not hit:
            continue   # 지도에 실린 묶음과 닿지 않음: 묶음 기록(remember)이 1년 동안 기억한다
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
