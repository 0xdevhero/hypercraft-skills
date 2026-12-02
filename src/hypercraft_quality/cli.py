import argparse,json
from pathlib import Path
from .core import load_registry,plan

def main():
 p=argparse.ArgumentParser(prog='hypercraft'); sub=p.add_subparsers(dest='cmd',required=True)
 i=sub.add_parser('index'); i.add_argument('--root',default='.'); i.add_argument('--out',default='.hypercraft/registry.json')
 r=sub.add_parser('route'); r.add_argument('task'); r.add_argument('--registry',default='.hypercraft/registry.json'); r.add_argument('--budget',type=int,default=6000); r.add_argument('--limit',type=int,default=8)
 a=p.parse_args()
 if a.cmd=='index':
  root=Path(a.root).resolve(); skills=[]
  for f in sorted(root.rglob('SKILL.md')):
   if any(x in f.parts for x in ('.git','__pycache__','.pytest_cache')): continue
   raw=f.read_text(encoding='utf-8',errors='replace'); fm=raw.split('---',2)[1] if raw.startswith('---') and raw.count('---')>=2 else ''
   import re
   def val(k):
    m=re.search(rf'(?m)^{k}:\s*(.*)$',fm); return m.group(1).strip().strip('\"\'') if m else ''
   skills.append({'name':val('name') or f.parent.name,'description':val('description'),'path':f.relative_to(root).as_posix(),'estimated_tokens':max(1,(len(raw)+3)//4),'tier':'recommended'})
  out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps({'schema_version':1,'skill_count':len(skills),'skills':skills},indent=2),encoding='utf-8'); print(f'Indexed {len(skills)} skills -> {out}')
 else:
  dep=Path('config/dependencies.json')
  manifest=json.loads(dep.read_text(encoding='utf-8')) if dep.exists() else None
  print(json.dumps(plan(a.task,load_registry(a.registry),a.budget,a.limit,manifest),indent=2))
if __name__=='__main__': main()
