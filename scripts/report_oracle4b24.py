"""Approved offline 4B report. No inference, networking or queue restoration."""
import csv
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.analyze_oracle4b24 import OUT, ORIGINAL, PLAN, RUN, require_complete, read, jl, sha, stamp, save, lines
from scripts.oracle4b_semantic_notes import NOTES

OLD=ORIGINAL/'execution24/analysis'
AXIS_MAP={
    'rule_understanding':'rule_scope_or_interpretation','rule_scope_execution':'rule_scope_or_interpretation',
    'condition_judgment':'condition_judgment','variable_binding':'variable_and_subject_binding',
    'base_rule_execution':'base_execution_and_intermediate_state_maintenance',
    'base_rule_composition':'base_execution_and_intermediate_state_maintenance',
    'combination_ledger':'multi_rule_combination_and_ledger','numeric_execution':'numeric_execution',
    'final_value_emission':'final_answer_numeric_fidelity'}
AXES=read(PLAN/'cross_model_analysis_plan_frozen.json')['errors']
LABELS=read(PLAN/'evaluation_plan_frozen.json')['errors']


def write(name,s):
    (OUT/name).write_text(s.rstrip()+'\n',encoding='utf8')


def label_counts(rows,fatal=False):
    return {m:{k:sum(k in r['labels'] and (not fatal or r['label_severity'][k]=='FATAL_OR_CONTRIBUTING_OBSERVATION')
        for r in rows if r['method']==m) for k in LABELS} for m in ('B0','O1')}


def resource_summary():
    samples=jl(RUN/'resource_samples.jsonl')
    keys=('owned_sum_rss_bytes','owned_sum_private_bytes','system_used_ram_bytes','system_available_ram_bytes')
    def aggregate(xs):
        out={'samples':len(xs),'samples_with_unobserved_pids':sum(bool(x['unobserved_pids']) for x in xs)}
        for key in keys:
            obs=[x for x in xs if x[key] is not None]
            mx=max(obs,key=lambda x:x[key]) if obs else None
            out[key]={'observed':len(obs),'missing':len(xs)-len(obs),'sampled_max':mx[key] if mx else None,
                'sampled_min':min(x[key] for x in obs) if obs else None,
                'peak_at':mx['at'] if mx else None,'peak_job_id':mx['job_id'] if mx else None}
        return out
    result={'overall':aggregate(samples),'by_job':{k:aggregate([x for x in samples if x['job_id']==k])
        for k in sorted(set(x['job_id'] for x in samples if x['job_id']))},
        'first_at':samples[0]['at'],'last_at':samples[-1]['at'],'interval_seconds_requested':5,
        'comparable_17b_memory':'NA_NOT_RECORDED',
        'limitations':['Sampled service process tree sum, not a guaranteed true peak',
            'RSS sum may count shared pages more than once; private bytes is a different Windows metric',
            'System used memory includes unrelated applications; not isolated incremental model RAM',
            'Missing process observations are NA, never zero; 1.7B comparable monitoring unavailable']}
    save('resource_summary.json',result)
    return result


def main():
    require_complete()
    assert not (OUT/'analysis_seal.json').exists(),'Final report sealed; append a separately named addendum'
    prior_seal=read(OLD/'analysis_seal.json')
    assert sha(OLD/'analysis_seal.json')==read(PLAN/'cross_model_analysis_plan_frozen.json')['immutable_17b_baseline']['prior_analysis_sha256']
    assert all(sha(OLD/p)==h for p,h in prior_seal['files'].items())
    assert all(sha(ROOT/p)==h for p,h in prior_seal['source'].items())
    preserved=read(OUT/'preservation_before_analysis.json')
    assert all(sha(ROOT/p)==h for p,h in preserved.items()),'Collection changed during analysis'
    packets=jl(OUT/'full24_symmetric_evidence.jsonl')
    byid={r['job_id']:r for r in packets}
    assert set(byid)==set(NOTES) and len(NOTES)==24
    reviews=[]
    for k,note in sorted(NOTES.items()):
        p=byid[k]
        evidence=[]
        for section,quote,interpretation in note['evidence']:
            start=p[section].find(quote)
            assert start>=0,(k,section,quote)
            evidence.append(dict(section=section,start=start,end=start+len(quote),quote=quote,interpretation=interpretation))
        if k.endswith('auction-g02-combined-O1'):
            quote='但587 / 3 是分数，约293.333...'
            start=p['thinking'].find(quote)
            assert start>=0
            evidence.append(dict(section='thinking',start=start,end=start+len(quote),quote=quote,
                interpretation='错误十进制旁注；实际采用的符号主式与A/B终值未受影响，非致命数值观察。'))
        reviews.append(dict(job_id=k,sample_id=p['sample_id'],game_type=p['game_type'],method=p['method'],correct=p['correct'],
            **{a:b for a,b in note.items() if a!='evidence'},response_evidence=evidence,
            raw_path=p['raw_path'],raw_sha256=p['raw_sha256'],public_target=p['public_target'],
            oracle_states=p['oracle_states'],reference_claims=p['target_reference_claims'],
            actual_answer=p['actual_answer'],expected_answer=p['expected_answer'],
            causal_attribution='Unknown: bypass + trusted framing + extra input + single-response variation are not separated'))
    lines('semantic_reviews24.jsonl',reviews)
    old_reviews=jl(OLD/'semantic_reviews24.jsonl')
    old_scores=jl(OLD/'scored_rows24.jsonl')
    oldlookup={(r['sample_id'],r['method']):r for r in old_reviews}
    oldscorelookup={(r['sample_id'],r['method']):r for r in old_scores}
    scorelookup={(r['sample_id'],r['method']):r for r in packets}
    reviewlookup={(r['sample_id'],r['method']):r for r in reviews}
    bindings=jl(PLAN/'baseline17b_binding24.jsonl')
    for b in bindings:
        assert sha(ROOT/b['source_raw_path'])==b['source_raw_sha256']
        assert sha(ROOT/b['outcome_source'])==b['outcome_source_sha256']
        assert sha(ROOT/b['semantic_review_source'])==b['semantic_review_source_sha256']
        oldpayload=read(ROOT/b['source_raw_path'])['payload']
        newpayload=read(ROOT/scorelookup[(b['sample_id'],b['method'])]['raw_path'])['payload']
        assert {k:v for k,v in oldpayload.items() if k!='model'}=={k:v for k,v in newpayload.items() if k!='model'}
    aligned=[]
    for r in old_reviews:
        assert all(k in AXIS_MAP for k in r['failure_loci'])
        aligned.append(dict(model='1.7B',sample_id=r['sample_id'],method=r['method'],correct=r['correct'],
            labels=r['labels'],label_severity=r['label_severity'],error_axes=sorted({AXIS_MAP[k] for k in r['failure_loci']}),
            axis_coding_scope='ALL_VISIBLE_LOCI_IN_SAVED_REVIEW; NOT_ALL_FATAL; NO_NEW_PER_AXIS_RECODING',
            source_review=(OLD/'semantic_reviews24.jsonl').relative_to(ROOT).as_posix(),source_job_id=r['job_id'],
            source_review_sha256=sha(OLD/'semantic_reviews24.jsonl'),new_review_this_round=False))
    for r in reviews:
        aligned.append(dict(model='4B',sample_id=r['sample_id'],method=r['method'],correct=r['correct'],labels=r['labels'],
            label_severity=r['label_severity'],error_axes=r['error_axes'],axis_coding_scope='ALL_CODED_VISIBLE_OBSERVATIONS; SEE_LABEL_SEVERITY',
            source_review=(OUT/'semantic_reviews24.jsonl').relative_to(ROOT).as_posix(),source_job_id=r['job_id'],
            source_review_sha256=sha(OUT/'semantic_reviews24.jsonl'),new_review_this_round=True))
    lines('aligned_source_reviews48.jsonl',aligned)
    save('error_axis_mapping.json',dict(source_map=AXIS_MAP,axis_counts_scope='overlapping response counts, all coded visible loci including nonfatal; not unique cognitive causes',
        primary_fatal_labels_separate=True,review_type='LLM assisted, not independent human',no_new_17b_score_or_note_edits=True))
    save('coding_scope.json',dict(final_review_status='ALL24_FULL_TEXT_REVIEW_COMPLETE',
        supersedes_pre_scoring_pending_status_without_changing_pre_scoring_files=True,
        oracle_ignored='Conservative whole-snapshot non-use; later omission is recorded separately',
        oracle_misread='Literal supplied numeric value/subject mismatch; semantic scope and other-person binding are separate',
        oracle_double_counted='Actual included-item recount; final committed and corrected provisional recount separated',
        corrected_speculation_not_automatically_coded_as_executed_error=True,overlapping_labels=True,
        independent_human_review=False,causal_attribution='Unknown'))
    counts={model:{m:{a:sum(a in r['error_axes'] for r in aligned if r['model']==model and r['method']==m)
        for a in AXES} for m in ('B0','O1')} for model in ('1.7B','4B')}
    save('error_axis_counts.json',counts)
    labels={model:{'all_observed':label_counts(xs),'fatal_or_contributing':label_counts(xs,True)}
        for model,xs in (('1.7B',old_reviews),('4B',reviews))}
    save('primary_error_label_counts.json',labels)
    pairs=[]
    for pair in jl(OUT/'paired_results12.jsonl'):
        sid=pair['sample_id']
        row=dict(pair)
        for model,ss,rr in (('17b',oldscorelookup,oldlookup),('4b',scorelookup,reviewlookup)):
            row[model]={m:dict(job_id=ss[(sid,m)]['job_id'],correct=ss[(sid,m)]['correct'],answer=ss[(sid,m)]['actual_answer'],
                labels=rr[(sid,m)]['labels'],assessment=rr[(sid,m)]['assessment']) for m in ('B0','O1')}
        row['baseline_model_gain']=int(row['4b']['B0']['correct'])-int(row['17b']['B0']['correct'])
        row['oracle_gain_4b']=int(row['4b']['O1']['correct'])-int(row['4b']['B0']['correct'])
        row['oracle_gain_17b']=int(row['17b']['O1']['correct'])-int(row['17b']['B0']['correct'])
        row['gain_difference']=row['oracle_gain_4b']-row['oracle_gain_17b']
        row['causal_attribution']='Unknown; descriptive matched-panel comparison'
        pairs.append(row)
    lines('cross_model_comparison12.jsonl',pairs)
    csvrows=[dict(sample_id=p['sample_id'],game_type=p['game_type'],category=p['category'],
        B0_17b=p['17b']['B0']['correct'],O1_17b=p['17b']['O1']['correct'],B0_4b=p['4b']['B0']['correct'],O1_4b=p['4b']['O1']['correct'],
        baseline_model_gain=p['baseline_model_gain'],oracle_gain_17b=p['oracle_gain_17b'],oracle_gain_4b=p['oracle_gain_4b'],gain_difference=p['gain_difference']) for p in pairs]
    with (OUT/'cross_model_comparison12.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(csvrows[0]));writer.writeheader();writer.writerows(csvrows)
    summary4=read(OUT/'performance_summary.json');summary17=read(OLD/'performance_summary.json')
    stats=read(OUT/'paired_statistics.json')
    assert [summary4[m]['correct'] for m in ('B0','O1')]==[9,8]
    assert stats['net_correct']==stats['repaired']-stats['regressed']==-1
    assert sum(p['baseline_model_gain'] for p in pairs)==9
    oracle=[r for r in reviews if r['method']=='O1']
    oracle_summary=dict(n=12,correct_literal_values=sum(r['oracle_use']['supplied_values_explicitly_read_correctly'] for r in oracle),
        literal_misread=sum(r['oracle_use']['literal_supplied_value_or_subject_misread_observed'] for r in oracle),
        entirely_ignored=sum(r['oracle_use']['whole_snapshot_ignored_observed'] for r in oracle),
        final_included_item_recount=sum(r['oracle_use']['committed_recount_of_included_base_items'] for r in oracle),
        provisional_recount_corrected=sum(r['oracle_use']['provisional_recount_corrected'] for r in oracle),
        wrong_upstream_recompute=sum(r['oracle_use']['wrong_upstream_recomputation'] for r in oracle),
        correct_final=sum(r['correct'] for r in oracle),self_generated_base_competence='NA_ORACLE_PROVIDED',
        literal_correct_does_not_certify_scope_or_dependency_correct=True)
    save('oracle_use_summary.json',oracle_summary)
    lines('oracle_use_review12.jsonl',[dict(job_id=r['job_id'],correct=r['correct'],oracle_use=r['oracle_use'],assessment=r['assessment']) for r in oracle])
    resource=resource_summary()
    cost=dict(models={'1.7B':summary17,'4B':summary4},separate_thinking_tokens='NA_NOT_EXPOSED',resource=resource['overall'])
    for model,s in (('1.7B',summary17),('4B',summary4)):
        cost[model+'_total_wall_seconds']=sum(s[m]['metrics']['wall_seconds']['total'] for m in ('B0','O1'))
    cost['total_wall_ratio']=cost['4B_total_wall_seconds']/cost['1.7B_total_wall_seconds']
    cost['per_method_wall_ratio']={m:summary4[m]['metrics']['wall_seconds']['total']/summary17[m]['metrics']['wall_seconds']['total'] for m in ('B0','O1')}
    cost['output_token_ratio']=sum(summary4[m]['metrics']['output_tokens']['total'] for m in ('B0','O1'))/sum(summary17[m]['metrics']['output_tokens']['total'] for m in ('B0','O1'))
    cost['4B_O1_to_B0_wall_ratio']=summary4['O1']['metrics']['wall_seconds']['total']/summary4['B0']['metrics']['wall_seconds']['total']
    cost['4B_O1_to_B0_output_ratio']=summary4['O1']['metrics']['output_tokens']['total']/summary4['B0']['metrics']['output_tokens']['total']
    cost['actual_input_matches_frozen_all24']=all(r['input_tokens']==r['static_input_tokens'] for r in packets)
    cost['actual_context_max_input_plus_output']=max(r['input_tokens']+r['output_tokens'] for r in packets)
    cost['max_output_tokens']=max(r['output_tokens'] for r in packets)
    cost['sampled_memory_not_comparable_with_17b']=True
    save('cost_comparison.json',cost)
    gate=dict(minimum_net_correct_gain=3,actual_net_correct_gain=-1,numeric_pass=False,
        no_obvious_new_protocol_issue=all(r['protocol_valid'] and not r['truncated'] and not r['empty_final'] for r in packets),
        positive_engineering_signal=False,ceiling_maximum_net_gain=12-summary4['B0']['correct'],
        not_statistical_significance=True,threshold_unchanged=True,oracle_is_deployable_algorithm=False)
    save('engineering_gate_final.json',gate)
    decision=dict(at=stamp(),status='OFFLINE_ANALYSIS_COMPLETE_STOP',research_questions={
        'baseline':'Markedly stronger on this fixed panel: 9/12 vs saved 0/12; not universal or pure parameter-size causality',
        'oracle_uptake':'No evidence of stronger Oracle incremental benefit: 2 repairs, 3 regressions, net -1 vs prior 0',
        'main_model':'Recommend 4B provisionally for small bounded development with CPU budgeting and independent future validation'},
        oracle_candidate='NO_POSITIVE_SIGNAL_DO_NOT_AUTOMATICALLY_ADVANCE',gate=gate,
        new_model_calls_in_analysis=0,new_network_requests_in_analysis=0,new_service_starts_in_analysis=0,
        additional_experiments_started=0,prior_queues_resumed=0,new_two_stage_method_developed=False,
        execution_authorization_closed=True,service_stopped=True,await_next_user_instruction=True,
        limitations=read(PLAN/'cross_model_analysis_plan_frozen.json')['limits'])
    save('research_decision.json',decision)
    save('comparison_summary.json',dict(models={'1.7B':{m:summary17[m]['correct'] for m in ('B0','O1')},'4B':{m:summary4[m]['correct'] for m in ('B0','O1')}},
        paired_4b=stats,paired_17b=read(OLD/'paired_statistics.json'),baseline_correct_gain=9,oracle_condition_correct_gain=8,
        oracle_net_gain_17b=0,oracle_net_gain_4b=-1,descriptive_gain_difference=-1,questions=12,new4b_calls=24,new17b_calls=0,
        old_scores_reused_unchanged=True,not_48_independent_questions=True,ceiling_net_gain=3))
    render_reports(pairs,reviews,counts,labels,cost,resource,stats,summary4,summary17)
    preserved_after={p:sha(ROOT/p) for p in preserved}
    assert preserved_after==preserved
    save('preservation_after_analysis.json',preserved_after)
    # Root task ledger is allowed to grow, while its prior bytes are archived.
    ledger=ROOT/'AGENTS.md'
    (OUT/'AGENTS_before_analysis_closeout.md').write_bytes(ledger.read_bytes())
    history=read(PLAN/'preservation_before.json')
    drift=[p for p,h in history.items() if p!='AGENTS.md' and sha(ROOT/p)!=h]
    assert not drift,drift[:5]
    save('analysis_validation_receipt.json',dict(at=stamp(),new_full_text_reviews=24,correct_controls=17,incorrect_responses=7,
        exact_evidence_spans=sum(len(r['response_evidence']) for r in reviews),all_evidence_verified=True,
        linked_old_full_reviews=24,old_analysis_seal_verified=True,model_only_payload_difference_verified24=True,
        input_tokens_match24=True,collection_paths_unchanged=len(preserved),historical_paths_unchanged_excluding_task_ledger=len(history)-(1 if 'AGENTS.md' in history else 0),
        historical_drift=drift,independent_human_review=False,new_model_calls=0,network=0,service_starts=0))
    prefix=('# staged_reasoning_oracle_4b_v1 ANALYSIS COMPLETE24 / STOP\n\n'
        '最新指令docs/USER_STAGED_ORACLE_4B_ANALYSIS_DIRECTIVE_20261224.md，入口results/staged_reasoning_oracle_4b_v1/execution24/analysis/experiment_report.md。'
        '4B B0=9/12、O1=8/12，修复2/退化3、净−1，未达净增>=3工程门；保存1.7B两组0/12，仅复用不重跑。'
        '4B基础能力在本面板明显更强，不等于更善于接受Oracle。O1正确读快照12/12，终态基础项重复1、主体绑定1、后续扣税或分配漏记2；另1份正确O1有已纠正的重复扣费。'
        '24新响应含17正确对照全文LLM辅助审查，24旧审查只读对齐，非独立人工；可见错误不等于唯一认知根因。'
        '建议4B暂作有CPU预算的小规模主开发模型，Oracle候选不晋级；修订/训练/原生模板和量化误差限制保留。'
        '4B输入29823、联合输出102514、调用墙钟3.909小时，约历史1.7B的6.56倍；协议24/24，无截断/空终答。'
        '本轮分析新增模型/网络/服务0，采集服务及执行授权已关闭；未开发两阶段方法，未扩大或恢复任何历史暂停队列，等待下一步指令。\n\n---\n\n')
    ledger.write_bytes(prefix.encode('utf8')+ledger.read_bytes())
    source_paths=['scripts/analyze_oracle4b24.py','scripts/view_oracle4b_review.py','scripts/oracle4b_semantic_notes.py','scripts/report_oracle4b24.py','scripts/oracle4b_report_text.py','tests/test_oracle4b_analysis_gate.py']
    seal=dict(sealed_at=stamp(),responses=24,questions=12,review_type='LLM assisted, not independent human',
        old_analysis_sha256=sha(OLD/'analysis_seal.json'),candidate_manifest_sha256=sha(PLAN/'freeze_manifest.json'),
        source={p:sha(ROOT/p) for p in source_paths},files={p.name:sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='analysis_seal.json'},
        ledger_sha256=sha(ledger),new_inference_calls=0,new_network_requests=0,new_service_starts=0,expansion=False)
    save('analysis_seal.json',seal)
    print(json.dumps(dict(report=str(OUT/'experiment_report.md'),correct_B0=9,correct_O1=8,net=-1,reviewed24=True,
        sampled_peak_rss_GiB=resource['overall']['owned_sum_rss_bytes']['sampled_max']/2**30),ensure_ascii=False))


def render_reports(pairs,reviews,counts,labels,cost,resource,stats,s4,s17):
    # The reporting text is kept in a new source, separate from all frozen workers.
    from scripts.oracle4b_report_text import render
    render(write,pairs,reviews,counts,labels,cost,resource,stats,s4,s17)


if __name__=='__main__':main()
