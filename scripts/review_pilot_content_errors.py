"""Same-Agent source-grounded review of post-hoc content mismatches; not a new run."""
from collections import Counter
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'results/phase1_pilot_v04'

MANUAL={
 'p04-prisoners_dilemma-v1-s4-identification':dict(labels=['B_rule_identification','D_payoff_subject_scope'],
     quote='这是B的基础矩阵收益项',finding='Response calls K01 a B payoff rule; source K01 is A base CC payoff. Both CC predicates are true, so this is observed recipient binding, not an arithmetic mistake.',confidence='high_visible_subject_mismatch'),
 'p04-prisoners_dilemma-v1-s5-single':dict(labels=['L_input_value_binding'],quote='已知P=8',
     finding='Input P=3 and R=8. Response selects the correct DD rule/formula P, then states P=8. This supports a visible value-binding error, not a pure arithmetic error or proof of classical-game-memory interference.',confidence='high_visible_input_mismatch'),
 'p04-dictator-v1-s5-identification':dict(labels=['B_rule_identification','K_cause_uncertain'],quote='K32规定B初始资源为0且不额外记收益项',
     finding='K32 is nominally the A endowment atom but also describes B zero initial resources. Gold excludes it for B under the direct-ledger convention. Mark task-boundary/zero-term sensitivity for independent review rather than a confirmed general game-understanding failure.',confidence='medium_task_definition_sensitive',quality_flag='mixed context clause in an intended single-recipient atom; review v0.4 source wording'),
 'p04-auction-v0-s0-combined':dict(labels=['L_input_field_binding','D_payoff_subject_scope'],quote='bidC=6',
     finding='Input bidC=0 while valueC=6. Response states bidC=6 and awards the item to C. The visible trace supports input-field confusion and downstream recipient error. It does not show a pure subtraction error.',confidence='high_visible_input_mismatch')
}

def main():
    queue=[json.loads(x) for x in (OUT/'content_review_queue.jsonl').read_text(encoding='utf-8').splitlines()]
    annotations=json.loads((ROOT/'data/private_gold/phase1_v04_template_annotations.json').read_text(encoding='utf-8'))
    bytemplate={t['template_id']:t for t in annotations};rows=[]
    for r in queue:
        labels=['K_cause_uncertain'];evidence=[]
        if r['task_type']=='identification':
            labels.insert(0,'B_rule_identification');t=bytemplate[r['template']];byid={t['role_to_id'][x['role']]:x for x in t['rules']}
            target=__import__('re').search(r'目标参与者为([ABC])',r['question']).group(1)
            fp=set(r['normalized_answer']['rule_ids'])-set(r['expected']['rule_ids'])
            other=[x for x in fp if x in byid and byid[x]['target'] not in (target,None)]
            inactive=[x for x in fp if x in byid and byid[x]['target']==target]
            if other:labels.append('D_payoff_subject_scope');evidence.append('False-positive source rules credit/debit a different recipient: '+str(sorted(other)))
            if inactive:labels.append('C_condition_applicability');evidence.append('False-positive rules for target are inactive under the frozen effective-branch definition: '+str(sorted(inactive)))
        elif r['task_type']=='condition':labels.insert(0,'C_condition_truth');evidence.append('Boolean output contradicts the explicit predicate; latent cause not visible in a bare answer.')
        if r['method']=='step_by_step' and r['sample_id'] in MANUAL:
            manual=MANUAL[r['sample_id']];assert manual['quote'] in r['raw_response']
            labels=manual['labels'];evidence.append(manual['finding']);r['visible_evidence_quote']=manual['quote'];r['confidence']=manual['confidence']
            if 'quality_flag'in manual:r['quality_flag']=manual['quality_flag']
        r.update(error_types=sorted(set(labels)),annotation_evidence=evidence or ['Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.'],
                 annotation_provenance='same-Agent source review and deterministic source/ID comparison; no new LLM calls',independent_human_review=False,
                 diagnostic_only=True,primary_strict_scores_unchanged=True)
        rows.append(r)
    (OUT/'reviewed_content_errors.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    packet=['# 内容敏感性错误案例（事后格式适配，非主成绩）','','完整原响应保留；只有下面标明的可见证据支持标签。直接数字输出不强猜内部原因。','']
    for r in rows:
        packet += ['## '+r['sample_id']+' / '+r['method'],'',r['question'],'','状态：`'+json.dumps(r['state'],ensure_ascii=False)+'`','']
        packet += ['- '+x['rule_id']+'：'+x['text'] for x in r['rules']]
        packet += ['','Gold：`'+json.dumps(r['expected'],ensure_ascii=False)+'`','',
                   '事后适配输出：`'+json.dumps(r['normalized_answer'],ensure_ascii=False)+'`','',
                   '标签：'+', '.join(r['error_types']),'',*r['annotation_evidence'],'','```text',r['raw_response'],'```','']
    (ROOT/'docs/phase1_content_error_casebook.md').write_text('\n'.join(packet),encoding='utf-8')
    print(json.dumps({'errors':len(rows),'by_method':{m:dict(Counter(c for r in rows if r['method']==m for c in r['error_types'])) for m in ('direct','step_by_step')}},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
