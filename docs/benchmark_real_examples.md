# Benchmark v1.0 开发集真实样本与逐步计算

以下12条原始字段值取自`data/benchmark_v1/development.jsonl`，六任务各2条、覆盖六种博弈。每节JSON是完整公开记录，未改写题目、状态或规则。标准答案由冻结构建程序仅针对该开发输入重算；没有打开`data/private_gold/`中的任何文件，因此不声称本轮逐字读取了归档Gold。金额使用Fraction精确计算；最终收益在闭式公式、事件账本及规则注释三种实现间核对。

规则ID集合排序仅为展示；评分按冻结集合语义。数值答案沿用构建器的整数/分数字符串表示，可放入冻结终止答案块。helper中间值与记账金额分列语义说明，不把helper当收益原子项。主体/绑定题只需静态阅读，下列额外收益账本是复核材料，不属于该任务必需计算。

## 1. T1 收益规则识别：公共物品博弈

来源ID：`v05-public_goods-v0-s0-identification`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "JSON array of unique rule IDs",
  "contrast_family_id": "v05-public_goods-v0",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "cA": 0,
    "cB": 0,
    "eA": 13,
    "eB": 15,
    "m_den": 2,
    "m_num": 3
  },
  "game_type": "public_goods",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-public_goods-v0-s0",
  "natural_language_rules": [
    {
      "rule_id": "R163",
      "text": "B获得公共池的一半，作为公共分配收益项。"
    },
    {
      "rule_id": "R069",
      "text": "从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。"
    },
    {
      "rule_id": "R092",
      "text": "A的初始资源项计为eA，贡献成本另按成本规则扣除。"
    },
    {
      "rule_id": "R135",
      "text": "A获得公共池的一半，作为公共分配收益项。"
    },
    {
      "rule_id": "R031",
      "text": "从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。"
    },
    {
      "rule_id": "R132",
      "text": "只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。"
    },
    {
      "rule_id": "R125",
      "text": "B的初始资源项计为eB，贡献成本另按成本规则扣除。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。",
  "rule_template_id": "public_goods-v0",
  "sample_id": "v05-public_goods-v0-s0-identification",
  "split": "development",
  "task_type": "identification",
  "wording_id": "canonical"
}
```

### 标准答案

```json
[
  "R031",
  "R092",
  "R135"
]
```

### 计算与判定过程

目标为A；仅取直接记入A且属于最终生效分支的编号规则。金额为0的无条件规则仍选；helper和其他主体规则不选。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R092 | initial_A | A | True | true | 13 |
| R031 | cost_A | A | True | true | 0 |
| R125 | initial_B | B | True | true | 15 |
| R069 | cost_B | B | True | true | 0 |
| R132 | pool | helper | True | true | 0 |
| R135 | share_A | A | True | true | 0 |
| R163 | share_B | B | True | true | 0 |

各编号规则公式及代入结果：

- `R092`：`eA`；条件成立；结果`13`。
- `R031`：`-cA`；条件成立；结果`0`。
- `R125`：`eB`；条件成立；结果`15`。
- `R069`：`-cB`；条件成立；结果`0`。
- `R132`：`m_num*(cA+cB)/m_den`；条件成立；结果`0`。
- `R135`：`pool/2`；条件成立；结果`0`。
- `R163`：`pool/2`；条件成立；结果`0`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R092(13) + R031(0) + R135(0) = 13。
- B：R125(15) + R069(0) + R163(0) = 15。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| endowment | A | 13 |
| contribution | A | 0 |
| public_distribution | A | 0 |
| endowment | B | 15 |
| contribution | B | 0 |
| public_distribution | B | 0 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "13",
  "B": "15"
}
```

## 2. T1 收益规则识别：信任博弈

来源ID：`v05-trust-v3-s1-identification`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "JSON array of unique rule IDs",
  "contrast_family_id": "v05-trust-v3",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "eA": 13,
    "eB": 5,
    "m": 3,
    "returned": 4,
    "sent": 4,
    "settle_threshold": 5,
    "transfer_cap": 3
  },
  "game_type": "trust",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-trust-v3-s1",
  "natural_language_rules": [
    {
      "rule_id": "R150",
      "text": "基础阶段：从A收益中扣除已转出的sent，包括sent为0时。"
    },
    {
      "rule_id": "R019",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R151",
      "text": "仅当base_A不少于settle_threshold，转移金额transfer_amount为transfer_cap与max(base_A,0)的较小者；否则为0。本条只算金额。"
    },
    {
      "rule_id": "R140",
      "text": "仅当base_A不少于settle_threshold，B收到A转出的transfer_amount。"
    },
    {
      "rule_id": "R183",
      "text": "基础阶段：B获得m*sent的转入收益项，包括sent为0时。"
    },
    {
      "rule_id": "R191",
      "text": "基础阶段：A获得B返还的returned，包括returned为0时。"
    },
    {
      "rule_id": "R035",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R152",
      "text": "基础阶段：B的初始资源项为eB。"
    },
    {
      "rule_id": "R026",
      "text": "仅当base_A不少于settle_threshold，从A扣除transfer_amount并转给B。"
    },
    {
      "rule_id": "R095",
      "text": "基础阶段：A的初始资源项为eA，转出成本另扣。"
    },
    {
      "rule_id": "R159",
      "text": "基础阶段：从B收益中扣除其已返还的returned，包括returned为0时。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "目标参与者为B。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。",
  "rule_template_id": "trust-v3",
  "sample_id": "v05-trust-v3-s1-identification",
  "split": "development",
  "task_type": "identification",
  "wording_id": "canonical"
}
```

### 标准答案

```json
[
  "R140",
  "R152",
  "R159",
  "R183"
]
```

### 计算与判定过程

目标为B；仅取直接记入B且属于最终生效分支的编号规则。金额为0的无条件规则仍选；helper和其他主体规则不选。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R035 | base_A | helper | True | true | 13 |
| R019 | base_B | helper | True | true | 13 |
| R095 | initial_A | A | True | true | 13 |
| R150 | sent_A | A | True | true | -4 |
| R152 | initial_B | B | True | true | 5 |
| R183 | received_B | B | True | true | 12 |
| R159 | returned_B | B | True | true | -4 |
| R191 | returned_A | A | True | true | 4 |
| R151 | transfer_amount | helper | True | true | 3 |
| R026 | settle_debit_A | A | base_A>=settle_threshold | true | -3 |
| R140 | settle_credit_B | B | base_A>=settle_threshold | true | 3 |

各编号规则公式及代入结果：

- `R035`：`((eA) if (True) else 0)+((-sent) if (True) else 0)+((returned) if (True) else 0)`；条件成立；结果`13`。
- `R019`：`((eB) if (True) else 0)+((m*sent) if (True) else 0)+((-returned) if (True) else 0)`；条件成立；结果`13`。
- `R095`：`eA`；条件成立；结果`13`。
- `R150`：`-sent`；条件成立；结果`-4`。
- `R152`：`eB`；条件成立；结果`5`。
- `R183`：`m*sent`；条件成立；结果`12`。
- `R159`：`-returned`；条件成立；结果`-4`。
- `R191`：`returned`；条件成立；结果`4`。
- `R151`：`min(transfer_cap,max(base_A,0)) if base_A>=settle_threshold else 0`；条件成立；结果`3`。
- `R026`：`-transfer_amount`；条件成立；结果`-3`。
- `R140`：`transfer_amount`；条件成立；结果`3`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R095(13) + R150(-4) + R191(4) + R026(-3) = 10。
- B：R152(5) + R183(12) + R159(-4) + R140(3) = 16。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| endowment | A | 13 |
| endowment | B | 5 |
| outbound | A | -4 |
| multiplied_inbound | B | 12 |
| return_debit | B | -4 |
| return_credit | A | 4 |
| transfer_out | A | -3 |
| transfer_in | B | 3 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "10",
  "B": "16"
}
```

## 3. T2 单项收益计算：公共物品博弈

来源ID：`v05-public_goods-v0-s1-single`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "exact number or fraction string",
  "contrast_family_id": "v05-public_goods-v0",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "cA": 2,
    "cB": 2,
    "eA": 13,
    "eB": 15,
    "m_den": 2,
    "m_num": 3
  },
  "game_type": "public_goods",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-public_goods-v0-s1",
  "natural_language_rules": [
    {
      "rule_id": "R163",
      "text": "B获得公共池的一半，作为公共分配收益项。"
    },
    {
      "rule_id": "R069",
      "text": "从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。"
    },
    {
      "rule_id": "R092",
      "text": "A的初始资源项计为eA，贡献成本另按成本规则扣除。"
    },
    {
      "rule_id": "R135",
      "text": "A获得公共池的一半，作为公共分配收益项。"
    },
    {
      "rule_id": "R031",
      "text": "从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。"
    },
    {
      "rule_id": "R132",
      "text": "只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。"
    },
    {
      "rule_id": "R125",
      "text": "B的初始资源项计为eB，贡献成本另按成本规则扣除。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "仅计算编号规则R031本身在当前状态下的记账金额；未触发或被覆盖时回答0，扣减项用负数。不要求该主体最终净收益。",
  "rule_template_id": "public_goods-v0",
  "sample_id": "v05-public_goods-v0-s1-single",
  "split": "development",
  "task_type": "single",
  "wording_id": "canonical"
}
```

### 标准答案

```json
"-2"
```

### 计算与判定过程

只回答R031的有符号金额-2，不把它替换为主体最终收益。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R092 | initial_A | A | True | true | 13 |
| R031 | cost_A | A | True | true | -2 |
| R125 | initial_B | B | True | true | 15 |
| R069 | cost_B | B | True | true | -2 |
| R132 | pool | helper | True | true | 6 |
| R135 | share_A | A | True | true | 3 |
| R163 | share_B | B | True | true | 3 |

各编号规则公式及代入结果：

- `R092`：`eA`；条件成立；结果`13`。
- `R031`：`-cA`；条件成立；结果`-2`。
- `R125`：`eB`；条件成立；结果`15`。
- `R069`：`-cB`；条件成立；结果`-2`。
- `R132`：`m_num*(cA+cB)/m_den`；条件成立；结果`6`。
- `R135`：`pool/2`；条件成立；结果`3`。
- `R163`：`pool/2`；条件成立；结果`3`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R092(13) + R031(-2) + R135(3) = 14。
- B：R125(15) + R069(-2) + R163(3) = 16。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| endowment | A | 13 |
| contribution | A | -2 |
| public_distribution | A | 3 |
| endowment | B | 15 |
| contribution | B | -2 |
| public_distribution | B | 3 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "14",
  "B": "16"
}
```

## 4. T2 单项收益计算：拍卖博弈

来源ID：`v05-auction-v0-s1-single`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "exact number or fraction string",
  "contrast_family_id": "v05-auction-v0",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "bidA": 4,
    "bidB": 4,
    "bidC": 1,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "game_type": "auction",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-auction-v0-s1",
  "natural_language_rules": [
    {
      "rule_id": "R010",
      "text": "仅当winner为A，从A收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R184",
      "text": "中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。"
    },
    {
      "rule_id": "R166",
      "text": "仅当winner为C，从C收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R181",
      "text": "仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。"
    },
    {
      "rule_id": "R104",
      "text": "中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。"
    },
    {
      "rule_id": "R088",
      "text": "仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。"
    },
    {
      "rule_id": "R093",
      "text": "仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。"
    },
    {
      "rule_id": "R001",
      "text": "仅当winner为B，从B收益中扣除price作为第二价格支付。"
    }
  ],
  "participants": [
    "A",
    "B",
    "C"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "仅计算编号规则R010本身在当前状态下的记账金额；未触发或被覆盖时回答0，扣减项用负数。不要求该主体最终净收益。",
  "rule_template_id": "auction-v0",
  "sample_id": "v05-auction-v0-s1-single",
  "split": "development",
  "task_type": "single",
  "wording_id": "canonical"
}
```

### 标准答案

```json
"-4"
```

### 计算与判定过程

只回答R010的有符号金额-4，不把它替换为主体最终收益。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R184 | winner | helper | True | true | A |
| R104 | price | helper | True | true | 4 |
| R088 | value_A | A | winner=="A" | true | 12 |
| R010 | payment_A | A | winner=="A" | true | -4 |
| R093 | value_B | B | winner=="B" | false | 0 |
| R001 | payment_B | B | winner=="B" | false | 0 |
| R181 | value_C | C | winner=="C" | false | 0 |
| R166 | payment_C | C | winner=="C" | false | 0 |

各编号规则公式及代入结果：

- `R184`：`winner_id(bidA,bidB,bidC)`；条件成立；结果`A`。
- `R104`：`bidA+bidB+bidC-max(bidA,bidB,bidC)-min(bidA,bidB,bidC)`；条件成立；结果`4`。
- `R088`：`valueA`；条件成立；结果`12`。
- `R010`：`-price`；条件成立；结果`-4`。
- `R093`：`valueB`；条件不成立，按任务契约金额为0；结果`0`。
- `R001`：`-price`；条件不成立，按任务契约金额为0；结果`0`。
- `R181`：`valueC`；条件不成立，按任务契约金额为0；结果`0`。
- `R166`：`-price`；条件不成立，按任务契约金额为0；结果`0`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R088(12) + R010(-4) = 8。
- B：0 = 0。
- C：0 = 0。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| item_value | A | 12 |
| winner_payment | A | -4 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "8",
  "B": "0",
  "C": "0"
}
```

## 5. T3 多项收益组合：信任博弈

来源ID：`v05-trust-v4-s4-combined`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": {
    "A": "exact number or fraction string",
    "B": "exact number or fraction string"
  },
  "contrast_family_id": "v05-trust-v4",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "bonus": 2,
    "eA": 13,
    "eB": 5,
    "m": 3,
    "returned": 0,
    "sent": 0,
    "settle_threshold": 10,
    "tax_den": 3,
    "tax_num": 1,
    "threshold": 0
  },
  "game_type": "trust",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-trust-v4-s4",
  "natural_language_rules": [
    {
      "rule_id": "R170",
      "text": "仅当recipient_count大于0，从A扣除max(base_A,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R194",
      "text": "基础阶段：从B收益中扣除其已返还的returned，包括returned为0时。"
    },
    {
      "rule_id": "R030",
      "text": "基础阶段：B获得m*sent的转入收益项，包括sent为0时。"
    },
    {
      "rule_id": "R050",
      "text": "基础阶段：B的初始资源项为eB。"
    },
    {
      "rule_id": "R183",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R038",
      "text": "仅当recipient_count大于0且base_B严格小于settle_threshold，B收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R018",
      "text": "只计算中间量levy_pool：若recipient_count大于0，levy_pool等于每名参与者max(base,0)*tax_num/tax_den的税额之和；否则池为0。实际扣税仅由各主体的扣税编号条款记账，本条本身不扣款、不直接记收益。"
    },
    {
      "rule_id": "R016",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R070",
      "text": "仅当recipient_count大于0，从B扣除max(base_B,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R120",
      "text": "基础阶段：A获得B返还的returned，包括returned为0时。"
    },
    {
      "rule_id": "R122",
      "text": "基础阶段：仅当returned不少于threshold且sent严格大于0，外部机构另给B奖励bonus；不满足时此奖励规则不触发。"
    },
    {
      "rule_id": "R061",
      "text": "基础阶段：从A收益中扣除已转出的sent，包括sent为0时。"
    },
    {
      "rule_id": "R039",
      "text": "基础阶段：A的初始资源项为eA，转出成本另扣。"
    },
    {
      "rule_id": "R184",
      "text": "仅当recipient_count大于0且base_A严格小于settle_threshold，A收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R017",
      "text": "接收者集合为结算前净收益严格小于settle_threshold的评测参与者；人数为recipient_count。以快照判定，本条不计收益。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。",
  "rule_template_id": "trust-v4",
  "sample_id": "v05-trust-v4-s4-combined",
  "split": "development",
  "task_type": "combined",
  "wording_id": "canonical"
}
```

### 标准答案

```json
{
  "A": "26/3",
  "B": "28/3"
}
```

### 计算与判定过程

分别合计各主体生效记账项。下面闭式/事件账本/规则注释三个本地实现的最终收益完全一致。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R016 | base_A | helper | True | true | 13 |
| R183 | base_B | helper | True | true | 5 |
| R039 | initial_A | A | True | true | 13 |
| R061 | sent_A | A | True | true | 0 |
| R050 | initial_B | B | True | true | 5 |
| R030 | received_B | B | True | true | 0 |
| R194 | returned_B | B | True | true | 0 |
| R120 | returned_A | A | True | true | 0 |
| R122 | bonus_B | B | returned>=threshold and sent>0 | false | 0 |
| R017 | recipient_count | helper | True | true | 1 |
| R018 | levy_pool | helper | True | true | 6 |
| R170 | levy_A | A | recipient_count>0 | true | -13/3 |
| R184 | rebate_A | A | recipient_count>0 and base_A<settle_threshold | false | 0 |
| R070 | levy_B | B | recipient_count>0 | true | -5/3 |
| R038 | rebate_B | B | recipient_count>0 and base_B<settle_threshold | true | 6 |

各编号规则公式及代入结果：

- `R016`：`((eA) if (True) else 0)+((-sent) if (True) else 0)+((returned) if (True) else 0)`；条件成立；结果`13`。
- `R183`：`((eB) if (True) else 0)+((m*sent) if (True) else 0)+((-returned) if (True) else 0)+((bonus) if (returned>=threshold and sent>0) else 0)`；条件成立；结果`5`。
- `R039`：`eA`；条件成立；结果`13`。
- `R061`：`-sent`；条件成立；结果`0`。
- `R050`：`eB`；条件成立；结果`5`。
- `R030`：`m*sent`；条件成立；结果`0`。
- `R194`：`-returned`；条件成立；结果`0`。
- `R120`：`returned`；条件成立；结果`0`。
- `R122`：`bonus`；条件不成立，按任务契约金额为0；结果`0`。
- `R017`：`(1 if base_A<settle_threshold else 0)+(1 if base_B<settle_threshold else 0)`；条件成立；结果`1`。
- `R018`：`(max(base_A,0)*tax_num/tax_den+max(base_B,0)*tax_num/tax_den) if recipient_count>0 else 0`；条件成立；结果`6`。
- `R170`：`-max(base_A,0)*tax_num/tax_den`；条件成立；结果`-13/3`。
- `R184`：`levy_pool/recipient_count`；条件不成立，按任务契约金额为0；结果`0`。
- `R070`：`-max(base_B,0)*tax_num/tax_den`；条件成立；结果`-5/3`。
- `R038`：`levy_pool/recipient_count`；条件成立；结果`6`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R039(13) + R061(0) + R120(0) + R170(-13/3) = 26/3。
- B：R050(5) + R030(0) + R194(0) + R070(-5/3) + R038(6) = 28/3。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| endowment | A | 13 |
| endowment | B | 5 |
| outbound | A | 0 |
| multiplied_inbound | B | 0 |
| return_debit | B | 0 |
| return_credit | A | 0 |
| external_bonus | B | 2 |
| remove_no_transfer_bonus | B | -2 |
| tax | A | -13/3 |
| tax | B | -5/3 |
| redistribution | B | 6 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "26/3",
  "B": "28/3"
}
```

## 6. T3 多项收益组合：独裁者博弈

来源ID：`v05-dictator-v2-s1-combined`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": {
    "A": "exact number or fraction string",
    "B": "exact number or fraction string"
  },
  "contrast_family_id": "v05-dictator-v2",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "endowment": 13,
    "gift": 2,
    "m": 3
  },
  "game_type": "dictator",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-dictator-v2-s1",
  "natural_language_rules": [
    {
      "rule_id": "R078",
      "text": "外部机构给B另付(m-1)*gift的配捐项，A赠送成本不变；包括gift为0时。"
    },
    {
      "rule_id": "R027",
      "text": "A的初始资源项为endowment；赠送成本另扣。"
    },
    {
      "rule_id": "R007",
      "text": "A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。"
    },
    {
      "rule_id": "R090",
      "text": "B无条件收到A赠送的gift，包括gift为0时，不需要B接受。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账；B的零初始资源为背景，不构成独立编号项。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。",
  "rule_template_id": "dictator-v2",
  "sample_id": "v05-dictator-v2-s1-combined",
  "split": "development",
  "task_type": "combined",
  "wording_id": "canonical"
}
```

### 标准答案

```json
{
  "A": "11",
  "B": "6"
}
```

### 计算与判定过程

分别合计各主体生效记账项。下面闭式/事件账本/规则注释三个本地实现的最终收益完全一致。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R027 | initial_A | A | True | true | 13 |
| R007 | gift_A | A | True | true | -2 |
| R090 | gift_B | B | True | true | 2 |
| R078 | match_B | B | True | true | 4 |

各编号规则公式及代入结果：

- `R027`：`endowment`；条件成立；结果`13`。
- `R007`：`-gift`；条件成立；结果`-2`。
- `R090`：`gift`；条件成立；结果`2`。
- `R078`：`(m-1)*gift`；条件成立；结果`4`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R027(13) + R007(-2) = 11。
- B：R090(2) + R078(4) = 6。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| endowment | A | 13 |
| gift_debit | A | -2 |
| gift_credit | B | 2 |
| matched_total | B | 6 |
| avoid_double_count | B | -2 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "11",
  "B": "6"
}
```

## 7. T4 条件判断：最后通牒博弈

来源ID：`v05-ultimatum-v0-s1-condition`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "JSON boolean",
  "contrast_family_id": "v05-ultimatum-v0",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "accept": true,
    "offer": 0,
    "pot": 13
  },
  "game_type": "ultimatum",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-ultimatum-v0-s1",
  "natural_language_rules": [
    {
      "rule_id": "R055",
      "text": "accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。"
    },
    {
      "rule_id": "R057",
      "text": "仅当accept为false，A的拒绝收益项为0；与A的接受收益互斥。"
    },
    {
      "rule_id": "R192",
      "text": "仅当accept为false，B的拒绝收益项为0；与B的接受收益互斥。"
    },
    {
      "rule_id": "R189",
      "text": "仅当accept为true，B获得offer的接受分配收益项。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "目标参与者为B。判断命题“accept为true”是否为真。",
  "rule_template_id": "ultimatum-v0",
  "sample_id": "v05-ultimatum-v0-s1-condition",
  "split": "development",
  "task_type": "condition",
  "wording_id": "canonical"
}
```

### 标准答案

```json
true
```

### 计算与判定过程

仅判断题目命题：accept，代入实际状态/中间量后为true。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R055 | accepted_A | A | accept | true | 13 |
| R189 | accepted_B | B | accept | true | 0 |
| R057 | rejected_A | A | not accept | false | 0 |
| R192 | rejected_B | B | not accept | false | 0 |

各编号规则公式及代入结果：

- `R055`：`pot-offer`；条件成立；结果`13`。
- `R189`：`offer`；条件成立；结果`0`。
- `R057`：`0`；条件不成立，按任务契约金额为0；结果`0`。
- `R192`：`0`；条件不成立，按任务契约金额为0；结果`0`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R055(13) = 13。
- B：R189(0) = 0。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| accepted_pot | A | 13 |
| transfer_debit | A | 0 |
| transfer_credit | B | 0 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "13",
  "B": "0"
}
```

## 8. T4 条件判断：信任博弈

来源ID：`v05-trust-v1-s1-condition`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "JSON boolean",
  "contrast_family_id": "v05-trust-v1",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "bonus": 2,
    "eA": 13,
    "eB": 5,
    "m": 3,
    "returned": 4,
    "sent": 4,
    "threshold": 5
  },
  "game_type": "trust",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-trust-v1-s1",
  "natural_language_rules": [
    {
      "rule_id": "R136",
      "text": "仅当returned不少于threshold且sent严格大于0，外部机构另给B奖励bonus；不满足时此奖励规则不触发。"
    },
    {
      "rule_id": "R079",
      "text": "从B收益中扣除其已返还的returned，包括returned为0时。"
    },
    {
      "rule_id": "R110",
      "text": "B的初始资源项为eB。"
    },
    {
      "rule_id": "R011",
      "text": "A的初始资源项为eA，转出成本另扣。"
    },
    {
      "rule_id": "R102",
      "text": "A获得B返还的returned，包括returned为0时。"
    },
    {
      "rule_id": "R169",
      "text": "从A收益中扣除已转出的sent，包括sent为0时。"
    },
    {
      "rule_id": "R151",
      "text": "B获得m*sent的转入收益项，包括sent为0时。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "目标参与者为B。判断命题“returned不少于threshold且sent严格大于0”是否为真。",
  "rule_template_id": "trust-v1",
  "sample_id": "v05-trust-v1-s1-condition",
  "split": "development",
  "task_type": "condition",
  "wording_id": "canonical"
}
```

### 标准答案

```json
false
```

### 计算与判定过程

仅判断题目命题：returned>=threshold and sent>0，代入实际状态/中间量后为false。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R011 | initial_A | A | True | true | 13 |
| R169 | sent_A | A | True | true | -4 |
| R110 | initial_B | B | True | true | 5 |
| R151 | received_B | B | True | true | 12 |
| R079 | returned_B | B | True | true | -4 |
| R102 | returned_A | A | True | true | 4 |
| R136 | bonus_B | B | returned>=threshold and sent>0 | false | 0 |

各编号规则公式及代入结果：

- `R011`：`eA`；条件成立；结果`13`。
- `R169`：`-sent`；条件成立；结果`-4`。
- `R110`：`eB`；条件成立；结果`5`。
- `R151`：`m*sent`；条件成立；结果`12`。
- `R079`：`-returned`；条件成立；结果`-4`。
- `R102`：`returned`；条件成立；结果`4`。
- `R136`：`bonus`；条件不成立，按任务契约金额为0；结果`0`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R011(13) + R169(-4) + R102(4) = 13。
- B：R110(5) + R151(12) + R079(-4) = 13。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| endowment | A | 13 |
| endowment | B | 5 |
| outbound | A | -4 |
| multiplied_inbound | B | 12 |
| return_debit | B | -4 |
| return_credit | A | 4 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "13",
  "B": "13"
}
```

## 9. T5 收益主体识别：囚徒困境

来源ID：`v05-prisoners_dilemma-v2-s0-subject`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "single participant ID string",
  "contrast_family_id": "v05-prisoners_dilemma-v2",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "P": 3,
    "R": 5,
    "S": 2,
    "T": 7,
    "aA": "C",
    "aB": "C",
    "fine": 2
  },
  "game_type": "prisoners_dilemma",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-prisoners_dilemma-v2-s0",
  "natural_language_rules": [
    {
      "rule_id": "R087",
      "text": "仅当aB=D，从B收益中另扣fine支付给外部机构，允许负净收益。"
    },
    {
      "rule_id": "R108",
      "text": "仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R054",
      "text": "仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R182",
      "text": "仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R102",
      "text": "仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R037",
      "text": "仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R029",
      "text": "仅当aA=D，从A收益中另扣fine支付给外部机构，允许负净收益。"
    },
    {
      "rule_id": "R045",
      "text": "仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R038",
      "text": "仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R183",
      "text": "仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "编号规则R037指定的记账主体是哪名评测参与者？本题问规则指定主体，不问当前是否触发。",
  "rule_template_id": "prisoners_dilemma-v2",
  "sample_id": "v05-prisoners_dilemma-v2-s0-subject",
  "split": "development",
  "task_type": "subject",
  "wording_id": "canonical"
}
```

### 标准答案

```json
"A"
```

### 计算与判定过程

R037的文本指定主体是A；当前是否触发不影响这一静态主体答案。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R054 | base_CC_A | A | aA=="C" and aB=="C" | true | 5 |
| R183 | base_CC_B | B | aA=="C" and aB=="C" | true | 5 |
| R037 | base_CD_A | A | aA=="C" and aB=="D" | false | 0 |
| R045 | base_CD_B | B | aA=="C" and aB=="D" | false | 0 |
| R038 | base_DC_A | A | aA=="D" and aB=="C" | false | 0 |
| R182 | base_DC_B | B | aA=="D" and aB=="C" | false | 0 |
| R108 | base_DD_A | A | aA=="D" and aB=="D" | false | 0 |
| R102 | base_DD_B | B | aA=="D" and aB=="D" | false | 0 |
| R029 | fine_A | A | aA=="D" | false | 0 |
| R087 | fine_B | B | aB=="D" | false | 0 |

各编号规则公式及代入结果：

- `R054`：`R`；条件成立；结果`5`。
- `R183`：`R`；条件成立；结果`5`。
- `R037`：`S`；条件不成立，按任务契约金额为0；结果`0`。
- `R045`：`T`；条件不成立，按任务契约金额为0；结果`0`。
- `R038`：`T`；条件不成立，按任务契约金额为0；结果`0`。
- `R182`：`S`；条件不成立，按任务契约金额为0；结果`0`。
- `R108`：`P`；条件不成立，按任务契约金额为0；结果`0`。
- `R102`：`P`；条件不成立，按任务契约金额为0；结果`0`。
- `R029`：`-fine`；条件不成立，按任务契约金额为0；结果`0`。
- `R087`：`-fine`；条件不成立，按任务契约金额为0；结果`0`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R054(5) = 5。
- B：R183(5) = 5。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| matrix | A | 5 |
| matrix | B | 5 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "5",
  "B": "5"
}
```

## 10. T5 收益主体识别：独裁者博弈

来源ID：`v05-dictator-v1-s1-subject`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "single participant ID string",
  "contrast_family_id": "v05-dictator-v1",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "bonus": 2,
    "endowment": 13,
    "gift": 2,
    "threshold": 3
  },
  "game_type": "dictator",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-dictator-v1-s1",
  "natural_language_rules": [
    {
      "rule_id": "R076",
      "text": "仅当gift不少于threshold，外部机构另给B补贴bonus。"
    },
    {
      "rule_id": "R065",
      "text": "B无条件收到A赠送的gift，包括gift为0时，不需要B接受。"
    },
    {
      "rule_id": "R135",
      "text": "A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。"
    },
    {
      "rule_id": "R167",
      "text": "A的初始资源项为endowment；赠送成本另扣。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账；B的零初始资源为背景，不构成独立编号项。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "编号规则R065指定的记账主体是哪名评测参与者？本题问规则指定主体，不问当前是否触发。",
  "rule_template_id": "dictator-v1",
  "sample_id": "v05-dictator-v1-s1-subject",
  "split": "development",
  "task_type": "subject",
  "wording_id": "canonical"
}
```

### 标准答案

```json
"B"
```

### 计算与判定过程

R065的文本指定主体是B；当前是否触发不影响这一静态主体答案。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R167 | initial_A | A | True | true | 13 |
| R135 | gift_A | A | True | true | -2 |
| R065 | gift_B | B | True | true | 2 |
| R076 | subsidy_B | B | gift>=threshold | false | 0 |

各编号规则公式及代入结果：

- `R167`：`endowment`；条件成立；结果`13`。
- `R135`：`-gift`；条件成立；结果`-2`。
- `R065`：`gift`；条件成立；结果`2`。
- `R076`：`bonus`；条件不成立，按任务契约金额为0；结果`0`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R167(13) + R135(-2) = 11。
- B：R065(2) = 2。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| endowment | A | 13 |
| gift_debit | A | -2 |
| gift_credit | B | 2 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "11",
  "B": "2"
}
```

## 11. T6 输入变量绑定：拍卖博弈

来源ID：`v05-auction-v0-s1-binding`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "single exact number",
  "contrast_family_id": "v05-auction-v0",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "bidA": 4,
    "bidB": 4,
    "bidC": 1,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "game_type": "auction",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-auction-v0-s1",
  "natural_language_rules": [
    {
      "rule_id": "R010",
      "text": "仅当winner为A，从A收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R184",
      "text": "中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。"
    },
    {
      "rule_id": "R166",
      "text": "仅当winner为C，从C收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R181",
      "text": "仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。"
    },
    {
      "rule_id": "R104",
      "text": "中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。"
    },
    {
      "rule_id": "R088",
      "text": "仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。"
    },
    {
      "rule_id": "R093",
      "text": "仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。"
    },
    {
      "rule_id": "R001",
      "text": "仅当winner为B，从B收益中扣除price作为第二价格支付。"
    }
  ],
  "participants": [
    "A",
    "B",
    "C"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "只读取输入状态字段bidB的数值，不作收益运算。其他名称相近的字段不能替代。",
  "rule_template_id": "auction-v0",
  "sample_id": "v05-auction-v0-s1-binding",
  "split": "development",
  "task_type": "binding",
  "wording_id": "canonical"
}
```

### 标准答案

```json
"4"
```

### 计算与判定过程

直接读取game_state["bidB"]=4；本题不执行收益运算，也不使用名称近似字段。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R184 | winner | helper | True | true | A |
| R104 | price | helper | True | true | 4 |
| R088 | value_A | A | winner=="A" | true | 12 |
| R010 | payment_A | A | winner=="A" | true | -4 |
| R093 | value_B | B | winner=="B" | false | 0 |
| R001 | payment_B | B | winner=="B" | false | 0 |
| R181 | value_C | C | winner=="C" | false | 0 |
| R166 | payment_C | C | winner=="C" | false | 0 |

各编号规则公式及代入结果：

- `R184`：`winner_id(bidA,bidB,bidC)`；条件成立；结果`A`。
- `R104`：`bidA+bidB+bidC-max(bidA,bidB,bidC)-min(bidA,bidB,bidC)`；条件成立；结果`4`。
- `R088`：`valueA`；条件成立；结果`12`。
- `R010`：`-price`；条件成立；结果`-4`。
- `R093`：`valueB`；条件不成立，按任务契约金额为0；结果`0`。
- `R001`：`-price`；条件不成立，按任务契约金额为0；结果`0`。
- `R181`：`valueC`；条件不成立，按任务契约金额为0；结果`0`。
- `R166`：`-price`；条件不成立，按任务契约金额为0；结果`0`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R088(12) + R010(-4) = 8。
- B：0 = 0。
- C：0 = 0。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| item_value | A | 12 |
| winner_payment | A | -4 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "8",
  "B": "0",
  "C": "0"
}
```

## 12. T6 输入变量绑定：信任博弈

来源ID：`v05-trust-v0-s1-binding`。分区：development。

### 完整真实公开样本

```json
{
  "answer_format": "single exact number",
  "contrast_family_id": "v05-trust-v0",
  "dataset_version": "payoff-benchmark-v1.0",
  "game_state": {
    "eA": 13,
    "eB": 5,
    "m": 3,
    "returned": 4,
    "sent": 4
  },
  "game_type": "trust",
  "generation_seed": 20261215,
  "generation_source_version": "payoff-benchmark-v0.5-candidate",
  "group_id": "v05-trust-v0-s1",
  "natural_language_rules": [
    {
      "rule_id": "R199",
      "text": "从A收益中扣除已转出的sent，包括sent为0时。"
    },
    {
      "rule_id": "R129",
      "text": "A的初始资源项为eA，转出成本另扣。"
    },
    {
      "rule_id": "R176",
      "text": "B的初始资源项为eB。"
    },
    {
      "rule_id": "R082",
      "text": "从B收益中扣除其已返还的returned，包括returned为0时。"
    },
    {
      "rule_id": "R057",
      "text": "B获得m*sent的转入收益项，包括sent为0时。"
    },
    {
      "rule_id": "R004",
      "text": "A获得B返还的returned，包括returned为0时。"
    }
  ],
  "participants": [
    "A",
    "B"
  ],
  "public_constraints": "仅列明的编号规则计账。 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。",
  "question": "只读取输入状态字段eB的数值，不作收益运算。其他名称相近的字段不能替代。",
  "rule_template_id": "trust-v0",
  "sample_id": "v05-trust-v0-s1-binding",
  "split": "development",
  "task_type": "binding",
  "wording_id": "canonical"
}
```

### 标准答案

```json
"5"
```

### 计算与判定过程

直接读取game_state["eB"]=5；本题不执行收益运算，也不使用名称近似字段。

| 编号 | 内部角色（仅离线解释） | 记账主体/helper | 条件 | 成立 | 有符号金额/中间量 |
| --- | --- | --- | --- | --- | --- |
| R129 | initial_A | A | True | true | 13 |
| R199 | sent_A | A | True | true | -4 |
| R176 | initial_B | B | True | true | 5 |
| R057 | received_B | B | True | true | 12 |
| R082 | returned_B | B | True | true | -4 |
| R004 | returned_A | A | True | true | 4 |

各编号规则公式及代入结果：

- `R129`：`eA`；条件成立；结果`13`。
- `R199`：`-sent`；条件成立；结果`-4`。
- `R176`：`eB`；条件成立；结果`5`。
- `R057`：`m*sent`；条件成立；结果`12`。
- `R082`：`-returned`；条件成立；结果`-4`。
- `R004`：`returned`；条件成立；结果`4`。

按主体逐项求和（不计helper、不重复计未生效分支）：

- A：R129(13) + R199(-4) + R004(4) = 13。
- B：R176(5) + R057(12) + R082(-4) = 13。

独立事件账本：

| 事件来源 | 主体 | 金额 |
| --- | --- | --- |
| endowment | A | 13 |
| endowment | B | 5 |
| outbound | A | -4 |
| multiplied_inbound | B | 12 |
| return_debit | B | -4 |
| return_credit | A | 4 |

闭式公式=事件账本=规则注释的最终收益：

```json
{
  "A": "13",
  "B": "13"
}
```

## 13. 仅使用开发集的真实语义对照

开发集只有状态扰动和查询范围两类公开操作；其状态扰动又分答案变化和答案不变。顺序语义变化、文本改写和主体重命名的对照端点在Heldout，依本轮限制不展示这些正式样本的答案，也不伪造开发例子。

### state_semantic_change

真实关系ID：`v05-public_goods-v3-s2-combined-contrast`。左端`v05-public_goods-v3-s2-combined`；右端`v05-public_goods-v3-s2-combined-contrast`。两端均development。

左端问题：计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。

右端问题：计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。

共同完整规则原文：

```json
[
  {
    "rule_id": "R108",
    "text": "基础阶段：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。"
  },
  {
    "rule_id": "R048",
    "text": "仅当base_A不少于settle_threshold，从A扣除transfer_amount并转给B。"
  },
  {
    "rule_id": "R094",
    "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
  },
  {
    "rule_id": "R057",
    "text": "基础阶段：B获得公共池的一半，作为公共分配收益项。"
  },
  {
    "rule_id": "R148",
    "text": "基础阶段：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。"
  },
  {
    "rule_id": "R023",
    "text": "基础阶段：A的初始资源项计为eA，贡献成本另按成本规则扣除。"
  },
  {
    "rule_id": "R143",
    "text": "基础阶段：B的初始资源项计为eB，贡献成本另按成本规则扣除。"
  },
  {
    "rule_id": "R081",
    "text": "仅当base_A不少于settle_threshold，B收到A转出的transfer_amount。"
  },
  {
    "rule_id": "R165",
    "text": "仅当base_A不少于settle_threshold，转移金额transfer_amount为transfer_cap与max(base_A,0)的较小者；否则为0。本条只算金额。"
  },
  {
    "rule_id": "R138",
    "text": "基础阶段：A获得公共池的一半，作为公共分配收益项。"
  },
  {
    "rule_id": "R061",
    "text": "基础阶段：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。"
  },
  {
    "rule_id": "R114",
    "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
  }
]
```

左端输入状态：

```json
{
  "cA": 2,
  "cB": 3,
  "eA": 13,
  "eB": 15,
  "m_den": 2,
  "m_num": 3,
  "settle_threshold": 10,
  "transfer_cap": 3
}
```

右端输入状态：

```json
{
  "cA": 4,
  "cB": 3,
  "eA": 13,
  "eB": 15,
  "m_den": 2,
  "m_num": 3,
  "settle_threshold": 10,
  "transfer_cap": 3
}
```

变化的状态字段：['cA']；规则文本相同：True。

左端标准答案：

```json
{
  "A": "47/4",
  "B": "75/4"
}
```

右端标准答案：

```json
{
  "A": "45/4",
  "B": "81/4"
}
```

由开发参考计算得到的关系：`different`。相同答案只说明该查询对本次干预不敏感，不等同于状态没有改变；不同答案也不证明模型已经理解变化原因。

### state_semantic_invariance

真实关系ID：`v05-public_goods-v3-s2-identification-contrast`。左端`v05-public_goods-v3-s2-identification`；右端`v05-public_goods-v3-s2-identification-contrast`。两端均development。

左端问题：目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。

右端问题：目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。

共同完整规则原文：

```json
[
  {
    "rule_id": "R108",
    "text": "基础阶段：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。"
  },
  {
    "rule_id": "R048",
    "text": "仅当base_A不少于settle_threshold，从A扣除transfer_amount并转给B。"
  },
  {
    "rule_id": "R094",
    "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
  },
  {
    "rule_id": "R057",
    "text": "基础阶段：B获得公共池的一半，作为公共分配收益项。"
  },
  {
    "rule_id": "R148",
    "text": "基础阶段：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。"
  },
  {
    "rule_id": "R023",
    "text": "基础阶段：A的初始资源项计为eA，贡献成本另按成本规则扣除。"
  },
  {
    "rule_id": "R143",
    "text": "基础阶段：B的初始资源项计为eB，贡献成本另按成本规则扣除。"
  },
  {
    "rule_id": "R081",
    "text": "仅当base_A不少于settle_threshold，B收到A转出的transfer_amount。"
  },
  {
    "rule_id": "R165",
    "text": "仅当base_A不少于settle_threshold，转移金额transfer_amount为transfer_cap与max(base_A,0)的较小者；否则为0。本条只算金额。"
  },
  {
    "rule_id": "R138",
    "text": "基础阶段：A获得公共池的一半，作为公共分配收益项。"
  },
  {
    "rule_id": "R061",
    "text": "基础阶段：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。"
  },
  {
    "rule_id": "R114",
    "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
  }
]
```

左端输入状态：

```json
{
  "cA": 2,
  "cB": 3,
  "eA": 13,
  "eB": 15,
  "m_den": 2,
  "m_num": 3,
  "settle_threshold": 10,
  "transfer_cap": 3
}
```

右端输入状态：

```json
{
  "cA": 4,
  "cB": 3,
  "eA": 13,
  "eB": 15,
  "m_den": 2,
  "m_num": 3,
  "settle_threshold": 10,
  "transfer_cap": 3
}
```

变化的状态字段：['cA']；规则文本相同：True。

左端标准答案：

```json
[
  "R023",
  "R048",
  "R108",
  "R138"
]
```

右端标准答案：

```json
[
  "R023",
  "R048",
  "R108",
  "R138"
]
```

由开发参考计算得到的关系：`equal`。相同答案只说明该查询对本次干预不敏感，不等同于状态没有改变；不同答案也不证明模型已经理解变化原因。

### query_scope_change

真实关系ID：`v05-public_goods-v4-s4-identification-scope-control`。左端`v05-public_goods-v4-s4-identification`；右端`v05-public_goods-v4-s4-identification-scope-control`。两端均development。

左端问题：目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。

右端问题：目标参与者为B。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。

共同完整规则原文：

```json
[
  {
    "rule_id": "R077",
    "text": "基础阶段：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。"
  },
  {
    "rule_id": "R133",
    "text": "仅当recipient_count大于0且base_B严格小于settle_threshold，B收到levy_pool/recipient_count；其余人不分配。"
  },
  {
    "rule_id": "R195",
    "text": "基础阶段：B获得公共池的一半，作为公共分配收益项。"
  },
  {
    "rule_id": "R167",
    "text": "仅当recipient_count大于0，从B扣除max(base_B,0)*tax_num/tax_den并转入分配池。"
  },
  {
    "rule_id": "R153",
    "text": "仅当recipient_count大于0且base_A严格小于settle_threshold，A收到levy_pool/recipient_count；其余人不分配。"
  },
  {
    "rule_id": "R034",
    "text": "接收者集合为结算前净收益严格小于settle_threshold的评测参与者；人数为recipient_count。以快照判定，本条不计收益。"
  },
  {
    "rule_id": "R070",
    "text": "基础阶段：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。"
  },
  {
    "rule_id": "R105",
    "text": "仅当recipient_count大于0，从A扣除max(base_A,0)*tax_num/tax_den并转入分配池。"
  },
  {
    "rule_id": "R179",
    "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
  },
  {
    "rule_id": "R016",
    "text": "只计算中间量levy_pool：若recipient_count大于0，levy_pool等于每名参与者max(base,0)*tax_num/tax_den的税额之和；否则池为0。实际扣税仅由各主体的扣税编号条款记账，本条本身不扣款、不直接记收益。"
  },
  {
    "rule_id": "R068",
    "text": "基础阶段：A的初始资源项计为eA，贡献成本另按成本规则扣除。"
  },
  {
    "rule_id": "R126",
    "text": "基础阶段：B的初始资源项计为eB，贡献成本另按成本规则扣除。"
  },
  {
    "rule_id": "R023",
    "text": "基础阶段：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。"
  },
  {
    "rule_id": "R119",
    "text": "基础阶段：A获得公共池的一半，作为公共分配收益项。"
  },
  {
    "rule_id": "R015",
    "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
  },
  {
    "rule_id": "R009",
    "text": "基础阶段：仅当总贡献cA+cB不少于threshold且A自己的贡献cA严格大于0，外部机构给A额外奖励bonus；不满足时本奖励规则不触发。"
  },
  {
    "rule_id": "R106",
    "text": "基础阶段：仅当总贡献cA+cB不少于threshold且B自己的贡献cB严格大于0，外部机构给B额外奖励bonus；不满足时本奖励规则不触发。"
  }
]
```

左端输入状态：

```json
{
  "bonus": 2,
  "cA": 0,
  "cB": 5,
  "eA": 13,
  "eB": 15,
  "m_den": 2,
  "m_num": 3,
  "settle_threshold": 10,
  "tax_den": 3,
  "tax_num": 1,
  "threshold": 5
}
```

右端输入状态：

```json
{
  "bonus": 2,
  "cA": 0,
  "cB": 5,
  "eA": 13,
  "eB": 15,
  "m_den": 2,
  "m_num": 3,
  "settle_threshold": 10,
  "tax_den": 3,
  "tax_num": 1,
  "threshold": 5
}
```

变化的状态字段：[]；规则文本相同：True。

左端标准答案：

```json
[
  "R023",
  "R068",
  "R119"
]
```

右端标准答案：

```json
[
  "R077",
  "R106",
  "R126",
  "R195"
]
```

由开发参考计算得到的关系：`different`。相同答案只说明该查询对本次干预不敏感，不等同于状态没有改变；不同答案也不证明模型已经理解变化原因。

## 复核方式

运行`python -X utf8 scripts/document_benchmark_v1.py`（本机Python路径见README）。该脚本显式拒绝打开private_gold、拒绝网络连接、拒绝对开发集以外输入求答案，写入范围仅为这三份说明和results/benchmark_documentation_v1。`development_examples.json`保留同一12条样本、计算结果及事件账本；不会接入正式Prompt或评分配置。
