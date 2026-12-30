# 总体研究技术路线图

图题：**面向经济博弈的大语言模型能力评测与推理增强研究总体技术路线**

图注：研究围绕静态经济博弈收益计算，依次开展评测基准构建、模型能力评测、能力瓶颈诊断、针对性免训练推理增强与独立实验验证。虚线框表示待筛选、组合与改进的候选机制；具体算法及增强效果有待实验确定。独立评测数据仅用于冻结方法后的最终验证。

## 文件与插入尺寸

|文件|用途|
|---|---|
|[research_framework.svg](research_framework.svg)|原生 SVG 主文件，文字、规则节点、表格、箭头均独立可编辑；包含内嵌矢量字体子集，无位图|
|[research_framework.pdf](research_framework.pdf)|单页矢量 PDF，约 180 × 129 mm，用于论文排版|
|[research_framework.png](research_framework.png)|4252 × 3047 像素、600 DPI，建议按 18 cm 宽插入 Word|
|[draw_research_framework.py](draw_research_framework.py)|完整本地绘图及导出程序|
|[preview.png](preview.png)|1800 × 1290 像素的检查预览|
|[validation.json](validation.json)|尺寸、字体、矢量检查、文本边界、样例复核与输出哈希|
|[sources.json](sources.json)|本次内容依据的路径与 SHA-256，记录原件版本|
|[render.html](render.html)|由主 SVG 自动生成的本地渲染包装，可用浏览器打开|

建议在 A4 正文中以 17–18 cm 宽插入 SVG 或 PDF，并保持纵横比。主内容字号在 18 cm 宽时约 6.2–7.4 pt，局部标签约 5.1–6.0 pt；信息较多，不建议缩至双栏单栏宽度。若学校正文版心仅 15–16 cm，建议使用横向页面或适当放大版心，并在最终打印样张中检查小标签。PNG 中的 DPI 元信息与物理尺寸一致；PDF 的页面尺寸由 Chromium 换算为整数点，实际约 179.92 × 129.12 mm。

## 主要内容依据及章节对应

主要依据为 `D:/Uni/graduate/毕业设计表格—全套/5.西安电子科技大学本科毕设设计（论文）开题报告（需装订）.docx`，本次定位到的修改时间为 2026-12-18 15:02。已直接读取 `word/document.xml` 中的正文，重点核读第二、第四、第六部分；附件中的“已粘贴的文本.txt”是绘图需求，没有将其冒充报告正文。同名嵌套目录下的 2023 年空白模板未作为内容依据。未修改报告原件。

|图中内容|开题报告对应位置|实际状态与辅助证据|
|---|---|---|
|任务范围及底部研究目标|第二部分；第四部分 2(4)–2(5)|静态收益计算；轻量模型免训练；“接近强模型”为待检验目标|
|A 经济博弈评测基准构建|第四部分 1(1)、1(2)、3、4(1)；第六部分 2、3|Benchmark v1.0 已构建；数量核对 `docs/benchmark_dataset_overview.md`、`docs/benchmark_dataset_statistics.md`|
|B 模型能力评测|第四部分 1(2)、1(3)、3；第六部分 3、4、5|统一协议与评分已有实现，多模型正式矩阵未完整完成；`docs/phase1_partial_experiment_report.md`|
|C 瓶颈诊断与错误分析|第四部分 1(3)、2(3)、3、4(2)；第六部分 4、5|已有部分统计及轻量模型解耦实验，诊断仍在开展；`docs/capability_decoupling_report.md`、`docs/lightweight_error_analysis.md`|
|D 四类候选机制及方法研究过程|第四部分 1(4)、2(4)、3 中四类候选机制、4(3)；第六部分 5|待筛选、组合、改进与验证；不固定算法内部结构，不声称四机制均已实现或有效|
|E 独立实验验证|第四部分 1(4)、2(5)、3 末段|拟开展；新独立封存数据待准备；`docs/PROJECT_STATE.md`、`docs/DECISIONS.md`|

同时核对了 `RESEARCH_PROMPT.md`、`docs/NOVELTY_STATUS.md`、`docs/EXPERIMENT_LOG.md`、`docs/primary_model_selection.md` 及任务书已有提取文本。内容有冲突时采用最新报告与本轮用户要求：不延续历史预设的 CGPR 固定架构。没有使用历史不完整模型结果绘制排名或准确率提升。

截至本次读取，项目状态记录本地 Thinking 补充实验正在继续，六份轻量模型报告仍主要描述旧 Non-Thinking 探索结果。因此图中只标“正在开展”，不预报在途实验结果；本次没有监控、恢复或干预任何实验进程，也没有模型调用及余额查询。

## 构图与技术语义

上层 A→B 连接规则与状态、可验证数据以及统一能力测量；中层 C→D 以较粗紫色箭头突出“能力瓶颈驱动方法设计”；下层 E 接收冻结后的方法及独立数据，联合评价准确性与资源开销。蓝、紫、橙、绿分别表达基准/测量、诊断、候选增强与验证。

四个 D 子模块横向并列且没有彼此串联箭头。其下“已有方法适配与对比→小规模可行性实验→有效机制筛选→针对性组合与改进”是**方法研究过程**，不是推理时必须执行的固定算法流程。C 的四类错误是归因维度，问号表示仍需证据检验；不建立四种错误与四种机制的一一映射。

Direct / Stepwise 是同一“提示”轴，Thinking 开/关属于单独“模式”轴，模型规模是另一轴。图示的是研究维度，并不承诺所有模型均支持完整 Thinking 开关或已经完成全因子实验。

E 使用“新独立评测数据”，与 A 中原 v1.0 划分明确区分。既有 Gold 曝光记录保留，不能把旧留出集重新宣称为最终独立封存集。图中独立数据只有到 E 的箭头，没有进入示例库、提示构建、候选筛选或算法开发的路径。

## 真实样本与计算复核

来源：`data/benchmark_v1/development.jsonl`，样本 ID 为 `v05-public_goods-v0-s1-combined`，状态组 `v05-public_goods-v0-s1`。此样本是基础公共物品开发样本；不把基础例子画成同时含有全部扩展规则。

|主体|初始资源|已给贡献|公共分配|最终收益|
|---|---:|---:|---:|---:|
|A|13|2|3|14|
|B|15|2|3|16|

倍率为 3/2，公共池为 `(3/2)×(2+2)=6`。A 的收益为 `13−2+6/2=14`，B 为 `15−2+6/2=16`。程序使用 `Fraction` 精确复核闭式与逐项事件账本的一致性，仅读取公开开发输入，没有读取私有 Gold 或私有执行器。

图中 `R132` 是公共池中间量，`R135` 是 A 的公共分配项，均取自该真实题面的规则编号。B 中“集合”对应 A 的收益规则识别答案 `{R092,R031,R135}`，单项 `3` 对应 R135，映射 `{A:14,B:16}` 对应组合计算；这些是同一规则状态下的任务表达示意。C 中“中间量是否被重复计账？”是用于解释归因位置的**假设性问题**，没有伪造模型响应或声称此样本已经观察到该错误。

## 绘图、复现与编辑

绘图使用 Python 标准库 `xml.etree.ElementTree` 直接生成 SVG XML；主元素为 `text`、`rect`、`circle`、`path`、`marker` 与语义 `g`。没有使用图像生成、位图描摹、Mermaid 或 Graphviz 默认布局。所有文字保留为 `text`，没有转成 SVG 轮廓。

在项目根目录执行（PowerShell）：

```powershell
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14.6-windows-x86_64-none/python.exe' figures/research_framework/draw_research_framework.py
```

依赖 `fontTools` 和 `Pillow`，程序优先使用项目已有 `.research-libs`；不下载依赖、不调用模型。字体使用本机实际存在的 Noto Sans SC 常规与粗体 OTF，导出前检查所有使用字符的字形覆盖，并把用到的字体子集内嵌到 SVG。只有字体轮廓被嵌入，不包含位图。重绘时会覆盖本目录生成的同名交付文件。

本地 Chrome/Edge headless 直接渲染同一 SVG 为 PNG，并打印同一 SVG 为矢量 PDF。HTML 使用 `@page` 固定实际插入尺寸；PNG 以 600 DPI 写入。当前 Chrome 将 CFF 字体导出为带 ToUnicode 映射的自包含 Type3 矢量字形；PDF 中无图像对象，因此放大仍为矢量，PDF 的后续文字编辑兼容性取决于编辑器。需要改内容时优先编辑 SVG 或 Python 源码。

源码 `build()` 定义文字、坐标、颜色和信息流；`WIDTH_MM`、`DPI` 控制导出尺寸。SVG 主要分组 ID：

- `A-benchmark-construction`、`B-model-evaluation`、`C-capability-bottleneck-diagnosis`、`D-candidate-training-free-enhancement`、`E-independent-validation`；
- `example-public-goods-state`、`example-pool-rule`、`example-share-rule`、`example-final-answer`；
- `diagnosis-stage-0` 至 `diagnosis-stage-3`，`candidate-D1` 至 `candidate-D4`；
- `A-to-B`、`B-to-C`、`C-to-D-bottleneck-driven`、`D-to-E-frozen-method`、`independent-data-to-E-only`。

可用 Inkscape、Illustrator 等编辑 SVG。部分编辑器不加载 SVG 内嵌网页字体；此时安装 Noto Sans SC，并把文字字体从内部族名 `Framework SC` 改为 `Noto Sans SC` 即可。若添加原先未出现的字符，建议修改 Python 后重生成，以扩充内嵌字体子集；否则新字符可能使用回退字体。

## 实际检查及限制

已执行多轮本地生成及预览检查，第二轮把 C 的例子明确标为“非真实响应”。已检查文字边界与成对文字重叠、全部字符字形覆盖、SVG 不含 `image`、语义 ID 唯一、PDF 单页与无位图对象、PNG 实际像素和 DPI，并人工检查主信息流、箭头、候选表达及开发/独立数据隔离。完整机器记录见 `validation.json`。

本图是总体研究路线，不展示完整规则原文、全部协议细节、已完成的算法架构或效果结论。独立人工语义审核、跨模型完整评测、新封存评估及最终增强方法有效性仍不能由本图替代。所有新增文件均位于本目录；没有修改开题报告正文、现有实验代码或研究数据。
