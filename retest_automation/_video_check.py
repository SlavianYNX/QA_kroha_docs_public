#!/usr/bin/env python3
"""Проверка видео: кадр на середине каждой записи -> videos/preview_<name>.png."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch  # noqa: E402

VIDS = Path(__file__).resolve().parent / "results" / "evidence_claims_1512" / "videos"

p, b = launch()
try:
    page = b.new_context(viewport={"width": 1280, "height": 950}).new_page()
    for f in sorted(VIDS.glob("v*.webm")):
        html = VIDS / ("_play_%s.html" % f.stem)
        html.write_text(
            "<!doctype html><meta charset=utf-8>"
            "<body style='margin:0;background:#111'>"
            "<video id=v src='%s' muted autoplay controls "
            "style='width:1280px;height:950px;object-fit:contain'></video>"
            "<script>v.onloadedmetadata=()=>{v.currentTime=v.duration*0.6;};"
            "</script></body>" % f.name, encoding="utf-8")
        page.goto("file:///" + str(html).replace("\\", "/"))
        page.wait_for_timeout(3500)
        dur = page.evaluate("() => { const v=document.getElementById('v');"
                            " return {d:v.duration, t:v.currentTime,"
                            " w:v.videoWidth, h:v.videoHeight, err:v.error&&v.error.code}; }")
        out = VIDS / ("preview_%s.png" % f.stem)
        page.screenshot(path=str(out))
        print("%-22s %s -> %s" % (f.name, dur, out.name))
        html.unlink()
finally:
    b.close()
    p.stop()
