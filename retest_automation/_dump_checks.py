import re
import sys
from pathlib import Path

HERE = Path(__file__).parent


def dump(fname, needles, before=1800, after=900):
    t = (HERE / fname).read_text(encoding="utf-8")
    for n in needles:
        m = re.search(r"log\(\s*" + n + r"\s*,", t)
        if not m:
            print(f"===== #{n} in {fname}: NOT FOUND")
            continue
        idx = m.start()
        s = max(0, idx - before)
        print(f"===== #{n} in {fname} at line {t[:idx].count(chr(10))+1}")
        print(t[s:idx + after])
        print()


if __name__ == "__main__":
    fname = sys.argv[1]
    before = int(sys.argv[2])
    after = int(sys.argv[3])
    dump(fname, sys.argv[4:], before, after)
