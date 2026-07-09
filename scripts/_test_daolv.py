import sys, json, os
sys.path.insert(0, '.')
from src.contracts.schemas import TextPackage
from src.orchestrator.pipeline import Pipeline

target = '修仙：从宗门分配道侣开始.txt'
base = r'C:\Users\18753\Desktop\笔记\小说\100本小说训练 玄幻'
novel_path = os.path.join(base, target)

with open(novel_path, 'r', encoding='utf-8') as f:
    full_text = f.read()

print(f'>>> Loaded {len(full_text)} chars')
lines = full_text.strip().split('\n')
title = lines[0].strip()[:40]
subtitle = ''
for line in lines[1:5]:
    line = line.strip()
    if line and not line.startswith('第') and len(line) > 3:
        subtitle = line[:60]
        break

pkg = TextPackage(book_title=title, subtitle=subtitle, genre='xianxia',
    intro=full_text[:6000], chapters=[full_text[:8000], full_text[8000:16000]],
    source_id='verify-novel-004-fix')

pipeline = Pipeline()
result = pipeline.dry_run(pkg, 'verify-novel-004-fix')

if result.get('status') == 'success':
    data = result['data']
    f = data['facts']
    p = f['protagonist']
    print(f'Protagonist: {p["name"]} ({p["gender"]}, {p["age_group"]})')
    print(f'Temperament: {p["temperament"]}')
    print(f'Appearance: {p["appearance"]}')
    print(f'Conflict: {f["conflict"]}')
    print(f'Setting: {f["setting"]}')
    print('\n--- POSITIVE PROMPT ---')
    print(data['prompt_bundle']['positive_prompt'])
else:
    print('ERROR:', json.dumps(result, ensure_ascii=False, indent=2))