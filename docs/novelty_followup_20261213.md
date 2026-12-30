# 跨领域查重补充（2026-12-13）

本轮新增一手来源与定向方法阅读，不声称完成所有候选的全文/源码审计。

- [NIST SP800-142 Practical Combinatorial Testing](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-142.pdf)，Kuhn/Kacker/Lei，2010：输入参数的t-way组合覆盖早已存在。只让两条规则同时触发不能自动构成创新。报告及概念已核对，82页未逐页精读。
- [Fraser/Zeller, Mutation-driven Generation of Unit Tests and Oracles](https://www.st.cs.uni-saarland.de/publications/files/fraser-issta-2010.pdf)，ISSTA2010：§3、式1–5把到达变异、状态感染、传播到可观察结果结合优化，§4生成区分断言。候选行为分歧、激活与传播并非CGPR新点。正文关键方法已读，未运行µtest。不要把2010会议版与2012期刊版混称。
- [Test generation from business rules](https://research.ibm.com/publications/test-generation-from-business-rules)，Jensen/Thummalapenta/Sinha/Chandra，ICST2015：规则转逻辑、约束求解驱动可触发规则的测试序列已有先例。本轮仅核对IBM官方摘要，全文/代码未读，不能据此断言其实现类型化收益图。
- [An Approach to Testing Banking Software Using Metamorphic Relations](https://www.cs.montana.edu/izurieta/pubs/IRI_2023.pdf)，Rahman/Izurieta，2023：银行函数的领域蜕变关系与变异评估已有金融应用。已打开6页全文，方法/实验定向阅读；不将其直接等同于收益规则自动形式化验证。
- [Metamorphic Testing for Smart Contract Validation](https://arxiv.org/html/2501.09955v1)，Villanueva/Srinivasan/Rehman，2025：众筹捐赠/状态转换蜕变关系，用Vertigo注入错误评估；§IV–VIII原文入口核对。不把“metamorphic contract”（可替换字节码合约）误当蜕变测试方法。
- [Contrapuntal Languages](https://arxiv.org/html/2610.30059v1)：本轮补读§3–5的adequacy/non-isomorphism、Cut/FindIso的SMT与MaxSAT实现及§6设置。种子代替不可获得意图，降低相关错误不等于正确性证明。离线reference/tests用于评价与实际无oracle接受过程应分开。该路线复杂度/调用量较高，暂不直接替代轻量研究路线。公开代码Figshare仍未核查。

针对本轮八问的阶段判断：

1. 规则/参数交互驱动测试已有成熟基础；“类型化经济收益关系→测试”的完整同构方法尚未核实，不能说不存在。
2. 用类型约束缩小适用变异空间本身属于传统适配思路；经济语义映射是否有额外信息需真错误支撑。
3. 候选行为差异选测试明确已有，Fraser/Zeller及CLOVER都是强对照。
4. 金融/银行/众筹蜕变测试已有；任意收益再分配的自动关系提取仍需进一步核验。
5. 依赖传播、回归、局部修复已有；类型化收益边定位的独立价值未确立。
6. 通用变异/CEGIS足以覆盖当前CGPR多个模块，不能以不同名词回避。
7. 尚无证据证明独立算法差异；激活/感染/传播＋贪心覆盖若直接改名，应归领域适配。
8. 更可行替代是基准实证＋带原文出处的局部关系检查；或对解析失败先用成熟Schema/SSA格式反馈，后者仅工程基线。

结论：**收窄，不能关闭首创性审查**。必须加入mutation propagation和t-way基线；只胜随机或边界不足以证明创新。核心七篇已有阅读记录沿用，不重复下载/运行；剩余附录、代码、经济基准线索仍在待查清单。
