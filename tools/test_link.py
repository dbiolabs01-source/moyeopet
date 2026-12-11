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
    return ps, link.remember(ps, prev, today, split=split)
back = link.entries   # 다음 날 읽는 모양 [(ids, 날, 갈라짐, 갈라질 때 빠져 있던 번호, 바뀌기 전 상호)]으로
R = lambda rows, cut=(): {"묶음": rows, "갈라진_묶음": list(cut)}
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
ok(all("hospital-5" not in (v[0] or []) for v in r.values()), "16 남은 기록이 서로 다른 가게로 갈라진 날 사라진 번호는 어느 쪽에도 안 붙임(누가 이어받았는지 모름)")
r = run([P("grooming-4", "grooming", "초코", lat=None)], prev=[["grooming-4", "boarding-4"]])
ok(r["grooming-4"][0] is None, "17 지도에 없는 기록만 남으면 묶지 않음")
ps = [P("grooming-50", "grooming", "솔밭"), P("grooming-51", "grooming", "달밭", lat=35.1, addr=B), P("boarding-51", "boarding", "달밭 호텔", lat=35.1, addr=B)]
r = run(ps, prev=[["hospital-50", "grooming-50"], ["boarding-51", "grooming-51"], ["hospital-50", "boarding-51", "grooming-51"]])
ok(r["grooming-50"][0] == ["hospital-50", "grooming-50"] and r["grooming-51"][0] == ["boarding-51", "grooming-51"],
   "18 사라진 번호는 최근 기록이 붙인 한 묶음에만(오래된 기록이 다른 묶음에 또 붙이지 않음)")

# 묶음 기록(groups.json): 며칠 빠짐·좌표 없음·잠깐 갈라짐
ps, reg = day([P("hospital-30", "hospital", "솔빛동물병원"), P("grooming-30", "grooming", "솔빛 미용")], [], "2026-12-11")
ok(reg == R([["2026-12-11", "hospital-30", "grooming-30"]]), "19 첫날 기록")
ps, reg = day([P("grooming-30", "grooming", "솔빛 미용", lat=None)], back(reg), "2026-12-12")
ok(reg == R([["2026-12-11", "hospital-30", "grooming-30"]]), "20 둘 다 지도에서 빠진 날은 지난 기록을 그대로 기억")
ps, reg = day([P("grooming-30", "grooming", "솔빛 미용")], back(reg), "2026-12-13")
ok(ids_of(ps, "grooming-30") == ["hospital-30", "grooming-30"] and reg == R([["2026-12-13", "hospital-30", "grooming-30"]]), "21 돌아오면 같은 대표 번호로 다시 묶음(병원은 별칭)")
ps, reg = day([P("x-1", "grooming", "다른가게")], [(["hospital-31", "grooming-31"], "2025-12-01")], "2026-12-13")
ok(reg == R([]), "22 1년 넘게 안 보인 기록은 지움")
ps, reg = day([P("hospital-40", "hospital", "보리동물병원"), P("transport-40", "transport", "보리"), P("grooming-40", "grooming", "보리 미용", lat=None)], [], "2026-12-11")
ps, reg = day([P("transport-40", "transport", "보리", lat=None), P("grooming-40", "grooming", "보리 미용"), P("boarding-40", "boarding", "보리호텔")], back(reg), "2026-12-12")
ok(ids_of(ps, "grooming-40") == ["hospital-40", "boarding-40", "grooming-40", "transport-40"], "23 기록된 번호가 다 지도 밖이어도 좌표 없는 기록이 고리가 되어 대표 그대로")
ps, reg = day([P("grooming-41", "grooming", "구름"), P("hospital-41", "hospital", "구름동물병원")], [(["grooming-41", "hospital-41"], "2026-12-10")], "2026-12-11")
ps, reg = day([P("grooming-41", "grooming", "구름"), P("hospital-41", "hospital", "하늘동물병원")], back(reg), "2026-12-12")
ok(reg == R([], [["2026-12-11", "grooming-41", "hospital-41", [], {}]]), "24 이름이 바뀌어 갈라진 날은 지난 묶음을 갈라진 묶음으로 기억")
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
ok(reg == R([], [["2026-12-11", "hospital-44", "grooming-44", [], {}]]), "29 미용실 이름이 바뀌어 다른 가게가 되면 갈라진 묶음으로 기억")
ps, reg = day([P("grooming-44", "grooming", "하늘미용")], back(reg), "2027-01-20")
ok(ids_of(ps, "grooming-44") is None and reg == R([], [["2026-12-11", "hospital-44", "grooming-44", [], {}]]), "30 한참 뒤 병원이 문을 닫아도 이름이 바뀐 미용실에 병원 번호를 안 붙임")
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
ok(ids_of(ps, "hospital-70") == ["hospital-70", "grooming-70"] and reg == R([["2026-12-12", "hospital-70", "grooming-70"]]),
   "34 좌표만 잃어 주소로 안 이어져도 이름이 같으면 갈라진 것이 아니고 계속 이어감")
G3 = [P("grooming-48", "grooming", "구름"), P("hospital-48", "hospital", "구름동물병원"), P("boarding-48", "boarding", "구름호텔")]
ps, reg = day(G3, [(["grooming-48", "boarding-48", "hospital-48"], "2026-12-10")], "2026-12-11")
ps, reg = day([P("grooming-48", "grooming", "구룸")] + G3[1:], back(reg), "2026-12-12")
ok(ids_of(ps, "hospital-48") == ["hospital-48", "boarding-48"], "35 대표 기록 이름이 하루 바뀌면 남은 묶음은 그날만 임시 대표")
ps, reg = day(G3, back(reg), "2026-12-13")
ok(ids_of(ps, "hospital-48") == ["grooming-48", "boarding-48", "hospital-48"] and reg == R([["2026-12-13", "grooming-48", "boarding-48", "hospital-48"]]),
   "36 이름이 돌아와 다시 합쳐지면 원래 대표 번호를 되찾고 갈라진 기억은 끝남")
ps, reg = day([P("x-2", "grooming", "다른가게")], [(["hospital-49", "grooming-49"], "2025-12-01", True)], "2026-12-13")
ok(reg == R([]), "37 갈라진 묶음도 1년 넘게 지나면 잊음")

# 갈라졌다가 다시 한 가게가 되면 아문다 (12-11 밤 5차: 4차 검증관 모의에서 하루 이름 깜빡임 뒤 문 닫은 대표 번호를 잃던 것)
G4 = [P("grooming-71", "grooming", "다래"), P("boarding-71", "boarding", "다래호텔"), P("transport-71", "transport", "다래")]
H4 = ["hospital-71", "boarding-71", "grooming-71", "transport-71"]
ps, reg = day(G4, [(["hospital-71", "grooming-71", "boarding-71", "transport-71"], "2026-12-10")], "2026-12-11")
ok(ids_of(ps, "grooming-71") == H4, "38 문 닫은 대표(병원)는 남은 묶음의 별칭으로 대표 그대로")
ps, reg = day([G4[0], P("boarding-71", "boarding", "깜빡호텔"), G4[2]], back(reg), "2026-12-12")
ok(ids_of(ps, "grooming-71") == ["grooming-71", "transport-71"] and reg["갈라진_묶음"] == [["2026-12-11", *H4, ["hospital-71"], {}]],
   "39 하루 이름이 깜빡여 갈라지면 그날 이미 빠져 있던 번호(문 닫은 대표)를 적어 두고 아무 데도 안 붙임")
ps, reg = day(G4, back(reg), "2026-12-13")
ok(ids_of(ps, "grooming-71") == H4 and reg == R([["2026-12-13", *H4]]), "40 다음 날 다시 한 가게가 되면 아물어 문 닫은 대표 번호를 되찾고 갈라진 기억은 끝남")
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
ok(ids_of(ps, "grooming-74") == ["hospital-74", "grooming-74"] and reg == R([["2026-12-13", "hospital-74", "grooming-74"]]),
   "46 다음 날 이름이 돌아오면 아물어 다시 한 가게(대표 그대로)")
ps, reg = day([P("hospital-75", "hospital", "다솜동물병원"), P("grooming-75", "grooming", "다솜")], [], "2026-12-11")
ps, reg = day([P("grooming-75", "grooming", "다솜")], back(reg), "2026-12-12", before={"hospital-75": "다솜동물병원", "grooming-75": "다솜"})
ok(ids_of(ps, "grooming-75") == ["hospital-75", "grooming-75"], "47 병원이 문을 닫으면 남은 미용실 하나에 병원 번호를 별칭으로(이름 그대로)")
ps, reg = day([P("grooming-75", "grooming", "깜빡")], back(reg), "2026-12-13", before={"grooming-75": "다솜"})
ok(ids_of(ps, "grooming-75") is None and reg["갈라진_묶음"] == [["2026-12-12", "hospital-75", "grooming-75", ["hospital-75"], {"grooming-75": "다솜"}]],
   "48 그 미용실 이름이 하루 바뀌면 그날은 병원 번호를 안 붙이고 바뀌기 전 상호를 적어 둠")
ps, reg = day([P("grooming-75", "grooming", "다솜")], back(reg), "2026-12-14", before={"grooming-75": "깜빡"})
ok(ids_of(ps, "grooming-75") == ["hospital-75", "grooming-75"] and reg == R([["2026-12-14", "hospital-75", "grooming-75"]]),
   "49 옛 상호로 돌아오면 혼자 남은 가게라도 아물어 병원 번호를 되찾음")

# 기록 파일이 없거나 깨졌을 때
with tempfile.TemporaryDirectory() as d:
    json.dump([{"id": "hospital-60", "ids": ["hospital-60", "grooming-60"]}, {"id": "grooming-60", "ids": ["hospital-60", "grooming-60"]}],
              open(os.path.join(d, "hospital.json"), "w", encoding="utf-8"))
    json.dump({"만든시각": "x"}, open(os.path.join(d, "summary.json"), "w", encoding="utf-8"))
    yesterday = [(["hospital-60", "grooming-60"], None, False, (), {})]
    ok(link.previous(d) == yesterday, "50 기록 파일이 없으면 어제 화면 자료로")
    open(os.path.join(d, "groups.json"), "w", encoding="utf-8").write("{깨짐")
    ok(link.previous(d) == yesterday, "51 기록 파일이 깨졌으면 어제 화면 자료로")
    json.dump({"묶음": []}, open(os.path.join(d, "groups.json"), "w", encoding="utf-8"))
    ok(link.previous(d) == yesterday, "52 기록이 비었어도 어제 화면 자료의 묶음은 이어감")
    json.dump({"묶음": [[20261211, "a-1", "b-1"], ["2026-12-11", "a-2"], ["2026-13-45", "a-3", "b-3"], ["2026-12-01", "a-4", "a-4"],
                        ["2026-12-05", "a-5", "b-5"], ["2026-12-09", "a-6", "b-6"], ["2026-12-09", "a-6", "b-6"]]},
              open(os.path.join(d, "groups.json"), "w", encoding="utf-8"))
    ok(link.previous(d) == yesterday + [(["a-6", "b-6"], "2026-12-09", False, (), {}), (["a-5", "b-5"], "2026-12-05", False, (), {})], "53 모양이 이상한 줄·겹친 줄은 건너뛰고 최근 것부터")
    link.save(d, {"묶음": [["2026-12-10", "a-7", "b-7"], ["2026-12-10", "a-11", "b-11", ["a-11"]]],
                  "갈라진_묶음": [["2026-12-08", "a-8", "b-8"], ["2026-12-01", "a-7", "b-7", []], "x", ["2026-12-02", 5, "b-9"],
                                ["2026-12-07", "a-9", "b-9", "c-9", ["a-9"]], ["2026-12-06", "a-10", "b-10", ["z-1"]],
                                ["2026-12-05", "a-12", "b-12", [], {"b-12": "옛이름"}], ["2026-12-04", "a-13", "b-13", [], {"z-1": "x"}]]})
    ok(link.previous(d) == yesterday + [(["a-7", "b-7"], "2026-12-10", True, (), {}), (["a-8", "b-8"], "2026-12-08", True, (), {}),
                                        (["a-9", "b-9", "c-9"], "2026-12-07", True, ("a-9",), {}), (["a-12", "b-12"], "2026-12-05", True, (), {"b-12": "옛이름"})]
       and not os.path.exists(os.path.join(d, "groups.json.tmp")) and "설명" in json.load(open(os.path.join(d, "groups.json"), encoding="utf-8")),
       "54 갈라진 묶음과 끝의 빠져 있던 번호·바뀌기 전 상호도 읽고(그 줄에 없는 번호·묶음 줄 끝 목록은 건너뜀), 두 곳에 같은 줄이 있으면 최근 날·갈라짐으로 합침, 다 쓴 뒤 바꿔 넣음")

    json.dump([{"id": "grooming-61", "name": "보리"}, {"id": 5, "name": "x"}, "y"], open(os.path.join(d, "grooming.json"), "w", encoding="utf-8"))
    open(os.path.join(d, "cafe.json"), "w", encoding="utf-8").write("[깨짐")
    ok(link.names(d) == {"grooming-61": "보리"}, "55 어제 화면 자료의 상호를 읽음(모양이 이상한 줄·깨진 파일·기록 파일은 건너뜀)")

print(f"시험 {N - bad}/{N} 통과" if not bad else f"!! 시험 {bad}개 실패")
sys.exit(1 if bad else 0)
