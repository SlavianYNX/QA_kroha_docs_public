#!/usr/bin/env python3
"""Разбор ответа POST register.php из p13_server_15.12.html."""
import re
from pathlib import Path

html = (Path(__file__).resolve().parent / "results" / "evidence_1212"
        / "p13_server_15.12.html").read_text(encoding="utf-8")
print("len:", len(html))
for pat in ("has-error", "field-error", "alert", "Пароль",
            "Слишком много", "Создан", "kabinet", "account"):
    print(f"{pat!r} -> {html.count(pat)}")

for m in re.findall(r'class="[^"]*error[^"]*"[^>]*>([^<]{5,200})', html)[:8]:
    print("ERR:", m.strip()[:180])

for m in re.findall(r'(<div class="alert[^"]*"[^>]*>)(.{0,300})', html, re.S)[:5]:
    print("ALERT:", re.sub(r"\s+", " ", m[1])[:250])

# видимый текст ключевых блоков
body = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
body = re.sub(r"<style.*?</style>", " ", body, flags=re.S)
text = re.sub(r"<[^>]+>", " ", body)
text = re.sub(r"\s+", " ", text)
i = text.find("Регистрация")
print("TEXT:", text[i:i + 700] if i >= 0 else text[:700])
