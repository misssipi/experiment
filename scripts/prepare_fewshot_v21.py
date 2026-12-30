"""Prepare a V2.1 review candidate. Final freeze/execution await user confirmation."""
import copy
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fewshot_reasoning_v21 import render, VERSION
from src.fewshot_retrieval import present
from scripts import build_fewshot_v2 as base
from scripts.phase1_v04_templates import calculate

OLD=ROOT/'results/fewshot_feasibility_v2';V1=ROOT/'results/fewshot_feasibility_v1';OUT=ROOT/'results/fewshot_feasibility_v21'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
def sha(p):return base.sha(p)
def dump(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lines(n,rows):(OUT/n).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
def md(n,s):(OUT/n).write_text(s.strip()+'\n',encoding='utf8')

def verify(old,new,source,v1):
    base.validate_pair(v1,old,source)
    assert {k:v for k,v in old.items() if k not in ('concise_reasoning','render_version')}=={k:v for k,v in new.items() if k not in ('concise_reasoning','render_version')}
    text,steps,edits=render(old);assert text==new['concise_reasoning']
    cs={c['rule_id']:c for c in old['verification']['claims']}
    for change in edits:
        claim=cs[change['rule_id']]
        # Use the deterministic oracle evaluator, not the emitted prose, to
        # recheck the truth value against the exact saved state/helper bindings.
        env=dict(source['game_state'])
        for c in old['verification']['claims']:
            for key,val in c['bindings'].items():
                if key not in env:
                    try:env[key]=base.Fraction(val)
                    except ValueError:env[key]=val
        assert bool(calculate(claim['condition'],env))==change['active']
        assert change['before'].replace(change['old_condition_span'],change['new_condition_span'],1)==change['after']
        assert ('当前状态满足触发条件' if claim['active'] else '当前状态不满足触发条件') in change['after']
    return {'example_id':old['example_id'],'status':'PASS_DETERMINISTIC','steps':steps,'edits':edits,'independent_human_review_complete':False}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'completion.json').exists():raise SystemExit('V2.1 candidate already completed; preserve existing review candidate')
    before={p.relative_to(ROOT).as_posix():sha(p) for folder in (V1,OLD) for p in folder.rglob('*') if p.is_file()}
    for p,h in read(OLD/'preservation_before.json').items():assert sha(ROOT/p)==h;before[p]=h
    # Original renderers/config/scorer are also retained exactly.
    for p,h in read(OLD/'fewshot_pilot_frozen_manifest.json')['source_hashes'].items():assert sha(ROOT/p)==h;before[p]=h
    dump('preservation_before.json',before)
    oldbank=jl(OLD/'fewshot_example_bank_v2.jsonl');v1map={e['example_id']:e for e in jl(V1/'fewshot_example_bank.jsonl')}
    source={s['sample_id']:s for s in jl(ROOT/'data/benchmark_v1/development.jsonl')}
    oldhash=sha(OLD/'fewshot_example_bank_v2.jsonl');newbank=[];proof=[]
    for old in oldbank:
        new=copy.deepcopy(old);text,_,_=render(old);new['concise_reasoning']=text
        new['render_version']={'version':VERSION,'parent_bank_sha256':oldhash,'parent_reasoning_sha256':hashlib.sha256(old['concise_reasoning'].encode()).hexdigest(),'parent_render_version':old['render_version'],'change_scope':'condition phrasing only: current state versus required trigger','semantic_review_type':'LLM-assisted','independent_human_review_complete':False,'user_final_confirmation':'PENDING'}
        proof.append(verify(old,new,source[old['provenance']['sample_id']],v1map[old['example_id']]))
        newbank.append(new)
    assert len(newbank)==108 and len({e['example_id'] for e in newbank})==108
    lines('fewshot_example_bank_v21.jsonl',newbank);lines('reasoning_step_evidence_v21.jsonl',proof)
    oldjobs=jl(OLD/'pilot_jobs_frozen.jsonl');newmap={e['example_id']:e for e in newbank};jobs=copy.deepcopy(oldjobs)
    for old,job in zip(oldjobs,jobs):
        if job['method']=='P2':
            job['payload']['messages'][1]['content']='以下为两个已解示例：\n'+'\n'.join(present(newmap[eid],True) for eid in job['example_ids'])
            job['payload_sha256']=base.digest(job['payload'])
            for key in job['payload']:
                if key!='messages':assert job['payload'][key]==old['payload'][key]
            assert job['payload']['messages'][0]==old['payload']['messages'][0]
            assert job['payload']['messages'][-1]==old['payload']['messages'][-1]
        else:assert job['payload']==old['payload']
        assert job['job_id']==old['job_id'] and job['example_ids']==old['example_ids']
    config=read(ROOT/'results/enhancement_phase1_v1/enhancement_phase1_prompt_config.json')
    # Reuse tokenize-only implementation with its output root redirected in
    # this process. No old source files, receipts, or manifests are overwritten.
    saved_out=base.OUT;base.OUT=OUT
    try:tokens=base.tokenize(oldbank,newbank,jobs,config)
    finally:base.OUT=saved_out
    tokens['comparison_from']='V2';tokens['comparison_to']='V2.1'
    name_map={'V1_reasoning_chars':'V2_reasoning_chars','V2_reasoning_chars':'V21_reasoning_chars','V1_reasoning_tokens':'V2_reasoning_tokens','V2_reasoning_tokens':'V21_reasoning_tokens','V1_present_tokens':'V2_present_tokens','V2_present_tokens':'V21_present_tokens'}
    tokens['examples']=[{name_map.get(k,k):v for k,v in row.items()} for row in tokens['examples']]
    for row in tokens['jobs']:
        row['V2_input_tokens']=row.pop('V1_input_tokens');row['delta_V21_minus_V2']=row.pop('delta_V2_minus_V1')
    dump('tokenizer_measurements_v21.json',tokens)
    # Delete nothing: generic tokenize-only output is retained as a raw receipt
    # with a note explaining its inherited V1/V2 column names.
    dump('tokenizer_column_note.json',{'raw_tokenizer_measurements.json':'The generic tokenizer_measurements.json uses inherited V1/V2 column names. Here those mean input baseline V2 and candidate V2.1. Use tokenizer_measurements_v21.json for normalized version names.'})
    lines('pilot_jobs_candidate.jsonl',jobs)
    selected=read(OLD/'pilot_selected_unique_ids.json');assert len(selected)==36
    assert all(newmap[eid]['source_template_id'].endswith('-v0') for eid in selected)
    dump('pilot_selected_unique_ids.json',selected)
    diff=['# V2→V2.1局部条件表述修订（待用户确认）','','只修正当前状态与触发要求的区分，不重构其他推理。所有V1/V2文件及哈希保留。以下为每个实际修改句子的完整前后对照。']
    for row in proof:
        if not row['edits']:continue
        diff+=['','## '+row['example_id']]
        for e in row['edits']:diff+=['','- V2：'+e['before'],'- V2.1：'+e['after']]
    md('fewshot_condition_revision_diff.md','\n'.join(diff))
    report=['# V2.1实际入提示示例复核（LLM辅助审查，非独立人工审查）','','仍为原F2的36条不同示例，全部来自六类博弈v0基础模板。不引入复杂示例、不改变检索方法或顺序。本轮不自动冻结最终版本或执行。']
    for eid in selected:
        e=newmap[eid];report+=['','## '+eid,'',base.question(e['question']),'','### V2.1推理','',e['concise_reasoning'],'','答案：`'+json.dumps(e['answer'],ensure_ascii=False)+'`。','本次用户最终修订确认：PENDING；独立人工审查：未完成。']
    md('fewshot_pilot_selected_examples_v21_review.md','\n'.join(report))
    changed=[r for r in proof if r['edits']];changed_ids={r['example_id'] for r in changed}
    p2d=[r['delta_V21_minus_V2'] for r in tokens['jobs'] if r['method']=='P2']
    summary={'verified_examples':len(proof),'changed_examples':len(changed),'changed_sentences':sum(len(r['edits']) for r in changed),'changed_selected_examples':len(changed_ids&set(selected)),'selected_unique_examples':len(selected),'candidate_payloads':len(jobs),'changed_P2_payloads':sum(a['payload_sha256']!=b['payload_sha256'] for a,b in zip(oldjobs,jobs)),'P0_P1_payloads_unchanged':all(a['payload']==b['payload'] for a,b in zip(oldjobs,jobs) if a['method']!='P2'),'max_input_tokens':tokens['max_input_tokens'],'all_fit_with_256_margin':all(r['input_tokens']+8192+256<=16384 for r in tokens['jobs']),'P2_delta_V21_minus_V2':{'min':min(p2d),'median':statistics.median(p2d),'max':max(p2d)},'execution_enabled':False,'final_freeze':'PENDING_USER_CONFIRMATION','model_calls':0}
    dump('verification_summary.json',summary)
    dump('semantic_review_record.json',{'type':'LLM-assisted semantic review','source':'user-reported review of V2 actual 36 selected examples and nine representative diffs','user_reported_conclusion':'No substantial rule selection, subject attribution, computation or answer errors found within reviewed scope; basic conditions for feasibility pilot met. Condition wording correction requested.','reviewed_version':'V2','V2_bank_sha256':oldhash,'independent_human_review_complete':False,'V21_change_scope':'local condition wording only','V21_final_confirmation':'PENDING','execution_authorization':'conditional on user confirmation of this revision; no model calls before that confirmation','planned_after_confirmation':{'normal_calls':108,'groups':['P0','P1','P2'],'targets':36,'no_automatic_next_stage':True,'retain_raw_response_tokens_latency':True,'comparisons':['P1-P0','P2-P0','P2-P1'],'report_tasks':['T1','T2','T3','core_macro']}})
    assert all(sha(ROOT/p)==h for p,h in before.items())
    dump('preservation_after.json',{'checked':len(before),'all_equal':True,'V1_bank_sha256':sha(V1/'fewshot_example_bank.jsonl'),'V2_bank_sha256':oldhash})
    md('fewshot_pilot_readiness_report.md',f'''# V2.1候选就绪核查：待确认后最终冻结

本次修订只将含混的条件语句改成“当前…；本规则要求…。当前状态满足/不满足触发条件”，包含accept、行动组合、胜者、阈值等同类条件；无条件项、helper解释、金额和合计不变。

108条确定性验证通过，修改{summary['changed_examples']}条示例、{summary['changed_sentences']}句话；实际36条入提示示例中{summary['changed_selected_examples']}条有此局部修改。题面、答案、ID、claims、event_trace、标签和参考来源不变。逐句差异见fewshot_condition_revision_diff.md；全库见fewshot_example_bank_v21.jsonl。

V2语义审查按用户指令记录为LLM辅助语义审查，不标记独立人工完成。用户报告的有限范围结论与本次修订范围单独保存在semantic_review_record.json；V2.1最终修订确认仍PENDING。当前只有候选清单和校验哈希，尚未冻结最终运行版本。

复制原108份任务顺序、原模型/采样/Thinking配置和原F2示例ID/顺序；P0/P1 payload完全相同，仅P2示例中的条件表达发生必要变化。36评价题不变，P1/P2仍为每题两例、同题面/答案/ID/顺序。实际去重36例全部来自六类博弈v0基础模板，是覆盖局限，不额外引入复杂示例。

本轮实际同GGUF分词；六个历史Thinking-ON模板校准完全一致：{tokens['calibration_all_exact']}。最大输入{tokens['max_input_tokens']} Token，加8192输出帽与额外256余量全部不超过16384：{summary['all_fit_with_256_margin']}。P2相对V2的输入增量{min(p2d)}—{max(p2d)}，中位{statistics.median(p2d)} Token；不宣称P1/P2等Token。长度没有触发替换示例或调整采样预算。

本轮模型调用0、付费API0、余额GET0、训练0、4B0；分词无warmup或生成，服务结束后停止。收到用户对局部修订的确认后，才以确认哈希最终冻结并按原计划运行108次；不能把本轮审查准备当已经获准立即启动。后续报告保留完整响应、协议/准确率、基于可定位证据的错误归因（不确定保留未知）、配对修复/退化、T1/T2/T3和Core、Token及耗时；三个预定对比P1−P0、P2−P0、P2−P1不改。停止于本轮预实验，不自动进入检索方法实验。

M2负结果和固定M2/消融暂缓不变；64次记账控制仍未执行，其独立人工复核门不受本次LLM辅助审查替代。
''')
    dump('candidate_manifest.json',{'status':'REVIEW_CANDIDATE_NOT_FINAL_FREEZE','enabled':False,'final_confirmation':'PENDING','planned_normal_calls_after_confirmation':108,'base_frozen_manifest_sha256':sha(OLD/'fewshot_pilot_frozen_manifest.json'),'files':{p.relative_to(ROOT).as_posix():sha(p) for p in OUT.iterdir() if p.is_file() and p.suffix!='.log' and p.name!='candidate_manifest.json'},'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),ROOT/'src/fewshot_reasoning_v21.py']}})
    dump('completion.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
