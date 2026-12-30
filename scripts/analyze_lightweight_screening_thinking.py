"""Offline analysis only, after predictions and E5 execution have been sealed."""
import csv,json,random,statistics,sys,hashlib,math
from collections import Counter,defaultdict
from datetime import datetime
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import score_one,canonical,loads
from src.lightweight_ir import execute,parse_rules,expression,reads
OUT=ROOT/'results/lightweight_thinking_v1'
CORE=('identification','single','combined')
MODELS=['qwen3_0.6b','qwen3_1.7b','qwen3_4b']
def dump(name,x):(OUT/name).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def mean(x):return sum(x)/len(x) if x else None
def table_csv(name,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rows)
def text(raw):return raw.get('response',{}).get('message',{}).get('content')
def correct(sample,raw,expected):return score_one(sample,text(raw),expected)
def resource(raw,samples):
    resp=raw.get('response',{});start=datetime.fromisoformat(raw['started_at']).timestamp();end=datetime.fromisoformat(raw['ended_at']).timestamp()
    rs=[x for x in samples if start<=x['unix_time']<=end]
    resident=[x for x in raw.get('resident_after',{}).get('models',[]) if x.get('name')==raw['payload']['model']]
    return {'wall_seconds':raw['wall_seconds'],'input_tokens':resp.get('prompt_eval_count',0),'output_tokens':resp.get('eval_count',0),
       'truncated':resp.get('done_reason')=='length','load_seconds':resp.get('load_duration',0)/1e9,
       'sampled_ollama_group_peak_rss_bytes':max((x['sum_rss_bytes'] for x in rs),default=None),
       'resource_sample_count':len(rs),'resident_bytes':sum(x.get('size',0) for x in resident),
       'resident_vram_bytes':sum(x.get('size_vram',0) for x in resident),'peak_vram_bytes':None,
       'new_model_call':not bool(raw.get('reused_from'))}
def summary(rs):
    return {'n':len(rs),'correct':sum(r['semantic_correct'] for r in rs),'accuracy':mean([r['semantic_correct'] for r in rs]),
      'core_macro':mean([mean([r['semantic_correct'] for r in rs if r.get('task')==t]) for t in CORE]) if all(any(r.get('task')==t for r in rs) for t in CORE) else None,
      'protocol_rate':mean([r.get('protocol_valid',False) for r in rs]),'extractable_rate':mean([r.get('interpretable',False) for r in rs]),
      'input_tokens':sum(r.get('input_tokens',0) for r in rs),'output_tokens':sum(r.get('output_tokens',0) for r in rs),
      'wall_seconds':sum(r.get('wall_seconds',0) for r in rs),'median_seconds':statistics.median(r.get('wall_seconds',0) for r in rs) if rs else None,
      'p95_seconds':sorted(r.get('wall_seconds',0) for r in rs)[math.ceil(.95*len(rs))-1] if rs else None,
      'max_sampled_ollama_group_rss_bytes':max((r['sampled_ollama_group_peak_rss_bytes'] for r in rs if r.get('sampled_ollama_group_peak_rss_bytes') is not None),default=None),
      'resource_monitored_cells':sum(r.get('resource_sample_count',0)>0 for r in rs),'truncated':sum(r.get('truncated',False) for r in rs)}
def paired(a,b):
    ids=sorted(set(a)&set(b));up=sum(not a[i] and b[i] for i in ids);down=sum(a[i] and not b[i] for i in ids);n=up+down
    p=min(1,2*sum(math.comb(n,k) for k in range(min(up,down)+1))/2**n) if n else 1
    return {'n':len(ids),'both_correct':sum(a[i] and b[i] for i in ids),'wrong_to_correct':up,'exact_mcnemar_exploratory_p':p,
       'correct_to_wrong':sum(a[i] and not b[i] for i in ids),'both_wrong':sum(not a[i] and not b[i] for i in ids),'difference':mean([int(b[i])-int(a[i]) for i in ids])}
def bootstrap(rs,a,b):
    # Template clustered paired Micro and core Macro; exploratory 22-template panel.
    aa={r['sample_id']:r for r in rs if r['setting']==a};bb={r['sample_id']:r for r in rs if r['setting']==b}
    common=sorted(set(aa)&set(bb));groups=defaultdict(list)
    for i in common:groups[aa[i]['template']].append(i)
    keys=sorted(groups);rng=random.Random(20261216);micro=[];macro=[]
    for _ in range(5000):
        ids=[i for _ in keys for i in groups[rng.choice(keys)]]
        if not ids:continue
        ds=[int(bb[i]['semantic_correct'])-int(aa[i]['semantic_correct']) for i in ids];micro.append(mean(ds))
        vals=[mean([int(bb[i]['semantic_correct'])-int(aa[i]['semantic_correct']) for i in ids if aa[i]['task']==t]) for t in CORE]
        if all(x is not None for x in vals):macro.append(mean(vals))
    def ci(x):x=sorted(x);return [x[int(.025*len(x))],x[min(len(x)-1,int(.975*len(x)))]] if x else None
    return {'a':a,'b':b,'n':len(common),'clusters':len(keys),'micro_difference_95ci':ci(micro),'core_macro_difference_95ci':ci(macro),'replicates':5000,'scope':'exploratory template clusters; no cross-game generalization claim'}

def rule_metrics(pred,s,gold):
    expected={r['id']:r for r in gold['oracle_ir']['rules']};out=[]
    if type(pred) is not dict or type(pred.get('rules')) is not list:return out
    byid={r.get('id'):r for r in pred['rules'] if isinstance(r,dict)}
    envs=[]
    for state in gold['probe_states']:
        sr=dict(s,game_state=state)
        try:
            executed=execute(gold['oracle_ir'],sr)
            env={k:Fraction(v) if type(v) is int else v for k,v in state.items()}
            for r in executed['trace']:
                try:value=Fraction(r['value'])
                except (ValueError,ZeroDivisionError):value=r['value']
                env['r_'+r['id']]=value
            envs.append(env)
        except Exception:continue
    for rid,exp in expected.items():
        row={'id':rid,'present':rid in byid,'subject_correct':False,'condition_behavior_pass':False,'expression_behavior_pass':False,
             'variable_reads_match':False,'dependency_reads_match':False,'condition_probes':0,'expression_probes':0}
        if rid in byid:
            p=byid[rid];row['subject_correct']=p.get('subject')==exp['subject']
            for field,metric in [('condition','condition_behavior_pass'),('expression','expression_behavior_pass')]:
                verdicts=[]
                for env in envs:
                    try:answer=expression(exp[field],env)
                    except Exception:continue
                    try:
                        value=expression(p[field],env)
                        verdicts.append((type(value) is bool and type(answer) is bool and value==answer) if field=='condition' else value==answer and type(value) is not bool)
                    except Exception:verdicts.append(False)
                row[metric]=bool(verdicts) and all(verdicts);row[field+'_probes']=len(verdicts)
            try:
                actual=reads(p['condition'])|reads(p['expression']);want=reads(exp['condition'])|reads(exp['expression'])
                row['variable_reads_match']={v for v in actual if not v.startswith('r_R')}=={v for v in want if not v.startswith('r_R')}
                row['dependency_reads_match']={v for v in actual if v.startswith('r_R')}=={v for v in want if v.startswith('r_R')}
            except Exception:pass
        row['all_selected_checks_pass']=all(row[k] for k in ('present','subject_correct','condition_behavior_pass','expression_behavior_pass','variable_reads_match','dependency_reads_match'))
        out.append(row)
    return out

def main():
    if not (OUT/'pipeline_complete.json').exists():raise SystemExit('Pipeline incomplete; no final report')
    samples={r['sample_id']:r for r in map(json.loads,(OUT/'screening_public.jsonl').read_text(encoding='utf-8').splitlines())}
    instances={r['sample_id']:r for r in map(json.loads,(OUT/'instances_public.jsonl').read_text(encoding='utf-8').splitlines())}
    gold=json.loads((OUT/'diagnostic_inputs/evaluation_gold.json').read_text(encoding='utf-8'))
    resource_samples=[json.loads(l) for l in (OUT/'resource_samples.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    screening=[];raws=[]
    for model in MODELS:
        for p in sorted((OUT/'raw/screening'/model).glob('*.json')):
            raw=json.loads(p.read_text(encoding='utf-8'));s=samples[raw['sample_id']]
            row={'model':model,'setting':model+'/'+raw['condition'],'method':raw['condition'],'sample_id':s['sample_id'],
                'task':s['task_type'],'game':s['game_type'],'template':s['rule_template_id'],'raw_path':p.relative_to(ROOT).as_posix()}
            row.update(correct(s,raw,gold[s['sample_id']]['answer']));row.update(resource(raw,resource_samples));screening.append(row);raws.append(raw)
    assert len(screening)==432
    settings=sorted({r['setting'] for r in screening})
    screen_summary={k:summary([r for r in screening if r['setting']==k]) for k in settings}
    strata=[]
    for setting in settings:
        for field in ('task','game','template'):
            for value in sorted({r[field] for r in screening}):
                rs=[r for r in screening if r['setting']==setting and r[field]==value]
                strata.append({'setting':setting,'stratum_type':field,'stratum':value,**summary(rs)})
    pairs=[]
    for model in MODELS:
        pairs.append(bootstrap(screening,model+'/direct',model+'/step_by_step'))
    for mode in ('direct','step_by_step'):
        for a,b in zip(MODELS,MODELS[1:]):pairs.append(bootstrap(screening,a+'/'+mode,b+'/'+mode))
    executions=json.loads((OUT/'predicted_execution.json').read_text(encoding='utf-8'));exmap={(r['model'],r['sample_id'],r['condition']):r for r in executions}
    targets=json.loads((OUT/'local_targets.json').read_text(encoding='utf-8'));dec=[];translation=[];rules_all=[]
    for model in MODELS[1:]:
        for s in instances.values():
            sid=s['sample_id'];gid=s['group_id'];d=gold[sid]
            for condition,stage in [('E1','decoupling'),('E4','oracle')]:
                p=OUT/'raw'/stage/model/(condition+'__'+gid+'.json');raw=json.loads(p.read_text(encoding='utf-8'));raws.append(raw)
                dec.append({'model':model,'sample_id':sid,'game':s['game_type'],'condition':condition,**correct(s,raw,d['answer']),**resource(raw,resource_samples)})
            p=OUT/'raw/decoupling'/model/('E2__'+gid+'.json');raw=json.loads(p.read_text(encoding='utf-8'));raws.append(raw)
            try:pred=loads(text(raw));parse_rules(pred,[r for r in s['natural_language_rules'] if r['rule_id']==targets[sid]],s['participants']);struct=True
            except Exception:pred={};struct=False
            rm=[r for r in rule_metrics(pred,s,d) if r['id']==targets[sid]]
            dec.append({'model':model,'sample_id':sid,'game':s['game_type'],'condition':'E2','structure_success':struct,
               'semantic_correct':struct and bool(rm) and rm[0]['all_selected_checks_pass'],**resource(raw,resource_samples)})
            for mode in ('global','local'):
                paths=sorted((OUT/'raw/decoupling'/model).glob(mode+'__'+gid+('*.json' if mode=='local' else '.json')))
                docs=[];rr=[];struct=True
                for p in paths:
                    raw=json.loads(p.read_text(encoding='utf-8'));raws.append(raw);rr.append(resource(raw,resource_samples))
                    try:doc=loads(text(raw));docs.extend(doc['rules'])
                    except Exception:struct=False
                pred={'rules':docs};ex=exmap[model,sid,mode]
                try:parse_rules(pred,s['natural_language_rules'],s['participants'])
                except Exception:struct=False
                metrics=rule_metrics(pred,s,d)
                for r in metrics:rules_all.append({'model':model,'sample_id':sid,'condition':mode,**r})
                merged={'model':model,'sample_id':sid,'game':s['game_type'],'condition':mode,'structure_success':struct,
                    'rule_coverage':mean([r['present'] for r in metrics]),'execution_success':ex['status']=='ok',
                    'semantic_correct':ex['status']=='ok' and canonical(s,ex['answer'])==canonical(s,d['answer']),
                    'calls':len(paths),'new_calls':sum(r['new_model_call'] for r in rr),'input_tokens':sum(r['input_tokens'] for r in rr),'output_tokens':sum(r['output_tokens'] for r in rr),
                    'wall_seconds':sum(r['wall_seconds'] for r in rr)+ex['executor_seconds'],'executor_seconds':ex['executor_seconds'],
                    'truncated':sum(r['truncated'] for r in rr),'error':ex.get('error')}
                for field in ('subject_correct','condition_behavior_pass','expression_behavior_pass','variable_reads_match','dependency_reads_match','all_selected_checks_pass'):
                    merged[field]=mean([r[field] for r in metrics])
                translation.append(merged)
                dec.append(dict(merged,condition='E5_'+mode))
    # Actual transmissions deduplicated by exact payload/digest, not logical reuse.
    unique={r['cache_key']:r for r in raws}
    totals={'logical_raw_records':len(raws),'unique_model_calls':len(unique),'paid_api_calls':0,'balance_calls':0,
        'input_tokens':sum(r['response'].get('prompt_eval_count',0) for r in unique.values()),'output_tokens':sum(r['response'].get('eval_count',0) for r in unique.values()),
        'inference_wall_seconds':sum(r['wall_seconds'] for r in unique.values()),'pipeline_elapsed_seconds':json.loads((OUT/'pipeline_complete.json').read_text(encoding='utf-8'))['elapsed_seconds'],
        'all_native_thinking_enabled':all(r['payload']['think'] is True for r in unique.values()),
        'all_native_thinking_observed':all(bool(r['response'].get('message',{}).get('thinking')) for r in unique.values()),
        'unique_generations_with_thinking_trace':sum(bool(r['response'].get('message',{}).get('thinking')) for r in unique.values()),
        'scope':'development convenience panel; no final generalization or strong-model parity conclusion'}
    decsum={};transsum={};effects={}
    for model in MODELS[1:]:
        decsum[model]={}
        for cond in ('E1','E2','E4','E5_global','E5_local'):
            rs=[r for r in dec if r['model']==model and r['condition']==cond]
            decsum[model][cond]={'n':len(rs),'correct':sum(r['semantic_correct'] for r in rs),'accuracy':mean([r['semantic_correct'] for r in rs]),
                'calls':sum(r.get('calls',1) for r in rs),'new_calls':sum(r.get('new_calls',int(r.get('new_model_call',True))) for r in rs),'input_tokens':sum(r['input_tokens'] for r in rs),'output_tokens':sum(r['output_tokens'] for r in rs),'wall_seconds':sum(r['wall_seconds'] for r in rs)}
        transsum[model]={}
        for mode in ('global','local'):
            rs=[r for r in translation if r['model']==model and r['condition']==mode]
            transsum[model][mode]={k:mean([r[k] for r in rs]) for k in ('structure_success','rule_coverage','execution_success','semantic_correct','subject_correct','condition_behavior_pass','expression_behavior_pass','variable_reads_match','dependency_reads_match','all_selected_checks_pass')}
            transsum[model][mode].update(calls=sum(r['calls'] for r in rs),new_calls=sum(r['new_calls'] for r in rs),input_tokens=sum(r['input_tokens'] for r in rs),output_tokens=sum(r['output_tokens'] for r in rs),wall_seconds=sum(r['wall_seconds'] for r in rs),truncated=sum(r['truncated'] for r in rs))
        maps={c:{r['sample_id']:r['semantic_correct'] for r in dec if r['model']==model and r['condition']==c} for c in decsum[model]}
        effects[model]={'E1_to_global_executor':paired(maps['E1'],maps['E5_global']),'E1_to_local_executor':paired(maps['E1'],maps['E5_local']),
            'global_to_local':paired(maps['E5_global'],maps['E5_local']),
            'E2_correct_E1_wrong':sum(maps['E2'][sid] and not maps['E1'][sid] for sid in maps['E1']),
            'oracle_model_execution_errors':24-decsum[model]['E4']['correct'],
            'executable_but_incorrect_global':sum(r['execution_success'] and not r['semantic_correct'] for r in translation if r['model']==model and r['condition']=='global'),
            'executable_but_incorrect_local':sum(r['execution_success'] and not r['semantic_correct'] for r in translation if r['model']==model and r['condition']=='local')}
        effects[model]['multi_group_subset_global_to_local']=paired(
            {sid:v for sid,v in maps['E5_global'].items() if len(instances[sid]['natural_language_rules'])>4},
            {sid:v for sid,v in maps['E5_local'].items() if len(instances[sid]['natural_language_rules'])>4})
    dump('screening_scores.json',screening);table_csv('screening_scores.csv',screening);dump('screening_summary.json',screen_summary);table_csv('screening_strata.csv',strata)
    dump('paired_bootstrap.json',pairs);dump('decoupling_scores.json',dec);table_csv('decoupling_scores.csv',dec);dump('decoupling_summary.json',decsum)
    dump('translation_scores.json',translation);table_csv('translation_scores.csv',translation);dump('translation_summary.json',transsum);table_csv('rule_conversion_scores.csv',rules_all)
    dump('rule_conversion_scores.json',rules_all);dump('paired_effects.json',effects);dump('experiment_totals.json',totals)
    print(json.dumps({'screening':screen_summary,'decoupling':decsum,'effects':effects,'totals':totals},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
