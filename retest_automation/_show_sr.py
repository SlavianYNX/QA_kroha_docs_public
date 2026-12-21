"""Что рендерит admin.php?tab=sitereviews: счётчики, фильтры, почему 1 из 20."""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
h = (Path(__file__).parent / "results" / "diag_sitereviews.html").read_text(encoding="utf-8")

i = h.find("ОПУБЛИКОВАНО")
print("=== блок счётчиков ===")
print(h[i - 1200:i + 600].replace("><", ">\n<"))

# ссылки/кнопки фильтров рядом со списком
j = h.find("Все отзывы")
print("\n=== фильтры списка ===")
seg = h[j - 3000:j]
for m in re.finditer(r'<(?:a|button|select|input)[^>]{0,300}>', seg):
    s = m.group(0)
    if any(k in s for k in ("filter", "status", "tab=", "data-", "name=")):
        print(" ", s[:220])

# сколько карточек sr-card вообще в HTML
print("\nsr-card в HTML:", len(re.findall(r"sr-card", h)))
print("sr_id values:", sorted(set(re.findall(r'name="sr_id" value="(\d+)"', h))))
