"""Limited source review/revision and fresh immutable 72-job execution preparation."""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.coverage_execution_common import read,jl,sha,digest,atomic,stamp
from src.atomic_rule_knowledge import render_units
OLD=ROOT/'results/atomic_rule_knowledge_v1';PLAN=ROOT/'results/atomic_rule_knowledge_v11';OUT=PLAN/'execution72'
def save(n,x):atomic(PLAN/n,x)
def lines(n,rows):(PLAN/n).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
def main():
    assert not (PLAN/'candidate_manifest.json').exists(),'Already sealed; do not regenerate'
    PLAN.mkdir(exist_ok=True);OUT.mkdir(exist_ok=True)
    manifest=read(OLD/'freeze_manifest.json')
    assert all(sha(OLD/p)==h for p,h in manifest['files'].items())
    assert all(sha(ROOT/p)==h for p,h in manifest['code'].items())
    bank=jl(OLD/'knowledge_bank16.jsonl');revised=copy.deepcopy(bank)
    u=next(u for u in revised if u['unit_id']=='exclusive')
    u['applicability']='题面明确互斥的行动组合、接受/拒绝或其他局部替代分支。'
    u['pitfalls']='局部替换只作用于题面明确指定的收益项和主体；不得推及其他主体、独立费用或全部收益，也不得凭本单元新增替换条款。'
    lines('knowledge_bank16_revised.jsonl',revised)
    choices=jl(OLD/'retrieval_choices24.jsonl');selected={i for c in choices for i in c['knowledge']['selected']}
    review=[]
    for item in bank:
        if item['unit_id'] not in selected:continue
        uid=item['unit_id']
        review.append(dict(unit_id=uid,review_type='LLM_ASSISTED_FINITE_REVIEW_NOT_INDEPENDENT_HUMAN',reviewed_fields=['applicability','inputs','steps','relations','pitfalls'],finding='Concrete offer/minimum example in exclusive pitfalls and minimum-specific applicability removed; generic local replacement scope retained' if uid=='exclusive' else 'No obvious same-kind positive instruction requiring an operation absent from its matched target; negative contrast warnings and conditional scope reminders retained',action='two fields in exclusive only' if uid=='exclusive' else 'unchanged',matched_target_ids=[c['sample_id'] for c in choices if uid in c['knowledge']['selected']],limitation='Finite obvious-issue review, not exhaustive proof of natural-language semantics'))
    lines('limited_selected_unit_review.jsonl',review)
    lines('revision_diff.jsonl',[dict(unit_id='exclusive',field=f,before=next(x for x in bank if x['unit_id']=='exclusive')[f],after=u[f]) for f in ('applicability','pitfalls')])
    jobs=jl(OLD/'pilot_jobs_frozen_disabled.jsonl');newjobs=copy.deepcopy(jobs);diff=[]
    for old,new in zip(jobs,newjobs):
        if new['method']=='M' and 'exclusive' in new['knowledge_ids']:
            new['payload']['messages'][1]['content']=render_units(new['knowledge_ids'],revised)
            new['payload_sha256']=digest(new['payload'])
        assert {k:v for k,v in old.items() if k not in ('payload','payload_sha256')}=={k:v for k,v in new.items() if k not in ('payload','payload_sha256')}
        if old['payload']!=new['payload']:
            assert old['method']=='M' and old['knowledge_ids']==new['knowledge_ids'] and old['payload']['messages'][0]==new['payload']['messages'][0] and old['payload']['messages'][-1]==new['payload']['messages'][-1]
            diff.append(dict(job_id=new['job_id'],old_payload_sha256=old['payload_sha256'],new_payload_sha256=new['payload_sha256']))
    assert len(diff)==2
    lines('jobs_frozen_disabled72.jsonl',newjobs);save('changed_payloads.json',diff)
    for old,new in [('pilot_public24.jsonl','public_targets.jsonl'),('retrieval_choices24.jsonl','retrieval_choices24.jsonl'),('execution_order_balance.json','execution_order_balance.json'),('evaluation_plan_frozen.json','evaluation_protocol_frozen.json')]:
        (PLAN/new).write_bytes((OLD/old).read_bytes())
    # Freeze strata before any response or evaluation answer access.
    strata={c['sample_id']:('enhanced20' if c['knowledge']['selected'] else 'abstain4') for c in choices}
    assert sum(v=='abstain4' for v in strata.values())==4
    byjob={(j['sample_id'],j['method']):j for j in newjobs}
    for sid,stratum in strata.items():
        if stratum=='abstain4':assert byjob[sid,'M']['payload']==byjob[sid,'B0']['payload']
    save('analysis_strata_frozen.json',dict(primary='all24',diagnostic=['enhanced20','abstain4'],assignment=strata,abstention_difference_attribution='Same-input new-response variation; cannot attribute M vs B0 to knowledge',gate='Original all24 gate unchanged; no stratum can replace primary or retune threshold',report_generation='Wait for user instruction after collection; no automatic Gold scoring, analysis or report'))
    from scripts.tokenize_structure_offline import VocabularyTokenizer,rendered
    tok=VocabularyTokenizer(Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6')
    counts=[dict(job_id=j['job_id'],sample_id=j['sample_id'],method=j['method'],input_tokens=len(tok.encode(rendered(j['payload'])))) for j in newjobs]
    assert all(r['input_tokens']+8192+256<=16384 for r in counts)
    oldcounts={r['job_id']:r['input_tokens'] for r in jl(OLD/'input_token_measurements72.jsonl')}
    assert all(r['input_tokens']==oldcounts[r['job_id']] for r in counts if r['job_id'] not in {d['job_id'] for d in diff})
    lines('input_token_measurements72.jsonl',counts)
    cfg=read(OLD/'experiment_config.json');cfg.update(enabled=False,readiness=False,execution_authorized=False,approval='AUTHORIZED_USER_20261224_SEPARATE_EXECUTION_GATE',blockers=[],version='atomic-rule-v11-limited-revision')
    save('experiment_config_disabled.json',cfg)
    # Preserve all existing result/data files and previous source dependencies, byte hashes only.
    protected={p.relative_to(ROOT).as_posix():sha(p) for folder in ('results','data') for p in (ROOT/folder).rglob('*') if p.is_file() and PLAN not in p.parents and '__pycache__' not in p.parts}
    protected.update({p:sha(ROOT/p) for p in manifest['code']});save('preservation_before.json',protected)
    (PLAN/'revision_review.md').write_text('# 运行前有限修订\n\n仅修改exclusive的适用条件措辞与pitfalls，删除具体offer/minimum迁移提示，换成通用局部替换作用域说明。其余实际检索单元逐字段有限LLM辅助检查，未见明显同类正向不适用操作要求，保留反面区分提醒；非独立人工验收。原版知识库、payload及hash保留。\n\n仅2份M payload改变；其余70份逐字不变。原24题、三组、共同seed、模型参数、选择、四道弃配、执行顺序与原24题工程门均不变。新增all24/enhanced20/abstain4分层sidecar，主评价标准原样复制。72个新请求，无重试重放或生成warmup；完成采集后关闭专属服务和授权，等待用户报告指令。\n',encoding='utf8')
    files={p.relative_to(ROOT).as_posix():sha(p) for p in PLAN.iterdir() if p.is_file()}
    save('candidate_manifest.json',dict(calls=72,methods=['B0','B1','M'],sampling_seed=20261216,parent_freeze_sha256=sha(OLD/'freeze_manifest.json'),files=files,changed_jobs=diff,model_calls_during_revision=0,target_gold_parsed=False,other_queues_enabled=False))
    print(json.dumps(dict(changed_payloads=len(diff),unchanged_payloads=70,reviewed_units=len(review),max_input=max(r['input_tokens'] for r in counts))))
if __name__=='__main__':main()
