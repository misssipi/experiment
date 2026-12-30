"""Public-only request planning. No dotenv read, client import, or network capability."""
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase1_protocol import messages,PROMPT_VERSION

def prepare():
    source=ROOT/'data/phase1_development/samples.jsonl'
    samples=[json.loads(s) for s in source.read_text(encoding='utf-8').splitlines()]
    selected=[r for r in samples if r['wording_id']=='canonical' and r['group_id'].endswith('-s'+r['rule_template_id'].rsplit('v',1)[1])]
    requests=[{'sample_id':r['sample_id'],'group_id':r['group_id'],'method':method,'prompt_version':PROMPT_VERSION,
               'messages':messages(r,method)} for r in selected for method in ('direct','step_by_step')]
    output=ROOT/'configs/phase1_pilot_requests.jsonl'
    output.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in requests),encoding='utf-8')
    # Conservative UTF8 byte proxy, not measured tokenization. Current verified highest tier.
    bound=sum((Decimal(len(json.dumps(r['messages'],ensure_ascii=False).encode())+8192)*Decimal('1.2')+Decimal(2048)*Decimal('4.8'))/1000000 for r in requests)
    plan={'phase':'phase1_pilot','authorization_status':'pending_new_explicit_budget','enabled':False,
          'data_version':samples[0]['dataset_version'],'dataset_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
          'request_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'model':'qwen3.7-flash-2026-07-15',
          'methods':['direct','step_by_step'],'native_schema':False,'enable_thinking':False,
          'temperature':0,'max_tokens':2048,'seed':'dataset=20261213; API seed unsupported/unverified',
          'samples':len(selected),'groups':len({r['group_id'] for r in selected}),'normal_calls':len(requests),'proposed_attempt_cap':160,
          'proposed_cost_cap_cny':'5','serial_rpm':6,'estimated_reservation_without_retry_cny':str(bound),
          'price_basis':'official model page rechecked 2026-12-13: highest-tier 1.2/4.8 CNY per million input/output',
          'price_source':'https://platform.qianwenai.com/docs/models/qwen3-7-flash',
          'not_a_formal_test':True,'other_model_families':'No credentials/budget; not silently replaced by multiple Qwen prompts',
          'factors_confounded':'game/template/numeric state are not fully crossed; not a controlled complexity experiment'}
    (ROOT/'configs/phase1_pilot_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(plan,ensure_ascii=False,indent=2));return plan
if __name__=='__main__':prepare()
