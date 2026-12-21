#!/usr/bin/env python3
import re
from pathlib import Path

import sweep_utils as su
from sweep_utils import OUT, goto

pw, br = su.launch()
try:
    ctx = br.new_context(viewport={"width": 1280, "height": 900},
                         ignore_https_errors=True)
    p = ctx.new_page()
    su.login(p, "qa_order_buyer")
    goto(p, "https://cu890693.tw1.ru/order.php?id=7", 650)
    html = p.content()
    (OUT / "order181_buyer.html").write_text(html, encoding="utf-8")
    for m in re.finditer(r'.{0,180}(?:спор|dispute|return|refund).{0,240}', html, re.I | re.S):
        print("---", m.group(0).replace("\n", " ")[:500])
finally:
    br.close()
    pw.stop()
