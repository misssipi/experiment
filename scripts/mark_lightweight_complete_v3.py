"""Final offline receipt, with explicit partial-scope accounting."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_screening_v3'
def main():
    receipt=json.loads((OUT/'delivery_receipt.json').read_text(encoding='utf-8'))
    for name,digest in receipt['hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    count=json.loads((OUT/'all_cohort_accounting.json').read_text(encoding='utf-8'))
    assert count['distinct_successful_local_generations_across_cohorts']==895
    note='''## 2026-12-16 收尾核对与账目补记

本阶段已停止模型调用并完成离线审计，交付范围为三模型共同36题（216响应）及两模型共同12个解耦实例。原4B完整72题/24实例矩阵未完成，不标记全量验收。六报告在docs，十项回答见algorithm_design_evidence.md。

共同分析涉及354个不同缓存键的成功生成，早期收尾记录353漏计了一份从比较表外复用的响应，已在结果及报告修正。整个v1/v2/v3阶段按缓存键去重共895份成功本地生成，另有2份中断未保存响应；已保存生成时间合计约119.47分钟。付费API及余额查询均0。数据与源代码未改；两份服务日志通过旧哈希前缀验证为仅追加。

结论：1.7B仅为当前配置下的工程候选，两模型均未达到可靠转换及正增益门。局部转换没有提高最终收益准确率；4B存在17/72截断。下一步先做新的开发样本上的解码/接口兼容诊断，再决定增强机制；不实施完整CGPR，不宣称达到强模型。完整收尾见results/lightweight_screening_v3/all_complete.json。

'''
    for name in ('docs/PROJECT_STATE.md','docs/EXPERIMENT_LOG.md'):
        p=ROOT/name;s=p.read_text(encoding='utf-8')
        if not s.startswith(note.splitlines()[0]):p.write_text(note+s,encoding='utf-8')
    (OUT/'all_complete.json').write_text(json.dumps({'completed':True,'scope':'balanced36-question12-instance subset','original_full_4B_matrix_complete':False,'offline_audit_passed':True,'all_cohort_accounting':count,'report_hashes_verified':True,'new_paid_calls':0},indent=2),encoding='utf-8')
    print('Balanced-subset delivery and audit complete. No further inference scheduled.')
if __name__=='__main__':main()
