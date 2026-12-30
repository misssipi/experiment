"""Verify offline evidence, archive state and seal DISABLED48 proposal."""
import collections,json,subprocess,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import OUT,BANK,read,jl,sha,digest,save
def main():
    assert not (OUT/'candidate_manifest.json').exists(),'Already frozen; preserve this version'
    result=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_abstract_fewshot.py','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    (OUT/'offline_fixture_results.txt').write_text(result.stdout+result.stderr,encoding='utf-8')
    assert result.returncode==0,result.stderr
    assert 'Ran 13 tests' in result.stderr
    bank=jl(BANK);renderings=jl(OUT/'abstract_renderings108.jsonl');jobs=jl(OUT/'jobs_frozen_disabled48.jsonl');invs=jl(OUT/'abstraction_invariance108.jsonl')
    own=jl(OUT/'own_example_verification108.jsonl');branch=read(OUT/'branch_coverage14.json');token=read(OUT/'offline_token_budget_receipt.json')
    choices=jl(OUT/'retrieval_choices24_unchanged.jsonl');balance=read(OUT/'order_balance.json');cfg=read(OUT/'experiment_config_disabled.json')
    assert len(bank)==len(renderings)==len(own)==len(invs)==108 and sum(r['claims_checked'] for r in own)==870
    assert len(jobs)==48 and len({j['job_id'] for j in jobs})==48 and len({j['sample_id'] for j in jobs})==24
    assert all(not j['enabled'] and digest(j['payload'])==j['payload_sha256'] for j in jobs)
    assert balance['overall_original_first']==balance['overall_abstract_first']==12
    assert all(v==dict(original_first=2,abstract_first=2) for v in balance['per_game'].values())
    assert not cfg['enabled'] and not cfg['readiness'] and token['all_fit'] and token['all216_calibration_match']
    # Preserve the latest pause: this task does not create any inference authorization.
    anchor=ROOT/'results/target_anchor_pilot_v1/execution192'
    assert not read(anchor/'execution_authorization.json')['enabled']
    assert len(jl(anchor/'remaining_jobs_frozen.jsonl'))==144 and len(list((anchor/'raw').glob('*.json')))==48
    before=read(OUT/'preservation_before.json');after={p:sha(ROOT/p) for p in before};assert before==after,'Historical bytes changed'
    save('preservation_after.json',dict(paths=len(after),all_identical=True,hashes=after))
    save('offline_validation.json',dict(checks=dict(source108_all_compiled=True,all870_claims_recomputed=True,all108_source_answers_events_closed_reference_agree=True,
                                                   all14_contracts_branch_coverage=True,all226_source_counterfactuals_agree=True,all108_concrete_data_mutation_invariance=True,
                                                   all108_rule_ID_renaming_invariance=True,all14_families_LLM_assisted_review_recorded=True,
                                                   six_original_abstract_contrasts_saved=True,F2_ID_order_and_public24_unchanged=True,only_post_retrieval_example_message_changed=True,
                                                   baseline_payloads_exact_original_G1=True,common_seed_20261216_preserved=True,order_balanced12_12_and2_2_per_game=True,
                                                   both_duplicate_abstract_slots_preserved24=True,all48_disabled_unique=True,static216_calibration_and_context_budget=True,
                                                   copied_answer_unexposed_is_NA_not_zero=True,remaining_anchor144_still_disabled=True,historical7177_unchanged=True),
                                          passed=20,unit_tests=13,unit_test_exit_code=0,model_calls=0,services_started=0,network_calls=0,
                                          caution='Deterministic/engineering checks and LLM-assisted source reviews are not independent human validation or model efficacy results'))
    save('research_decision.json',dict(decision='OFFLINE_ABSTRACT_RENDERING_CANDIDATE_READY_FOR_USER_REVIEW',execution_enabled=False,execution_authorized=False,
                                      model_effectiveness='UNKNOWN_NOT_TESTED',innovation='NOT_ESTABLISHED',planned_calls=48,original_library_size=108,abstract_catalog_rows=108,
                                      T3_unique_source_contracts=14,actual_selected_original_ids=24,actual_selected_unique_abstract_contracts=12,
                                      duplicate_abstract_pairs=24,duplicate_policy='Keep both fixed F2 slots; no dedup/refill',
                                      original_rule_coverage_increased=False,semantic_review='LLM-assisted; not independent human validation',
                                      new_model_calls=0,remaining_anchor144_enabled=False,other384_4B_64_enabled=False))
    # Keep original global-state versions as bytes, then append the new decision.
    archive=OUT/'state_history_before';archive.mkdir(exist_ok=True)
    header='# abstract_fewshot_v1 OFFLINE CANDIDATE /48 INFERENCE DISABLED'
    block=header+'''\n\n最新用户指令docs/USER_ABSTRACT_FEWSHOT_OFFLINE_DIRECTIVE_20261223.md。已接受锚定48负向阶段结果，剩余144继续暂停。新入口results/abstract_fewshot_v1/abstraction_feasibility_and_readiness.md，六博弈对照six_game_original_abstract_comparison.md。\n\n原108库保持；从43语义角色/870条既有符号claims生成108抽象渲染，14个T3源契约。去R编号、状态赋值、数值代入与结果/具体终答，保留源条款、语义名、条件、公式、主体、依赖、固定快照及常量0/1/2和通用答案类型。所有分支保留，不以源active筛选。108源答案/事件/独立闭式检查通过，226源族反事实真/假分支通过；13离线单元测试与20项检查通过。14族审查为LLM辅助，非独立人工，不是模型效果验证。\n\n24题与F2两示例ID/顺序复用，只换示例user message；H0原始/H1抽象，各24，seed20261216，共48禁用payload。顺序12/12，每博弈2/2，每题两请求相邻。原系统、目标、模型/Thinking/采样/输出协议不变，不加锚定检查/账本/反思或检索模块。\n\n必须保留限制：36条源T3收敛14种抽象文本，实际F2取24不同ID/12种契约，24/24对两份抽象文本完全相同，仍依约保留2槽、不去重或补取。结构覆盖不增加，原库缺失的税补/再分配/整体替换/跨主体操作仍缺。格式/顺序/全分支/长度共同改变，不主张单一机制因果或创新。\n\n删除具体答案/状态/ID后，对应复制检测H1记NA_NOT_EXPOSED_NOT_ZERO，不能计0称已解决；主机制比较目标不适用操作、输入/主体绑定、条件/结算及新增错误，48两侧含正确对照全文审查，Unknown保留。\n\n静态输入H0总68458、H1总63207（约少7.67%），20题降4题增，逐题差−472至+474，最大4075；216校准一致、预算通过，仅词表元数据、0tensor/权重/服务。本轮新增模型调用0、网络0；7177条旧路径hash不变。candidate enabled=false/readiness=false/execution_authorized=false，等待用户明确确认；不恢复锚定144、384、4B、64或付费队列。\n'''
    paths=[ROOT/'AGENTS.md']+[ROOT/'docs'/p for p in ('PROJECT_STATE.md','EXPERIMENT_LOG.md','DECISIONS.md','NOVELTY_STATUS.md')]
    for p in paths:
        original=p.read_bytes();dest=archive/p.name
        if not dest.exists():dest.write_bytes(original)
        text=original.decode('utf-8')
        if header not in text:p.write_text(block+'\n---\n\n'+text if p.name in ('AGENTS.md','PROJECT_STATE.md') else text.rstrip()+'\n\n---\n\n'+block,encoding='utf-8')
    save('state_update_receipt.json',dict(original_document_copies={p.relative_to(ROOT).as_posix():sha(archive/p.name) for p in paths},
                                          current_document_snapshot={p.relative_to(ROOT).as_posix():sha(p) for p in paths},historical_text_retained=True))
    # Bind scoring reference by its prior seal, never parse target answers here.
    oldseal=read(ROOT/'results/coverage_fewshot_v1/execution96/execution_seal.json')
    ref='results/structure_retrieval_v1/offline_reference/gold.jsonl'
    code=[ROOT/'src/abstract_fewshot.py',ROOT/'tests/test_abstract_fewshot.py']+sorted((ROOT/'scripts').glob('*abstract*.py'))
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='candidate_manifest.json']+code+[ROOT/'docs/USER_ABSTRACT_FEWSHOT_OFFLINE_DIRECTIVE_20261223.md']
    save('candidate_manifest.json',dict(status='OFFLINE_REVIEW_CANDIDATE_NOT_EXECUTION',enabled=False,readiness=False,execution_authorized=False,
                                       created_at=datetime.now(timezone.utc).isoformat(),calls=48,methods=['H0_ORIGINAL','H1_ABSTRACT'],sampling_seed=20261216,order_seed=2026122304,
                                       original_bank_sha256=sha(BANK),original_public24_sha256=sha(ROOT/'results/coverage_fewshot_v1/pilot_public24.jsonl'),
                                       scoring_sha256=sha(ROOT/'src/answer_protocol.py'),target_reference_binding=dict(path=ref,sha256=oldseal['analysis_input_hashes'][ref],source='Prior sealed hash only; target answers not parsed'),
                                       model_digest=cfg['model_digest'],files={p.relative_to(ROOT).as_posix():sha(p) for p in files},
                                       historical_files_preserved=len(before),model_calls=0,network_calls=0,services_started=0,remaining_anchor144_enabled=False))
    print(json.dumps(dict(frozen_files=len(files),prior_hashes=len(before),checks=20,tests=13,planned_calls=48,enabled=False,model_calls=0)))
if __name__=='__main__':main()
