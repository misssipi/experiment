# 轻量级模型调查与选择

核验日期：2026-12-15。以下区分官方卡信息、理论容量估算、本机实测。候选不等于已安装或能力验收通过；上游main是可变版本，正式实验必须另外封存commit/revision、权重SHA256、tokenizer、chat template及量化工具版本。

## 候选矩阵

| 明确模型ID | 官方标称总参数 | 许可证 | 模式与定位 |
|---|---:|---|---|
| [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) | 0.6B | Apache-2.0 | 原始混合Thinking/Non-Thinking；仅本机下界诊断 |
| [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | 1.7B | Apache-2.0 | 同一权重可切换模式；优先筛选 |
| [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) | 4.0B | Apache-2.0 | 同一权重可切换模式；主要候选 |
| [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) | 8.2B | Apache-2.0 | 规模上界，CPU速度待测 |
| [Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | 4.0B | Apache-2.0 | 仅Non-Thinking，独立checkpoint，不与原4B混用 |
| [Qwen/Qwen3-4B-Thinking-2507](https://huggingface.co/Qwen/Qwen3-4B-Thinking-2507) | 4.0B | Apache-2.0 | Thinking专用checkpoint；不同于在同一权重打开开关 |
| [microsoft/Phi-4-mini-instruct](https://huggingface.co/microsoft/Phi-4-mini-instruct) | 3.8B | MIT | 跨家族首选对照；不要与mini-reasoning/flash-reasoning混称 |
| [HuggingFaceTB/SmolLM3-3B](https://huggingface.co/HuggingFaceTB/SmolLM3-3B) | 3B | Apache-2.0 | 可切换扩展思考；中文训练相对少，中文理解需先过门 |

模式开关必须记录实际chat template kwargs或Ollama think字段；Stepwise提示不是打开原生Thinking。Qwen原始小规模卡声明原生32768上下文，本机GGUF报告40960，不以文件上限证明长文本可靠性。2507的长上下文不能当本机可用资源承诺。

量化：Qwen发布官方[0.6B GGUF](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF)、[1.7B GGUF](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF)、[4B GGUF](https://huggingface.co/Qwen/Qwen3-4B-GGUF)、[8B GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF)；具体Q4/Q8文件需下载前核实文件清单与hash，不由模型名猜文件名。SmolLM3官方卡提供量化集合入口。Phi本机量化产物与后端兼容未验收。量化是实验因素；主对照同一模型/量化，补小样本Q8或高精度敏感性，不能把4bit模型和另一个8bit模型差异全归因算法。

结构化输出由后端和模型共同决定。[Ollama官方文档](https://docs.ollama.com/capabilities/structured-outputs)支持JSON Schema约束；必须实测字段、类型、拒答及截断。语法约束不会保证主体、运算符或规则含义正确。本轮format=json是JSON模式，并非完整按题Schema约束。未来B1—Ours统一输出后端条件，另做有/无Schema对照。

## 容量与速度

下表仅按标称P×字节数计算权重理论量，不含量化元数据、KV cache、计算缓冲、运行时及系统占用；不是实际显存。GB为十进制。

| 参数P | BF16理论GB | INT8理论GB | 4bit理论GB | 单并发4bit、4K—8K上下文的总内存规划区间 |
|---:|---:|---:|---:|---|
| 0.6B | 1.2 | 0.6 | 0.3 | 2—4GiB |
| 1.7B | 3.4 | 1.7 | 0.85 | 3—6GiB |
| 4.0B | 8.0 | 4.0 | 2.0 | 5—9GiB |
| 8.2B | 16.4 | 8.2 | 4.1 | 8—14GiB |
| 3.8B / 3B | 7.6 / 6.0 | 3.8 / 3.0 | 1.9 / 1.5 | 约5—9 / 4—8GiB |

规划区间是启动预留假设，必须以指定后端峰值实测替代。KV容量近似`2×层数×KV头数×头维度×上下文长度×KV元素字节×并发数`，不能用权重大小代替。CPU可不使用独立显存；若将来GPU部署，需单独测VRAM。当前本机无已验证离散GPU路径，不建议依赖CUDA或在Python3.14直接安装整套训练依赖。

当前仅0.6B有本轮速度证据：本机CPU中位解码约60—70 token/s，整题中位约0.75/2.00秒；其余候选速度均未测，不能线性按参数比外推。完整审计见[硬件文档](local_hardware_audit.md)。

## 选择规则

优先顺序：1.7B与4B形成基本规模比较；4B作为主模型候选、1.7B作为资源更低候选；8B验证增强收益是否随规模变化；0.6B不作为唯一结论来源；Phi-4-mini验证跨家族，SmolLM3作为备选。不要为了最大提升幅度而选几乎不会理解输入的模型。

先在相同72道分层开发题（六游戏×六任务×两状态组）对每个模型运行B1/B2，记录类型有效率、binding/subject/condition成绩、组合准确率及耗时。预先提出筛选门：输出有效≥90%，三个基础任务合计≥70%，仍有至少10道真实核心错误可诊断；该门是工程研究选择规则，不是理论最佳模型定义。当前0.6B的12例未满足基础语义证据要求，不据小样本宣布永久淘汰。筛选后最多两主模型；未达门先改善通用输入协议并全组公平重测，不改冻结Benchmark。

模型最终选择、稳定来源映射、1.7B/4B/8B中文能力与实际速度仍待完成。当前完成的是可核验候选调查与0.6B诊断，不是多模型正式排名。
