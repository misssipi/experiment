"""Explicit opt-in connectivity only, five network attempts including retries."""
import argparse
import json
from pathlib import Path
import sys
import subprocess
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from model_client import Config,Client,CallError,BudgetError
from ir_tools import SCHEMA,prepare

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--execute',action='store_true');ap.add_argument('--ir',action='store_true');args=ap.parse_args()
    cfg=Config.from_env(ROOT/'.env')
    if not args.execute:
        print(json.dumps({'credential_present':bool(cfg.key),'enabled':cfg.enabled,'model':cfg.model,'base_url':cfg.base,'max_calls':cfg.max_calls,'max_cost_cny':str(cfg.max_cost)}));sys.exit(0)
    client=Client(cfg,ROOT/'results/qwen_connectivity')
    fmt={'type':'json_schema','json_schema':{'name':'connection','strict':True,'schema':{
        'type':'object','properties':{'ok':{'type':'boolean'}},'required':['ok'],'additionalProperties':False}}}
    prompt='Return JSON with ok true.';sample_id='connectivity-001'
    if args.ir:
        records=[json.loads(line) for line in (ROOT/'data/development/samples.jsonl').read_text(encoding='utf-8').splitlines()]
        row=next(r for r in records if r['game_type']=='trust' and r['task_type']=='combined')
        prompt=('将以下公开规则转换为JSON，包含program列表。语句字段仅id、target、expression、source_span。每个id与target唯一，target不得覆盖输入。'
          '用新的变量表示更新。最终target为payoff_A、payoff_B。expression支持+ - * /、比较、and/or/not、Python的a if condition else b、min/max。'
          '禁止属性、索引、导入。source_span逐字引用对应规则片段。\n'+json.dumps({'rules':row['natural_language_rules'],'state':row['game_state']},ensure_ascii=False))
        sample_id=row['sample_id'];fmt={'type':'json_schema','json_schema':{'name':'rule_ir','strict':True,'schema':SCHEMA}}
    try:
        r=client.complete([{'role':'user','content':prompt}],sample_id,'ir-feature-v1' if args.ir else 'connectivity-v1',fmt)
        parsed=json.loads(r['response']['choices'][0]['message']['content'])
        if args.ir:
            program,info=prepare(parsed,row['game_state'],row['natural_language_rules'])
            proc=subprocess.run([sys.executable,'-B',str(ROOT/'src/worker.py')],input=json.dumps({'state':row['game_state'],'program':program}),capture_output=True,text=True,timeout=5)
            result={'sample_id':sample_id,'json_valid':True,'schema_valid':True,'annotations':info,'execution':json.loads(proc.stdout),'kind':'single_feature_test_not_baseline'}
            (ROOT/'results/qwen_connectivity/ir_feature.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps({'json_valid':True,'schema_valid':True,'execution_status':result['execution']['status']}))
        else:
            print(json.dumps({'cache_hit':r['cache_hit'],'json_valid':True,'schema_valid':isinstance(parsed,dict) and set(parsed)=={'ok'} and type(parsed['ok']) is bool,'model':r['response'].get('model')}))
    except (CallError,BudgetError,ValueError,KeyError): print('Connectivity not verified; inspect sanitized ledger status.')
    finally:
        report=client.report();(ROOT/'results/qwen_connectivity/report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
