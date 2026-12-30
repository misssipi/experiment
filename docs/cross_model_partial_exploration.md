# 其他模型已有正式响应的共同题探索

阶段性离线分析，快照：2026-12-15T19:18:41.481843+08:00。本报告不是完整正式实验结果；新增API调用0，Benchmark/Prompt/Gold/主评分器/SAP均未修改。结论限于已观察覆盖，原完整A方案仍未完成。

## 共同样本探索，不是四模型排名

| 模型/服务商/提示 | 共同题数 | SAA | PC | 模板数 |
| --- | --- | --- | --- | --- |
| deepseek_official&#124;deepseek-flash&#124;direct | 40 | 70.00% | 87.50% | 2 |
| qianwen&#124;glm-5.1&#124;direct | 40 | 70.00% | 90.00% | 2 |
| qianwen&#124;kimi-k2.6&#124;direct | 40 | 67.50% | 92.50% | 2 |
| qianwen&#124;qwen3.7-flash-2026-07-15&#124;direct | 40 | 80.00% | 100.00% | 2 |

四模型Direct共同40题均在拍卖，只有极少模板。保持provider/model/advertised_version记录；旧平台DeepSeek70份不混入官方主结果。差异只描述共同题子集，不推论六博弈总体排序。Qwen分步也只有40题，不能充当完整跨模型提示效应。

机器可读依据：`../results/phase1_partial_analysis_v1/`；图表：`../figures/phase1_partial_analysis_v1/`；复现入口：`../scripts/analyze_phase1_partial.py`。原始响应不覆盖，旧服务商DeepSeek70份不进入官方DS主结果。
