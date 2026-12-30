"""Deterministic all-rules heuristic, NOT a model and NOT an LLM response."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.score_phase1 import score

def main():
    read=lambda p:[json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
    public=[r for r in read(ROOT/'data/phase1_development/samples.jsonl') if r['task_type']=='identification' and r['wording_id']=='canonical']
    ids={r['sample_id'] for r in public}; gold=[r for r in read(ROOT/'data/private_gold/phase1_development.jsonl') if r['sample_id'] in ids]
    predictions=[{'sample_id':r['sample_id'],'response_text':json.dumps({'answer':{'rule_ids':[k['rule_id'] for k in r['natural_language_rules']]}}),
                  'provenance':'deterministic_all_rules_heuristic_NOT_LLM'} for r in public]
    result=score(predictions,gold)
    report={'experiment_kind':'deterministic_dataset_shortcut_audit_NOT_LLM','calls':0,'api_cost':'0','canonical_only':True,
            'summary':result['summary'],'identification_metrics':result['by_task']['identification'],
            'interpretation':'All-block cases require no selection; report selective applicability separately and add source/subject diagnostics before formal freeze.'}
    path=ROOT/'results/phase1_data_audit/all_rules_heuristic.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
