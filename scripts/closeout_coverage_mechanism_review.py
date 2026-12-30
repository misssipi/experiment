"""Archive current state documents, append latest offline decision and seal sidecar."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.review_coverage_mechanisms import OUT,read,sha,dump

BLOCK='''# 2026-12-23 coverage_mechanism_review_v1 OFFLINE COMPLETE / NEW INFERENCE DISABLED

最新用户指令docs/USER_COVERAGE_MECHANISM_OFFLINE_DIRECTIVE_20261223.md。入口results/coverage_mechanism_review_v1/mechanism_analysis_report.md。固定144覆盖库与F3暂缓，原108库+F2的G1仅为候选基线；旧96次准确率/评分不改。

G1/G2/G3共72份统一宽筛，38份疑似全部闭合，加其他退化/正确对照共48份全文LLM辅助复核（非独立人工），覆盖全部14份跨博弈响应和7道退化两端；其余11错/13对未追加完整语义结论。原20份完整示例答案相等：7明确终答采纳、8状态/数值串用、5其他错误且复制Unknown；3份出现完整正确目标候选后改示例答案，仅2目标且含同message重复，不证明稳定正确理解。补充发现5份非完整答案相等的来源串用。

G1→G2七退化中3题实际payload/seed/options完全相同（auction-g07、PD-g07、ultimatum-g01），不能算扩库改变提示造成；另4题换示例，仍不能将单次差异作因果。原G2/G3同payload17题的2修复1退化也不归为F3收益。跨博弈14响应全错、同博弈58响应20对；长提示/复杂度/来源混杂，只作描述关联，正确对照完整保留。

证据支持离线准备单一边界标记+目标范围声明候选，原108库、F2两个示例ID/顺序、系统提示、输出协议和评分不变；不加账本/反思/检索改造。候选每题+67输入Token、最大4142，词表元数据校准96/96；无权重加载或服务。

待用户另行确认的建议为24题×原G1/候选×两个共同seed(20261216、20261223)×每seed两重复=192调用，题内8格顺序平衡、以24题为分析簇。仅两个seed各一次的96设计不能估计同seed波动。当前proposal enabled=false、execution_authorized=false；没有新执行器，未获新调用授权，不复用旧96授权。

本轮模型调用0、网络0、服务启动0；190保护源、原冻结manifest和6535历史结果hash保持。全部原始响应/评分保留，语义笔记独立sidecar。原384、4B、64控制及付费队列仍关闭，等待用户下一步。共享规则族、已曝光开发集、小样本、额外提示Token和近重复限制保留，无独立最终验证/创新结论。
'''

def main():
    archive=OUT/'state_history_before';archive.mkdir(exist_ok=True)
    paths=[ROOT/'AGENTS.md']+[ROOT/'docs'/n for n in ('PROJECT_STATE.md','EXPERIMENT_LOG.md','DECISIONS.md','NOVELTY_STATUS.md')]
    for p in paths:
        dest=archive/p.name
        if not dest.exists():dest.write_bytes(p.read_bytes())
        old=p.read_text(encoding='utf-8')
        if BLOCK.splitlines()[0] in old:continue
        if p.name in ('AGENTS.md','PROJECT_STATE.md'):p.write_text(BLOCK+'\n---\n\n'+old,encoding='utf-8')
        else:p.write_text(old.rstrip()+'\n\n---\n\n'+BLOCK,encoding='utf-8')
    dump('research_decision.json',dict(decision='PAUSE_FIXED_COVERAGE_AND_F3_RETAIN_ORIGINAL_G1_AS_CANDIDATE',
                                      lightweight_prompt_candidate='TARGET_SCOPE_BOUNDARIES_ONLY',candidate_effectiveness='UNTESTED',
                                      review='LLM-assisted; not independent human validation',
                                      new_model_calls=0,network_calls=0,services_started=0,
                                      proposed_calls=192,common_seeds=[20261216,20261223],within_seed_repetitions=2,
                                      execution_enabled=False,execution_authorized=False,
                                      historical384_enabled=False,model4B_enabled=False,bookkeeping64_enabled=False))
    dump('state_document_update_receipt.json',dict(original_copies={p.relative_to(ROOT).as_posix():sha(archive/p.name) for p in paths},
                                                   current_files={p.relative_to(ROOT).as_posix():sha(p) for p in paths},prior_text_preserved=True))
    # Original result tree is still immutable after all sidecar/report work.
    snapshot=read(OUT/'source_snapshot_before.json');assert all(sha(ROOT/p)==h for p,h in snapshot.items())
    scripts=[ROOT/'scripts'/n for n in ('review_coverage_mechanisms.py','report_coverage_mechanisms.py','prepare_target_anchor_candidate.py','closeout_coverage_mechanism_review.py')]
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='review_manifest.json']+scripts+[ROOT/'docs/USER_COVERAGE_MECHANISM_OFFLINE_DIRECTIVE_20261223.md']
    dump('review_manifest.json',dict(status='OFFLINE_REVIEW_COMPLETE_NEW_EXECUTION_DISABLED',files={p.relative_to(ROOT).as_posix():sha(p) for p in files},
                                    prior_protected_sources=len(snapshot),prior_sources_unchanged=True,model_calls=0,services_started=0,network_calls=0,
                                    review_type='LLM-assisted; NOT independent human validation',next_action='Wait for separate user decision; no inference'))
    print(json.dumps(dict(sealed=len(files),protected=len(snapshot),calls=0),ensure_ascii=False))

if __name__=='__main__':main()
