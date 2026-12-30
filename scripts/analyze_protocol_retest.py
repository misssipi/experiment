"""Offline v3 retest scores. Does not call any model or read API credentials."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.score_protocol_v3 import score

def read(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def main():
    samples=read('configs/protocol_retest_v3/samples.jsonl');oldgold={r['sample_id']:r for r in read('data/private_gold/phase1_development_v04.jsonl')};gold=[]
    for r in samples:
        g=dict(oldgold[r['source_sample_id']]);a=g['answer'];g.update(sample_id=r['sample_id'],answer=a['rule_ids'] if r['task_type']=='identification' else a['active'] if r['task_type']=='condition' else a['value'] if r['task_type']=='single' else a);gold.append(g)
    results={};complete=True;monitor_agreement=True;truncations=0
    for method in ('direct','step_by_step'):
        path=ROOT/f'results/protocol_retest_v3_raw/{method}.jsonl'
        if not path.exists():raise SystemExit('Retest has no real response file; report remains pending.')
        predictions=read(str(path.relative_to(ROOT)));result=score(samples,predictions,gold);results[method]=result
        if len(predictions)!=24:complete=False
        byid={r['sample_id']:r for r in result['rows']}
        for r in predictions:
            if byid[r['sample_id']]['protocol_valid']!=r['monitor']['protocol_valid']:monitor_agreement=False
            truncations+=int(r.get('finish_reason')=='length')
    compliant={m:round(r['summary']['protocol_compliance']*24) for m,r in results.items()};passed=complete and sum(compliant.values())>=46 and min(compliant.values())>=23 and monitor_agreement and not truncations
    # Repeated failures in a task across both settings are an explicit systemic
    # gate, even if an overall average could hide them.
    failed_by_task={t:sum(not r['protocol_valid'] for result in results.values() for r in result['rows'] if r['task_type']==t) for t in ('identification','condition','single','combined')}
    if any(n>=2 for n in failed_by_task.values()):passed=False
    out=ROOT/'results/protocol_retest_v3';out.mkdir(exist_ok=True)
    cost=json.loads((ROOT/'results/protocol_retest_v3_raw/cost_report.json').read_text(encoding='utf-8'))
    report=dict(complete=complete,gate_passed=passed,compliant_by_method=compliant,monitor_offline_agreement=monitor_agreement,truncations=truncations,failed_by_task=failed_by_task,methods={m:r['summary'] for m,r in results.items()},cost=cost,interpretation='Real protocol test only; changed prompts/background confound old/new score comparisons, no universal cross-model reliability proof')
    for m,r in results.items():(out/(m+'_scores.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'docs/protocol_retest_results.md').write_text('# 真实协议复测结果\n\n```json\n'+json.dumps(report,ensure_ascii=False,indent=2)+'\n```\n\n原始响应位于results/protocol_retest_v3_raw，未替代旧v0.4严格成绩。费用为保守估算而非服务商账单。\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
