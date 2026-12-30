"""Private/offline inspection packet. This document must not be sent as model input."""
import json
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    rows=[json.loads(x) for x in (ROOT/'data/phase1_development/samples.jsonl').read_text(encoding='utf-8').splitlines()]
    gold={r['sample_id']:r for r in [json.loads(x) for x in (ROOT/'data/private_gold/phase1_development.jsonl').read_text(encoding='utf-8').splitlines()]}
    examples=[r for r in rows if r['wording_id']=='canonical' and '-s1-' in r['sample_id'] and r['task_type']=='combined']
    text=['# 离线审查包：18模板典型样例','',
          '包含私有答案与计算流水，只供质量审查；不是公开模型输入，不代表独立人员已复核。模板状态s1各取一例，所有规则/状态必须以JSONL为准。','']
    for r in examples:
        text.extend(['## '+r['rule_template_id'],'','状态：`'+json.dumps(r['game_state'],ensure_ascii=False)+'`',''])
        text.extend('- '+item['rule_id']+'：'+item['text'] for item in r['natural_language_rules'])
        text.extend(['','最终收益：`'+json.dumps(gold[r['sample_id']]['answer'],ensure_ascii=False)+'`','', '|主体|收益变动|来源|','|---|---|---|'])
        text.extend('|'+event['participant']+'|'+event['amount']+'|'+event['source']+'|' for event in gold[r['sample_id']]['gold_execution_trace'])
        text.append('')
    (ROOT/'docs/dataset_review_examples.md').write_text('\n'.join(text),encoding='utf-8')
    id_rows=[r for r in rows if r['wording_id']=='canonical' and r['task_type']=='identification']
    all_blocks=sum(len(gold[r['sample_id']]['answer']['rule_ids'])==len(r['natural_language_rules']) for r in id_rows)
    result={'canonical_identification_questions':len(id_rows),'all_blocks_selected_for_A':all_blocks,
            'not_all_blocks_selected_for_A':len(id_rows)-all_blocks,
            'number_of_applicable_A_blocks_distribution':dict(Counter(len(gold[r['sample_id']]['answer']['rule_ids']) for r in id_rows)),
            'independent_human_review':False,'warning':'All-block cases may support a shortcut; diagnose before formal freeze.'}
    (ROOT/'results/phase1_data_audit/identification_quality.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
