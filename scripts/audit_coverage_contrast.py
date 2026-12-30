"""Non-mutating supplement to the sealed pilot: actual method separation."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/coverage_fewshot_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
    if (OUT/'contrast_addendum_manifest.json').exists():raise SystemExit('Addendum already sealed')
    jobs=[json.loads(x) for x in (OUT/'pilot_jobs_frozen_disabled.jsonl').read_text(encoding='utf8').splitlines()];byid={}
    for j in jobs:byid.setdefault(j['sample_id'],{})[j['method']]=j
    rows=[]
    for sid,groups in byid.items():
        a=groups['G2'];b=groups['G3'];rows.append(dict(sample_id=sid,G2_example_ids=a['example_ids'],G3_example_ids=b['example_ids'],set_changed=set(a['example_ids'])!=set(b['example_ids']),order_or_pair_changed=a['example_ids']!=b['example_ids'],payload_identical=a['payload']==b['payload']))
    summary=dict(total=24,set_changed=sum(r['set_changed'] for r in rows),order_only=sum(r['order_or_pair_changed'] and not r['set_changed'] for r in rows),identical_payloads=sum(r['payload_identical'] for r in rows),formal_jobs_retained=96,panel_reselected=False,bank_expanded_further=False,model_calls=0,details=rows)
    assert (summary['set_changed'],summary['order_only'],summary['identical_payloads'])==(6,1,17)
    write('retrieval_contrast_addendum.json',summary)
    text='''# 冻结补充：G2/G3方法区分度

固定24题中，G2/G3有17题完整payload相同；6题更换示例集合，1题仅示例顺序不同。因此，结构检索额外收益的实际提示差异只在7题存在，不能把24题全部称为24个不同提示的机制比较。

按用户要求保留四组96次预实验任务，包括这些相同payload；本轮不自动合并调用、不改选题、不扩大示例库、不调权重。将来即便执行，同payload任务也是同方法输入的重复，不能把其输出差异直接归为F3效果；采样seed相同也不把未来实际响应预先假定为完全一致。

G2−G1仍是本轮主要库增强比较。G3−G2应报告完整24题的固定主口径，同时把6道集合变化、1道仅顺序变化和17道相同payload作预先标记的诊断分层；后者样本过少，不作独立确认性检验。不能观察结果后挑7题改写主要终点。

本补充不修改已封存的主清单、payload、配置或研究决策。独立sidecar manifest绑定主freeze_manifest及任务文件hash。整体候选仍禁用，等待用户审阅示例及明确确认。
'''
    (OUT/'retrieval_contrast_addendum.md').write_text(text,encoding='utf8')
    write('contrast_addendum_manifest.json',dict(parent_freeze_sha256=sha(OUT/'freeze_manifest.json'),jobs_sha256=sha(OUT/'pilot_jobs_frozen_disabled.jsonl'),files={p:sha(ROOT/p) for p in ['scripts/audit_coverage_contrast.py','results/coverage_fewshot_v1/retrieval_contrast_addendum.json','results/coverage_fewshot_v1/retrieval_contrast_addendum.md']},enabled=False,model_calls=0))
    print(json.dumps({k:v for k,v in summary.items() if k!='details'},ensure_ascii=False))
if __name__=='__main__':main()
