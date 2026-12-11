"""새로 만든 자료가 지난번보다 크게 줄었으면 올리지 않는다(공공데이터 API가 일부만 답한 날을 막는다).
실행: python3 tools/guard.py  → 줄었으면 1로 끝나 GitHub Actions 가 올리기를 건너뛴다."""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
new = json.load(open(os.path.join(ROOT, "data", "summary.json"), encoding="utf-8"))
try:
    old = json.loads(subprocess.run(["git", "show", "HEAD:data/summary.json"], cwd=ROOT,
                                    capture_output=True, text=True, check=True).stdout)
except Exception:
    print("비교할 지난 자료가 없어 그대로 올립니다"); sys.exit(0)
o, n = old.get("지도에_실린_수", {}), new.get("지도에_실린_수", {})
bad = [f"{k}: {v} → {n.get(k, 0)}" for k, v in o.items() if v >= 50 and n.get(k, 0) < v * 0.7]
if sum(n.values()) < sum(o.values()) * 0.85:
    bad.append(f"전체: {sum(o.values())} → {sum(n.values())}")
if bad:
    print("크게 줄어서 이번 자료는 올리지 않습니다: " + "; ".join(bad)); sys.exit(1)
print("크게 줄어든 곳 없음: " + ", ".join(f"{k} {o.get(k, 0)}→{v}" for k, v in sorted(n.items())))
