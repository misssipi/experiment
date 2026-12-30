"""Limited source-only audit of frozen F2 pairs; never loads targets or gold."""
import collections,copy,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import BANK,read,jl,sha,digest,source_only_guard
from scripts.audit_abstract_fewshot import run,closed_reference,fixtures
from src.abstract_fewshot_v11 import compile_branch_example,present,verify_region
from src.fewshot_retrieval import present as raw_present
OUT=ROOT/'results/abstract_fewshot_v11';OLD=ROOT/'results/abstract_fewshot_v1'
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
def lines(n,xs):(OUT/n).write_text(''.join(json.dumps(x,ensure_ascii=False,default=str)+'\n' for x in xs),encoding='utf-8')
def md(n,s):(OUT/n).write_text(s.strip()+'\n',encoding='utf-8')

def differences(a,b):
    sa,sb=a['path']['steps'],b['path']['steps'];assert a['contract']==b['contract']
    return dict(outer_activation=[x['role'] for x,y in zip(sa,sb) if x['active']!=y['active']],
                override_activation=[x['role'] for x,y,n in zip(sa,sb,a['contract']['nodes']) if n['kind']=='override' and x['active']!=y['active']],
                nested_conditions=[x['role'] for x,y in zip(sa,sb) if x['conditional_choices']!=y['conditional_choices']],
                selector_or_tie=[x['role'] for x,y in zip(sa,sb) if x['selector_choices']!=y['selector_choices']])

def main():
    assert not (OUT/'candidate_manifest.json').exists(),'Preserve seal; use another directory'
    access=[];source_only_guard(access)
    choices=jl(OLD/'retrieval_choices24_unchanged.jsonl');bank={e['example_id']:e for e in jl(BANK)}
    ids=sorted({i for c in choices for i in c['example_ids']});assert len(choices)==24 and len(ids)==24
    catalog={};verifications=[];probes=[]
    for eid in ids:
        e=bank[eid];compiled=compile_branch_example(e);ir=compiled['contract'];text=present(compiled)
        env,active,total=run(ir,e['question']['game_state']);assert total==closed_reference(ir,e['question']['game_state'])
        assert all(active[c['role']]==c['active'] and str(env[c['role']])==str(c['value']) for c in e['verification']['claims'])
        changed=copy.deepcopy(e);changed['answer']='DO_NOT_USE'
        for c in changed['verification']['claims']:c.update(active=False,value='DO_NOT_USE',bindings={'DO_NOT_USE':99999})
        changed['verification']['event_trace']=[]
        assert present(compile_branch_example(changed))==text
        renamed=copy.deepcopy(e)
        for c in renamed['verification']['claims']:
            old=c['rule_id'];new='R99999'+old[1:];c['rule_id']=new;c['source_text']=c['source_text'].replace(old,new)
            for r in renamed['question']['natural_language_rules']:
                if r['rule_id']==old:r['rule_id']=new
                r['text']=r['text'].replace(old,new)
        assert present(compile_branch_example(renamed))==text
        assert not re.search(r'\bR\d+\b',text)
        assert 'game_state' not in text and 'DO_NOT_USE' not in text
        literals=sorted(set(re.findall(r'(?<![A-Za-z_])\d+(?:\.\d+)?',text)))
        assert set(literals)<={'0','1','2'},(eid,literals)
        model=json.loads(text)
        assert all(isinstance(v,str) and not re.fullmatch(r'[+-]?\d+(?:/\d+)?',v) for v in model['结果关系'].values())
        in_region=out_region=0
        for state in [e['question']['game_state']]+fixtures(ir):
            assert run(ir,state)[2]==closed_reference(ir,state)
            valid=verify_region(compiled,state)
            if valid:
                assert present(compile_branch_example(dict(e,question=dict(e['question'],game_state=state))))==text
                in_region+=1
            else:out_region+=1
            probes.append(dict(example_id=eid,source_only_probe=state,inside_source_symbolic_region=valid,
                               path_preserved_if_applicable=valid,closed_form_match=True))
        assert in_region>=1
        catalog[eid]=dict(example_id=eid,source_family=e['source_template_id'],compiled=compiled,rendered_example=text,rendered_sha256=digest(text))
        verifications.append(dict(example_id=eid,source_guard_and_value_match=True,closed_form_match=True,
                                  cached_answer_trace_mutation_invariant=True,rule_ID_rename_invariant=True,
                                  no_concrete_state_or_final_numbers=True,semantic_numeric_literals=literals,
                                  inside_region_probes=in_region,outside_region_probes=out_region))
    audits=[];packet=['# 原24题Top-2源例分支复核与修订渲染\n\n仅源示例证据；没有读取目标答案或历史正确率。源状态和原答案只在此审查包出现，不进入抽象payload。自动检查及本轮语义审阅属于LLM辅助，不是独立人工验证。\n']
    table=['| 目标题 | 原F2两例 | 外层条件差异 | 覆盖差异 | 内部分支差异 | 极值/并列差异 | 修订后同文 |','|---|---|---|---|---|---|---|']
    for c in choices:
        es=[bank[i] for i in c['example_ids']];rs=[catalog[i] for i in c['example_ids']];d=differences(*[r['compiled'] for r in rs]);same=rs[0]['rendered_example']==rs[1]['rendered_example']
        assert same==(not any(d.values()))
        aa=[]
        for e,r in zip(es,rs):
            env,active,_=run(r['compiled']['contract'],e['question']['game_state'])
            aa.append(dict(example_id=e['example_id'],source_state=e['question']['game_state'],
                           active_roles=[k for k,v in active.items() if v],
                           active_override_roles=[n['role'] for n in r['compiled']['contract']['nodes'] if n['kind']=='override' and active[n['role']]],
                           symbolic_premises=r['compiled']['path']['assumptions'],branch_steps=r['compiled']['path']['steps'],abstract_sha256=r['rendered_sha256']))
        numeric_only=[]
        for x,y in zip(es[0]['verification']['claims'],es[1]['verification']['claims']):
            if x['active']==y['active'] and x['value']!=y['value']:numeric_only.append(x['role'])
        row=dict(sample_id=c['sample_id'],game_type=c['game_type'],original_F2_ids=c['example_ids'],source_families=c['source_family_labels'],
                 differences=d,source_evidence=aa,changed_values_without_activation_change=numeric_only,abstract_identical=same,
                 classification='SAME_PATH_NUMERIC_VARIANT' if same else 'SOURCE_PATH_DIFFERENCE_PRESERVED',source_contract_identical=True,
                 review='LLM-assisted deterministic source-clause audit; not independent human validation')
        audits.append(row)
        table.append('| '+c['sample_id']+' | '+' / '.join(c['example_ids'])+' | '+' | '.join(', '.join(d[k]) or '无' for k in ('outer_activation','override_activation','nested_conditions','selector_or_tie'))+' | '+('是' if same else '否')+' |')
        packet.append('\n## '+c['sample_id']+'\n\n判定：'+('同一执行路径，允许抽象相同。' if same else '存在执行路径差异，修订后保留。')+'\n\n差异角色：`'+json.dumps(d,ensure_ascii=False)+'`\n')
        for j,(e,r) in enumerate(zip(es,rs),1):
            packet.append('\n### Top-'+str(j)+' '+e['example_id']+'\n\n原始示例（含原状态、推理和答案，审查专用）：\n\n```json\n'+json.dumps(json.loads(raw_present(e,True)),ensure_ascii=False,indent=2)+'\n```\n\n修订抽象示例（模型可见全文）：\n\n```json\n'+json.dumps(json.loads(r['rendered_example']),ensure_ascii=False,indent=2)+'\n```\n')
    unique_pairs={tuple(a['original_F2_ids']):a for a in audits}
    receipt=dict(target_pairs=24,unique_source_examples=24,unique_source_pairs=len(unique_pairs),
                 source_path_different_pairs=sum(not a['abstract_identical'] for a in audits),identical_pairs=sum(a['abstract_identical'] for a in audits),
                 outer_condition_different_pairs=sum(bool(a['differences']['outer_activation']) for a in audits),
                 override_different_pairs=sum(bool(a['differences']['override_activation']) for a in audits),
                 nested_condition_different_pairs=sum(bool(a['differences']['nested_conditions']) for a in audits),
                 selector_tie_different_pairs=sum(bool(a['differences']['selector_or_tie']) for a in audits),
                 unique_pair_path_differences=sum(not a['abstract_identical'] for a in unique_pairs.values()),
                 unique_pair_identical=sum(a['abstract_identical'] for a in unique_pairs.values()),probe_count=len(probes),
                 inside_region_probes=sum(p['inside_source_symbolic_region'] for p in probes),checks_all_pass=True,old_V1_pair_duplicates=24,
                 target_panel_read=False,target_gold_read=False,historical_outcomes_read=False,cached_results_not_renderer_inputs=True,
                 source_only_access_blocks=access,source_bank_sha256=sha(BANK),renderer_sha256=sha(ROOT/'src/abstract_fewshot_v11.py'),
                 model_calls=0,network_calls=0,services_started=0,rendering_scope='Only the 24 selected T3 source examples; other84 and old108 catalog unchanged')
    lines('selected_source_renderings24.jsonl',catalog.values());lines('pair_branch_audit24.jsonl',audits)
    lines('source_verification24.jsonl',verifications);lines('source_region_probe_checks.jsonl',probes)
    save('source_branch_review_receipt.json',receipt)
    md('pair_branch_review24.md','# 原24题Top-2分支核查\n\n```json\n'+json.dumps(receipt,ensure_ascii=False,indent=2)+'\n```\n\n'+'\n'.join(table)+'\n\n逐项原文与抽象全文见 [pair_comparison_packet.md](pair_comparison_packet.md)。外层条件、覆盖、内部条件、极值并列是不同层次；不可相加当作互斥总数。拍卖四题均仍为A获胜，差异是最高并列范围及二价选择路径，不是四题更换获胜者。无条件数值由零变正不擅自增加新分支。')
    md('pair_comparison_packet.md','\n'.join(packet));print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':main()
