"""Freeze public development selection, 72 requests and prospective gate."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.task_answer_protocol import VERSION,messages
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def rows(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def write(p,x):(ROOT/p).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def lines(p,rs):(ROOT/p).write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rs),encoding='utf-8')
def main():
    folder=ROOT/'configs/cross_model_v4';folder.mkdir(exist_ok=True)
    if (ROOT/'results/cross_model_v4_raw/calls.sqlite3').exists():raise SystemExit('Real ledger exists; cannot re-prepare frozen inputs')
    old=rows('configs/protocol_confirmation_v31/samples.jsonl');candidate=rows('data/formal_candidate_v05/samples.jsonl');lookup={r['sample_id']:r for r in candidate}
    ids=['v05-public_goods-v3-s0-combined','v05-trust-v4-s0-identification','v05-ultimatum-v0-s0-subject','v05-prisoners_dilemma-v2-s0-single','v05-dictator-v2-s0-condition','v05-auction-v2-s0-combined']
    extra=[lookup[s] for s in ids];assert all(r['split']=='development' for r in old+extra)
    formal={r['sample_id'] for r in rows('configs/formal_v05/samples.jsonl')}
    assert not formal.intersection(r['sample_id'] for r in old+extra)
    samples=[dict(r,validation_origin='historical_dev_v04' if r in old else 'current_v05_development') for r in old+extra]
    assert len(samples)==12 and len({r['sample_id'] for r in samples})==12 and len({r['game_type'] for r in samples})==6
    registry=json.loads((ROOT/'configs/formal_v05/model_registry.json').read_text(encoding='utf-8'));requests=[]
    # Stage A consists of four first Direct requests, included in the same 72.
    for model in registry:
        r=samples[0];requests.append(dict(sample_id=r['sample_id'],model=model['model'],method='direct',stage='A',prompt_version=VERSION,messages=messages(r)))
    for model in registry:
        for method in (('direct','step_by_step') if model['family'] in ('Qwen','DeepSeek') else ('direct',)):
            for s in samples:
                if method=='direct' and s['sample_id']==samples[0]['sample_id']:continue
                requests.append(dict(sample_id=s['sample_id'],model=model['model'],method=method,stage='B',prompt_version=VERSION,messages=messages(s,method)))
    assert len(requests)==72
    lines('configs/cross_model_v4/samples.jsonl',samples);lines('configs/cross_model_v4/requests.jsonl',requests);write('configs/cross_model_v4/model_registry.json',registry)
    specification='''# 输出协议v4.0及前瞻工程验收（调用前固定）

所有模型/提示共用<<<ANSWER>>>与<<<END>>>；解释放在块前普通文本，块内为单个任务JSON值。严格合规要求起止各一次、顺序正确、块后只有空白、块内满足原v3 canonical类型；Direct指令要求无解释，但解析器和旧v3一样不将可选解释本身作为结构失败。重复块（即使相同）、单边标记、非法JSON、错类型或缺主体均不得猜补。

仅当完全没有任一标记时，保守语义提取允许整份回复是：(a)单个合法任务JSON值；(b)唯一完整json代码围栏包裹(a)；(c)整份合法JSON对象，恰含answer及可选字符串explanation，且answer本身满足原类型。三种都记协议不合规/规范化；不搜散落段落、不找最后答案、不修复转义或括号、不计算模型表达式、不用LLM或Gold提取。多个JSON值、含其他字段的包装或无法确定答案弃权。语义相等仍完全使用src/answer_protocol.py的canonical：ID集合排序、精确Fraction、布尔严格类型、全参与者映射、不舍入。Gold仅在离线评分。

必报：严格PC、合法答案提取率interpretable/n、不可解析率、SAA、E2E、归一化次数与类型；SAA和E2E分母均为12预定题，E2E还须严格PC。语义错不可用来阻塞协议冻结。

工程门：(1)六个模型×提示设置各≥11/12合法提取；(2)四模型有有效权限/结构/usage且模型身份与请求一致；(3)在线离线全量monitor字段完全相同，异常全部记录；(4)没有已知评分误接受/误拒绝；(5)同一模型在≥2个不同sample_id上出现相同任务类型不可解析视为系统性（跨提示去重样本，不把同题两次当两独立病例）；(6)所有未解析都有预定弃权处理。无严格PC数量下限，无语义准确率门槛。这是有限、相关开发样本的工程门，不是总体可靠性保证。

Stage A先四模型各第一道Direct（计入72），检查真实返回身份、鉴权、结构、usage及是否有reasoning_content/reasoning_tokens或显式think标签；参数统一temperature0/max_tokens2048/enable_thinking=false/native_schema=false，HTTP200不能证明服务器内部执行机制。接口/身份/usage/Thinking/length异常则停该模型，不换模型；其他模型可继续。Stage B对应通过模型完成其余清单；同一模型×提示连续3次不可解释则停该模型，以免无价值调用。绝不按语义是否正确停机。全局共享90尝试/5元两帽；网络失败保守预留、不把缓存当调用。每份原始响应/解析/配置/成本保存；未来正式120和6174次仍无授权。
'''
    (ROOT/'configs/cross_model_v4/protocol.md').write_text(specification,encoding='utf-8')
    plan=dict(phase='cross_model_protocol',enabled=False,authorization_status='user_approved',approval_record=dict(source='docs/USER_CROSS_MODEL_DIRECTIVE_20261213.md',source_sha256=sha('docs/USER_CROSS_MODEL_DIRECTIVE_20261213.md'),normal_calls=72,attempt_cap=90,cost_cap_cny='5',scope='development only; substitutes the old 20 access checks; never formal1049'),normal_calls=72,samples=12,attempt_cap=90,cost_cap_cny='5',prompt_version=VERSION,temperature=0,max_tokens=2048,enable_thinking=False,native_schema=False,timeout=90,retries=2,rpm=6,sample_sha256=sha('configs/cross_model_v4/samples.jsonl'),request_sha256=sha('configs/cross_model_v4/requests.jsonl'),protocol_sha256=sha('configs/cross_model_v4/protocol.md'),registry_sha256=sha('configs/cross_model_v4/model_registry.json'),quality_gate=dict(min_interpretable_per_cell=11,cell_denominator=12,cells=6,all_four_models_interface_valid=True,all_monitor_fields_agree=True,no_known_scoring_error=True,systematic_unparseable_distinct_samples_per_model_task=2,strict_pc_not_a_gate=True,semantic_accuracy_not_a_gate=True),selection=dict(by_game=dict(Counter(s['game_type'] for s in samples)),by_task=dict(Counter(s['task_type'] for s in samples)),rationale='Six prior targeted dev failures/types including repeated dictator JSON; six current development tasks adding subject and deeper PG/trust composition. Not a performance-representative sample; no formal responses consulted.'))
    write('configs/cross_model_v4/plan.json',plan);print(json.dumps(plan,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
