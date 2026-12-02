from __future__ import annotations
import json, re
from pathlib import Path

STOP=set('a an the and or for to of in on with by from into build create make fix update add implement design review audit test write develop using use'.split())
SYN={'secure':'security','secured':'security','testing':'test','tests':'test','verified':'verification','verify':'verification','apis':'api','restful':'rest'}
RISK={
 'critical': {'production deploy','credential rotation','payment processing','delete database','data migration','production database'},
 'high': {'secure','secured','authentication','authorization','secrets','encryption','personal data','payment','security','injection','permission','deployment'},
 'medium': {'api','database','concurrency','performance','migration','external input'},
}
def terms(s): return [SYN.get(t,t) for t in re.findall(r'[a-z0-9+#.-]+',s.lower()) if len(t)>1 and t not in STOP]
def score(query, rec):
 q=terms(query)
 if not q:return 0.0
 name=terms(rec.get('name','').replace('-',' ')); desc=terms(rec.get('description',''))
 hit=set(q); return round((sum(3 for t in hit if t in name)+sum(1 for t in hit if t in desc))/(len(hit)**0.5),4)
def classify_risk(task):
 t=task.lower()
 for level, phrases in RISK.items():
  if any(p in t for p in phrases): return level
 return 'low'
def route(task, registry, limit=8, min_score=.25):
 ranked=[]
 for r in registry:
  s=score(task,r)
  if s>=min_score: ranked.append({**r,'score':s})
 return sorted(ranked,key=lambda x:(-x['score'],x['name']))[:max(0,limit)]
def load_registry(path):
 data=json.loads(Path(path).read_text(encoding='utf-8'))
 if data.get('schema_version')!=1 or not isinstance(data.get('skills'),list): raise ValueError('Unsupported registry schema')
 return data['skills']
def resolve_dependencies(selected, registry, manifest):
 by_name={r["name"]:r for r in registry}; deps=manifest.get("dependencies",{})
 ordered=[]; seen=set(); visiting=set()
 def visit(name):
  if name in visiting: raise ValueError(f"Dependency cycle detected at {name}")
  if name in seen: return
  if name not in by_name: raise ValueError(f"Unknown dependency: {name}")
  visiting.add(name)
  for dep in deps.get(name,[]): visit(dep)
  visiting.remove(name); seen.add(name); ordered.append(by_name[name])
 for item in selected: visit(item["name"])
 return ordered

def safe_skill_text(root, record):
 base=Path(root).resolve(); p=(base/record['path']).resolve()
 if p!=base and base not in p.parents: raise ValueError('Skill path escapes configured root')
 if p.is_symlink() or not p.is_file(): raise ValueError('Skill path is not a regular file')
 return p.read_text(encoding='utf-8')
def plan(task, registry, budget=6000, limit=8, dependency_manifest=None):
 if budget<0: raise ValueError('budget must be >= 0')
 risk=classify_risk(task); ranked=route(task,registry,limit)
 if dependency_manifest is not None: ranked=resolve_dependencies(ranked,registry,dependency_manifest)
 # Governance is always included and counted separately; never silently remove mandatory controls.
 mandatory=['QUALITY_CONSTITUTION.md','QUALITY_GATES.md']
 selected=[]; omitted=[]; used=0
 for r in ranked:
  cost=int(r.get('estimated_tokens',1))
  if used+cost<=budget: selected.append(r); used+=cost
  else: omitted.append({'name':r['name'],'reason':'context_budget'})
 return {'task':task,'risk':risk,'governance_files':mandatory,'selected':selected,'omitted':omitted,'estimated_skill_tokens':used,'budget':budget,'requires_independent_review':risk in ('high','critical'),'warning':'Lexical routing and byte/4 estimates are advisory; host must enforce policy and actual tokenizer budgets.'}
