from pathlib import Path
p = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\sync_registry_3011.py")
s = p.read_text(encoding="utf-8")
old = '''                mm = re.search(
                    r"<" + p + r'c\\b[^>]*\\br="M' + str(rn) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
                    body,
                    re.S,
                )'''
new = '''                mm = re.search(
                    r"<" + p + r'c\\b[^>]*\\br="M' + str(rn) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
                    body,
                    re.S,
                )'''
if old in s:
    p.write_text(s.replace(old, new), encoding='utf-8')
    print('replaced')
else:
    # fallback: fix by reconstructing that specific block via string index
    idx = s.find('br="M\' + str(rn)')
    print('idx', idx)
    # replace the broken line area
    start = s.rfind('mm = re.search(', 0, idx)
    end = s.find(')', idx)
    # find closing of re.search call - next '                )' after idx
    end2 = s.find('\n                )', idx)
    block = s[start:end2+len('\n                )')]
    fixed = '''mm = re.search(
                    r"<" + p + r'c\\b[^>]*\\br="M' + str(rn) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
                    body,
                    re.S,
                )'''
    p.write_text(s[:start] + fixed + s[end2+len('\n                )'):], encoding='utf-8')
    print('fixed by index')
