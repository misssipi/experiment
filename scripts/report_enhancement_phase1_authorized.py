"""Offline reports after 760 complete, or all 824 with independently reviewed controls.

Uses the sealed scorer and paired-bootstrap functions. Never launches inference.
Semantic causes stay explicitly unreviewed unless supported by a separate record.
"""
from collections import Counter,defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
import analyze_enhancement_phase1 as frozen
from src.answer_protocol import score_one,loads
OUT=frozen.OUT;METHODS=frozen.METHODS;CORE=frozen.CORE;TASKS=frozen.TASKS
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x.strip()]
def write(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
def md(n,s):(OUT/n).write_text(s+'\n',encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(h,rs):return frozen.table(h,rs)
def performance(rows):
    result={}
    for method in METHODS:
      rs=[r for r in rows if r['method']==method]
      if not rs:continue
      tasks={t:frozen.summary([r for r in rs if r['task']==t]) for t in TASKS}
      result[method]={'overall':frozen.summary(rs),'tasks':tasks,'games':{g:frozen.summary([r for r in rs if r['game']==g]) for g in sorted({r['game'] for r in rs})},
        'core_macro':statistics.mean(tasks[t]['accuracy'] for t in CORE) if all(tasks[t]['n'] for t in CORE) else None}
    return result
def comparisons(rows,lookup,panel):
    result=[]
    for baseline in METHODS[:3]:
      for scope in ('T3','core','overall'):
        rs=[r for r in rows if scope=='overall' or scope=='core' and r['task'] in CORE or scope=='T3' and r['task']=='combined']
        maps={m:{r['sample_id']:r['semantic_correct'] for r in rs if r['method']==m} for m in (baseline,'M2')}
        v=frozen.paired(maps[baseline],maps['M2']);v.update(panel=panel,scope=scope,baseline=baseline,method='M2',
          bootstrap=[frozen.cluster_interval(maps[baseline],maps['M2'],lookup,c,'core_macro' if scope=='core' else 'accuracy') for c in ('group_id','rule_template_id')]);result.append(v)
    return result
def main():
    assert not (OUT/'worker.lock').exists(),'Never score while inference is active'
    assert (OUT/'main_supplemental_completion.json').exists(),'760 responses incomplete; no partial method evaluation'
    seal=read(OUT/'preparation_seal.json');assert all(sha(ROOT/p)==h for p,h in seal['sha256'].items()),'Frozen source/input drift'
    alljobs=read(OUT/'jobs.json');with_controls=(OUT/'formal_completion.json').exists()
    jobs=alljobs if with_controls else [j for j in alljobs if j['stage']!='accounting']
    assert len(jobs)==(824 if with_controls else 760)
    lookup={s['sample_id']:s for name in ('main','supplemental','accounting') for s in jl(OUT/'public'/(name+'.jsonl'))}
    gold={g['sample_id']:g for g in jl(OUT/'offline_reference/gold.jsonl')};rows=[];rawmap={}
    for j in jobs:
      p=OUT/'raw/formal'/(j['job_id']+'.json');r=read(p);assert r['status']=='received' and r['payload_sha256']==j['payload_sha256'];rawmap[j['job_id']]=r
      s=lookup[j['sample_id']];resp=r['response'];msg=resp.get('message',{});score=score_one(s,msg.get('content',''),gold[s['sample_id']]['answer'])
      if 'online_protocol' in r:assert score['protocol_valid']==r['online_protocol']['protocol_valid'],'Online/offline scorer inconsistency'
      rows.append({'sample_id':s['sample_id'],'group_id':s['group_id'],'template_id':s['rule_template_id'],'task':s['task_type'],'game':s['game_type'],'cohort':s['cohort'],'wording_id':s['wording_id'],
        'method':j['method'],**score,'input_tokens':resp.get('prompt_eval_count',0),'output_tokens':resp.get('eval_count',0),'thinking_tokens':None,
        'thinking_characters':len(msg.get('thinking','')),'content_characters':len(msg.get('content','')),'truncated':resp.get('done_reason')=='length','wall_seconds':r['wall_seconds'],'raw_path':p.relative_to(ROOT).as_posix(),'raw_sha256':sha(p)})
    with (OUT/'enhancement_phase1_scored_rows.csv').open('w',encoding='utf-8-sig',newline='') as f:
      writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    write('formal_scored_rows.json',rows)
    balanced=[r for r in rows if r['cohort']=='main'];expanded=[r for r in rows if r['cohort'] in ('main','supplemental')]
    assert len(balanced)==576 and len(expanded)==760
    balanced_perf=performance(balanced);expanded_perf=performance(expanded)
    paired=comparisons(balanced,lookup,'balanced_144')+comparisons(expanded,lookup,'expanded_190')
    write('enhancement_phase1_performance.json',{'balanced_144':balanced_perf,'expanded_190':expanded_perf,'supplemental_46':performance([r for r in rows if r['cohort']=='supplemental']),'accounting_status':'complete' if with_controls else 'pending_independent_human_review'})
    write('enhancement_phase1_paired_comparison.json',paired)
    index={(r['sample_id'],r['method']):r for r in rows};transitions=[]
    for s in [s for s in lookup.values() if s['cohort']=='main']:
      for baseline in METHODS[:3]:
        a,b=index[s['sample_id'],baseline],index[s['sample_id'],'M2'];evidence=[]
        for role,row in [('baseline',a),('M2',b)]:
          r=rawmap[s['sample_id']+'__'+row['method']];msg=r['response']['message'];think=msg.get('thinking','')
          primary='E3' if not row['semantic_correct'] and row['truncated'] else 'E1' if not row['semantic_correct'] and not row['protocol_valid'] else None
          evidence.append({'role':role,'method':row['method'],'semantic_correct':row['semantic_correct'],'observable_primary_error':primary,
            'semantic_attribution_status':'not_reviewed; do not count absent labels as absence of semantic error','final_content':msg.get('content',''),
            'thinking_tail':think[-1400:],'thinking_tail_start_character':max(0,len(think)-1400),'thinking_full_raw':row['raw_path']+'#/response/message/thinking','raw_path':row['raw_path']})
        transitions.append({'question_id':s['sample_id'],'state_group_id':s['group_id'],'template_id':s['rule_template_id'],'task_type':s['task_type'],'baseline':baseline,
          'baseline_correct':a['semantic_correct'],'M2_correct':b['semantic_correct'],'gold_answer':gold[s['sample_id']]['answer'],
          'outcome':'both_correct' if a['semantic_correct'] and b['semantic_correct'] else 'repaired' if b['semantic_correct'] else 'regressed' if a['semantic_correct'] else 'both_wrong',
          'evidence':evidence,'causal_mechanism_claim':False})
    (OUT/'enhancement_phase1_error_transitions.jsonl').write_text(''.join(json.dumps(t,ensure_ascii=False)+'\n' for t in transitions),encoding='utf8')
    suite=[]
    groupids=read(OUT/'enhancement_phase1_dataset_manifest.json')['strict_complete_groups']
    for gid in groupids:
      samples=[s for s in lookup.values() if s['group_id']==gid];combined=next(s for s in samples if s['task_type']=='combined')
      for method in METHODS:
        bytask={t:[s for s in samples if s['task_type']==t] for t in TASKS};correct={t:all(index[s['sample_id'],method]['semantic_correct'] for s in bytask[t]) for t in TASKS if bytask[t]}
        suite.append({'group_id':gid,'method':method,'combined_id':combined['sample_id'],'combined_correct':correct['combined'],
          'T1_target_correct':correct.get('identification'),'all_T2_correct':correct.get('single'),'all_condition_checks_correct':correct.get('condition'),'all_numeric_field_checks_correct':correct.get('binding'),
          'all_observed_basics_correct':all(correct.get(t,False) for t in ('identification','single','condition','binding','subject')),
          'counts':{t:len(ss) for t,ss in bytask.items()},'sample_ids':{t:[s['sample_id'] for s in ss] for t,ss in bytask.items()},
          'limitation':'T1 and subject ask one selected target; numeric fields exclude Boolean/categorical direct binding. No claim all latent reasoning or all-subject identification is correct.'})
    write('enhancement_phase1_complete_suite_analysis.json',suite)
    accounting={'status':'pending_independent_human_review','planned_calls':64,'executed':0,'independent_validation_claim':False}
    if with_controls:
      status=read(OUT/'accounting_human_review_status.json');assert status['reviewer_kind']=='human' and status['independent_of_generation'] is True
      controls=[r for r in rows if r['cohort']=='accounting'];assert len(controls)==64
      accounting={'status':'complete','executed':64,'review_record':status,'settings':{method+'/'+word:frozen.summary([r for r in controls if r['method']==method and r['wording_id']==word]) for method in ('B1','M2') for word in ('original','clarified')},'pairs':[]}
      for method in ('B1','M2'):
        maps={word:{r['sample_id'].removesuffix('-'+word):r['semantic_correct'] for r in controls if r['method']==method and r['wording_id']==word} for word in ('original','clarified')}
        normalized_lookup={r['sample_id'].removesuffix('-original'):lookup[r['sample_id']] for r in controls if r['method']==method and r['wording_id']=='original'}
        accounting['pairs'].append({'method':method,**frozen.paired(maps['original'],maps['clarified']),
          'bootstrap':[frozen.cluster_interval(maps['original'],maps['clarified'],normalized_lookup,c,'accuracy') for c in ('group_id','rule_template_id')]})
      accounting['wording_gain_difference_M2_minus_B1']=accounting['pairs'][1]['net_change']-accounting['pairs'][0]['net_change']
      accounting['limitation']='16 questions / 8 state groups; descriptive interaction, not a causal internal-mechanism result'
    write('enhancement_phase1_accounting_results.json',accounting)
    m2,b1,b2=[balanced_perf[m] for m in ('M2','B1','B2')];gain=m2['core_macro']-b1['core_macro'];t3gain=m2['tasks']['combined']['accuracy']-b1['tasks']['combined']['accuracy']
    quantitative_pass=gain>=.05 and m2['core_macro']>b2['core_macro'] and t3gain>=0
    decision={'quantitative_engineering_gate_met':quantitative_pass,'core_gain_M2_minus_B1':gain,'core_gain_M2_minus_B2':m2['core_macro']-b2['core_macro'],'T3_gain_M2_minus_B1':t3gain,
      'predeclared_gain_band':'at_least_5pp' if gain>=.05 else '2_to_5pp' if gain>=.02 else 'below_2pp','semantic_attribution_pending':True,'accounting_complete':with_controls,
      'automatically_start_next_phase':False,'independent_test_claim':False,'decision_status':'quantitative evidence available; semantic review and next research decision still required'}
    write('enhancement_phase2_decision.json',decision)
    perf_table=table(['Method','T3 correct/n','Core Macro','Overall correct/n','protocol errors','truncated'],[[m,f"{p['tasks']['combined']['correct']}/{p['tasks']['combined']['n']}",f"{p['core_macro']:.2%}",f"{p['overall']['correct']}/{p['overall']['n']}",p['overall']['n']-p['overall']['protocol_valid'],p['overall']['truncated']] for m,p in balanced_perf.items()])
    pairtable=table(['Baseline','Scope','n','Both correct','Repaired','Regressed','Both wrong','Net change'],[[p['baseline'],p['scope'],p['n'],p['both_correct'],p['wrong_to_correct'],p['correct_to_wrong'],p['both_wrong'],f"{p['net_change']:+.2%}"] for p in paired if p['panel']=='balanced_144'])
    common='本轮为探索性开发阶段证据，复用17个开发模板、8个既有开发状态组及16个新状态组；144题中43题的完整公开题面与既有开发题完全一致，190题中也是43题；与旧72题的题面和状态签名重合均为0。历史2419条Gold曝光不清零；不是最终独立测试。详细映射见execution_data_reuse_audit.json。主要T3仅24题且组内任务相关；状态组配对Bootstrap及模板敏感性区间在JSON中。Thinking为可观察生成文本，不等同内部机制。'
    md('enhancement_phase1_experiment_report.md','# 正式采集后的探索性统计\n\n'+common+'\n\n采集状态：'+('824/824完成。' if with_controls else '760/760主/补充完成；64次控制等待独立人工复核，未声称全部824完成。')+'\n\n144题平衡主面板：\n\n'+perf_table+'\n\n'+pairtable+'\n\n190题扩展结果单列于performance JSON的expanded_190，不替代144题主要口径。完整配套两组结果见complete_suite_analysis，目标T1及主体检查覆盖范围有限，不声称所有基础能力已证明充分。记账控制见accounting_results，未完成人工复核不能给出真实控制效果。\n\n规则语义、主体/字段绑定错误是否减少、是否发生语义错误类型迁移、A6是否主导：当前自动输出只确定终答配对及协议/截断变化，语义归因待证据评阅，不能从终答差异强行推断。所有转移有两侧Thinking片段、原文路径与参考答案，未赋值标签不等于该错误不存在。\n\n原工程判据量化项：\n\n```json\n'+json.dumps(decision,ensure_ascii=False,indent=2)+'\n```\n\n不得自动进入消融或动态Few-shot。当前仅提供下一步决策所需的量化证据，语义评阅仍是未完成项。')
    md('enhancement_phase1_accounting_control_report.md','# 记账控制结果\n\n```json\n'+json.dumps(accounting,ensure_ascii=False,indent=2)+'\n```\n\n尚无独立人工复核时不运行，不把自动一致性检查描述成独立验证。')
    cost={m:frozen.summary([r for r in rows if r['method']==m]) for m in METHODS};write('enhancement_phase1_actual_cost.json',cost)
    md('enhancement_phase1_cost_analysis.md','# 实测推理成本\n\n'+table(['Method','Calls','Input tokens','Total output tokens','Wall hours','Median seconds','P95 seconds','Truncated'],[[m,v['n'],v['input_tokens']['sum'],v['output_tokens']['sum'],round(v['wall_seconds']['sum']/3600,3),v['wall_seconds']['median'],v['wall_seconds']['p95'],v['truncated']] for m,v in cost.items()])+'\n\nThinking单独Token数NA；联合输出Token不得冒充Thinking Token。B2/M2输入额外158 Token相同不保证实际输出或CPU成本相同。上表含补充/已执行控制，方法调用数可不同；比较成本时另参考144题同题主面板指标。无付费API、无余额GET、无训练。')
    cases=[]
    for baseline in METHODS[:3]:
      for outcome in ('repaired','regressed','both_wrong','both_correct'):
        selected=sorted([t for t in transitions if t['baseline']==baseline and t['outcome']==outcome],key=lambda x:(x['task_type']!='combined',x['question_id']))[:2]
        for t in selected:
          cases.append('## '+baseline+' / '+outcome+' / '+t['question_id']+'\n\n公开状态：`'+json.dumps(lookup[t['question_id']]['game_state'],ensure_ascii=False)+'`\n\n公开规则：`'+json.dumps(lookup[t['question_id']]['natural_language_rules'],ensure_ascii=False)+'`\n\n参考：`'+json.dumps(gold[t['question_id']],ensure_ascii=False)+'`\n\n两侧证据：\n\n```json\n'+json.dumps(t['evidence'],ensure_ascii=False,indent=2)+'\n```\n\n选择原则：每类优先综合题，按ID取前两例；不据效果大小挑选。语义原因仍待评阅。')
    md('enhancement_phase1_representative_cases.md','# 终答转移与原始证据\n\n'+common+'\n\n'+'\n\n'.join(cases))
    md('enhancement_phase2_decision.md','# 后续研究判断\n\n原冻结工程判据量化结果：\n\n```json\n'+json.dumps(decision,ensure_ascii=False,indent=2)+'\n```\n\n未根据结果调整主要面板、阈值或提示；未实施后续模块。A6占比、规则/绑定错误变化及控制解释仍需逐题证据评阅，当前不能假装已完成这些归因。')
    # Four actual-data figure families; no semantic cause is invented for a plot.
    os.environ['MPLCONFIGDIR']=str(OUT/'mpl_cache');sys.path.insert(0,str(ROOT/'.research-libs'))
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    dest=OUT/'figures';dest.mkdir(exist_ok=True)
    def save(fig,name):
      for ext in ('png','pdf','svg'):fig.savefig(dest/(name+'.'+ext),dpi=300,bbox_inches='tight')
      plt.close(fig)
    fig,ax=plt.subplots();ax.bar(METHODS,[100*balanced_perf[m]['tasks']['combined']['accuracy'] for m in METHODS]);ax.set_ylim(0,100);ax.set_ylabel('T3 accuracy (%)');ax.set_title('Balanced 144 panel; T3 n=24');save(fig,'formal_T3_performance')
    fig,ax=plt.subplots(figsize=(10,4))
    for k,m in enumerate(METHODS):ax.bar([i+(k-1.5)*.19 for i in range(6)],[100*balanced_perf[m]['tasks'][t]['accuracy'] for t in TASKS],.19,label=m)
    ax.set_xticks(range(6),TASKS,rotation=15);ax.set_ylabel('Accuracy (%)');ax.legend();save(fig,'formal_task_performance')
    fig,ax=plt.subplots()
    for k,b in enumerate(METHODS[:3]):
      p=next(x for x in paired if x['panel']=='balanced_144' and x['scope']=='T3' and x['baseline']==b);ax.bar(k-.16,p['wrong_to_correct'],.3,color='#3b8',label='Repaired' if k==0 else None);ax.bar(k+.16,p['correct_to_wrong'],.3,color='#d65',label='Regressed' if k==0 else None)
    ax.set_xticks(range(3),METHODS[:3]);ax.set_ylabel('Paired T3 outcomes');ax.set_title('Outcome transitions; semantic causes pending review');ax.legend();save(fig,'formal_error_outcome_transitions')
    fig,ax=plt.subplots();ax.bar(METHODS,[balanced_perf[m]['overall']['wall_seconds']['mean'] for m in METHODS]);ax.set_ylabel('Mean seconds / question');ax.set_title('Balanced 144 panel CPU cost');save(fig,'formal_inference_cost')
    write('formal_analysis_manifest.json',{'status':'quantitative_reports_complete_semantic_review_pending','received':len(rows),'accounting_complete':with_controls,'frozen_seal_sha256':sha(OUT/'preparation_seal.json'),
      'script_sha256':sha(Path(__file__)),'source_raw_sha256':{r['raw_path']:r['raw_sha256'] for r in rows},'semantic_attribution_not_finished':True,'auto_next_phase':False})
    run=read(OUT/'enhancement_phase1_run_manifest.json');run.update(status='824_collected_quantitative_reports_ready_semantic_review_pending' if with_controls else '760_collected_accounting_human_review_pending',formal_model_calls=len(rows),accounting_executed=64 if with_controls else 0,semantic_attribution_status='pending_evidence_review',auto_next_phase=False);write('enhancement_phase1_run_manifest.json',run)
    log='# enhancement_phase1_v1 quantitative checkpoint\n\n'+('824/824 collected.' if with_controls else '760/760 main and supplemental collected;64 controls pending independent human review.')+'\n\nT3 remains primary on balanced 144; extended 190 and suite separate. Semantic evidence review not completed. No next phase launched.\n'
    for name in ('EXPERIMENT_LOG.md','DECISIONS.md'):
      with (ROOT/'docs'/name).open('a',encoding='utf8') as f:f.write('\n\n'+log)
    state=ROOT/'docs/PROJECT_STATE.md';state.write_text(log+'\n'+state.read_text(encoding='utf8'),encoding='utf8')
    print(json.dumps({'received':len(rows),'quantitative_gate_met':quantitative_pass,'accounting_complete':with_controls,'semantic_review_pending':True}))
if __name__=='__main__':main()
