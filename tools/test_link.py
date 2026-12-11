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
def day(ps, prev, today):   # 하루치: 지난 기록 [(ids, 날)]로 묶고 다음 기록을 만든다
    ps = copy.deepcopy(ps); link.link(ps, [i for i, _ in prev]); return ps, link.remember(ps, prev, today)
back = lambda reg: [(g[1:], g[0]) for g in reg]
ids_of = lambda ps, i: next(p for p in ps if p["id"] == i).get("ids")
bad = 0
def ok(c, m):
    global bad
    bad += not c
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
ok(sum("hospital-5" in (v[0] or []) for v in r.values()) == 1 and r["boarding-5"][0] == ["hospital-5", "boarding-5"], "16 사라진 대표 번호는 한 묶음에만 붙음(동점이면 번호 순)")
r = run([P("grooming-4", "grooming", "초코", lat=None)], prev=[["grooming-4", "boarding-4"]])
ok(r["grooming-4"][0] is None, "17 지도에 없는 기록만 남으면 묶지 않음")
ps = [P("grooming-50", "grooming", "솔밭"), P("grooming-51", "grooming", "달밭", lat=35.1, addr=B), P("boarding-51", "boarding", "달밭 호텔", lat=35.1, addr=B)]
r = run(ps, prev=[["hospital-50", "grooming-50"], ["boarding-51", "grooming-51"], ["hospital-50", "boarding-51", "grooming-51"]])
ok(r["grooming-50"][0] == ["hospital-50", "grooming-50"] and r["grooming-51"][0] == ["boarding-51", "grooming-51"],
   "18 사라진 번호는 최근 기록이 붙인 한 묶음에만(오래된 기록이 다른 묶음에 또 붙이지 않음)")

# 묶음 기록(groups.json): 며칠 빠짐·좌표 없음·잠깐 갈라짐
ps, reg = day([P("hospital-30", "hospital", "솔빛동물병원"), P("grooming-30", "grooming", "솔빛 미용")], [], "2026-12-11")
ok(reg == [["2026-12-11", "hospital-30", "grooming-30"]], "19 첫날 기록")
ps, reg = day([P("grooming-30", "grooming", "솔빛 미용", lat=None)], back(reg), "2026-12-12")
ok(reg == [["2026-12-11", "hospital-30", "grooming-30"]], "20 둘 다 지도에서 빠진 날은 지난 기록을 그대로 기억")
ps, reg = day([P("grooming-30", "grooming", "솔빛 미용")], back(reg), "2026-12-13")
ok(ids_of(ps, "grooming-30") == ["hospital-30", "grooming-30"] and reg == [["2026-12-13", "hospital-30", "grooming-30"]], "21 돌아오면 같은 대표 번호로 다시 묶음(병원은 별칭)")
ps, reg = day([P("x-1", "grooming", "다른가게")], [(["hospital-31", "grooming-31"], "2025-12-01")], "2026-12-13")
ok(reg == [], "22 1년 넘게 안 보인 기록은 지움")
ps, reg = day([P("hospital-40", "hospital", "보리동물병원"), P("transport-40", "transport", "보리"), P("grooming-40", "grooming", "보리 미용", lat=None)], [], "2026-12-11")
ps, reg = day([P("transport-40", "transport", "보리", lat=None), P("grooming-40", "grooming", "보리 미용"), P("boarding-40", "boarding", "보리호텔")], back(reg), "2026-12-12")
ok(ids_of(ps, "grooming-40") == ["hospital-40", "boarding-40", "grooming-40", "transport-40"], "23 기록된 번호가 다 지도 밖이어도 좌표 없는 기록이 고리가 되어 대표 그대로")
ps, reg = day([P("grooming-41", "grooming", "구름"), P("hospital-41", "hospital", "구름동물병원")], [(["grooming-41", "hospital-41"], "2026-12-10")], "2026-12-11")
ps, reg = day([P("grooming-41", "grooming", "구름"), P("hospital-41", "hospital", "하늘동물병원")], back(reg), "2026-12-12")
ok(reg == [["2026-12-11", "grooming-41", "hospital-41"]], "24 이름이 바뀌어 갈라진 날은 지난 묶음을 기억")
ps, reg = day([P("grooming-41", "grooming", "구름"), P("hospital-41", "hospital", "구름동물병원")], back(reg), "2026-12-13")
ok(ids_of(ps, "hospital-41") == ["grooming-41", "hospital-41"], "25 다시 합쳐지면 대표 번호 그대로(병원이 있어도)")

# 기록 파일이 없거나 깨졌을 때
with tempfile.TemporaryDirectory() as d:
    json.dump([{"id": "hospital-60", "ids": ["hospital-60", "grooming-60"]}, {"id": "grooming-60", "ids": ["hospital-60", "grooming-60"]}],
              open(os.path.join(d, "hospital.json"), "w", encoding="utf-8"))
    json.dump({"만든시각": "x"}, open(os.path.join(d, "summary.json"), "w", encoding="utf-8"))
    yesterday = [(["hospital-60", "grooming-60"], None)]
    ok(link.previous(d) == yesterday, "26 기록 파일이 없으면 어제 화면 자료로")
    open(os.path.join(d, "groups.json"), "w", encoding="utf-8").write("{깨짐")
    ok(link.previous(d) == yesterday, "27 기록 파일이 깨졌으면 어제 화면 자료로")
    json.dump({"묶음": []}, open(os.path.join(d, "groups.json"), "w", encoding="utf-8"))
    ok(link.previous(d) == yesterday, "28 기록이 비었어도 어제 화면 자료의 묶음은 이어감")
    json.dump({"묶음": [[20261211, "a-1", "b-1"], ["2026-12-11", "a-2"], ["2026-13-45", "a-3", "b-3"], ["2026-12-01", "a-4", "a-4"],
                        ["2026-12-05", "a-5", "b-5"], ["2026-12-09", "a-6", "b-6"], ["2026-12-09", "a-6", "b-6"]]},
              open(os.path.join(d, "groups.json"), "w", encoding="utf-8"))
    ok(link.previous(d) == yesterday + [(["a-6", "b-6"], "2026-12-09"), (["a-5", "b-5"], "2026-12-05")], "29 모양이 이상한 줄·겹친 줄은 건너뛰고 최근 것부터")

print(f"시험 {29 - bad}/29 통과" if not bad else f"!! 시험 {bad}개 실패")
sys.exit(1 if bad else 0)
