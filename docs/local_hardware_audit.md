# 本地硬件与模型审计

2026-12-15，北京时间；证据：`results/lightweight_phase2_20261215/hardware_audit.json`、`ollama_resident_after.json`。可复跑入口`scripts/audit_lightweight_local.py`；该脚本会更新本轮审计快照，归档后应另设输出目录再复跑。

## 实际观测

| 项目 | 结果 | 证据边界 |
|---|---|---|
| CPU | Intel Core i9-13900H，20逻辑处理器 | 注册表及os.cpu_count；未实测持续频率/功耗 |
| 内存 | 34,086,969,344字节，约31.75GiB；当时可用约16.12GiB | Windows GlobalMemoryStatusEx，瞬时值 |
| 显示设备 | Intel Iris Xe Graphics，驱动32.0.101.5763 | 注册表；WMI枚举被拒，不能排除未枚举外置设备 |
| NVIDIA | PATH及System32未找到nvidia-smi | 不将“命令缺失”单独当无独显证明 |
| 工作盘 | 总约375.82GiB，空闲约145.43GiB | 首次只读观测，后续写入会变化 |
| 系统 | Windows 11，build26300，x86-64 | Python platform |
| Python | 3.14.6，项目原绝对路径 | 未修改系统环境 |
| Python推理包 | 当前解释器未找到torch/transformers/accelerate/llama-cpp-python/psutil | 不代表所有其他解释器均未安装 |
| Ollama | 0.40.21，localhost:11434可用 | 本地version/tags/show/ps，无凭据读取 |
| llama.cpp独立CLI | PATH未发现llama-cli/llama-server | Ollama仍可自带llamacpp runner |
| Hugging Face默认缓存 | 默认hub目录不存在 | 不声称扫描了全盘自定义缓存 |

WMI四项只读查询均返回Access Denied，改用注册表/Windows内存接口；未提权、未变更驱动或配置。display注册表中的共享显存字段不能作为独立VRAM容量。CPU部署路径已实际跑通；核显加速未验证。

## 已安装模型

| 名称 | 磁盘字节 | 元信息 | 研究用途 |
|---|---:|---|---|
| qwen3:0.6b | 522653767 | Q4_K_M；GGUF标751632384参数；digest `7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435` | 本轮免费冒烟；上游revision尚未映射，不把标签等同完整来源证明 |
| econ-qwen06-untrained-q8:latest | 639446789 | Q8_0，596.05M | 来源/训练/污染未核验，暂排除 |
| econ-qwen06-ordinary-q8:latest | 639446789 | Q8_0，596.05M | 同上 |
| econ-qwen06-multitask-q8:latest | 639446789 | Q8_0，596.05M | 同上 |
| econ-qwen06-contrast-q8:latest | 639446789 | Q8_0，596.05M | 同上 |

完整digest与能力标签保留在JSON。标签untrained不构成未训练证明。官方0.6B名义规模与本地GGUF参数计数不同，后续须固定原权重revision、tokenizer与转换版本，不能将这些本地定制模型混成同规模控制组。

## 实际开发探测

12道此前文档已展示的开发题×Direct/Stepwise，24/24收到响应、0重试，原生Thinking全部关闭。seed20261215，temperature0，num_ctx8192，num_predict512，format=json，两提示同输出上限。推理进程只读取开发公开字段；文件审计钩子禁止Gold、已发布推导、oracle和.env，网络审计钩子仅允许127.0.0.1:11434。它是工程隔离，不是OS沙箱安全证明。独立离线汇总才读取原开发说明的答案，未打开private_gold。

| 指标 | Direct | Stepwise |
|---|---:|---:|
| 正确 | 2/12 | 2/12 |
| JSON合法 / 有效answer类型 | 12/12，10/12 | 12/12，10/12 |
| 输入 / 输出tokens | 6498 / 167 | 6654 / 1113 |
| 总墙钟时间 | 12.923秒 | 27.147秒 |
| 单题中位墙钟 | 0.752秒 | 1.997秒 |
| 解码速度中位数 | 70.04 token/s | 60.09 token/s |
| 输出截断 | 0 | 0 |

速度来自Ollama eval_count/eval_duration，不能当整题吞吐；全程包含加载和不同长度prompt，两模式先后运行、热缓存/启动顺序混杂，没有做速度显著性比较。旧强模型Tokenizer不同，token数不能直接换算FLOPs。

运行后ps报告驻留1,532,367,993字节（约1.43GiB），size_vram=0、context8192，支持本次CPU路径判断。这是服务报告的驻留快照，不是实测峰值RAM/VRAM；本轮峰值显存、功率、电费均NA。免费仅指API费用为0。

复现：使用README所列Python运行`python -X utf8 scripts/run_lightweight_dev_smoke.py`，已有结果会跳过；离线运行`scripts/summarize_lightweight_dev_smoke.py`。结果目录`results/lightweight_phase2_20261215/`保存固定计划、完整payload、原始响应、digest、逐题指标。当前37项公开冻结哈希匹配，2031个既有证据文件前后无变化；未新增私有Gold哈希读取。

下一步本机优先CPU单并发1.7B/4B量化；32GB系统内存使8B量化具有内存可行性，但速度和长上下文峰值仍需测量。未下载新权重，未修改Ollama全局设置，未运行云端模型。
