from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
errors=[]
for p in root.rglob('SKILL.md'):
 if any(x in p.parts for x in ('.git','__pycache__','.pytest_cache')): continue
 s=p.read_text(encoding='utf-8',errors='replace')
 if not s.startswith('---\n') and not s.startswith('---\r\n'): errors.append(f'{p}: missing YAML frontmatter'); continue
 parts=s.split('---',2)
 if len(parts)<3: errors.append(f'{p}: unterminated frontmatter'); continue
 fm=parts[1]
 for key in ('name:','description:'):
  if key not in fm: errors.append(f'{p}: missing {key}')
reg=json.loads((root/'.hypercraft/registry.json').read_text(encoding='utf-8'))
print(f"Skills indexed: {len(reg['skills'])}; validation findings: {len(errors)}")
for e in errors[:100]: print('ERROR',e)
sys.exit(1 if errors else 0)
