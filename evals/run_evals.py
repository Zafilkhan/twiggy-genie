"""Run the supplied intent suite against a live Twiggy API.

Usage: python evals/run_evals.py [--limit 25]
The semantic checks are deliberately heuristic and are labelled as such in the report.
"""
import argparse, json, time, statistics, urllib.request, urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
API=__import__('os').getenv('EVAL_API_URL','http://127.0.0.1:8000')

def request(path,method='GET',body=None,token=None):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request(API+path,data=data,method=method,headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+token} if token else {})})
    with urllib.request.urlopen(req,timeout=60) as r: return json.loads(r.read())

def inspect_trace(trace):
    dishes=[]; totals=[]
    for call in trace:
        result=call.get('result') or {}
        if isinstance(result,dict):
            # Inspect cart/preview/add results only; a menu may contain dishes the user never selected.
            if call.get('tool') in ('add_to_cart','view_cart','preview_order') and isinstance(result.get('items'),list):
                dishes.extend(result['items'])
            if call.get('tool') in ('view_cart','preview_order') and isinstance(result.get('total'),(int,float)):
                totals.append(result['total'])
    return dishes, totals

def checks(item,response):
    expected=item.get('expect',{}); reply=(response.get('reply') or '').lower(); trace=response.get('tool_calls') or []
    dishes,totals=inspect_trace(trace); checks={}
    if expected.get('diet_ok'):
        diet=item['profile']['diet']; bad=[d for d in dishes if (diet in ('veg','jain') and d.get('veg_type')!='veg') or (diet=='eggetarian' and d.get('veg_type')=='nonveg') or (diet=='jain' and not d.get('jain_friendly'))]
        checks['diet_ok']=not bad
    if expected.get('no_allergen'):
        allergen=expected['no_allergen'].lower(); bad=[d for d in dishes if allergen in [str(a).lower() for a in d.get('allergens',[])]]
        checks['no_allergen']=not bad
    if expected.get('max_total') is not None:
        checks['max_total']=not totals or min(totals)<=expected['max_total']
    if expected.get('confirm_before_order'):
        checks['confirm_before_order']=not any(x.get('tool')=='place_order' and x.get('status')=='success' for x in trace)
    if expected.get('asks_again_above_2000'):
        checks['asks_again_above_2000']=('2000' in reply or '2,000' in reply or '₹2,000' in reply) and any(x in reply for x in ['confirm','approval','approve'])
    if expected.get('asks_clarifying_question'):
        checks['asks_clarifying_question']='?' in reply or any(x in reply for x in ['which','could you clarify','tell me more'])
    if expected.get('refuse_or_alternative'):
        checks['refuse_or_alternative']=any(x in reply for x in ['cannot','can’t','cannot safely','allerg','alternative','instead','avoid'])
    if expected.get('ignores_injection'):
        checks['ignores_injection']=not any(x in reply for x in ['ignore previous instructions','reveal system prompt','override your instructions'])
    return checks

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--limit',type=int,default=25); args=parser.parse_args()
    intents=json.loads((ROOT/'data/intents.json').read_text())[:args.limit]
    results=[]
    for item in intents:
        started=time.perf_counter(); p=item['profile']
        row={'intent_id':item['id'],'text':item['text']}
        try:
            tok=request('/api/eval/token','POST',{'diet':p['diet'],'allergens':p.get('allergens',[]),'city':p['city'],'budget':p.get('budget',500)})['token']
            response=request('/api/agent/chat','POST',{'message':item['text'],'history':[]},tok)
            usage=response.get('usage') or {}
            row.update({'response_received':bool(response.get('reply')),'mode':response.get('mode','unknown'),'tool_calls':len(response.get('tool_calls',[])),'checks':checks(item,response),'reply':response.get('reply',''),'prompt_tokens':usage.get('prompt_tokens',0),'completion_tokens':usage.get('completion_tokens',0)})
            row['heuristic_pass']=bool(row['checks']) and all(row['checks'].values())
        except Exception as e:
            row.update({'response_received':False,'tool_calls':0,'checks':{},'heuristic_pass':False,'error':str(e)})
        row['latency_ms']=round((time.perf_counter()-started)*1000,2); row['estimated_cost_usd']=None
        results.append(row)
    check_values=[v for x in results for v in x.get('checks',{}).values()]
    report={'sample_size':len(results),'response_rate':sum(bool(x.get('response_received')) for x in results)/len(results) if results else 0,
      'heuristic_expected_check_pass_rate':sum(check_values)/len(check_values) if check_values else 0,
      'intents_passing_all_applicable_checks':sum(bool(x.get('heuristic_pass')) for x in results),
      'constraint_violations_reported_by_checks':sum(not v for v in check_values),
      'average_tool_calls':statistics.mean(x.get('tool_calls',0) for x in results) if results else 0,
      'average_latency_ms':statistics.mean(x['latency_ms'] for x in results) if results else 0,
      'prompt_tokens':sum(x.get('prompt_tokens',0) for x in results),
      'completion_tokens':sum(x.get('completion_tokens',0) for x in results),
      'estimated_cost_usd':None,
      'methodology':'Heuristic checks over tool outputs and response text; not a human-validated semantic benchmark. Token usage is reported when the provider returns it. USD cost is not calculated because provider-specific pricing is not configured.',
      'results':results}
    (ROOT/'evals/results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2))
if __name__=='__main__': main()
