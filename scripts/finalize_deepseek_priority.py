"""Publish DS-only completion and cumulative project accounting; no network/Gold."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
from zoneinfo import ZoneInfo
import json, shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/deepseek_priority_v1'


def main():
    def read(path):
        return json.loads(path.read_text(encoding='utf-8'))

    info = read(OUT / 'completion_audit.json')
    if not info.get('complete') or not info.get('analysis_completed') or not info.get('Gold_read'):
        raise ValueError('Complete independent analysis required before completion publication')
    summary = read(OUT / 'scored/summary.json')
    policy = read(ROOT / 'configs/deepseek_priority_v1/plan.json')
    ledger = read(OUT / 'analysis_inputs/raw/cost_report.json')
    charged = sum((D(v['conservative_occupancy_cny']) for v in ledger['providers'].values()), D(0))
    stamp = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(timespec='seconds')
    metrics = ['| 提示 | 核心三任务等权SAA | 总体SAA | PC | E2E |', '|---|---:|---:|---:|---:|']
    for cell, values in sorted(summary['methods'].items()):
        s = values['summary']
        metrics.append('| '+cell.split('|')[1]+' | '+' | '.join(f'{v:.2%}' for v in (
            values['primary_core_task_macro_semantic_accuracy'], s['semantic_answer_accuracy'],
            s['protocol_compliance'], s['end_to_end_accuracy']))+' |')
    body = f'''# DeepSeek官方全量采集及独立离线分析完成

完成核验时间：{stamp}。官方DeepSeek共2098/2098份真实正式响应，Direct与分步各1049份；复用14份，新增{info['new']}份。千问本阶段调用0，Qwen/GLM/Kimi尚余4036份，完整A四模型6294份尚未完成，任务书第4项仍不作最终验收。Benchmark、Prompt、参数及冻结评分规则未改变。

{chr(10).join(metrics)}

本阶段实际模型尝试{info['model_attempts']}次、余额GET {info['metadata_GET']}次、合计HTTP {info['http_attempts']}次（包含原先已使用的1次GET，未重置历史次数）。全部2098份输入Token {info['input_tokens']}、输出Token {info['output_tokens']}。新增本项目模型Token理论费用{info['new_theoretical_model_fee_cny']}元，含复用14份的DS理论费用合计{info['full_DS_theoretical_fee_cny']}元。本次未取得项目专属账单，不将Token理论费用冒充实际发票金额。

采集窗口共享账户余额{info['model_window_start_account_balance_cny']}→{info['last_account_balance_cny']}元，净下降{info['shared_account_net_decrease_cny']}元。它包含其他项目消费，不作为本项目费用；历史83.66/17.91元等变化继续保留独立审计，不声称逐笔精确归因。最新余额为最后已授权GET的观察值，非持续实时值。

本项目累计正式理论/必要上界及未知失败预留占款{D(policy['history_formal_cny'])+charged}元（帽145），累计第一阶段{D(policy['history_stage_cny'])+charged}元（帽150），本阶段占款{charged}元（DS子帽100）。未知失败预留没有无依据释放；共享账户变化没有重复计入项目预算。单次成功临时预留已按实际Token结算。

独立本地评分在2098份全部采集后读取冻结Gold，未调用外部API。统计数据位于results/deepseek_priority_v1/scored与analysis，图表和绘图原数据位于figures/deepseek_priority_v1，绘图代码为scripts/plot_deepseek_priority.py。完整284组对照、模板聚类95%区间、配对效应、复杂度与ID/OOD、真实错误病例和DS单模型瓶颈报告已生成。完整A的8项Holm族尚未齐全，单模型原始p不充当完整族确认性结论。

后续保持千问队列关闭及已有结果冻结，等待后续千问执行安排；不在正式题上开发/调优/选择增强方法。第二阶段仅保留条件性候选，不实施CGPR，不进行付费LLM分类。DS单模型发现不宣称为跨模型共性。
'''
    names = ['AGENTS.md', 'docs/PROJECT_STATE.md', 'docs/PHASE1_STATUS.md', 'docs/EXPERIMENT_LOG.md',
             'docs/NEXT_STEPS.md', 'docs/DECISIONS.md', 'docs/deepseek_formal_execution_report.md']
    for name in names:
        path = ROOT / name
        old = path.read_text(encoding='utf-8') if path.exists() else ''
        if old.startswith(body.splitlines()[0]):
            continue
        backup = ROOT / 'docs/archive/deepseek_complete_20261214' / name
        backup.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and not backup.exists():
            shutil.copy2(path, backup)
        path.write_text(body+'\n---\n\n'+old, encoding='utf-8')
    (OUT / 'completion_publication.json').write_text(json.dumps(dict(
        published_at=stamp, ds_complete=True, full_A_complete=False, task4_accepted=False,
        formal_project_occupancy_cny=str(D(policy['history_formal_cny'])+charged),
        stage_project_occupancy_cny=str(D(policy['history_stage_cny'])+charged),
        qianwen_remaining=4036, documents=names), ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
