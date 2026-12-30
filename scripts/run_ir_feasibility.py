"""Prepare-only by default; 12 public inputs, three IR formats, no Gold access."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from model_client import Config,Client,CallError,BudgetError
from ir_tools import SCHEMA,prepare
INSTRUCTION=('输出JSON对象program列表。语句只有id、target、expression、source_span。每条语句id唯一，每个target只赋值一次，不得覆盖输入。'
 '更新用新变量，最后只定义一次payoff_A、payoff_B作为最终结果。expression限整数、变量、+ - * /、比较、and/or/not、a if condition else b、min/max。'
 '禁止属性、索引、导入、循环及其他函数。source_span逐字引用原文连续片段，不用省略号或引用指令。不要解释。')
EXAMPLE=('格式例（非博弈模板）：装置说明“出口甲计数是入口x的两倍。出口乙计数为0。”输入x=1。'
 '输出{"program":[{"id":"a","target":"payoff_A","expression":"x*2","source_span":"出口甲计数是入口x的两倍"},'
 '{"id":"b","target":"payoff_B","expression":"0","source_span":"出口乙计数为0"}]}。实际收益完全按下方原文。')

def plan():
    path=ROOT/'data/development_v02/samples.jsonl'
    rows=[json.loads(l) for l in path.read_text(encoding='utf-8').splitlines()]
    requests=[]
    for r in rows:
        if r['task_type']!='combined': continue
        public={'rules':r['natural_language_rules'],'state':r['game_state'],'legal_state_contract':r['legal_state_contract']}
        for mode in ['A_full','C_schema','E_schema_example']:
            prompt=INSTRUCTION+(EXAMPLE if mode=='E_schema_example' else '')+'\n'+json.dumps(public,ensure_ascii=False,sort_keys=True)
            requests.append({'sample_id':r['sample_id'],'mode':mode,'prompt_version':'ir-feasibility-v1','messages':[{'role':'user','content':prompt}],
              'response_format':None if mode=='A_full' else {'type':'json_schema','json_schema':{'name':'payoff_ir','strict':True,'schema':SCHEMA}},'public':public})
    result={'dataset_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'calls_without_retries':len(requests),'max_attempts':40,'proposed_cap_cny':'2','structural_templates':3,'requests':requests}
    target=ROOT/'configs/ir_feasibility_plan.json';target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--execute',action='store_true');args=ap.parse_args()
    frozen=plan()
    if not args.execute:
        print(json.dumps({k:v for k,v in frozen.items() if k!='requests'}));sys.exit(0)
    c=Config.from_env(ROOT/'.env')
    if c.phase!='ir_feasibility': raise SystemExit('Separately authorized phase/budget required.')
    client=Client(c,ROOT/'results/qwen_ir_feasibility');results=[]
    for request in frozen['requests']:
        try: raw=client.complete(request['messages'],request['sample_id'],request['prompt_version']+'-'+request['mode'],request['response_format'])
        except (CallError,BudgetError): break
        item={'sample_id':request['sample_id'],'mode':request['mode'],'cache_hit':raw['cache_hit'],'response_model':raw['response'].get('model')}
        try:
            document=json.loads(raw['response']['choices'][0]['message']['content']);item['json_valid']=True
            statements=document.get('program') if isinstance(document,dict) else None
            item['schema_fields_valid']=isinstance(statements,list) and bool(statements) and all(isinstance(r,dict) and set(r)=={'id','target','expression','source_span'} and all(type(v) is str for v in r.values()) for r in statements)
            if item['schema_fields_valid']:
                item['source_spans_valid']=all(bool(r['source_span']) and any(r['source_span'] in text for text in request['public']['rules']) for r in statements)
                item['unique_targets']=len({r['target'] for r in statements})==len(statements)
            program,annotation=prepare(document,request['public']['state'],request['public']['rules'])
            item.update(schema_and_provenance_valid=True,annotations=annotation)
            p=subprocess.run([sys.executable,'-B',str(ROOT/'src/worker.py')],input=json.dumps({'state':request['public']['state'],'program':program}),capture_output=True,text=True,timeout=5)
            item['execution']=json.loads(p.stdout)
        except (ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc: item['pipeline_error']=type(exc).__name__
        results.append(item)
        (client.db.parent/'parsed.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
        (client.db.parent/'report.json').write_text(json.dumps(client.report(),indent=2),encoding='utf-8')
    print(json.dumps(client.report()))
