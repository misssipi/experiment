"""Final presentation clarification; parent sealed analysis remains unchanged."""
import json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.coverage_execution_common import read,jl,sha,stamp,atomic
RUN=ROOT/'results/atomic_rule_knowledge_v11/execution72';PARENT=RUN/'analysis';OUT=RUN/'analysis_final'
def main():
    assert not OUT.exists(),'Final analysis exists; no overwrite'
    parent=read(PARENT/'analysis_seal.json');assert all(sha(ROOT/n)==h for n,h in parent['files'].items())
    assert all(sha(ROOT/n)==h for n,h in parent['code'].items())
    OUT.mkdir()
    for p in PARENT.iterdir():
        if p.is_file() and p.name!='analysis_seal.json':shutil.copyfile(p,OUT/p.name)
    report=OUT/'error_mechanism_report.md';text=report.read_text(encoding='utf8')
    text=text.replace('| source_numeric_binding | 0 | 3 | 0 |','| source_numeric_binding | NA（未暴露） | 3 | NA（未暴露） |')
    text=text.replace('| source_answer_adoption | 0 | 2 | 0 |','| source_answer_adoption | NA（未暴露） | 2 | NA（未暴露） |')
    text=text.replace('| knowledge_matched_but_execution_omission | 0 | 0 | 17 |','| knowledge_matched_but_execution_omission | NA | NA | 17 |')
    text=text.replace('| knowledge_representation_missing | 0 | 0 | 0 |','| knowledge_representation_missing（单一缺失根因） | NA | NA | Unknown |')
    report.write_text(text+'\n未暴露的复制类字段以NA显示，不以0称复制已消除。knowledge_representation_missing没有被单独确认为完整根因，不能用0表示知识完备。Unknown行的数字只是已标记的特定轨迹断点计数；所有方法因果仍Unknown。\n',encoding='utf8')
    counts=read(OUT/'mechanism_counts.json')
    for d in counts['counts'].values():
        for m in ('B0','M'):
            for k in ('source_numeric_binding','source_answer_adoption'):d[m][k]=None
        for m in ('B0','B1'):
            for k in ('knowledge_matched_but_execution_omission','knowledge_representation_missing'):d[m][k]=None
        d['M']['knowledge_representation_missing']=None
    counts['missing_value_semantics']='Source copying unexposed in B0/M: NA_NOT_EXPOSED_NOT_ZERO; knowledge single missing root cause: Unknown, not verified absence.'
    atomic(OUT/'mechanism_counts.json',counts)
    p=OUT/'token_time_cache_report.md';p.write_text(p.read_text(encoding='utf8').replace('分析前只读进程/监听核查','封存报告前只读进程/监听核查'),encoding='utf8')
    perf=read(OUT/'performance_by_stratum.json');rows=jl(OUT/'scored_rows.jsonl');reviews=jl(OUT/'semantic_reviews72.jsonl')
    assert len(rows)==len(reviews)==72
    for m in ('B0','B1','M'):
        assert perf['all24'][m]['correct']==perf['enhanced20'][m]['correct']+perf['abstain4'][m]['correct']
        assert perf['all24'][m]['n']==24 and perf['enhanced20'][m]['n']==20 and perf['abstain4'][m]['n']==4
    assert read(OUT/'research_decision.json')['required_M_correct']==8
    assert read(OUT/'research_decision.json')['actual_M_correct']==4
    assert not read(RUN/'execution_authorization.json')['enabled']
    assert read(RUN/'runtime_shutdown.json')['stopped']
    assert sum(r['truncated'] for r in rows)==1 and sum(not r['protocol_valid'] for r in rows)==1
    snapshot=read(PARENT/'preservation_before_analysis.json');assert all(sha(ROOT/n)==h for n,h in snapshot.items())
    atomic(OUT/'finalization_receipt.json',dict(at=stamp(),parent_analysis_sha256=sha(PARENT/'analysis_seal.json'),parent_preserved=True,changes='Presentation only: unexposed copy NA, knowledge-missing single root cause Unknown, timing wording; scored rows, pairs, manual observations and raw unchanged',scored_rows_sha256=sha(OUT/'scored_rows.jsonl'),matches_parent_scores=sha(OUT/'scored_rows.jsonl')==sha(PARENT/'scored_rows.jsonl'),validation='72 exact spans, 24 reference checks, strata sum consistency, fixed gate8 vs actual4, one protocol failure, raw/history unchanged',new_model_calls=0,new_network_calls=0,services_started=0))
    atomic(OUT/'analysis_seal.json',dict(at=stamp(),parent_analysis_seal_sha256=sha(PARENT/'analysis_seal.json'),files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.iterdir() if p.is_file()},code_sha256=sha(Path(__file__)),protected_inputs=len(snapshot),all_input_hashes_unchanged=True,execution_authorized=False,other_queues_enabled=False))
    agent=ROOT/'AGENTS.md';old=agent.read_bytes();(OUT/'AGENTS_before_closeout.md').write_bytes(old)
    block='# atomic_rule_knowledge_v11 ANALYSIS COMPLETE72 / NO EXPANSION\n\n最新指令docs/USER_ATOMIC72_ANALYSIS_DIRECTIVE_20261224.md。入口results/atomic_rule_knowledge_v11/execution72/analysis_final/experiment_report.md。72真实调用已完整关闭；B0/B1/M全24题5/6/4，增强20题4/5/3，弃配4题1/1/1。M-B0修复1/退化2，M-B1修复2/退化4；M须至少8/24而仅4，新增1次8192截断/空终答，当前候选扩大No-Go。72份含正确对照对称全文LLM辅助审查，非独立人工；16份M错误可见已表示步骤未执行/组合，阈值别名歧义、基础算法未展开与执行遗漏分开，因果Unknown。未暴露复制NA非0，弃配同输入差异不归因知识。实际输入26203/68172/34454，联合输出35500/41916/35234，均时71.49/121.18/83.44秒；独立Thinking Token NA。raw/候选/原统计门及历史hash保留，分析新增模型/网络/服务0；执行授权关闭，旧144、384、4B、64及付费队列不恢复，等待下一步指令。\n\n---\n\n'
    agent.write_bytes(block.encode('utf8')+old)
    atomic(OUT/'state_update_receipt.json',dict(agents_path='AGENTS.md',old_sha256=sha(OUT/'AGENTS_before_closeout.md'),new_sha256=sha(agent),previous_bytes_preserved_as_suffix=agent.read_bytes().endswith(old),analysis_seal_sha256=sha(OUT/'analysis_seal.json')))
    print(json.dumps(dict(report=(OUT/'experiment_report.md').as_posix(),final_seal=sha(OUT/'analysis_seal.json'),protected_inputs=len(snapshot),new_model_calls=0)))
if __name__=='__main__':main()
