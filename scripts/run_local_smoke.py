"""Real zero-fee localhost Ollama smoke run. Reads only public benchmark input.

No gold import or reference execution. No cloud endpoint support. Cache keyed by
the exact prompt, model digest and generation options. Not a formal evaluation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:11434'
MODEL='qwen3:0.6b'

def call(path, payload=None, timeout=120):
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(BASE+path,data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=timeout) as r: return json.load(r)

def main(mode):
    tags=call('/api/tags')
    model=next(m for m in tags['models'] if m['name']==MODEL)
    options={'temperature':0,'seed':20261212,'num_predict':512,'num_ctx':4096}
    rows=[json.loads(l) for l in (ROOT/'data/development/samples.jsonl').read_text(encoding='utf-8').splitlines()]
    chosen=[]
    for game in ['public_goods','trust','ultimatum']:
        for task in (['identification','single','combined'] if mode=='direct' else ['combined']):
            index={'identification':0,'single':1,'combined':2}[task]
            chosen.append(next(r for r in rows if r['game_type']==game and r['task_type']==task and f'-{index:02d}-' in r['sample_id']))
    dest=ROOT/'results/local_smoke'/mode
    dest.mkdir(parents=True,exist_ok=True)
    predictions=[]
    for row in chosen:
        if mode=='direct':
            instruction='根据规则和状态回答问题，只返回一个JSON对象，字段按问题要求，数值用整数或分数字符串。不输出额外说明。'
        else:
            instruction=('将自然语言收益规则转换为按顺序执行的JSON程序，只返回{"program":[...]}。'
             '每条语句严格包含id、target、expression三个字段，表达式只能用状态变量、已定义变量、整数、+ - * /、比较、and/or/not、Python三元条件表达式、min/max。'
             '每个target只能定义一次，最后定义payoff_A与payoff_B。不能使用属性、索引、导入或其他函数。')
        prompt=instruction+'\n'+json.dumps(row,ensure_ascii=False,sort_keys=True)
        payload={'model':MODEL,'messages':[{'role':'user','content':prompt}], 'stream':False,'think':False,'format':'json','options':options}
        key=hashlib.sha256(json.dumps({'payload':payload,'digest':model['digest']},sort_keys=True).encode()).hexdigest()
        cached=dest/(key+'.json')
        if cached.exists():
            record=json.loads(cached.read_text(encoding='utf-8'))
        else:
            start=time.perf_counter()
            record={'sample_id':row['sample_id'],'prompt':prompt,'model':MODEL,'digest':model['digest'], 'options':options,'mode':mode,'prompt_version':'smoke-v1','api_cost':0,'status':'pending'}
            try:
                record['raw_response']=call('/api/chat',payload)
                record['status']='received'
            except Exception as exc:
                record['status']='request_error';record['error']=type(exc).__name__
            record['wall_seconds']=time.perf_counter()-start
            cached.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        answer={}
        try:
            content=json.loads(record['raw_response']['message']['content'])
            if mode=='direct': answer=content
            else:
                req={'state':row['game_state'],'program':content['program']}
                proc=subprocess.run([sys.executable,'-B',str(ROOT/'src/worker.py')],input=json.dumps(req),capture_output=True,text=True,timeout=5)
                execution=json.loads(proc.stdout)
                record['execution']=execution
                if execution['status']=='ok':
                    answer={k:execution['values'][k] for k in ['payoff_A','payoff_B']}
        except (KeyError,ValueError,TypeError,subprocess.TimeoutExpired):
            record['parse_or_execution_error']=True
        record['answer']=answer
        (dest/(row['sample_id']+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        predictions.append({'sample_id':row['sample_id'],'answer':answer})
        print(json.dumps({'sample_id':row['sample_id'],'status':record['status'],'seconds':round(record['wall_seconds'],2)},ensure_ascii=True),flush=True)
    (dest/'predictions.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in predictions),encoding='utf-8')
    (dest/'run.json').write_text(json.dumps({'kind':'real_local_smoke','mode':mode,'model':model,'options':options,'sample_ids':[r['sample_id'] for r in chosen],'api_cost':0},indent=2),encoding='utf-8')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['direct','ir'],default='direct')
    main(ap.parse_args().mode)
