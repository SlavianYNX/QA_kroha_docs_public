import zipfile, re
from pathlib import Path

docx_path = Path("d:/ПРОЕКТЫ_АКАТОСФЕРА/Кроха/market-functional-testcases.docx")
z = zipfile.ZipFile(docx_path)
for name in z.namelist():
    if name.endswith('.xml'):
        data = z.read(name).decode('utf-8', errors='ignore')
        urls = re.findall(r'https?://[^\s<>"\']+', data)
        if urls:
            print(f'=== {name} ===')
            for u in urls:
                print(u)
        for kw in ['stand', 'стенд', 'kroha', 'кроха', 'URL', 'url']:
            if kw.lower() in data.lower():
                print(f'Ключевое слово "{kw}" в {name}')
print("Готово")