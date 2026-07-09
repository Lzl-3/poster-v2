import sys, json, os
sys.path.insert(0, '.')
from src.contracts.schemas import TextPackage
from src.orchestrator.pipeline import Pipeline

target = '帮女帝疗伤三年，我偷偷成仙了.txt'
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

print(f'Title: {title}')
print(f'Subtitle: {subtitle}')

pkg = TextPackage(
    book_title=title,
    subtitle=subtitle,
    genre='xianxia',
    intro=full_text[:6000],
    chapters=[full_text[:8000], full_text[8000:16000]],
    source_id='verify-novel-005'
)

pipeline = Pipeline()
print('\n>>> Running dry-run...')
result = pipeline.dry_run(pkg, 'verify-novel-005')

if result.get('status') == 'success':
    data = result['data']
    pb = data['prompt_bundle']
    print(pb['positive_prompt'])
else:
    print('ERROR:', json.dumps(result, ensure_ascii=False, indent=2))