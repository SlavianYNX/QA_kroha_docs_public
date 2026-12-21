import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
r = json.load(open("retest_automation/results/sweep_results.json", encoding="utf-8"))
for n in ("39", "43", "223", "224"):
    rec = r.get(n, {})
    print(f"#{n} {rec.get('verdict')} ({rec.get('date')}) {rec.get('group')}")
    print("   ", rec.get("fact"))
    print("    shot:", rec.get("shot"))
