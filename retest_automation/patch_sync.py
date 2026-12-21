from pathlib import Path
p = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\sync_registry_3011.py")
s = p.read_text(encoding="utf-8")
bad = '''        ca = re.search(
            r"<" + p + r'c\\b[^>]*\\br="A' + str(rnum) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
            body,
            re.S,
        )'''
good = '''        ca = re.search(
            r"<" + p + r'c\\b[^>]*\\br="A' + str(rnum) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
            body,
            re.S,
        )'''
if bad not in s:
    # try to locate by line
    lines = s.splitlines()
    for i, line in enumerate(lines):
        if 'br="A\'' in line and 'str(rnum)' in line:
            print('found', i, line)
    raise SystemExit('not found')
p.write_text(s.replace(bad, good), encoding="utf-8")
print('ok')
