"""Source-only108 compiler. Run BEFORE the separate public-panel/payload stage."""
import ast,collections,copy,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import OUT,BANK,jl,sha,digest,save,lines,source_only_guard
from src.abstract_fewshot import VERSION,compile_example,present
def main():
    assert (OUT/'preservation_before.json').exists()
    assert not (OUT/'candidate_manifest.json').exists(),'Frozen: use a new version'
    blocked=[];source_only_guard(blocked)
    bank=jl(BANK);assert len(bank)==108
    rows=[];mapping=[];invariance=[];schema=[]
    for e in bank:
        ir=compile_example(e);text=present(ir)
        assert not re.search(r'R\d{3}',text)
        assert set(re.findall(r'(?<![A-Za-z0-9_])\d+(?![A-Za-z0-9_])',text))<={'0','1','2'},'Unproven numeric literal'
        assert all(k not in text for k in ('game_state','concise_reasoning','event_trace','"active"','"bindings"','"answer"'))
        # Strong metamorphic checks: no numerical state or evaluated trace enters.
        mutated=copy.deepcopy(e)
        mutated['question']['game_state']={k:999983 for k in e['question']['game_state']}
        mutated['answer']='FORBIDDEN_CONCRETE_ANSWER_SENTINEL';mutated['concise_reasoning']='FORBIDDEN_WORKED_TRACE_SENTINEL'
        mutated['verification']['event_trace']=[]
        for c in mutated['verification']['claims']:c.update(active=not c['active'],value='999979',bindings={'sentinel':'999961'})
        assert present(compile_example(mutated))==text
        renamed=copy.deepcopy(e);idmap={c['rule_id']:f'R{500+i:03d}' for i,c in enumerate(renamed['verification']['claims'])}
        for r in renamed['question']['natural_language_rules']:r['rule_id']=idmap[r['rule_id']]
        renamed['question']['question']=re.sub(r'R\d{3}',lambda m:idmap[m.group()],renamed['question']['question'])
        for c in renamed['verification']['claims']:c['rule_id']=idmap[c['rule_id']]
        assert present(compile_example(renamed))==text
        rows.append(dict(example_id=e['example_id'],task_type=e['task_type'],game_type=e['game_type'],render_version=VERSION,
                         source_bank_sha256=sha(BANK),contract=ir,rendered_example=text,rendered_sha256=digest(text)))
        mapping.append(dict(example_id=e['example_id'],rules=[dict(source_rule_id=c['rule_id'],semantic_name=next(n['name'] for n in ir['nodes'] if n['role']==c['role']),
                                                                 source_role=c['role'],source_text_sha256=digest(c['source_text'])) for c in e['verification']['claims']]))
        invariance.append(dict(example_id=e['example_id'],all_concrete_data_mutation_invariant=True,rule_ID_renaming_invariant=True,
                               evaluated_active_value_bindings_not_used=True,all_source_rules_preserved=len(ir['nodes'])==len(e['verification']['claims'])))
        schema.append(dict(example_id=e['example_id'],task=e['task_type'],claims=len(e['verification']['claims']),rules=len(e['question']['natural_language_rules']),
                           intermediate_count=sum(n['subject'] is None for n in ir['nodes']),snapshot_count=sum(n['kind']=='snapshot' for n in ir['nodes']),
                           conditional_count=sum(n['guard']!='True' for n in ir['nodes']),original_source_template=e['source_template_id']))
    lines('abstract_renderings108.jsonl',rows);lines('source_rule_name_mapping108.jsonl',mapping);lines('abstraction_invariance108.jsonl',invariance)
    save('source_schema_audit.json',dict(n=108,tasks=dict(collections.Counter(e['task_type'] for e in bank)),games=dict(collections.Counter(e['game_type'] for e in bank)),
                                        template_families=len({e['source_template_id'] for e in bank}),semantic_roles=len({c['role'] for e in bank for c in e['verification']['claims']}),
                                        unique_combined_renderings=len({r['rendered_example'] for r in rows if r['task_type']=='combined'}),
                                        rows=schema,claims_fields=list(bank[0]['verification']['claims'][0]),
                                        removed_fields=['question.game_state','answer','concise_reasoning','verification.active/value/bindings/event_trace'],
                                        retained_fields=['source_text','role->semantic_name','subject','condition','expression','kind','symbolic_dependency','snapshot_scope']))
    save('source_build_receipt.json',dict(source_bank_sha256=sha(BANK),renderer_sha256=sha(ROOT/'src/abstract_fewshot.py'),
                                         source_rows=108,source_only_process=True,target_panel_read=False,target_reference_read=False,outcome_read=False,
                                         blocked_accesses=blocked,network_calls=0,model_calls=0,services_started=0,
                                         isolation_level='Process audit hook + whitelist + metamorphic invariance, not OS isolation',
                                         renderings_sha256=sha(OUT/'abstract_renderings108.jsonl')))
    print(json.dumps(dict(rendered=108,unique_T3=len({r['rendered_example'] for r in rows if r['task_type']=='combined'}),model_calls=0)))
if __name__=='__main__':main()
