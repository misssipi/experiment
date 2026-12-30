# 第一阶段多家族候选：官方目录已查，尚未调用

2026-12-13核查千问AI平台官方模型页。下表是候选目录，不是已授权的正式模型清单；目前执行器仅允许Qwen。平台列出服务不代表账户已有权限或接口参数完全一致。

|模型/家族|官方页面|已核实价格（元/百万tokens）|结构化输出|未解决项|
|---|---|---|---|---|
|qwen3.7-flash-2026-07-15 / Qwen|[模型文档](https://platform.qianwenai.com/docs/models/qwen3-7-flash)|≤32k输入0.2、输出0.8；最高阶梯1.2/4.8|支持，前轮原生Schema真实验证|新144请求需独立预算；本模型不构成多模型研究|
|deepseek-v4.1-flash / DeepSeek|[模型文档](https://platform.qianwenai.com/docs/models/deepseek-v4-1-flash)|目录别名闲时1/4、忙时2/8；不自动外推到其他快照|文档支持|精确快照价格/Thinking参数/温度/权限需核实，未连通测试|
|ZHIPU/GLM-5.3-Flash / GLM|[模型文档](https://platform.qianwenai.com/docs/models/glm-5-3-flash-by-zhipu)|输入0.8、输出2.8；缓存输入0.23|文档支持|智谱原厂服务，不能假设Qwen相同Thinking参数或账户权限；快照/端点未验证|
|kimi-k2.6 / Kimi|[模型文档](https://platform.qianwenai.com/docs/models/kimi-k2-6)|输入6.5、输出27；缓存输入1.3|文档明确不支持|快照/Thinking关闭参数/温度/权限待核实；不能模拟native Schema|

主比较采用共享答案JSON提示，原生Schema单独作接口因素。若某模型不能关闭Thinking或固定temperature，应在能力和成本比较中单列设置差异。暂不运行，也不将旧Qwen授权扩展到其他模型。

后续预算需逐模型给出样本、方法、输入/输出上限、重试量、单阶段与累计费用硬帽。是否增加第五/第六家族取决于可用性与研究价值，不能用同一家族多个提示满足数量要求。
