# 가게 묶음(link.py) 시험. 하나라도 틀리면 끝 코드 1 — 매일 갱신(GitHub Actions)이 자료를 만들기 전에 돌린다.
# 돌리기: python3 -B tools/test_link.py
import copy, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import link

A = "서울특별시 강남구 테헤란로 1"
B = "부산광역시 해운대구 해운대로 5"
def P(i, kind, name, lat=37.5, addr=A):
    return {"id": i, "kind": kind, "name": name, "addr": addr, "tel": "", "lat": lat, "lng": 127.0 if lat else None}
def run(ps, prev=()):
    ps = copy.deepcopy(ps); link.link(ps, prev)
    return {p["id"]: (p.get("ids"), p.get("gid"), p.get("also")) for p in ps}
def day(ps, prev, today, before=None):   # 하루치: collect 와 같은 순서로, 지난 기록(과 어제 상호)으로 묶고 다음 기록을 만든다
    ps, split = copy.deepcopy(ps), {}
    link.link(ps, prev, split=split, before=before)
    return ps, link.remember(ps, prev, today, split=split, names=before)
back = link.entries   # 다음 날 읽는 모양 [(ids, 날, 갈라짐, 갈라질 때 빠져 있던 번호, 바뀌기 전 상호)]으로
R = lambda rows, cut=(): {"묶음": rows, "갈라진_묶음": list(cut)}
nr = lambda reg: {k: v for k, v in reg.items() if k != "상호"}   # 묶음 줄만(마지막으로 본 상호는 빼고)
nm = lambda ps: {p["id"]: p["name"] for p in ps if p.get("lat")}   # 어제 화면 자료의 상호
def walk(days):   # collect 와 같은 순서로 여러 날: 지난 기록과 마지막으로 본 상호(기록의 '상호' + 어제 지도)를 넘긴다
    reg, yest = None, []
    for ps, today in days:
        ps, reg = day(ps, back(reg) if reg else [], today, before={**(reg or {}).get("상호", {}), **nm(yest)})
        yest = ps
    return ps, reg
ids_of = lambda ps, i: next(p for p in ps if p["id"] == i).get("ids")
bad = N = 0
def ok(c, m):
    global bad, N
    bad += not c; N += 1
    print(("통과 " if c else "!! 실패 ") + m)

# 같은 가게인가
r = run([P("hospital-1", "hospital", "해피동물병원"), P("grooming-1", "grooming", "해피 미용"), P("boarding-1", "boarding", "해피호텔"), P("pharmacy-1", "pharmacy", "해피동물약국")])
ok(r["grooming-1"][0] == ["hospital-1", "boarding-1", "grooming-1"], "1 병원·미용·호텔 한 묶음, 대표는 병원")
ok(r["pharmacy-1"] == (None, None, None), "2 같은 건물 약국은 안 묶임")
ok(r["grooming-1"][1] == "ghospital-1" and r["hospital-1"][2] == ["boarding", "grooming"], "3 목록 묶음·다른 종류 표시")
r = run([P("hospital-2", "hospital", "강남동물병원"), P("grooming-2", "grooming", "강남애견백화점"), P("shop-x", "shop", "다이소 롯데마트영통"), P("shop-y", "shop", "롯데마트영통")])
ok(all(v == (None, None, None) for v in r.values()), "4 짧은 동네 이름·앞에 붙은 다른 말은 안 묶임")
r = run([P("hospital-3", "hospital", "스마트동물병원 강동암사점"), P("grooming-3", "grooming", "스마트동물병원")])
ok(r["grooming-3"][0] == ["hospital-3", "grooming-3"], "5 뒤에 지점 이름만 붙은 같은 가게는 묶임")
r = run([P("hospital-20", "hospital", "충북대학교 동물병원"), P("cul-aaa", "culture", "충북대학교박물관"), P("cul-bbb", "shop", "롯데마트 안성점"), P("hospital-21", "hospital", "롯데마트 안성점 쿨펫")])
ok(all(v == (None, None, None) for v in r.values()), "6 캠퍼스 안 박물관·마트 안 병원은 앞부분이 같아도 안 묶임")
r = run([P("cul-ggg", "culture", "경주예술의전당"), P("cul-hhh", "culture", "경주예술의전당 알천미술관")])
ok(all(v == (None, None, None) for v in r.values()), "7 문화시설 단지 안의 다른 곳은 안 묶임")
r = run([P("grooming-22", "grooming", "도그원"), P("cul-ccc", "cafe", "도그원 애견카페")])
ok(r["cul-ccc"][0] == ["grooming-22", "cul-ccc"], "8 문화정보원 장소도 이름 핵심이 같으면 묶임")
r = run([P("grooming-23", "grooming", "핑크언니PET샵"), P("cul-ddd", "shop", "핑크언니펫샵")])
ok(r["cul-ddd"][0] == ["grooming-23", "cul-ddd"], "9 표기만 다른 문화정보원 가게는 묶임")
r = run([P("hospital-24", "hospital", "아마존동물병원"), P("cul-eee", "shop", "아마존 애견용품할인마트"), P("grooming-24", "grooming", "아마존")])
ok(r["cul-eee"][0] == ["hospital-24", "cul-eee", "grooming-24"], "10 '마트'가 긴 쪽 업종 이름에만 있으면 같은 가게")
r = run([P("cul-fff", "shop", "스마트펫"), P("grooming-25", "grooming", "스마트펫 강남점")])
ok(r["cul-fff"][0] == ["grooming-25", "cul-fff"], "11 '스마트'는 마트가 아니다")

# 대표 번호 이어받기
r = run([P("grooming-9", "grooming", "멍멍살롱"), P("hospital-9", "hospital", "멍멍 동물병원")], prev=[["boarding-9", "grooming-9"]])
ok(r["grooming-9"][0] == ["boarding-9", "grooming-9", "hospital-9"], "12 대표 번호가 사라져도 별칭으로 남고 대표 그대로")
r = run([P("grooming-8", "grooming", "멍멍살롱")], prev=[["boarding-8", "grooming-8"]])
ok(r["grooming-8"][0] == ["boarding-8", "grooming-8"] and r["grooming-8"][1] is None, "13 혼자 남아도 옛 번호 후기를 읽음(목록 묶음은 없음)")
r = run([P("grooming-7", "grooming", "구름"), P("hospital-7", "hospital", "구름동물병원")], prev=[["grooming-7", "hospital-7"]])
ok(r["hospital-7"][0] == ["grooming-7", "hospital-7"], "14 한 번 정한 대표 번호는 병원이 있어도 안 바뀜")
r = run([P("grooming-6", "grooming", "별빛"), P("hospital-6", "hospital", "달빛동물병원")], prev=[["grooming-6", "hospital-6"]])
ok(r["hospital-6"][0] is None and r["grooming-6"][0] is None, "15 이름이 바뀌어 갈라지면 남은 번호끼리 섞지 않음")
r = run([P("grooming-5", "grooming", "하늘"), P("boarding-5", "boarding", "하늘 호텔", lat=35.1, addr=B)], prev=[["hospital-5", "grooming-5", "boarding-5"]])
ok(all("hospital-5" not in (v[0] or []) for v in r.values()), "16 상호를 모를 때(첫 실행) 남은 기록이 서로 다른 가게로 갈라진 날 사라진 번호는 어느 쪽에도 안 붙임(누가 이어받았는지 모름. 상호를 알면 이름 그대로인 쪽이 받음: 시험 56·58)")
r = run([P("grooming-4", "grooming", "초코", lat=None)], prev=[["grooming-4", "boarding-4"]])
ok(r["grooming-4"][0] is None, "17 지도에 없는 기록만 남으면 묶지 않음")
ps = [P("grooming-50", "grooming", "솔밭"), P("grooming-51", "grooming", "달밭", lat=35.1, addr=B), P("boarding-51", "boarding", "달밭 호텔", lat=35.1, addr=B)]
r = run(ps, prev=[["hospital-50", "grooming-50"], ["boarding-51", "grooming-51"], ["hospital-50", "boarding-51", "grooming-51"]])
ok(r["grooming-50"][0] == ["hospital-50", "grooming-50"] and r["grooming-51"][0] == ["boarding-51", "grooming-51"],
   "18 사라진 번호는 최근 기록이 붙인 한 묶음에만(오래된 기록이 다른 묶음에 또 붙이지 않음)")

# 묶음 기록(groups.json): 며칠 빠짐·좌표 없음·잠깐 갈라짐
ps, reg = day([P("hospital-30", "hospital", "솔빛동물병원"), P("grooming-30", "grooming", "솔빛 미용")], [], "2026-12-11")
ok(nr(reg) == R([["2026-12-11", "hospital-30", "grooming-30"]]), "19 첫날 기록")
ps, reg = day([P("grooming-30", "grooming", "솔빛 미용", lat=None)], back(reg), "2026-12-12")
ok(nr(reg) == R([["2026-12-11", "hospital-30", "grooming-30"]]), "20 둘 다 지도에서 빠진 날은 지난 기록을 그대로 기억")
ps, reg = day([P("grooming-30", "grooming", "솔빛 미용")], back(reg), "2026-12-13")
ok(ids_of(ps, "grooming-30") == ["hospital-30", "grooming-30"] and nr(reg) == R([["2026-12-13", "hospital-30", "grooming-30"]]), "21 돌아오면 같은 대표 번호로 다시 묶음(병원은 별칭)")
ps, reg = day([P("x-1", "grooming", "다른가게")], [(["hospital-31", "grooming-31"], "2025-12-01")], "2026-12-13")
ok(nr(reg) == R([]), "22 1년 넘게 안 보인 기록은 지움")
ps, reg = day([P("hospital-40", "hospital", "보리동물병원"), P("transport-40", "transport", "보리"), P("grooming-40", "grooming", "보리 미용", lat=None)], [], "2026-12-11")
ps, reg = day([P("transport-40", "transport", "보리", lat=None), P("grooming-40", "grooming", "보리 미용"), P("boarding-40", "boarding", "보리호텔")], back(reg), "2026-12-12")
ok(ids_of(ps, "grooming-40") == ["hospital-40", "boarding-40", "grooming-40", "transport-40"], "23 기록된 번호가 다 지도 밖이어도 좌표 없는 기록이 고리가 되어 대표 그대로")
ps, reg = day([P("grooming-41", "grooming", "구름"), P("hospital-41", "hospital", "구름동물병원")], [(["grooming-41", "hospital-41"], "2026-12-10")], "2026-12-11")
ps, reg = day([P("grooming-41", "grooming", "구름"), P("hospital-41", "hospital", "하늘동물병원")], back(reg), "2026-12-12")
ok(nr(reg) == R([], [["2026-12-11", "grooming-41", "hospital-41", [], {}]]), "24 이름이 바뀌어 갈라진 날은 지난 묶음을 갈라진 묶음으로 기억")
ps, reg = day([P("grooming-41", "grooming", "구름"), P("hospital-41", "hospital", "구름동물병원")], back(reg), "2026-12-13")
ok(ids_of(ps, "hospital-41") == ["grooming-41", "hospital-41"], "25 다시 합쳐지면 대표 번호 그대로(병원이 있어도)")
ps, reg = day([P("hospital-42", "hospital", "노을동물병원"), P("grooming-42", "grooming", "노을")], [], "2026-12-11")
ps, reg = day([P("hospital-42", "hospital", "새벽동물병원"), P("grooming-42", "grooming", "노을"), P("boarding-42", "boarding", "노을호텔")], back(reg), "2026-12-12")
ok(ids_of(ps, "grooming-42") == ["grooming-42", "boarding-42"], "26 옛 대표(병원)가 갈라져 나가면 남은 묶음은 새 대표")
ps, reg = day([P("grooming-42", "grooming", "노을"), P("boarding-42", "boarding", "노을호텔")], back(reg), "2026-12-13")
ok(ids_of(ps, "grooming-42") == ["grooming-42", "boarding-42"] and reg["갈라진_묶음"] == [["2026-12-11", "hospital-42", "grooming-42", [], {}]],
   "27 갈라져 나간 옛 대표가 나중에 사라져도 남은 묶음에 안 붙이고 대표 그대로(되돌아가지 않음)")
r = run([P("grooming-43", "grooming", "바람"), P("hospital-43", "hospital", "바람동물병원")], prev=[(["grooming-43", "x-1"], "2026-12-12"), (["hospital-43", "x-2"], "2026-12-12")])
ok(r["grooming-43"][0][0] == "hospital-43", "28 같은 날 두 묶음이 합쳐지면 오래 가는 허가(병원)가 대표")

# 갈라진 묶음은 번호를 다른 가게에 붙이지 않는다 (12-11 밤 4차 품질 검증 재현)
ps, reg = day([P("hospital-44", "hospital", "구름동물병원"), P("grooming-44", "grooming", "구름")], [], "2026-12-11")
ps, reg = day([P("hospital-44", "hospital", "구름동물병원"), P("grooming-44", "grooming", "하늘미용")], back(reg), "2026-12-12")
ok(nr(reg) == R([], [["2026-12-11", "hospital-44", "grooming-44", [], {}]]), "29 미용실 이름이 바뀌어 다른 가게가 되면 갈라진 묶음으로 기억")
ps, reg = day([P("grooming-44", "grooming", "하늘미용")], back(reg), "2027-01-20")
ok(ids_of(ps, "grooming-44") is None and nr(reg) == R([], [["2026-12-11", "hospital-44", "grooming-44", [], {}]]), "30 한참 뒤 병원이 문을 닫아도 이름이 바뀐 미용실에 병원 번호를 안 붙임")
ps, reg = day([P("hospital-45", "hospital", "솔빛동물병원"), P("grooming-45", "grooming", "솔빛")], [], "2026-12-11")
ps, reg = day([P("hospital-45", "hospital", "새봄동물병원"), P("grooming-45", "grooming", "솔빛")], back(reg), "2026-12-12")
ps, reg = day([P("grooming-45", "grooming", "솔빛")], back(reg), "2026-12-13")
ok(ids_of(ps, "grooming-45") is None, "31 팔려서 이름이 바뀐 병원이 하루 빠져도 남은 미용실 후기는 미용실 번호로")
ps, reg = day([P("hospital-46", "hospital", "도토리동물병원"), P("cul-46", "cafe", "도토리")], [], "2026-12-11")
ps, reg = day([P("hospital-46", "hospital", "도토리동물병원"), P("cul-46", "cafe", "솔방울")], back(reg), "2026-12-12")
ps, reg = day([P("hospital-46", "hospital", "도토리동물병원"), P("cul-46", "cafe", "솔방울", lat=None)], back(reg), "2026-12-13")
ok(ids_of(ps, "hospital-46") is None, "32 이름이 바뀐 카페가 다음 날 좌표를 잃어도 옛 병원 화면에 안 붙음")
ps, reg = day([P("hospital-47", "hospital", "보람동물병원"), P("grooming-47", "grooming", "보람")], [], "2026-12-11")
ps, reg = day([P("hospital-47", "hospital", "보람동물병원"), P("grooming-47", "grooming", "다솜", lat=None)], back(reg), "2026-12-12")
ok(ids_of(ps, "hospital-47") is None and reg["갈라진_묶음"] == [["2026-12-11", "hospital-47", "grooming-47", [], {}]],
   "33 이름이 바뀐 날 좌표까지 빠져도(주소로 다른 가게임을 앎) 안 붙이고 갈라진 묶음으로 기억")
M = "서울특별시 강남구 ***"   # 가려진 주소: 주소 열쇠가 없어 좌표로만 이어진다
ps, reg = day([P("hospital-70", "hospital", "초록동물병원", lat=37.6, addr=M), P("grooming-70", "grooming", "초록", lat=37.6)], [], "2026-12-11")
ps, reg = day([P("hospital-70", "hospital", "초록동물병원", lat=37.6, addr=M), P("grooming-70", "grooming", "초록", lat=None)], back(reg), "2026-12-12")
ok(ids_of(ps, "hospital-70") == ["hospital-70", "grooming-70"] and nr(reg) == R([["2026-12-12", "hospital-70", "grooming-70"]]),
   "34 좌표만 잃어 주소로 안 이어져도 이름이 같으면 갈라진 것이 아니고 계속 이어감")
G3 = [P("grooming-48", "grooming", "구름"), P("hospital-48", "hospital", "구름동물병원"), P("boarding-48", "boarding", "구름호텔")]
ps, reg = day(G3, [(["grooming-48", "boarding-48", "hospital-48"], "2026-12-10")], "2026-12-11")
ps, reg = day([P("grooming-48", "grooming", "구룸")] + G3[1:], back(reg), "2026-12-12")
ok(ids_of(ps, "hospital-48") == ["hospital-48", "boarding-48"], "35 대표 기록 이름이 하루 바뀌면 남은 묶음은 그날만 임시 대표")
ps, reg = day(G3, back(reg), "2026-12-13")
ok(ids_of(ps, "hospital-48") == ["grooming-48", "boarding-48", "hospital-48"] and nr(reg) == R([["2026-12-13", "grooming-48", "boarding-48", "hospital-48"]]),
   "36 이름이 돌아와 다시 합쳐지면 원래 대표 번호를 되찾고 갈라진 기억은 끝남")
ps, reg = day([P("x-2", "grooming", "다른가게")], [(["hospital-49", "grooming-49"], "2025-12-01", True)], "2026-12-13")
ok(nr(reg) == R([]), "37 갈라진 묶음도 1년 넘게 지나면 잊음")

# 갈라졌다가 다시 한 가게가 되면 아문다 (12-11 밤 5차: 4차 검증관 모의에서 하루 이름 깜빡임 뒤 문 닫은 대표 번호를 잃던 것)
G4 = [P("grooming-71", "grooming", "다래"), P("boarding-71", "boarding", "다래호텔"), P("transport-71", "transport", "다래")]
H4 = ["hospital-71", "boarding-71", "grooming-71", "transport-71"]
ps, reg = day(G4, [(["hospital-71", "grooming-71", "boarding-71", "transport-71"], "2026-12-10")], "2026-12-11")
ok(ids_of(ps, "grooming-71") == H4, "38 문 닫은 대표(병원)는 남은 묶음의 별칭으로 대표 그대로")
ps, reg = day([G4[0], P("boarding-71", "boarding", "깜빡호텔"), G4[2]], back(reg), "2026-12-12")
ok(ids_of(ps, "grooming-71") == ["grooming-71", "transport-71"] and reg["갈라진_묶음"] == [["2026-12-11", *H4, ["hospital-71"], {}]],
   "39 상호를 모를 때(첫 실행) 하루 이름이 깜빡여 갈라지면 그날 이미 빠져 있던 번호(문 닫은 대표)를 적어 두고 아무 데도 안 붙임(상호를 알면 이름 그대로인 쪽이 받음)")
ps, reg = day(G4, back(reg), "2026-12-13")
ok(ids_of(ps, "grooming-71") == H4 and nr(reg) == R([["2026-12-13", *H4]]), "40 다음 날 다시 한 가게가 되면 아물어 문 닫은 대표 번호를 되찾고 갈라진 기억은 끝남")
ps, reg = day([P("hospital-72", "hospital", "마루동물병원"), P("grooming-72", "grooming", "마루"), P("boarding-72", "boarding", "마루호텔")], [], "2026-12-11")
ps, reg = day([P("hospital-72", "hospital", "마루동물병원"), P("grooming-72", "grooming", "마루"), P("boarding-72", "boarding", "바다호텔")], back(reg), "2026-12-12")
ps, reg = day([P("hospital-72", "hospital", "마루동물병원"), P("grooming-72", "grooming", "마루")], back(reg), "2027-01-20")
ok(ids_of(ps, "hospital-72") == ["hospital-72", "grooming-72"] and reg["갈라진_묶음"] == [["2026-12-11", "hospital-72", "boarding-72", "grooming-72", [], {}]],
   "41 팔려 나간 기록이 나중에 문을 닫으면 아물지 않아 그 번호(새 주인 후기)를 옛 가게에 안 붙임")

# 팔린 가게만 남고 나머지가 빠진 날 (12-11 밤 5차: 4차 검증관 모의에 남은 잘못 붙음. 어제 화면 자료의 상호와 견준다)
M3 = [P("hospital-73", "hospital", "마루동물병원"), P("grooming-73", "grooming", "마루"), P("boarding-73", "boarding", "마루호텔")]
ps, r1 = day(M3, [], "2026-12-11")
y1 = {p["id"]: p["name"] for p in M3}
ps, reg = day([P("boarding-73", "boarding", "바다호텔")], back(r1), "2026-12-12", before=y1)
ok(ids_of(ps, "boarding-73") is None and reg["갈라진_묶음"] == [["2026-12-11", "hospital-73", "boarding-73", "grooming-73", ["hospital-73", "grooming-73"], {"boarding-73": "마루호텔"}]],
   "42 팔려 이름이 바뀐 기록만 남고 나머지가 빠진 날은 빠진 번호를 그 가게에 안 붙임")
ps, reg = day([P("boarding-73", "boarding", "바다호텔")], back(reg), "2026-12-13", before={"boarding-73": "바다호텔"})
ok(ids_of(ps, "boarding-73") is None and len(reg["갈라진_묶음"]) == 1, "43 다음 날도 그 가게 하나만 남아 있으면 아물지 않음(새 이름이 그대로여도)")
ps, reg = day([P("boarding-73", "boarding", "마루호텔")], back(r1), "2026-12-12", before=y1)
ok(ids_of(ps, "boarding-73") == ["hospital-73", "boarding-73", "grooming-73"], "44 이름이 그대로면 빠진 번호를 별칭으로 붙여 대표 그대로")
ps, r1 = day([P("hospital-74", "hospital", "보라동물병원"), P("grooming-74", "grooming", "보라")], [], "2026-12-11")
ps, reg = day([P("grooming-74", "grooming", "깜빡")], back(r1), "2026-12-12", before={"hospital-74": "보라동물병원", "grooming-74": "보라"})
ok(ids_of(ps, "grooming-74") is None, "45 하루 이름이 깜빡인 기록만 남은 날도 안 붙임")
ps, reg = day([P("hospital-74", "hospital", "보라동물병원"), P("grooming-74", "grooming", "보라")], back(reg), "2026-12-13", before={"grooming-74": "깜빡"})
ok(ids_of(ps, "grooming-74") == ["hospital-74", "grooming-74"] and nr(reg) == R([["2026-12-13", "hospital-74", "grooming-74"]]),
   "46 다음 날 이름이 돌아오면 아물어 다시 한 가게(대표 그대로)")
ps, reg = day([P("hospital-75", "hospital", "다솜동물병원"), P("grooming-75", "grooming", "다솜")], [], "2026-12-11")
ps, reg = day([P("grooming-75", "grooming", "다솜")], back(reg), "2026-12-12", before={"hospital-75": "다솜동물병원", "grooming-75": "다솜"})
ok(ids_of(ps, "grooming-75") == ["hospital-75", "grooming-75"], "47 병원이 문을 닫으면 남은 미용실 하나에 병원 번호를 별칭으로(이름 그대로)")
ps, reg = day([P("grooming-75", "grooming", "깜빡")], back(reg), "2026-12-13", before={"grooming-75": "다솜"})
ok(ids_of(ps, "grooming-75") is None and reg["갈라진_묶음"] == [["2026-12-12", "hospital-75", "grooming-75", ["hospital-75"], {"grooming-75": "다솜"}]],
   "48 그 미용실 이름이 하루 바뀌면 그날은 병원 번호를 안 붙이고 바뀌기 전 상호를 적어 둠")
ps, reg = day([P("grooming-75", "grooming", "다솜")], back(reg), "2026-12-14", before={"grooming-75": "깜빡"})
ok(ids_of(ps, "grooming-75") == ["hospital-75", "grooming-75"] and nr(reg) == R([["2026-12-14", "hospital-75", "grooming-75"]]),
   "49 옛 상호로 돌아오면 혼자 남은 가게라도 아물어 병원 번호를 되찾음")

# 갈라진 날 어제 상호 그대로 남은 가게가 하나뿐이면 그 가게가 이어 간다 (12-11 밤 6차: 5차 충돌 검증 재현. 4차는 맞게 이어받던 경우)
G5 = [P("grooming-81", "grooming", "구름"), P("transport-81", "transport", "구름"), P("boarding-81", "boarding", "구름호텔")]
D5 = [P("hospital-81", "hospital", "구름동물병원")] + G5
S5 = G5[:2] + [P("boarding-81", "boarding", "바다호텔")]
H5 = ["hospital-81", "grooming-81", "transport-81"]
ps, reg = day(D5, [], "2026-12-11")
ps, reg = day(G5, back(reg), "2026-12-12", before=nm(D5))
r56 = reg
ps, reg = day(S5, back(reg), "2026-12-13", before=nm(G5))
ok(ids_of(ps, "grooming-81") == H5 and ids_of(ps, "boarding-81") is None,
   "50 대표(병원)가 문 닫은 뒤 남은 호텔 하나만 팔리면 이름 그대로인 미용·운송이 병원 번호를 이어받음(팔린 호텔에는 안 붙음)")
ps, reg = day(S5, back(reg), "2027-03-01", before=nm(S5))
ok(ids_of(ps, "grooming-81") == H5 and reg["묶음"][0] == ["2027-03-01", *H5], "51 다음 날부터는 남은 가게의 묶음 기록이 이어 감")
r57 = reg
ps, reg = day(S5[1:], back(r57), "2027-03-02", before=nm(S5))
ok(ids_of(ps, "transport-81") == H5 and ids_of(ps, "boarding-81") is None, "52 그 뒤 미용이 문을 닫아도 운송이 병원·미용 번호를 이어받고, 팔린 호텔에는 안 붙음")
ps, reg = day([P("grooming-81", "grooming", "하늘"), P("transport-81", "transport", "하늘"), S5[2]], back(r57), "2027-03-02", before=nm(S5))
ok(ids_of(ps, "grooming-81") == ["grooming-81", "transport-81"], "53 이어 가던 가게도 통째로 이름이 바뀌면(팔림) 병원 번호를 안 붙임")
ps, reg = day(G5[:2] + [P("boarding-81", "boarding", "바다호텔", lat=None)], back(r56), "2026-12-13", before=nm(G5))
ok(ids_of(ps, "grooming-81") == H5, "54 팔린 호텔이 그날 좌표까지 빠져도 병원 번호만 이어받고 팔린 호텔 번호는 안 붙임")
N4 = [P("hospital-84", "hospital", "누리동물병원"), P("grooming-84", "grooming", "누리", addr=M), P("transport-84", "transport", "누리"), P("boarding-84", "boarding", "누리호텔")]
ps, reg = day(N4, [], "2026-12-11")
ps, reg = day(N4[1:], back(reg), "2026-12-12", before=nm(N4))
ps, reg = day([P("grooming-84", "grooming", "누리", lat=None, addr=M), N4[2], P("boarding-84", "boarding", "바다호텔")], back(reg), "2026-12-13", before=nm(N4[1:]))
ok(ids_of(ps, "transport-84") == ["hospital-84", "grooming-84", "transport-84"], "55 이어 가는 쪽에서 좌표 없이 남은 같은 이름의 기록 번호도 함께 이어받음")
O6 = [P("grooming-82", "grooming", "소나무"), P("boarding-82", "boarding", "소나무호텔")]
ps, reg = day([P("hospital-82", "hospital", "소나무동물병원")] + O6, [], "2026-12-11")
ps, reg = day(O6, back(reg), "2026-12-12", before=nm([P("hospital-82", "hospital", "소나무동물병원")] + O6))
ps, reg = day([O6[0], P("boarding-82", "boarding", "소나무호텔", lat=35.1, addr=B)], back(reg), "2026-12-13", before=nm(O6))
ok(ids_of(ps, "grooming-82") == ["hospital-82", "grooming-82"] and ids_of(ps, "boarding-82") is None,
   "56 두 쪽 다 상호 그대로면(옮김·표기만 바뀜) 기록이 많은 쪽, 같으면 오래 가는 허가(미용) 쪽이 문 닫은 대표 번호를 이어받음")
O7 = [P("hospital-83", "hospital", "다온동물병원"), P("grooming-83", "grooming", "다온"), P("boarding-83", "boarding", "다온호텔")]
ps, reg = day(O7, [], "2026-12-11")
ps, reg = day([O7[1]], back(reg), "2026-12-12", before=nm(O7))
ps, reg = day([O7[1], P("boarding-83", "boarding", "바다호텔")], back(reg), "2026-12-13", before=nm([O7[1]]))
ok(ids_of(ps, "grooming-83") is None, "57 다른 쪽 기록이 어제 지도에 없어 바뀐 줄 모르면(빠졌다가 돌아옴) 안 붙임")
ps, reg = day(G4, [(["hospital-71", "grooming-71", "boarding-71", "transport-71"], "2026-12-10")], "2026-12-11")
ps, reg = day([G4[0], P("boarding-71", "boarding", "깜빡호텔"), G4[2]], back(reg), "2026-12-12", before=nm(G4))
ok(ids_of(ps, "grooming-71") == ["hospital-71", "grooming-71", "transport-71"], "58 하루 이름이 깜빡인 날도 어제 상호 그대로인 쪽이 하나뿐이면 그쪽이 문 닫은 대표 번호를 이어받음")
ps, reg = day(G4, back(reg), "2026-12-13", before={"grooming-71": "다래", "transport-71": "다래", "boarding-71": "깜빡호텔"})
ok(ids_of(ps, "grooming-71") == H4 and nr(reg) == R([["2026-12-13", *H4]]), "59 다음 날 이름이 돌아오면 아물어 원래 묶음 그대로(기록도 하나로)")

ps, reg = walk([([P("hospital-89", "hospital", "온새동물병원"), P("grooming-89", "grooming", "온새"), P("transport-89", "transport", "온새"),
                   P("boarding-89", "boarding", "온새호텔")], "2026-12-11"),
                 ([P("grooming-89", "grooming", "온새"), P("transport-89", "transport", "온새"), P("boarding-89", "boarding", "온새호텔")], "2026-12-12"),
                 ([P("grooming-89", "grooming", "온새"), P("transport-89", "transport", "온새"), P("boarding-89", "boarding", "온새호텔", lat=35.1, addr=B)], "2026-12-13")])
ok(ids_of(ps, "grooming-89") == ["hospital-89", "grooming-89", "transport-89"] and ids_of(ps, "boarding-89") is None, "60 옮긴 쪽보다 기록이 많은 쪽이 이어받음")

# 마지막으로 본 상호와 견준다 (12-11 밤 6차: 5차 품질 검증 재현 — 어제 지도에 없던 기록은 이름이 바뀐 줄 몰랐음)
def away(gap):   # 병원이 문 닫아 혼자 남은 미용실이 gap 일 빠졌다가 새 주인 이름으로 돌아옴
    return walk([([P("hospital-85", "hospital", "마루동물병원"), P("grooming-85", "grooming", "마루")], "2026-12-11"),
                 ([P("grooming-85", "grooming", "마루")], "2026-12-12")] + [([], "2026-12-%02d" % (13 + k)) for k in range(gap)]
                + [([P("grooming-85", "grooming", "바다미용")], "2026-12-%02d" % (13 + gap))])
ps, reg = away(1)
ok(ids_of(ps, "grooming-85") is None, "61 병원이 문 닫아 혼자 남은 미용실이 하루 빠졌다가 새 이름으로 돌아오면 병원 번호를 안 붙임")
ps, reg = away(3)
ok(ids_of(ps, "grooming-85") is None and reg["상호"] == {"hospital-85": "마루동물병원", "grooming-85": "바다미용"},
   "62 사흘 빠졌다 돌아와도 같음(빠진 동안에도 마지막으로 본 상호를 이어 적음)")
ps, reg = walk([([P("hospital-85", "hospital", "마루동물병원"), P("grooming-85", "grooming", "마루")], "2026-12-11"),
                ([P("grooming-85", "grooming", "마루")], "2026-12-12"), ([P("grooming-85", "grooming", "바다미용", lat=None)], "2026-12-13"),
                ([P("grooming-85", "grooming", "바다미용")], "2026-12-14")])
ok(ids_of(ps, "grooming-85") is None and reg["갈라진_묶음"] == [["2026-12-12", "hospital-85", "grooming-85", ["hospital-85"], {"grooming-85": "마루"}]],
   "63 좌표 없이 남은 날 새 이름으로 바뀌어도 알아보고, 지도에 돌아와도 병원 번호를 안 붙임")
ps, reg = walk([([P("hospital-86", "hospital", "다래동물병원"), P("grooming-86", "grooming", "다래"), P("boarding-86", "boarding", "다래호텔")], "2026-12-11"),
                ([P("grooming-86", "grooming", "다래"), P("boarding-86", "boarding", "다래호텔", lat=None)], "2026-12-12"),
                ([P("grooming-86", "grooming", "바다"), P("boarding-86", "boarding", "바다호텔", lat=None)], "2026-12-13")])
ok(ids_of(ps, "grooming-86") is None, "64 좌표를 잃은 호텔까지 가게 전체가 새 이름이 되면(통째로 팔림) 병원 번호를 안 붙임")
W2 = [P("hospital-87", "hospital", "다래동물병원"), P("grooming-87", "grooming", "다래")]
ps, reg = walk([(W2 + [P("boarding-87", "boarding", "다래호텔")], "2026-12-11"), ([W2[0], P("grooming-87", "grooming", "깜빡")], "2026-12-12"),
                (W2 + [P("boarding-87", "boarding", "바다호텔")], "2026-12-13"), (W2 + [P("boarding-87", "boarding", "바다호텔")], "2026-12-14"), (W2, "2026-12-15")])
ok(ids_of(ps, "hospital-87") == ["hospital-87", "grooming-87"], "65 갈라질 때 빠져 있던 호텔이 그사이 새 가게로 나타났다 다시 빠지면 아물어도 그 번호를 안 붙임")
ps, reg = walk([([P("hospital-88", "hospital", "보리동물병원"), P("grooming-88", "grooming", "보리"), P("boarding-88", "boarding", "보리호텔")], "2026-12-11"),
                ([P("boarding-88", "boarding", "바다호텔")], "2026-12-12"),
                ([P("boarding-88", "boarding", "보리호텔"), P("grooming-88", "grooming", "하늘미용")], "2026-12-13")])
ok(ids_of(ps, "boarding-88") is None and ids_of(ps, "grooming-88") is None and len(reg["갈라진_묶음"]) == 1,
   "66 이름이 바뀌어 갈라진 기록이 옛 상호로 돌아와도 다른 기록이 다른 가게로 나타나 있으면 아물지 않음(멈추지 않고)")

# 표기만 바뀐 상호는 이름이 바뀐 것으로 보지 않는다 (12-11 밤 6차: 5차 품질 검증이 실제 묶음 기록으로 센 표기 바뀜)
def respell(hospital, old, new):   # 병원이 문 닫은 뒤 혼자 남은 미용실 상호의 표기만 바뀜
    ps, reg = walk([([P("hospital-90", "hospital", hospital), P("grooming-90", "grooming", old)], "2026-12-11"),
                    ([P("grooming-90", "grooming", old)], "2026-12-12"), ([P("grooming-90", "grooming", new)], "2026-12-13")])
    return ids_of(ps, "grooming-90")
HG = ["hospital-90", "grooming-90"]
ok(respell("남산동물병원", "남산펫살롱", "남산PET살롱") == HG, "67 병원이 문 닫은 뒤 미용실 상호가 펫→PET 로 표기만 바뀌면 병원 번호 그대로")
ok(respell("다온동물병원", "다온", "다온본점") == HG, "68 뒤에 '본점'만 붙어도 그대로")
ok(respell("다나은동물병원", "다나은강아지미용센터", "다나은강아지미 용센터") == HG, "69 업종 낱말 가운데에 띄어쓰기가 들어가도 그대로")
ok(respell("해피동물병원", "해피 미용", "해피미용") == HG, "70 띄어쓰기만 바뀌어도 그대로")
ok(respell("행복동물병원", "행복애견미용", "행복반려견미용") == HG, "71 애견→반려견 처럼 업종 낱말만 바뀌어도 그대로")
ok(respell("해피하우스동물병원", "해피펫하우스", "해피PET하우스") == HG, "72 펫 뒤에 다른 말이 이어져도 펫↔PET 표기만 바뀐 것은 그대로")
ok(respell("행복동물병원", "행복애견미용", "바다애견미용") is None, "73 앞부분까지 바뀌면(새 주인) 병원 번호를 안 붙임")

# 지도에 실린 기록이 하나도 없는 날 (12-11 밤 6차 작은 세계 탐색 재현)
W3 = [P("hospital-95", "hospital", "다래동물병원"), P("grooming-95", "grooming", "다래")]
ps, reg = walk([(W3, "2026-12-11"), ([P("hospital-95", "hospital", "다래동물병원", lat=None), P("grooming-95", "grooming", "바다미용", lat=None)], "2026-12-12"),
                ([P("grooming-95", "grooming", "바다미용")], "2026-12-13")])
ok(ids_of(ps, "grooming-95") is None, "74 둘 다 좌표 없이 남은 날 미용실만 팔려 이름이 바뀌면, 다음 날 혼자 지도에 나와도 병원 번호를 안 붙임")
ps, reg = walk([(W3, "2026-12-11"), ([P("hospital-95", "hospital", "다래동물병원", lat=None), P("grooming-95", "grooming", "다래", lat=None)], "2026-12-12"),
                ([P("grooming-95", "grooming", "다래")], "2026-12-13")])
ok(ids_of(ps, "grooming-95") == ["hospital-95", "grooming-95"], "75 둘 다 좌표 없이 남은 날도 이름이 그대로면 이어 가고, 다음 날 병원이 빠져도 병원 번호 그대로")

# 규칙을 하나씩 꺼 봐도 시험이 다 통과하던 곳 (12-11 밤 6차 변이 시험)
ps, reg = walk([([P("grooming-91", "grooming", "다래"), P("boarding-91", "boarding", "다래호텔")], "2026-12-11"),
                ([P("grooming-91", "grooming", "다래"), P("boarding-91", "boarding", "다래호텔", lat=35.1, addr=B)], "2026-12-12"),
                ([P("grooming-91", "grooming", "다래"), P("boarding-91", "boarding", "다래호텔", lat=None, addr=B)], "2026-12-13")])
ok(ids_of(ps, "grooming-91") is None and len(reg["갈라진_묶음"]) == 1,
   "76 옮겨 갈라진 가게가 좌표를 잃어 지도에 한 곳만 남으면 이름이 같아도 아물지 않음(옮긴 주소의 번호를 안 붙임)")
ps, reg = walk([([P("hospital-92", "hospital", "행복한동물병원"), P("grooming-92", "grooming", "행복한세상"), P("boarding-92", "boarding", "행복한호텔")], "2026-12-11"),
                ([P("hospital-92", "hospital", "행복한동물병원"), P("grooming-92", "grooming", "행복한나라")], "2026-12-12")])
ok(ids_of(ps, "grooming-92") == ["hospital-92", "boarding-92", "grooming-92"],
   "77 남은 기록 가운데 하나만 상호가 바뀌고(오늘도 같은 가게로 묶임) 나머지가 그대로면 갈라지지 않고 빠진 호텔 번호도 그대로")
ps = [P("grooming-93", "grooming", "다래"), P("boarding-93", "boarding", "바다호텔", lat=35.1, addr=B)]
prev = back(R([["2026-12-10", "grooming-93", "boarding-93"]]))
link.link(ps, prev)
ok(nr(link.remember(ps, prev, "2026-12-11")) == R([], [["2026-12-10", "grooming-93", "boarding-93", [], {}]]),
   "78 split 없이 불러도 지난 묶음 번호가 오늘 두 가게에 나뉘어 있으면 remember 가 스스로 갈라진 묶음으로 기억")
ps, reg = walk([([P("boarding-94", "boarding", "다래호텔"), P("transport-94", "transport", "다래")], "2026-12-11"),
                ([P("boarding-94", "boarding", "다래호텔"), P("transport-94", "transport", "바다")], "2026-12-12"),
                ([P("hospital-94", "hospital", "다래동물병원"), P("boarding-94", "boarding", "다래호텔"), P("transport-94", "transport", "바다")], "2026-12-13")])
ok((ids_of(ps, "hospital-94") or [""])[0] == "boarding-94" and "hospital-94" in ids_of(ps, "hospital-94"),
   "79 갈라진 묶음도 대표 번호를 지키는 데 씀: 남은 호텔 자리에 같은 이름 병원이 새로 들어와도 대표는 호텔 번호 그대로")

# 앞 몇 글자만 같은 새 상호는 이름이 바뀐(팔린) 것으로 본다 (12-11 밤 7차: 6차 품질 검증 재현 — 새 주인이 문 닫은 옛 대표 번호를 읽었음)
ok(respell("해피동물병원", "해피애견미용", "해피독") is None, "87 병원이 문 닫아 혼자 남은 미용실이 앞 두 글자만 같은 새 상호로 바뀌면(팔림) 병원 번호를 안 붙임")
ok(respell("푸피동물병원", "푸피", "푸피봉팔애견미용") is None, "88 옛 상호가 새 상호 안에 통째로 들어 있어도 핵심이 세 글자 미만이면 바뀐 것으로 봄")
ok(respell("더원메디동물병원", "더원메디센타", "더원메디센터") == HG, "89 센타↔센터 표기만 바뀌면 병원 번호 그대로")
ok(respell("테오동물병원", "테오애견미용", "테오종합애견미용") == HG, "90 '종합'만 붙어도 그대로")
ok(respell("다온동물병원", "다온", "다온지점") is None, "91 '지점'은 지명에 섞여('명지점') 목록에서 뺌: '지점'이 붙으면 바뀐 것으로 봄(번호를 잃는 쪽, 8차)")
ps, reg = walk([([P("hospital-100", "hospital", "푸피동물병원"), P("grooming-100", "grooming", "푸피"), P("boarding-100", "boarding", "푸피호텔")], "2026-12-11"),
                ([P("grooming-100", "grooming", "푸피"), P("boarding-100", "boarding", "푸피호텔")], "2026-12-12"),
                ([P("grooming-100", "grooming", "푸피봉팔애견미용"), P("boarding-100", "boarding", "푸피호텔")], "2026-12-13")])
ok(ids_of(ps, "boarding-100") == ["hospital-100", "boarding-100"] and ids_of(ps, "grooming-100") is None,
   "92 병원이 문 닫은 뒤 미용실만 앞 두 글자 같은 새 상호로 팔리면 이름 그대로인 호텔이 병원 번호를 이어받음(팔린 미용실은 안 받음)")
ps, reg = walk([([P("hospital-101", "hospital", "구름동물병원"), P("grooming-101", "grooming", "구름미용"), P("boarding-101", "boarding", "구름호텔"),
                  P("transport-101", "transport", "구름펫")], "2026-12-11"),
                ([P("grooming-101", "grooming", "구름미용"), P("boarding-101", "boarding", "구름나라"), P("transport-101", "transport", "구름나라")], "2026-12-12")])
ok(ids_of(ps, "grooming-101") == ["hospital-101", "grooming-101"] and "hospital-101" not in (ids_of(ps, "boarding-101") or []),
   "93 호텔·운송이 함께 앞 두 글자 같은 새 상호로 팔리면 기록이 더 많아도 새 주인 쪽은 병원 번호를 못 받고 이름 그대로인 미용실이 받음")
W5 = [P("pharmacy-102", "pharmacy", "현대약국"), P("pharmacy-103", "pharmacy", "현대약국"), P("pharmacy-104", "pharmacy", "현대약국")]
ps, reg = walk([(W5, "2026-12-11"), ([P("pharmacy-103", "pharmacy", "현대만득이네동물약국"), W5[2]], "2026-12-12")])
ok(ids_of(ps, "pharmacy-104") == ["pharmacy-102", "pharmacy-104"] and ids_of(ps, "pharmacy-103") is None,
   "94 약국 하나가 빠진 날 다른 약국이 앞 두 글자만 같은 새 상호로 팔리면 이름 그대로인 약국이 빠진 번호를 이어받음")
ps, reg = walk([(W5[:2], "2026-12-11"), ([P("pharmacy-103", "pharmacy", "현대종합약국")], "2026-12-12")])
ok(ids_of(ps, "pharmacy-103") is None, "95 약국은 '종합'이 붙어도 바뀐 것으로 봄(약국은 띄어쓰기·대소문자만 너그럽게)")
ps, reg = walk([([P("hospital-105", "hospital", "해피독동물병원"), P("grooming-105", "grooming", "해피독"), P("boarding-105", "boarding", "해피독스"),
                  P("transport-105", "transport", "해피독")], "2026-12-11"),
                ([P("grooming-105", "grooming", "해피독"), P("boarding-105", "boarding", "해피독월드"),
                  P("transport-105", "transport", "해피독", lat=35.1, addr=B)], "2026-12-12")])
ok(ids_of(ps, "transport-105") == ["hospital-105", "transport-105"] and "hospital-105" not in (ids_of(ps, "grooming-105") or []),
   "96 갈라진 날 이름이 바뀐 기록이 하나라도 든 쪽(오늘도 미용실과 묶인 팔린 호텔)은 이어 가는 쪽이 아님: 이름 그대로인 쪽만 문 닫은 대표 번호를 받음")
MA = "서울특별시 강남구 테헤*로 1"   # 가려진 주소(주소로 안 이어짐)
ps, reg = walk([([P("hospital-106", "hospital", "해피독동물병원"), P("grooming-106", "grooming", "해피독스"), P("boarding-106", "boarding", "해피독"),
                  P("transport-106", "transport", "해피독랜드")], "2026-12-11"),
                ([P("grooming-106", "grooming", "해피독스"), P("boarding-106", "boarding", "구름호텔"),
                  P("transport-106", "transport", "해피독랜드", lat=None, addr=MA)], "2026-12-12")])
ok(ids_of(ps, "grooming-106") is None,
   "97 갈라진 날 지도 밖에 남은 기록이 이어 갈 쪽과 다른 가게(이름 그대로)면 누가 이어받는지 몰라 문 닫은 대표 번호를 안 붙임")
W6 = [P("hospital-107", "hospital", "다래동물병원"), P("grooming-107", "grooming", "다래")]
ps, reg = walk([(W6, "2026-12-11"), ([P("grooming-107", "grooming", "깜빡")], "2026-12-12"),
                ([W6[0], P("grooming-107", "grooming", "깜빡")], "2026-12-13"), ([W6[1]], "2026-12-14")])
ok(ids_of(ps, "grooming-107") == ["hospital-107", "grooming-107"],
   "98 갈라질 때 빠져 있던 병원이 옛 상호 그대로 돌아왔다가 문 닫아도, 미용실 이름이 돌아오면 아물어 병원 번호를 붙임")
ps, reg = walk([(W6, "2026-12-11"), ([P("grooming-107", "grooming", "깜빡")], "2026-12-12"),
                ([P("hospital-107", "hospital", "하늘동물병원", lat=None), P("grooming-107", "grooming", "깜빡")], "2026-12-13"), ([W6[1]], "2026-12-14")])
ok(ids_of(ps, "grooming-107") is None,
   "99 갈라질 때 빠져 있던 병원이 좌표 없이 새 상호로 나타났다가 다시 빠지면 미용실 이름이 돌아와도 그 번호를 안 붙임")
ps = [P("hospital-108", "hospital", "다래동물병원", lat=None), P("grooming-108", "grooming", "깜빡")]
prev = back(R([], [["2026-12-10", "hospital-108", "grooming-108", ["hospital-108"], {"grooming-108": "다래"}]]))
link.link(ps, prev)
ok(link.remember(ps, prev, "2026-12-11", names={"grooming-108": "깜빡"})["갈라진_묶음"][0][3] == []
   and link.remember(ps, prev, "2026-12-11", names={"hospital-108": "다래동물병원", "grooming-108": "깜빡"})["갈라진_묶음"][0][3] == ["hospital-108"],
   "100 갈라질 때 빠져 있던 번호가 나타나면 상호를 모를 때는 빼고, 옛 상호 그대로면 둠")

# 이름 바뀜 판단의 경계 (12-12 8차: 7차 품질 검증 — 세 글자 이상 앞부분이 같은 새 상호에 옛 대표 번호가 붙었고, 이 경계를 시험이 못 잡았음)
def rn(kind, old, new):
    return link.renamed({"id": kind + "-x", "kind": kind, "name": new}, old)
KEEP = [("hospital", "닥터펫 동물병원", "닥터펫동물병원"), ("grooming", "핑크언니PET샵", "핑크언니펫샵"), ("hospital", "대동가축병원", "대동동물병원"),
        ("hospital", "테오동물병원", "테오종합동물병원"), ("grooming", "행복애견미용", "행복반려견미용"), ("boarding", "서하온", "서하온 애견유치원&애견호텔"),
        ("hospital", "공원옆동물병원", "공원옆동물의료센터"), ("grooming", "종합애견미용", "종합펫살롱"),
        ("hospital", "24시 동물병원", "24시동물병원"),
        ("pharmacy", "창원 세계로약국", "창원세계로약국"), ("pharmacy", "위례동물약국", "위례약국")]
SOLD = [("grooming", "대학로동물병원", "대학로멍멍살롱"), ("grooming", "구름빛미용", "구름빛나라애견미용"), ("exhibition", "냥춘기 캣카페", "냥춘기 캣카페 해운대본점"),
        ("grooming", "해피애견미용", "더해피펫살롱"), ("grooming", "원당애견센터", "원당애견미용"), ("grooming", "해피애견미용", "해피애견미용지점"),
        ("grooming", "하늘애견미용", "하늘동물애견미용"), ("hospital", "24시동물병원", "동물병원 24시"),
        ("pharmacy", "광주종로약국", "광주종로온누리약국"), ("pharmacy", "현대약국", "현대종합약국")]
wrong = [r for r in KEEP if rn(*r)]
ok(not wrong, "102 표기만 바뀜(띄어쓰기·PET·가축병원·종합·반려견, 업종 낱말로만 된 상호도)이나 업종 낱말만 바뀌어 핵심이 같으면(목록 낱말을 지우기 전 상호로도 견줌) 같은 가게" + (f" — 틀림 {wrong}" if wrong else ""))
wrong = [r for r in SOLD if not rn(*r)]
ok(not wrong, "103 세 글자 이상 앞부분만 같거나·옛 핵심이 새 상호 안에 들어 있거나·목록에 없는 낱말(센터·지점·동물)이 붙거나·핵심이 두 글자 미만이면 바뀐 것으로 봄(약국은 '종합'도)" + (f" — 틀림 {wrong}" if wrong else ""))
ok(respell("대학로동물병원", "대학로동물병원", "대학로멍멍살롱") is None,
   "104 병원이 문 닫아 혼자 남은 미용실이 세 글자 이상 같은 앞부분을 살린 새 상호로 바뀌면(팔림) 병원 번호를 안 붙임")
ps, reg = walk([(W6, "2026-12-11"), ([P("grooming-107", "grooming", "깜빡")], "2026-12-12"),
                ([P("hospital-107", "hospital", "다래 동물병원"), P("grooming-107", "grooming", "깜빡")], "2026-12-13"), ([W6[1]], "2026-12-14")])
ok(ids_of(ps, "grooming-107") == ["hospital-107", "grooming-107"],
   "105 갈라질 때 빠져 있던 병원이 표기만 바뀐 옛 상호(띄어쓰기)로 돌아왔다가 문 닫아도 아묾")
ps, reg = walk([(W6, "2026-12-11"), ([P("grooming-107", "grooming", "깜빡")], "2026-12-12"),
                ([P("hospital-107", "hospital", "다래동물병원", lat=35.1, addr=B), P("grooming-107", "grooming", "깜빡")], "2026-12-13"), ([W6[1]], "2026-12-14")])
ok(ids_of(ps, "grooming-107") == ["hospital-107", "grooming-107"],
   "106 갈라질 때 빠져 있던 병원이 옛 상호 그대로 다른 곳에 나타났다가 문 닫아도 아묾(상호가 같으면 같은 가게로 봄)")

# 기록 파일이 없거나 깨졌을 때
with tempfile.TemporaryDirectory() as d:
    json.dump([{"id": "hospital-60", "ids": ["hospital-60", "grooming-60"]}, {"id": "grooming-60", "ids": ["hospital-60", "grooming-60"]}],
              open(os.path.join(d, "hospital.json"), "w", encoding="utf-8"))
    json.dump({"만든시각": "x"}, open(os.path.join(d, "summary.json"), "w", encoding="utf-8"))
    yesterday = [(["hospital-60", "grooming-60"], None, False, (), {})]
    ok(link.previous(d) == yesterday, "80 기록 파일이 없으면 어제 화면 자료로")
    open(os.path.join(d, "groups.json"), "w", encoding="utf-8").write("{깨짐")
    ok(link.previous(d) == yesterday, "81 기록 파일이 깨졌으면 어제 화면 자료로")
    json.dump({"묶음": []}, open(os.path.join(d, "groups.json"), "w", encoding="utf-8"))
    ok(link.previous(d) == yesterday, "82 기록이 비었어도 어제 화면 자료의 묶음은 이어감")
    json.dump({"묶음": [[20261211, "a-1", "b-1"], ["2026-12-11", "a-2"], ["2026-13-45", "a-3", "b-3"], ["2026-12-01", "a-4", "a-4"],
                        ["2026-12-05", "a-5", "b-5"], ["2026-12-09", "a-6", "b-6"], ["2026-12-09", "a-6", "b-6"]]},
              open(os.path.join(d, "groups.json"), "w", encoding="utf-8"))
    ok(link.previous(d) == yesterday + [(["a-6", "b-6"], "2026-12-09", False, (), {}), (["a-5", "b-5"], "2026-12-05", False, (), {})], "83 모양이 이상한 줄·겹친 줄은 건너뛰고 최근 것부터")
    link.save(d, {"묶음": [["2026-12-10", "a-7", "b-7"], ["2026-12-10", "a-11", "b-11", ["a-11"]]],
                  "갈라진_묶음": [["2026-12-08", "a-8", "b-8"], ["2026-12-01", "a-7", "b-7", []], "x", ["2026-12-02", 5, "b-9"],
                                ["2026-12-07", "a-9", "b-9", "c-9", ["a-9"]], ["2026-12-06", "a-10", "b-10", ["z-1"]],
                                ["2026-12-05", "a-12", "b-12", [], {"b-12": "옛이름"}], ["2026-12-04", "a-13", "b-13", [], {"z-1": "x"}],
                                ["2026-12-03", "a-9", "b-9", "c-9", ["a-9", "b-9"]]]})
    ok(link.previous(d) == yesterday + [(["a-7", "b-7"], "2026-12-10", True, (), {}), (["a-8", "b-8"], "2026-12-08", True, (), {}),
                                        (["a-9", "b-9", "c-9"], "2026-12-07", True, ("a-9",), {}), (["a-12", "b-12"], "2026-12-05", True, (), {"b-12": "옛이름"})]
       and not os.path.exists(os.path.join(d, "groups.json.tmp")) and "설명" in json.load(open(os.path.join(d, "groups.json"), encoding="utf-8")),
       "84 갈라진 묶음과 끝의 빠져 있던 번호·바뀌기 전 상호도 읽고(그 줄에 없는 번호·묶음 줄 끝 목록은 건너뜀), 두 곳에 같은 줄이 있으면 최근 날·갈라짐으로 합침, 다 쓴 뒤 바꿔 넣음")

    json.dump([{"id": "grooming-61", "name": "보리"}, {"id": 5, "name": "x"}, "y"], open(os.path.join(d, "grooming.json"), "w", encoding="utf-8"))
    open(os.path.join(d, "cafe.json"), "w", encoding="utf-8").write("[깨짐")
    json.dump({"묶음": [], "상호": {"grooming-61": "옛보리", "a-1": "옛이름", "b-1": 5}}, open(os.path.join(d, "groups.json"), "w", encoding="utf-8"))
    ok(link.names(d) == {"grooming-61": "보리", "a-1": "옛이름"}, "85 묶음 기록의 마지막으로 본 상호도 읽고 어제 화면 자료가 덮음")
    json.dump({"묶음": [], "상호": ["x"]}, open(os.path.join(d, "groups.json"), "w", encoding="utf-8"))
    ok(link.names(d) == {"grooming-61": "보리"}, "86 어제 화면 자료의 상호를 읽음(모양이 이상한 줄·깨진 파일·기록 파일은 건너뜀)")
    json.dump([{"id": "a-20", "ids": [["a-20"], "b-20"]}, {"id": "b-21", "ids": 5}, {"id": "c-22", "ids": ["c-22", "c-22"]}, {"id": "d-23", "ids": ["d-23", "e-23"]}, {"id": "f-24", "ids": ["f-24", ""]}],
              open(os.path.join(d, "boarding.json"), "w", encoding="utf-8"))
    ok([e[0] for e in link.previous(d)] == [["d-23", "e-23"], ["hospital-60", "grooming-60"]],
       "101 어제 화면 자료의 ids 칸 모양이 이상하면(번호 목록이 아님·같은 번호 두 번·빈 번호) 그 줄만 건너뜀(멈추지 않음)")

print(f"시험 {N - bad}/{N} 통과" if not bad else f"!! 시험 {bad}개 실패")
sys.exit(1 if bad else 0)
