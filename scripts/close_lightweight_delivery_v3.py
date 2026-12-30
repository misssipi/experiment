"""Offline editorial audit and closure. No inference or network."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_screening_v3'
def main():
    docs=['lightweight_model_screening_report','capability_decoupling_report','local_vs_global_translation_report','lightweight_error_analysis','primary_model_selection','algorithm_design_evidence']
    for name in docs:
        p=ROOT/'docs'/f'{name}.md';s=p.read_text(encoding='utf-8').replace('scripts/run_uniform_lightweight_v3.py','scripts/run_bounded_lightweight_v3.py')
        p.write_text(s,encoding='utf-8')
    additions={
      'lightweight_model_screening_report':'''\n\n## 区分效度与配置限制的最终核对\n\n本共同36题没有天花板，但也没有证实稳定的模型规模区分效度：相邻模型总体准确率的模板聚类差区间均跨0。4B的Direct/Stepwise分别9/36、8/36输出截断，合计17/72；因此不能把其较低成绩解释为内在能力弱于1.7B。temperature=0与原生Schema下的生成行为可能构成配置影响，尚未完成温度/解码参数或更简洁协议的受控对照。未据这些观察修改本批评分或重发响应。\n''',
      'local_vs_global_translation_report':'''\n\n## 结果解释核对\n\n表中“调用”写为逻辑任务数/实际新增生成数；例如局部26/23，3份与全局请求完全一致而复用。1.7B局部转换改善了覆盖率、主体检查和可执行率，但最终收益仍为1/12；4B仍为0/12。因此仅支持部分接口指标改善，不支持局部方法整体更可靠。9个需要多组转换的实例中，两模型的全局与局部最终收益均无错转对。\n\n行为检查失败还包含语法或未定义变量造成的无法求值，不能将其全部命名为纯语义错误。当前接口可能偏难；小模型规则理解瓶颈与IR表达能力尚未完全分离。\n''',
      'capability_decoupling_report':'''\n\n## 补偿效果的准确边界\n\n1.7B从E1的3/12变为E5的1/12：修正1个原错误，同时把3个原正确答案变错，净下降2题。4B从3/12变为0/12：未修正原错误，新增3个错误。此原型没有实现端到端补偿。E4→E6的7题与12题差距只说明在正确IR前提下存在执行/聚合补偿空间，不等于可部署算法已修复这些错误，也不等于所有错误都是纯四则计算。\n''',
      'lightweight_error_analysis':'''\n\n## 两个可回查的开发病例\n\n原始文件均在results/lightweight_screening_v3/raw/decoupling/。public_goods-v0-s0的1.7B全局转换只输出R163一条规则，expression写常量0，遗漏其余编号。这是可直接观察的覆盖/实例特化问题，不能仅诊断为算术错误。对应文件qwen3_1.7b/global__v05-public_goods-v0-s0.json。\n\n同实例4B的expression写成“r_R031 = cA”这样的赋值语句，违反本批仅接受表达式的IR接口；而原文要求从A扣除cA，正号也存在可见不一致。其他项还把公共池分配写为(eA+eB)/2。这同时暴露语法/接口和原文转换问题，不能将全部失败归入同一语义原因。对应文件qwen3_4b/global__v05-public_goods-v0-s0.json。\n\n同实例Oracle条件中，1.7B的最终answer为正确的A=13、B=15，但explanation推导却写出0、0。因此本报告依据可核验答案和执行结果评分，不把解释文本当作可靠内部推理轨迹。4B该Oracle实例答0、0，也不能从单个末端答案区分纯算术与聚合/变量引用错误。\n''',
      'primary_model_selection':'''\n\n## 选择资格与下一步\n\n1.7B只是当前固定配置下的低成本工程候选，两个模型均未达到预设局部转换可靠性门。它不构成“1.7B内在推理能力强于4B”的结论。4B存在17/72截断，下一步应先用新的开发样本排查解码设置、输出接口和IR表达负担，再决定是否换模型或研究完整增强。不能仅据当前排名跳过这一步。\n''',
      'algorithm_design_evidence':'''\n\n## 对本阶段十个问题的回答\n\n1. 暂选1.7B为低成本工程候选；没有模型通过可靠转换及正增益门。\n2. 共同36题Direct/Stepwise：0.6B均17/36，1.7B均20/36，4B均19/36；核心Macro分别27.78/27.78、38.89/33.33、27.78/22.22%。\n3. 本面板没有天花板；规模差异区间跨0，尚不能确认足够、稳定的小模型区分效度。\n4. 同时观察到覆盖、主体/变量、IR语法及执行/聚合困难，尚不能把主要瓶颈单独归为语义理解或组合推理。\n5. 局部转换改善了1.7B的部分中间指标，但两模型最终收益均未提高；没有整体更可靠的证据。\n6. 可部署路径中1.7B修正1个E1原错误、新增3错；4B修正0、新增3错。正确IR的Oracle执行器为12/12，只是诊断上限。\n7. 转换/接口错误确实限制了执行器补偿，但还不能声称已证明“语义错误成为唯一主要瓶颈”。\n8. 精确执行、类型和完整性检查具备工程证据；局部覆盖/主体改善有有限开发证据；自适应反馈与修复尚无实验依据。\n9. 下一步最值得做的是小规模接口与解码兼容诊断、简化类型化规则转换及普通神经符号基线。当前不宜开发完整创新框架；只有新开发对照显示端到端净增益后再增加局部反馈。\n10. 540题×五方法的成本代理外推约1.7B 7.65设备小时、4B 25.84小时，合计33.49小时；非已实现完整算法的实测成本，电费未测、本地API费为0。\n\n完整4B原计划未完成。上述结论均基于已公开说明的平衡子集，不将缺失题补0冒充模型输出。\n\n跨批次账目另见results/lightweight_screening_v3/all_cohort_accounting.json：三批按缓存键去重共895份成功本地生成，另有2份中断无保存响应记录；已保存生成时间合计约119.47分钟。主表子集涉及的独立生成数不能冒充整个阶段总调用数；全部付费调用和余额查询仍为0。\n'''}
    for name,note in additions.items():
        p=ROOT/'docs'/f'{name}.md';s=p.read_text(encoding='utf-8')
        if note.splitlines()[2] not in s:p.write_text(s+note,encoding='utf-8')
    (OUT/'editorial_review.json').write_text(json.dumps({'reports_checked':6,'no_new_model_calls':True,'negative_results_explicit':True,'configuration_confound_explicit':True,'reproduction_entry':'scripts/run_bounded_lightweight_v3.py','hashes':{name:hashlib.sha256((ROOT/'docs'/f'{name}.md').read_bytes()).hexdigest() for name in docs}},indent=2),encoding='utf-8')
if __name__=='__main__':main()
