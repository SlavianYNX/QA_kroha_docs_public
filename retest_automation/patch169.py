import json
p='results/sweep_results.json'
d=json.load(open(p,encoding='utf-8'))
if '169' not in d:
    d['169']={'group':'sweep_g7_carry','verdict':'FAIL','fact':'Регистрация с городом Moscow прошла без ошибок валидации; требуется решение ТЗ о допустимости латиницы.','shot':'s40_latin_register.png','date':'25.11.2026'}
json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('ok')
