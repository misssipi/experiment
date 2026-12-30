"""Archive state-document versions and seal only the new offline48 analysis."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.analyze_target_anchor48 import OUT,RUN,read,sha,save
from scripts.anchor_execution_common import stamp
BLOCK='''# target_anchor_pilot_v1 PARTIAL48 ANALYSIS COMPLETE / REMAINING144 DISABLED

最新指令docs/USER_TARGET_ANCHOR48_ANALYSIS_DIRECTIVE_20261223.md：用户在48次暂停后明确要求先做本批分析，覆盖此前等待完整192再读Gold的条件。入口results/target_anchor_pilot_v1/analysis48_v1/partial48_experiment_report.md。

本批seed20261216、重复1、24题两方法，原G1 8/24（33.33%）、锚定6/24（25.00%）；2修复4退化、4双对14双错，差−8.33个百分点，题簇95%区间[−25.00,+4.17]pp。两侧协议各24/24，无截断。完整192终点未完成；两个seed差异与同seed重复一致性NA，不将48响应当48道独立题。

48份均对称全文LLM辅助复核（非独立人工），8份与此前已审原文逐字一致且目标/示例相同，复用证明另存；其余40份阅读全文。可见状态/数值/示例结算操作串用8→5，示例独有编号用于目标18→15；明确直接采纳示例终答0→1。复制Unknown错误响应12/16，不能将相等指纹4→3叫复制已减少。完整正确目标终答再被完整示例终答替换本批未确证，不称已消除。标签可重叠，含正确对照的非致命轨迹错误。

候选输入每题+67 Token，联合输出39696→21808、平均墙钟120.85→63.91秒；独立Thinking Token仍NA。原G1先运行21对、候选先3对，过滤子集保留冻结相对顺序但自身不平衡；记录实际cache，不作缓存/时间因果归因。历史同payload G1的11→8仅作跨运行诊断，不充当冻结重复2。

当前候选不据本批晋级、不替代原G1，原G1仅候选基线；完整192门槛待定，不作完整实验最终No-Go，不挑seed或按结果修提示。剩余144仍冻结禁用，不自动恢复；原384/4B/64及旧付费队列关闭。原48 raw/配置/哈希不改，89直接保护路径与6770历史路径一致。语义复核、评分及研究决策均独立sidecar，新增实验模型调用0、网络0、服务启动0。共享规则族/近重复、曝光开发集、小样本与单次运行限制保留，无独立最终验证或创新结论。
'''
def main():
    assert read(OUT/'offline_validation.json')['passed']==17
    assert not read(RUN/'execution_authorization.json')['enabled']
    assert all(sha(ROOT/p)==h for p,h in read(OUT/'source_snapshot_before.json').items())
    archive=OUT/'state_history_before';archive.mkdir(exist_ok=True)
    paths=[ROOT/'AGENTS.md']+[ROOT/'docs'/p for p in ('PROJECT_STATE.md','EXPERIMENT_LOG.md','DECISIONS.md','NOVELTY_STATUS.md')]
    for p in paths:
        old=p.read_text(encoding='utf-8');dest=archive/p.name
        if not dest.exists():dest.write_bytes(p.read_bytes())
        if BLOCK.splitlines()[0] in old:continue
        p.write_text(BLOCK+'\n---\n\n'+old if p.name in ('AGENTS.md','PROJECT_STATE.md') else old.rstrip()+'\n\n---\n\n'+BLOCK,encoding='utf-8')
    save('state_update_receipt.json',dict(original_document_copies={p.relative_to(ROOT).as_posix():sha(archive/p.name) for p in paths},
                                          current_document_snapshot={p.relative_to(ROOT).as_posix():sha(p) for p in paths},historical_text_retained=True))
    save('analysis_completion.json',dict(status='PARTIAL48_OFFLINE_ANALYSIS_COMPLETE',completed_at=stamp(),responses_analyzed=48,questions=24,
                                         model_sampling_seed=20261216,repetition=1,scored_reference_records=24,
                                         full_symmetric_reviews=48,exact_prior_review_reuses=8,semantic_review='LLM-assisted; NOT independent human validation',
                                         original_execution_files_unchanged=True,new_experimental_model_calls=0,services_started=0,network_calls=0,
                                         remaining144_enabled=False,automatic_resume=False,full192_endpoint_complete=False))
    scripts=[ROOT/'scripts'/n for n in ('analyze_target_anchor48.py','report_target_anchor48.py','closeout_target_anchor48_analysis.py')]
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='analysis_manifest.json']+scripts+[ROOT/'docs/USER_TARGET_ANCHOR48_ANALYSIS_DIRECTIVE_20261223.md']
    save('analysis_manifest.json',dict(created_at=stamp(),status='SEALED_PARTIAL48_ANALYSIS_REMAINING144_DISABLED',
                                       files={p.relative_to(ROOT).as_posix():sha(p) for p in files},
                                       parent_execution_manifest_sha256=sha(RUN/'final_result_manifest.json'),
                                       parent_execution_seal_sha256=sha(RUN/'execution_seal.json'),new_model_calls=0,services_started=0,
                                       original_raw_responses_retained=True,remaining144_enabled=False))
    print(json.dumps(dict(sealed_files=len(files),analyzed=48,new_model_calls=0),ensure_ascii=False))
if __name__=='__main__':main()
