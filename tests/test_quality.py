import json, pytest
from hypercraft_quality.core import score,route,classify_risk,plan,safe_skill_text

def test_route_relevant():
 r=[{'name':'python-api','description':'secure REST APIs Python','estimated_tokens':10}]
 assert route('Build Python REST API',r)[0]['name']=='python-api'
def test_risk(): assert classify_risk('Change authentication and encryption')=='high'
def test_budget_never_drops_governance():
 p=plan('Build secure API',[],budget=0)
 assert 'QUALITY_CONSTITUTION.md' in p['governance_files'] and 'QUALITY_GATES.md' in p['governance_files']
def test_negative_budget():
 with pytest.raises(ValueError): plan('x',[],budget=-1)
def test_path_traversal(tmp_path):
 root=tmp_path/'root'; root.mkdir()
 with pytest.raises(ValueError): safe_skill_text(root,{'path':'../secret.md'})
def test_empty_query(): assert score('the and to',{'name':'python','description':'api'})==0


def test_dependency_resolution_and_cycle():
 from hypercraft_quality.core import resolve_dependencies
 a={'name':'a','description':'','estimated_tokens':1}; b={'name':'b','description':'','estimated_tokens':1}
 assert [x['name'] for x in resolve_dependencies([a],[a,b],{'dependencies':{'a':['b']}})]==['b','a']
 with pytest.raises(ValueError): resolve_dependencies([a],[a,b],{'dependencies':{'a':['b'],'b':['a']}})


def test_secure_task_is_high_risk_and_plan_resolves_dependencies():
 from hypercraft_quality.core import plan
 a={'name':'api-security','description':'secure REST API security','estimated_tokens':10}
 b={'name':'test-basics','description':'unit testing','estimated_tokens':10}
 result=plan('Build a secure REST API', [a,b], budget=100, dependency_manifest={'dependencies':{'api-security':['test-basics']}})
 assert result['risk']=='high'
 assert [x['name'] for x in result['selected']]==['test-basics','api-security']
