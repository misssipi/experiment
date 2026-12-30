"""Offline observable-error annotation. Explicitly no independent-human claim."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.score_phase1 import score
from src.phase1_protocol import parse_response
from scripts.review_pilot_content_errors import MANUAL

def extract_final_answer(text):
    """Sensitivity-only recovery of the LAST answer JSON value. Never primary grading."""
    if not isinstance(text,str):return None
    pos=text.rfind('"answer"')
    if pos<0:return None
    colon=text.find(':',pos)
    if colon<0:return None
    try:
        suffix=text[colon+1:].lstrip()
        value,offset=json.JSONDecoder().raw_decode(suffix)
        strict=parse_response('{"answer":'+suffix[:offset]+'}')
        return value if isinstance(value,dict) and strict['protocol_valid'] else None
    except ValueError:return None

def main():
    folder=ROOT/'results/phase1_pilot_v04'
    queue=[json.loads(x) for x in (folder/'review_queue.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    ann=json.loads((ROOT/'data/private_gold/phase1_v04_template_annotations.json').read_text(encoding='utf-8'))
    ann={r['template_id']:r for r in ann}
    public={r['sample_id']:r for r in [json.loads(x) for x in (ROOT/'configs/phase1_pilot_v04/samples.jsonl').read_text(encoding='utf-8').splitlines()]}
    gold={r['sample_id']:r for r in [json.loads(x) for x in (ROOT/'data/private_gold/phase1_development_v04.jsonl').read_text(encoding='utf-8').splitlines()]}
    reviewed=[]
    for row in queue:
        labels=list(row['initial_error_types']); evidence=[];target=public[row['sample_id']]['target_participant']
        actual=row['actual_answer'];t=ann[row['template']];byid={t['role_to_id'][r['role']]:r for r in t['rules']}
        if 'A_output_protocol'in labels:
            recovered=extract_final_answer(row['raw_response'])
            if recovered is not None:
                fixture=[dict(sample_id=row['sample_id'],response_text=json.dumps({'answer':recovered}))]
                sensitivity=score(fixture,[gold[row['sample_id']]])
                row['format_recovery_sensitivity']={'answer':recovered,'correct':sensitivity['summary']['correct']==1,'not_primary_grade':True}
                evidence.append('Outer response invalid; a last answer object can be decoded separately. Strict score unchanged.')
        elif row['task']=='identification' and isinstance(actual,dict):
            pred=set(actual['rule_ids']);truth=set(row['expected_answer']['rule_ids'])
            other=[rid for rid in pred-truth if rid in byid and byid[rid]['target'] not in (None,target)]
            helpers=[rid for rid in pred-truth if rid in byid and byid[rid]['target'] is None]
            if other:
                labels.append('D_payoff_subject_scope');evidence.append(f'Observable false-positive rules {other} explicitly credit/debit another participant; target={target}. No claim about latent cause.')
            if helpers:evidence.append(f'False-positive helper-only rules {helpers}; task explicitly excludes helper rules.')
            evidence.append(f'False positives={sorted(pred-truth)}, missing={sorted(truth-pred)}')
        elif row['task']=='condition':evidence.append('Returned boolean contradicts the explicit source predicate under the provided state; no formula/arithmetic cause inferred.')
        if row['method']=='step_by_step' and row['sample_id'] in MANUAL:
            manual=MANUAL[row['sample_id']];assert manual['quote'] in row['raw_response']
            had_format='A_output_protocol'in labels
            labels=list(manual['labels'])+(['A_output_protocol'] if had_format else [])
            evidence.append(manual['finding']);row['visible_evidence_quote']=manual['quote']
            if 'quality_flag'in manual:row['quality_flag']=manual['quality_flag']
        row.update(error_types=sorted(set(labels)),annotation_evidence=evidence,annotation_method='deterministic visible-outcome classification + same-Agent source review; no extra model calls',
                   independently_adjudicated=False,attribution_confidence='high for output/selection mismatch; underlying cognitive cause uncertain')
        reviewed.append(row)
    (folder/'reviewed_errors.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in reviewed),encoding='utf-8')
    packet=['# 本轮真实错误审查包','','仅离线使用；包含Gold，不得发送为推理反馈。类别基于可见输出；K保留未确定原因。未进行独立人工裁决。','']
    for r in reviewed:
        packet += ['## '+r['sample_id']+' / '+r['method'],'',r['question'],'','状态：`'+json.dumps(r['state'],ensure_ascii=False)+'`','']
        packet += ['- '+s['rule_id']+'：'+s['text'] for s in r['source_rules']]
        packet += ['','Gold：`'+json.dumps(r['expected_answer'],ensure_ascii=False)+'`','',
                   '标签：'+', '.join(r['error_types']),'',*r['annotation_evidence'],'','原始输出：','', '```text',str(r['raw_response']),'```','']
    (ROOT/'docs/phase1_pilot_error_review_packet.md').write_text('\n'.join(packet),encoding='utf-8')
    print(json.dumps({'reviewed_wrong_responses':len(reviewed),'independent_human_review':False,'additional_model_calls':0},indent=2))
if __name__=='__main__':main()
