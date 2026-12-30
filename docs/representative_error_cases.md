# 真实错误案例与参考轨迹

阶段性离线分析，快照：2026-12-15T19:18:41.481843+08:00。本报告不是完整正式实验结果；新增API调用0，Benchmark/Prompt/Gold/主评分器/SAP均未修改。结论限于已观察覆盖，原完整A方案仍未完成。

## 案例选择与证据规则

按预先定义现象类别、sample_id和cell字典序选首例；另取五个观察游戏的分步错误首例及最终答案正确但可见计算错误反例。重复案例合并类别，不为支持某增强方法挑选；完整病例库包含全部错误/协议失败及检测到的可见轨迹矛盾。没有足够主体/字段语义错误时不虚构该类例子。全部原始回答完整展示，未截断、未补引号、未改答案。

| 优先覆盖类别 | 命中响应数（可重叠） | 是否有可展示案例 |
| --- | --- | --- |
| output_protocol | 64 | 有 |
| rule_identification | 105 | 有 |
| single_correct_combined_wrong | 57 | 有 |
| condition_or_propagation | 54 | 有 |
| subject_or_binding | 0 | 无充分符合样本 |
| tax_redistribution | 37 | 有 |
| order_sensitive | 129 | 有 |
| snapshot | 318 | 有 |
| both_prompts_wrong | 86 | 有 |
| stepwise_introduced | 4 | 有 |
| explicit_arithmetic_contradiction | 11 | 有 |

## 案例1：v05-auction-v1-s2-identification-contrast / Direct

类别：output_protocol。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-auction-v1-s2-identification-contrast",
  "game": "auction",
  "template": "auction-v1",
  "rules": [
    {
      "rule_id": "R152",
      "text": "仅当winner为C，从C收益中扣除bidC作为第一价格支付。"
    },
    {
      "rule_id": "R174",
      "text": "仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。"
    },
    {
      "rule_id": "R045",
      "text": "仅当winner为B，从B收益中扣除bidB作为第一价格支付。"
    },
    {
      "rule_id": "R199",
      "text": "中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。"
    },
    {
      "rule_id": "R193",
      "text": "仅当winner为A，从A收益中扣除bidA作为第一价格支付。"
    },
    {
      "rule_id": "R100",
      "text": "仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。"
    },
    {
      "rule_id": "R020",
      "text": "仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。"
    }
  ],
  "state": {
    "bidA": 3,
    "bidB": 6,
    "bidC": 3,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "question": "目标参与者为C。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。"
}
```

### 标准答案与参考计算

```json
[]
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| item_value | B | 11 |
| winner_payment | B | -6 |

```json
{
  "final_payoffs": {
    "A": "0",
    "B": "5",
    "C": "0"
  },
  "selected_component": "payment_B",
  "binding_field": "valueA"
}
```

### 原始模型回答

```text
<<<["R020"]>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-29.json`。

另一提示的同题原始回答（原样）：

```text
最高报价为B的6，故winner=B；C未胜出，R020、R152均不触发。R199只确定中间量winner，不直接计入C收益。其余规则作用于A或B，与目标参与者C无关。因此没有规则直接计入C的最终净收益。

<<<ANSWER>>>
[]
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": false,
  "interpretable": false,
  "semantic_correct": false,
  "primary_observable": "E1",
  "secondary_observable": [
    "E15"
  ],
  "answer_difference": {},
  "internal_cause": "E15",
  "local_evidence": [],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-auction-v1-s2-combined-contrast",
      "task": "combined",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v1-s2-identification-contrast",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v1-s2-condition-contrast",
      "task": "condition",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例2：v05-auction-v0-s2-identification / Direct

类别：rule_identification。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-auction-v0-s2-identification",
  "game": "auction",
  "template": "auction-v0",
  "rules": [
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
  "state": {
    "bidA": 1,
    "bidB": 6,
    "bidC": 3,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "question": "目标参与者为C。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。"
}
```

### 标准答案与参考计算

```json
[]
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| item_value | B | 11 |
| winner_payment | B | -3 |

```json
{
  "final_payoffs": {
    "A": "0",
    "B": "8",
    "C": "0"
  },
  "selected_component": "value_B",
  "binding_field": "bidC"
}
```

### 原始模型回答

```text
<<<ANSWER>>>
["R166", "R181"]
<<<END>>>
```

完整raw来源：`results/formal_provider_v2_parallel/raw/deepseek_official/attempt-26.json`。

另一提示的同题原始回答（原样）：

```text
报价：A=1，B=6，C=3。最高报价者为B，故 winner=B，C 未胜出。第二高报价 price=3。目标参与者为C，C 未胜出，因此 C 的估值收益规则 R181 与支付扣除规则 R166 均不触发；其余规则或只定中间量，或作用于 A/B，均不直接计入 C 的最终净收益。最终生效且直接计入 C 的规则集合为空。

<<<ANSWER>>>
[]
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E2",
  "secondary_observable": [],
  "answer_difference": {
    "missing_rule_ids": [],
    "extra_rule_ids": [
      "R166",
      "R181"
    ]
  },
  "internal_cause": "E15",
  "local_evidence": [
    {
      "extra_selected_rule_roles": [
        {
          "rule_id": "R166",
          "role": "payment_C",
          "target": "C",
          "condition": "winner==\"C\""
        },
        {
          "rule_id": "R181",
          "role": "value_C",
          "target": "C",
          "condition": "winner==\"C\""
        }
      ],
      "omitted_active_zero_rules": []
    }
  ],
  "candidate_explanations": [
    {
      "code": "E14",
      "pattern": "Extra selected rule(s): inspect whether target/scope misunderstood; answer alone does not establish cause"
    }
  ],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-auction-v0-s2-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v0-s2-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v0-s2-combined",
      "task": "combined",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v0-s2-condition",
      "task": "condition",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v0-s2-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v0-s2-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例3：v05-auction-v0-s2-combined / Direct

类别：single_correct_combined_wrong。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-auction-v0-s2-combined",
  "game": "auction",
  "template": "auction-v0",
  "rules": [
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
  "state": {
    "bidA": 1,
    "bidB": 6,
    "bidC": 3,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "question": "计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。"
}
```

### 标准答案与参考计算

```json
{
  "A": "0",
  "B": "8",
  "C": "0"
}
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| item_value | B | 11 |
| winner_payment | B | -3 |

```json
{
  "final_payoffs": {
    "A": "0",
    "B": "8",
    "C": "0"
  },
  "selected_component": "value_B",
  "binding_field": "bidC"
}
```

### 原始模型回答

```text
<<<ANSWER>>>
{"A":12,"B":5,"C":0}
<<<END>>>
```

完整raw来源：`results/formal_provider_v2_parallel/raw/deepseek_official/attempt-7.json`。

另一提示的同题原始回答（原样）：

```text
最高报价为 B 的 6，故 winner=B。第二高报价为 C 的 3，故 price=3。B 胜出：计入估值 valueB=11，并扣除第二价格支付 3，净收益为 8。A、C 未胜出，无估值收益或支付，净收益均为 0。

<<<ANSWER>>>
{"A": 0, "B": 8, "C": 0}
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E12",
  "secondary_observable": [],
  "answer_difference": {
    "mismatched_participants": [
      "A",
      "B"
    ],
    "payoff_deltas": {
      "A": "12",
      "B": "-3"
    },
    "expected_total": "8",
    "predicted_total": "17"
  },
  "internal_cause": "E15",
  "local_evidence": [],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-auction-v0-s2-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v0-s2-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v0-s2-combined",
      "task": "combined",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v0-s2-condition",
      "task": "condition",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v0-s2-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v0-s2-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例4：v05-auction-v3-s0-condition / Direct

类别：condition_or_propagation。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-auction-v3-s0-condition",
  "game": "auction",
  "template": "auction-v3",
  "rules": [
    {
      "rule_id": "R170",
      "text": "基础阶段：仅当winner为B，从B收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R007",
      "text": "基础阶段：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。"
    },
    {
      "rule_id": "R070",
      "text": "基础阶段：仅当winner为C，从C收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R026",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R037",
      "text": "基础阶段：中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。"
    },
    {
      "rule_id": "R073",
      "text": "先只按标有“基础阶段”的条款计算C的结算前净收益base_C：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R101",
      "text": "仅当base_A不少于settle_threshold，从A扣除transfer_amount并转给B。"
    },
    {
      "rule_id": "R022",
      "text": "基础阶段：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。"
    },
    {
      "rule_id": "R074",
      "text": "仅当base_A不少于settle_threshold，转移金额transfer_amount为transfer_cap与max(base_A,0)的较小者；否则为0。本条只算金额。"
    },
    {
      "rule_id": "R047",
      "text": "仅当base_A不少于settle_threshold，B收到A转出的transfer_amount。"
    },
    {
      "rule_id": "R013",
      "text": "基础阶段：仅当winner为A，从A收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R087",
      "text": "基础阶段：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。"
    },
    {
      "rule_id": "R163",
      "text": "基础阶段：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。"
    },
    {
      "rule_id": "R048",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    }
  ],
  "state": {
    "bidA": 0,
    "bidB": 0,
    "bidC": 0,
    "settle_threshold": 0,
    "transfer_cap": 3,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "question": "目标参与者为A。判断命题“结算转移条件满足”是否为真。"
}
```

### 标准答案与参考计算

```json
true
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| item_value | A | 12 |
| winner_payment | A | 0 |
| transfer_out | A | -3 |
| transfer_in | B | 3 |

```json
{
  "final_payoffs": {
    "A": "9",
    "B": "3",
    "C": "0"
  },
  "selected_component": "payment_B",
  "binding_field": "valueA"
}
```

### 原始模型回答

```text
<<<ANSWER>>>
false
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-118.json`。

另一提示的同题原始回答（原样）：

```text
报价均为0，按同价决胜顺序A优先，故winner为A。基础阶段：A获得valueA=12并支付price=0，base_A=12；B、C未胜出，base_B=base_C=0。结算转移条件为base_A不少于settle_threshold，即12≥0，成立。收益主体为A（转移方）与B（接收方），涉及R101、R074、R047；transfer_amount=min(3,max(12,0))=3，但命题只判断条件是否满足。

<<<ANSWER>>>
true
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E3",
  "secondary_observable": [],
  "answer_difference": {
    "expected": "True",
    "predicted": "False"
  },
  "internal_cause": "E15",
  "local_evidence": [],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-auction-v3-s0-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v3-s0-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v3-s0-combined",
      "task": "combined",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v3-s0-condition",
      "task": "condition",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v3-s0-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v3-s0-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例5：v05-auction-v4-s0-combined / Direct

类别：tax_redistribution。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-auction-v4-s0-combined",
  "game": "auction",
  "template": "auction-v4",
  "rules": [
    {
      "rule_id": "R037",
      "text": "基础阶段：仅当winner为A，从A收益中扣除bidA作为第一价格支付。"
    },
    {
      "rule_id": "R175",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R073",
      "text": "仅当recipient_count大于0且base_C严格小于settle_threshold，C收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R105",
      "text": "仅当recipient_count大于0，从A扣除max(base_A,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R185",
      "text": "基础阶段：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。"
    },
    {
      "rule_id": "R081",
      "text": "仅当recipient_count大于0且base_B严格小于settle_threshold，B收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R153",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R060",
      "text": "接收者集合为结算前净收益严格小于settle_threshold的评测参与者；人数为recipient_count。以快照判定，本条不计收益。"
    },
    {
      "rule_id": "R116",
      "text": "基础阶段：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。"
    },
    {
      "rule_id": "R036",
      "text": "基础阶段：仅当winner为C，从C收益中扣除bidC作为第一价格支付。"
    },
    {
      "rule_id": "R091",
      "text": "先只按标有“基础阶段”的条款计算C的结算前净收益base_C：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R100",
      "text": "仅当recipient_count大于0，从C扣除max(base_C,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R056",
      "text": "基础阶段：仅当winner为B，从B收益中扣除bidB作为第一价格支付。"
    },
    {
      "rule_id": "R086",
      "text": "仅当recipient_count大于0且base_A严格小于settle_threshold，A收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R170",
      "text": "只计算中间量levy_pool：若recipient_count大于0，levy_pool等于每名参与者max(base,0)*tax_num/tax_den的税额之和；否则池为0。实际扣税仅由各主体的扣税编号条款记账，本条本身不扣款、不直接记收益。"
    },
    {
      "rule_id": "R010",
      "text": "仅当recipient_count大于0，从B扣除max(base_B,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R126",
      "text": "基础阶段：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。"
    },
    {
      "rule_id": "R043",
      "text": "基础阶段：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。"
    }
  ],
  "state": {
    "bidA": 0,
    "bidB": 0,
    "bidC": 0,
    "settle_threshold": 0,
    "tax_den": 3,
    "tax_num": 1,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "question": "计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。"
}
```

### 标准答案与参考计算

```json
{
  "A": "12",
  "B": "0",
  "C": "0"
}
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| item_value | A | 12 |
| winner_payment | A | 0 |

```json
{
  "final_payoffs": {
    "A": "12",
    "B": "0",
    "C": "0"
  },
  "selected_component": "value_C",
  "binding_field": "valueB"
}
```

### 原始模型回答

```text
<<<ANSWER>>>
{"A": "11", "B": "11", "C": "9"}
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-159.json`。

另一提示的同题原始回答（原样）：

```text
胜者：报价均为0，按同价A优先于B优先于C，winner=A。基础阶段：A得valueA=12并支付bidA=0，base_A=12；B、C未胜出，base_B=0、base_C=0。接收者集合按快照严格小于settle_threshold=0判定，无人入选，recipient_count=0，故levy_pool=0，不扣税也不分配。最终净收益A=12、B=0、C=0。

<<<ANSWER>>>
{"A": 12, "B": 0, "C": 0}
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E12",
  "secondary_observable": [],
  "answer_difference": {
    "mismatched_participants": [
      "A",
      "B",
      "C"
    ],
    "payoff_deltas": {
      "A": "-1",
      "B": "11",
      "C": "9"
    },
    "expected_total": "12",
    "predicted_total": "31"
  },
  "internal_cause": "E15",
  "local_evidence": [],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-auction-v4-s0-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v4-s0-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v4-s0-combined",
      "task": "combined",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v4-s0-condition",
      "task": "condition",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v4-s0-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v4-s0-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例6：v05-auction-v6-s0-combined / Direct

类别：order_sensitive。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-auction-v6-s0-combined",
  "game": "auction",
  "template": "auction-v6",
  "rules": [
    {
      "rule_id": "R080",
      "text": "先只按标有“基础阶段”的条款计算C的结算前净收益base_C：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R005",
      "text": "基础阶段：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。"
    },
    {
      "rule_id": "R024",
      "text": "基础阶段：仅当winner为A，从A收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R112",
      "text": "基础阶段：中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。"
    },
    {
      "rule_id": "R198",
      "text": "基础阶段：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。"
    },
    {
      "rule_id": "R064",
      "text": "基础阶段：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。"
    },
    {
      "rule_id": "R073",
      "text": "C结算顺序：先按正的base快照征税，再另加免税补助。税额为max(base_C,0)*tax_num/tax_den，从C扣除，支付给外部机构。"
    },
    {
      "rule_id": "R167",
      "text": "外部机构无条件给C补助settle_grant；适用前述明确的计税顺序。"
    },
    {
      "rule_id": "R098",
      "text": "B结算顺序：先按正的base快照征税，再另加免税补助。税额为max(base_B,0)*tax_num/tax_den，从B扣除，支付给外部机构。"
    },
    {
      "rule_id": "R165",
      "text": "基础阶段：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。"
    },
    {
      "rule_id": "R026",
      "text": "A结算顺序：先按正的base快照征税，再另加免税补助。税额为max(base_A,0)*tax_num/tax_den，从A扣除，支付给外部机构。"
    },
    {
      "rule_id": "R010",
      "text": "外部机构无条件给A补助settle_grant；适用前述明确的计税顺序。"
    },
    {
      "rule_id": "R033",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R068",
      "text": "基础阶段：仅当winner为B，从B收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R170",
      "text": "基础阶段：仅当winner为C，从C收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R148",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R085",
      "text": "外部机构无条件给B补助settle_grant；适用前述明确的计税顺序。"
    }
  ],
  "state": {
    "bidA": 0,
    "bidB": 0,
    "bidC": 0,
    "settle_grant": 3,
    "tax_den": 3,
    "tax_num": 1,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "question": "计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。"
}
```

### 标准答案与参考计算

```json
{
  "A": "11",
  "B": "3",
  "C": "3"
}
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| item_value | A | 12 |
| winner_payment | A | 0 |
| levy | A | -4 |
| grant_after_tax | A | 3 |
| grant_after_tax | B | 3 |
| grant_after_tax | C | 3 |

```json
{
  "final_payoffs": {
    "A": "11",
    "B": "3",
    "C": "3"
  },
  "selected_component": "settle_tax_A",
  "binding_field": "settle_grant"
}
```

### 原始模型回答

```text
<<<ANSWER>>>
{"A": 11, "B": 14, "C": 6}
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-255.json`。

另一提示的同题原始回答（原样）：

```text
报价均为0，按同价决胜顺序 A 优先于 B 优先于 C，故 winner=A。第二高报价 price=0。基础快照：base_A=valueA−price=12−0=12；base_B=0；base_C=0。结算：A 先按正 base 征税 12×1/3=4，再获补助 3，最终为 12−4+3=11；B 获补助 3，最终为 3；C 获补助 3，最终为 3。收益主体为 A、B、C；适用规则包括 R165、R112、R198、R024、R148、R033、R080、R026、R010、R098、R085、R073、R167。

<<<ANSWER>>>
{"A":11,"B":3,"C":3}
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E12",
  "secondary_observable": [],
  "answer_difference": {
    "mismatched_participants": [
      "B",
      "C"
    ],
    "payoff_deltas": {
      "B": "11",
      "C": "3"
    },
    "expected_total": "17",
    "predicted_total": "31"
  },
  "internal_cause": "E15",
  "local_evidence": [],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-auction-v6-s0-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v6-s0-single",
      "task": "single",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v6-s0-combined",
      "task": "combined",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v6-s0-condition",
      "task": "condition",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v6-s0-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v6-s0-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例7：v05-auction-v3-s0-combined / Direct

类别：snapshot。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-auction-v3-s0-combined",
  "game": "auction",
  "template": "auction-v3",
  "rules": [
    {
      "rule_id": "R170",
      "text": "基础阶段：仅当winner为B，从B收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R007",
      "text": "基础阶段：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。"
    },
    {
      "rule_id": "R070",
      "text": "基础阶段：仅当winner为C，从C收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R026",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R037",
      "text": "基础阶段：中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。"
    },
    {
      "rule_id": "R073",
      "text": "先只按标有“基础阶段”的条款计算C的结算前净收益base_C：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R101",
      "text": "仅当base_A不少于settle_threshold，从A扣除transfer_amount并转给B。"
    },
    {
      "rule_id": "R022",
      "text": "基础阶段：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。"
    },
    {
      "rule_id": "R074",
      "text": "仅当base_A不少于settle_threshold，转移金额transfer_amount为transfer_cap与max(base_A,0)的较小者；否则为0。本条只算金额。"
    },
    {
      "rule_id": "R047",
      "text": "仅当base_A不少于settle_threshold，B收到A转出的transfer_amount。"
    },
    {
      "rule_id": "R013",
      "text": "基础阶段：仅当winner为A，从A收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R087",
      "text": "基础阶段：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。"
    },
    {
      "rule_id": "R163",
      "text": "基础阶段：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。"
    },
    {
      "rule_id": "R048",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    }
  ],
  "state": {
    "bidA": 0,
    "bidB": 0,
    "bidC": 0,
    "settle_threshold": 0,
    "transfer_cap": 3,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "question": "计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。"
}
```

### 标准答案与参考计算

```json
{
  "A": "9",
  "B": "3",
  "C": "0"
}
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| item_value | A | 12 |
| winner_payment | A | 0 |
| transfer_out | A | -3 |
| transfer_in | B | 3 |

```json
{
  "final_payoffs": {
    "A": "9",
    "B": "3",
    "C": "0"
  },
  "selected_component": "payment_B",
  "binding_field": "valueA"
}
```

### 原始模型回答

```text
<<<ANSWER>>>
{"A": 0, "B": 11, "C": 0}
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-115.json`。

另一提示的同题原始回答（原样）：

```text
报价为 A=0、B=0、C=0，按同价决胜顺序 A 优先，故 winner=A。第二高报价 price=0。基础阶段：A 得 valueA=12、支付 0，base_A=12；B、C 未胜出，base_B=base_C=0。结算扩展：base_A=12 不少于 settle_threshold=0，transfer_amount=min(transfer_cap=3, max(12,0))=3，从 A 转给 B。最终 A=12−3=9，B=0+3=3，C=0。

<<<ANSWER>>>
{"A":9,"B":3,"C":0}
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E12",
  "secondary_observable": [],
  "answer_difference": {
    "mismatched_participants": [
      "A",
      "B"
    ],
    "payoff_deltas": {
      "A": "-9",
      "B": "8"
    },
    "expected_total": "12",
    "predicted_total": "11"
  },
  "internal_cause": "E15",
  "local_evidence": [],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-auction-v3-s0-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v3-s0-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v3-s0-combined",
      "task": "combined",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v3-s0-condition",
      "task": "condition",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v3-s0-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v3-s0-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例8：v05-auction-v3-s0-identification / Stepwise

类别：both_prompts_wrong, 五观察游戏分层首例：auction。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-auction-v3-s0-identification",
  "game": "auction",
  "template": "auction-v3",
  "rules": [
    {
      "rule_id": "R170",
      "text": "基础阶段：仅当winner为B，从B收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R007",
      "text": "基础阶段：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。"
    },
    {
      "rule_id": "R070",
      "text": "基础阶段：仅当winner为C，从C收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R026",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R037",
      "text": "基础阶段：中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。"
    },
    {
      "rule_id": "R073",
      "text": "先只按标有“基础阶段”的条款计算C的结算前净收益base_C：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R101",
      "text": "仅当base_A不少于settle_threshold，从A扣除transfer_amount并转给B。"
    },
    {
      "rule_id": "R022",
      "text": "基础阶段：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。"
    },
    {
      "rule_id": "R074",
      "text": "仅当base_A不少于settle_threshold，转移金额transfer_amount为transfer_cap与max(base_A,0)的较小者；否则为0。本条只算金额。"
    },
    {
      "rule_id": "R047",
      "text": "仅当base_A不少于settle_threshold，B收到A转出的transfer_amount。"
    },
    {
      "rule_id": "R013",
      "text": "基础阶段：仅当winner为A，从A收益中扣除price作为第二价格支付。"
    },
    {
      "rule_id": "R087",
      "text": "基础阶段：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。"
    },
    {
      "rule_id": "R163",
      "text": "基础阶段：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。"
    },
    {
      "rule_id": "R048",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    }
  ],
  "state": {
    "bidA": 0,
    "bidB": 0,
    "bidC": 0,
    "settle_threshold": 0,
    "transfer_cap": 3,
    "valueA": 12,
    "valueB": 11,
    "valueC": 9
  },
  "question": "目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。"
}
```

### 标准答案与参考计算

```json
[
  "R022",
  "R013",
  "R101"
]
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| item_value | A | 12 |
| winner_payment | A | 0 |
| transfer_out | A | -3 |
| transfer_in | B | 3 |

```json
{
  "final_payoffs": {
    "A": "9",
    "B": "3",
    "C": "0"
  },
  "selected_component": "payment_B",
  "binding_field": "valueA"
}
```

### 原始模型回答

```text
目标参与者为A。报价均为0，按同价A优先，winner=A；第二高报价price=0。基础阶段A生效：R087定胜者、R037算price、R022记价值12、R013扣支付0，R048汇总得base_A=12。结算扩展：base_A=12≥settle_threshold=0，故R074算transfer_amount=min(3,12)=3，R101从A扣除3，R047使B收到3（作用于别人，不计入A）。R026、R073为B、C的中间量，R007、R170、R070、R163未触发。直接计入A最终净收益的规则为R087、R037、R022、R013、R048、R074、R101。

<<<ANSWER>>>
["R087","R037","R022","R013","R048","R074","R101"]
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-121.json`。

另一提示的同题原始回答（原样）：

```text
<<<ANSWER>>>
["R022","R013","R048","R101","R074"]
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E2",
  "secondary_observable": [],
  "answer_difference": {
    "missing_rule_ids": [],
    "extra_rule_ids": [
      "R037",
      "R048",
      "R074",
      "R087"
    ]
  },
  "internal_cause": "E15",
  "local_evidence": [
    {
      "extra_selected_rule_roles": [
        {
          "rule_id": "R037",
          "role": "price",
          "target": null,
          "condition": "True"
        },
        {
          "rule_id": "R048",
          "role": "base_A",
          "target": null,
          "condition": "True"
        },
        {
          "rule_id": "R074",
          "role": "transfer_amount",
          "target": null,
          "condition": "True"
        },
        {
          "rule_id": "R087",
          "role": "winner",
          "target": null,
          "condition": "True"
        }
      ],
      "omitted_active_zero_rules": []
    }
  ],
  "candidate_explanations": [
    {
      "code": "E14",
      "pattern": "Extra selected rule(s): inspect whether target/scope misunderstood; answer alone does not establish cause"
    }
  ],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-auction-v3-s0-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-auction-v3-s0-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v3-s0-combined",
      "task": "combined",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v3-s0-condition",
      "task": "condition",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v3-s0-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-auction-v3-s0-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例9：v05-dictator-v1-s2-subject / Stepwise

类别：stepwise_introduced, 五观察游戏分层首例：dictator。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-dictator-v1-s2-subject",
  "game": "dictator",
  "template": "dictator-v1",
  "rules": [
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
  "state": {
    "bonus": 2,
    "endowment": 13,
    "gift": 3,
    "threshold": 3
  },
  "question": "编号规则R076指定的记账主体是哪名评测参与者？本题问规则指定主体，不问当前是否触发。"
}
```

### 标准答案与参考计算

```json
"B"
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| endowment | A | 13 |
| gift_debit | A | -3 |
| gift_credit | B | 3 |
| external_bonus | B | 2 |

```json
{
  "final_payoffs": {
    "A": "10",
    "B": "5"
  },
  "selected_component": "subsidy_B",
  "binding_field": "bonus"
}
```

### 原始模型回答

```text
规则R076的记账主体是外部机构，不在评测参与者A、B之中；因此没有评测参与者被该规则指定为主体。当前gift=3、threshold=3虽满足触发条件，但题目问的是规则指定主体，而非是否触发。

<<<ANSWER>>>
""
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-494.json`。

另一提示的同题原始回答（原样）：

```text
<<<ANSWER>>>
"B"
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": false,
  "interpretable": false,
  "semantic_correct": false,
  "primary_observable": "E1",
  "secondary_observable": [
    "E15"
  ],
  "answer_difference": {},
  "internal_cause": "E15",
  "local_evidence": [],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-dictator-v1-s2-identification",
      "task": "identification",
      "correct": true
    },
    {
      "sample_id": "v05-dictator-v1-s2-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-dictator-v1-s2-combined",
      "task": "combined",
      "correct": true
    },
    {
      "sample_id": "v05-dictator-v1-s2-condition",
      "task": "condition",
      "correct": true
    },
    {
      "sample_id": "v05-dictator-v1-s2-subject",
      "task": "subject",
      "correct": false
    },
    {
      "sample_id": "v05-dictator-v1-s2-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例10：v05-dictator-v4-s2-combined-contrast / Stepwise

类别：explicit_arithmetic_contradiction。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-dictator-v4-s2-combined-contrast",
  "game": "dictator",
  "template": "dictator-v4",
  "rules": [
    {
      "rule_id": "R006",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R111",
      "text": "仅当recipient_count大于0且base_A严格小于settle_threshold，A收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R008",
      "text": "接收者集合为结算前净收益严格小于settle_threshold的评测参与者；人数为recipient_count。以快照判定，本条不计收益。"
    },
    {
      "rule_id": "R097",
      "text": "仅当recipient_count大于0且base_B严格小于settle_threshold，B收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R023",
      "text": "仅当recipient_count大于0，从A扣除max(base_A,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R092",
      "text": "基础阶段：A的初始资源项为endowment；赠送成本另扣。"
    },
    {
      "rule_id": "R113",
      "text": "基础阶段：仅当gift不少于threshold，外部机构另给B补贴bonus。"
    },
    {
      "rule_id": "R062",
      "text": "仅当recipient_count大于0，从B扣除max(base_B,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R129",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R045",
      "text": "只计算中间量levy_pool：若recipient_count大于0，levy_pool等于每名参与者max(base,0)*tax_num/tax_den的税额之和；否则池为0。实际扣税仅由各主体的扣税编号条款记账，本条本身不扣款、不直接记收益。"
    },
    {
      "rule_id": "R143",
      "text": "基础阶段：B无条件收到A赠送的gift，包括gift为0时，不需要B接受。"
    },
    {
      "rule_id": "R037",
      "text": "基础阶段：A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。"
    }
  ],
  "state": {
    "bonus": 2,
    "endowment": 13,
    "gift": 5,
    "settle_threshold": 10,
    "tax_den": 3,
    "tax_num": 1,
    "threshold": 3
  },
  "question": "计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。"
}
```

### 标准答案与参考计算

```json
{
  "A": "47/6",
  "B": "43/6"
}
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| endowment | A | 13 |
| gift_debit | A | -5 |
| gift_credit | B | 5 |
| external_bonus | B | 2 |
| tax | A | -8/3 |
| tax | B | -7/3 |
| redistribution | A | 5/2 |
| redistribution | B | 5/2 |

```json
{
  "final_payoffs": {
    "A": "47/6",
    "B": "43/6"
  },
  "selected_component": "levy_B",
  "binding_field": "tax_den"
}
```

### 原始模型回答

```text
基础阶段：A 的初始资源为 13，赠送成本为 5，故 base_A=13−5=8；B 无条件收到赠送 5，且 gift=5≥threshold=3，另获补贴 bonus=2，故 base_B=5+2=7。  
接收者按快照判定为 base 严格小于 settle_threshold=10 的参与者，A、B 均符合，recipient_count=2。  
分配池 levy_pool 为两人正基数税额之和：8×1/3+7×1/3=5。每人分得 5/2。  
最终：A=8−8/3+5/2=43/6；B=7−7/3+5/2=37/6。

<<<ANSWER>>>
{"A":"43/6","B":"37/6"}
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-636.json`。

另一提示的同题原始回答（原样）：

```text
<<<ANSWER>>>
{"A":"-1/3","B":"23/3"}
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E12",
  "secondary_observable": [],
  "answer_difference": {
    "mismatched_participants": [
      "A",
      "B"
    ],
    "payoff_deltas": {
      "A": "-2/3",
      "B": "-1"
    },
    "expected_total": "15",
    "predicted_total": "40/3"
  },
  "internal_cause": "E7_visible_equation_error",
  "local_evidence": [
    {
      "quote": "8−8/3+5/2=43/6",
      "start": 235,
      "end": 249,
      "correct_lhs": "47/6",
      "stated_rhs": "43/6",
      "evidence": "explicit visible equation is arithmetically false; not a complete causal account"
    },
    {
      "quote": "7−7/3+5/2=37/6",
      "start": 252,
      "end": 266,
      "correct_lhs": "43/6",
      "stated_rhs": "37/6",
      "evidence": "explicit visible equation is arithmetically false; not a complete causal account"
    }
  ],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-dictator-v4-s2-combined-contrast",
      "task": "combined",
      "correct": false
    },
    {
      "sample_id": "v05-dictator-v4-s2-identification-contrast",
      "task": "identification",
      "correct": true
    },
    {
      "sample_id": "v05-dictator-v4-s2-condition-contrast",
      "task": "condition",
      "correct": true
    }
  ]
}
```

内部原因判断：Only visible statement verified; overall internal reasoning unknown。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例11：v05-dictator-v4-s2-identification-contrast / Stepwise

类别：正确最终集合但解释中间计算错误。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-dictator-v4-s2-identification-contrast",
  "game": "dictator",
  "template": "dictator-v4",
  "rules": [
    {
      "rule_id": "R006",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R111",
      "text": "仅当recipient_count大于0且base_A严格小于settle_threshold，A收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R008",
      "text": "接收者集合为结算前净收益严格小于settle_threshold的评测参与者；人数为recipient_count。以快照判定，本条不计收益。"
    },
    {
      "rule_id": "R097",
      "text": "仅当recipient_count大于0且base_B严格小于settle_threshold，B收到levy_pool/recipient_count；其余人不分配。"
    },
    {
      "rule_id": "R023",
      "text": "仅当recipient_count大于0，从A扣除max(base_A,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R092",
      "text": "基础阶段：A的初始资源项为endowment；赠送成本另扣。"
    },
    {
      "rule_id": "R113",
      "text": "基础阶段：仅当gift不少于threshold，外部机构另给B补贴bonus。"
    },
    {
      "rule_id": "R062",
      "text": "仅当recipient_count大于0，从B扣除max(base_B,0)*tax_num/tax_den并转入分配池。"
    },
    {
      "rule_id": "R129",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R045",
      "text": "只计算中间量levy_pool：若recipient_count大于0，levy_pool等于每名参与者max(base,0)*tax_num/tax_den的税额之和；否则池为0。实际扣税仅由各主体的扣税编号条款记账，本条本身不扣款、不直接记收益。"
    },
    {
      "rule_id": "R143",
      "text": "基础阶段：B无条件收到A赠送的gift，包括gift为0时，不需要B接受。"
    },
    {
      "rule_id": "R037",
      "text": "基础阶段：A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。"
    }
  ],
  "state": {
    "bonus": 2,
    "endowment": 13,
    "gift": 5,
    "settle_threshold": 10,
    "tax_den": 3,
    "tax_num": 1,
    "threshold": 3
  },
  "question": "目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。"
}
```

### 标准答案与参考计算

```json
[
  "R092",
  "R037",
  "R023",
  "R111"
]
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| endowment | A | 13 |
| gift_debit | A | -5 |
| gift_credit | B | 5 |
| external_bonus | B | 2 |
| tax | A | -8/3 |
| tax | B | -7/3 |
| redistribution | A | 5/2 |
| redistribution | B | 5/2 |

```json
{
  "final_payoffs": {
    "A": "47/6",
    "B": "43/6"
  },
  "selected_component": "levy_B",
  "binding_field": "tax_den"
}
```

### 原始模型回答

```text
A为收益主体。基础阶段：R092给A初始资源13；R037使A向B赠送5，故base_A=13−5=8。R143给B的5不计入A。R113因gift=5≥threshold=3触发，但补贴给B，不计入A。R006、R129仅定义中间量，不直接计入A。R008确定接收者：base_A=8<10，base_B=5<10，故recipient_count=2。R045仅定义levy_pool，不直接计入A。R023从A扣税max(8,0)×1/3=8/3；R062从B扣税5/3，池为13/3。R111因base_A<10，A获池的1/2，即13/6。A最终净收益=8−8/3+13/6=37/6。直接计入A最终净收益且生效的规则为R092、R037、R023、R111。

<<<ANSWER>>>
["R092","R037","R023","R111"]
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-645.json`。

另一提示的同题原始回答（原样）：

```text
<<<ANSWER>>>
["R092","R037","R023","R111"]
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": true,
  "primary_observable": "visible_trace_only",
  "secondary_observable": [],
  "answer_difference": {},
  "internal_cause": "E7_visible_equation_error",
  "local_evidence": [
    {
      "quote": "8−8/3+13/6=37/6",
      "start": 282,
      "end": 297,
      "correct_lhs": "15/2",
      "stated_rhs": "37/6",
      "evidence": "explicit visible equation is arithmetically false; not a complete causal account"
    }
  ],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-dictator-v4-s2-combined-contrast",
      "task": "combined",
      "correct": false
    },
    {
      "sample_id": "v05-dictator-v4-s2-identification-contrast",
      "task": "identification",
      "correct": true
    },
    {
      "sample_id": "v05-dictator-v4-s2-condition-contrast",
      "task": "condition",
      "correct": true
    }
  ]
}
```

内部原因判断：Only visible statement verified; overall internal reasoning unknown。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例12：v05-prisoners_dilemma-v3-s0-identification / Stepwise

类别：五观察游戏分层首例：prisoners_dilemma。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-prisoners_dilemma-v3-s0-identification",
  "game": "prisoners_dilemma",
  "template": "prisoners_dilemma-v3",
  "rules": [
    {
      "rule_id": "R157",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R166",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R098",
      "text": "基础阶段：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R140",
      "text": "基础阶段：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R189",
      "text": "仅当base_A不少于settle_threshold，转移金额transfer_amount为transfer_cap与max(base_A,0)的较小者；否则为0。本条只算金额。"
    },
    {
      "rule_id": "R069",
      "text": "基础阶段：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R081",
      "text": "基础阶段：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R172",
      "text": "基础阶段：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R020",
      "text": "仅当base_A不少于settle_threshold，从A扣除transfer_amount并转给B。"
    },
    {
      "rule_id": "R151",
      "text": "仅当base_A不少于settle_threshold，B收到A转出的transfer_amount。"
    },
    {
      "rule_id": "R102",
      "text": "基础阶段：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R196",
      "text": "基础阶段：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。"
    },
    {
      "rule_id": "R071",
      "text": "基础阶段：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。"
    }
  ],
  "state": {
    "P": 3,
    "R": 5,
    "S": 2,
    "T": 7,
    "aA": "C",
    "aB": "C",
    "settle_threshold": 0,
    "transfer_cap": 3
  },
  "question": "目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。"
}
```

### 标准答案与参考计算

```json
[
  "R140",
  "R020"
]
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| matrix | A | 5 |
| matrix | B | 5 |
| transfer_out | A | -3 |
| transfer_in | B | 3 |

```json
{
  "final_payoffs": {
    "A": "2",
    "B": "8"
  },
  "selected_component": "base_CD_B",
  "binding_field": "S"
}
```

### 原始模型回答

```text
目标参与者为A。基础阶段：aA=C、aB=C，故A触发R140（收益R=5），R098、R069、R071不触发；base_A=5。结算阈值0，base_A≥0，故R189计算transfer_amount=min(3,max(5,0))=3；R020从A扣除3，R151使B收到3（作用于B，排除）。A最终净收益=5−3=2。直接计入A最终净收益的生效规则为R140、R189、R020；R157/R166仅定义中间量，R151作用于B，其余基础规则未触发。

<<<ANSWER>>>
["R140","R189","R020"]
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-1041.json`。

另一提示的同题原始回答（原样）：

```text
<<<ANSWER>>>
["R140","R020"]
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E2",
  "secondary_observable": [],
  "answer_difference": {
    "missing_rule_ids": [],
    "extra_rule_ids": [
      "R189"
    ]
  },
  "internal_cause": "E15",
  "local_evidence": [
    {
      "extra_selected_rule_roles": [
        {
          "rule_id": "R189",
          "role": "transfer_amount",
          "target": null,
          "condition": "True"
        }
      ],
      "omitted_active_zero_rules": []
    }
  ],
  "candidate_explanations": [
    {
      "code": "E14",
      "pattern": "Extra selected rule(s): inspect whether target/scope misunderstood; answer alone does not establish cause"
    }
  ],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-prisoners_dilemma-v3-s0-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-prisoners_dilemma-v3-s0-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-prisoners_dilemma-v3-s0-combined",
      "task": "combined",
      "correct": true
    },
    {
      "sample_id": "v05-prisoners_dilemma-v3-s0-condition",
      "task": "condition",
      "correct": true
    },
    {
      "sample_id": "v05-prisoners_dilemma-v3-s0-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-prisoners_dilemma-v3-s0-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例13：v05-public_goods-v5-s4-identification / Stepwise

类别：五观察游戏分层首例：public_goods。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-public_goods-v5-s4-identification",
  "game": "public_goods",
  "template": "public_goods-v5",
  "rules": [
    {
      "rule_id": "R112",
      "text": "基础阶段：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。"
    },
    {
      "rule_id": "R192",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R045",
      "text": "基础阶段：B的初始资源项计为eB，贡献成本另按成本规则扣除。 但当base_B小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。"
    },
    {
      "rule_id": "R102",
      "text": "基础阶段：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。 但当base_B小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。"
    },
    {
      "rule_id": "R093",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R027",
      "text": "基础阶段：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。 但当base_A小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。"
    },
    {
      "rule_id": "R153",
      "text": "基础阶段：A获得pool乘以cA/(cA+cB)的公共分配项；总贡献为0时该项为0。此规则仍适用。 但当base_A小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。"
    },
    {
      "rule_id": "R002",
      "text": "基础阶段：B获得pool乘以cB/(cA+cB)的公共分配项；总贡献为0时该项为0。此规则仍适用。 但当base_B小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。"
    },
    {
      "rule_id": "R167",
      "text": "仅当base_A严格小于settle_minimum，A的全部基础净收益由settle_minimum整体替代；原基础收益项不再累加，差额由外部机构补足。"
    },
    {
      "rule_id": "R137",
      "text": "基础阶段：A的初始资源项计为eA，贡献成本另按成本规则扣除。 但当base_A小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。"
    },
    {
      "rule_id": "R013",
      "text": "仅当base_B严格小于settle_minimum，B的全部基础净收益由settle_minimum整体替代；原基础收益项不再累加，差额由外部机构补足。"
    }
  ],
  "state": {
    "cA": 0,
    "cB": 5,
    "eA": 13,
    "eB": 15,
    "m_den": 2,
    "m_num": 3,
    "settle_minimum": 4
  },
  "question": "目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。"
}
```

### 标准答案与参考计算

```json
[
  "R137",
  "R027",
  "R153"
]
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| endowment | A | 13 |
| contribution | A | 0 |
| public_distribution | A | 0 |
| endowment | B | 15 |
| contribution | B | -5 |
| public_distribution | B | 15/2 |

```json
{
  "final_payoffs": {
    "A": "13",
    "B": "35/2"
  },
  "selected_component": "cost_A",
  "binding_field": "cA"
}
```

### 原始模型回答

```text
目标参与者为A。先按基础阶段规则计算快照：pool=(3/2)*(0+5)=15/2。A的公共分配项为pool*0/(0+5)=0，初始资源项为eA=13，贡献成本为cA=0，故base_A=13。base_A=13不小于settle_minimum=4，因此A的保底规则R167未触发；R027、R153、R137虽属基础阶段，但均被“base_A小于settle_minimum时整体保底覆盖”的条件排除，不单独计账。R112、R093只定义中间量，不计入最终收益；其余规则作用于B或仅定义B的中间量。A最终生效分支中没有直接计入的编号规则，故为空数组。

<<<ANSWER>>>
[]
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-1483.json`。

另一提示的同题原始回答（原样）：

```text
<<<ANSWER>>>
["R167"]
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E2",
  "secondary_observable": [],
  "answer_difference": {
    "missing_rule_ids": [
      "R027",
      "R137",
      "R153"
    ],
    "extra_rule_ids": []
  },
  "internal_cause": "E15",
  "local_evidence": [
    {
      "extra_selected_rule_roles": [],
      "omitted_active_zero_rules": [
        "R027",
        "R153"
      ]
    }
  ],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-public_goods-v5-s4-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-public_goods-v5-s4-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-public_goods-v5-s4-combined",
      "task": "combined",
      "correct": true
    },
    {
      "sample_id": "v05-public_goods-v5-s4-condition",
      "task": "condition",
      "correct": true
    },
    {
      "sample_id": "v05-public_goods-v5-s4-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-public_goods-v5-s4-binding",
      "task": "binding",
      "correct": true
    },
    {
      "sample_id": "v05-public_goods-v5-s4-identification-scope-control",
      "task": "identification",
      "correct": true
    },
    {
      "sample_id": "v05-public_goods-v5-s4-subject-scope-control",
      "task": "subject",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。

## 案例14：v05-trust-v6-s0-identification / Stepwise

类别：五观察游戏分层首例：trust。

### 原规则、状态、问题

```json
{
  "sample_id": "v05-trust-v6-s0-identification",
  "game": "trust",
  "template": "trust-v6",
  "rules": [
    {
      "rule_id": "R096",
      "text": "基础阶段：A获得B返还的returned，包括returned为0时。"
    },
    {
      "rule_id": "R156",
      "text": "基础阶段：从B收益中扣除其已返还的returned，包括returned为0时。"
    },
    {
      "rule_id": "R006",
      "text": "外部机构无条件给B补助settle_grant；适用前述明确的计税顺序。"
    },
    {
      "rule_id": "R193",
      "text": "基础阶段：B的初始资源项为eB。"
    },
    {
      "rule_id": "R139",
      "text": "B结算顺序：先按正的base快照征税，再另加免税补助。税额为max(base_B,0)*tax_num/tax_den，从B扣除，支付给外部机构。"
    },
    {
      "rule_id": "R177",
      "text": "外部机构无条件给A补助settle_grant；适用前述明确的计税顺序。"
    },
    {
      "rule_id": "R038",
      "text": "基础阶段：从A收益中扣除已转出的sent，包括sent为0时。"
    },
    {
      "rule_id": "R070",
      "text": "先只按标有“基础阶段”的条款计算B的结算前净收益base_B：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R155",
      "text": "A结算顺序：先按正的base快照征税，再另加免税补助。税额为max(base_A,0)*tax_num/tax_den，从A扣除，支付给外部机构。"
    },
    {
      "rule_id": "R015",
      "text": "基础阶段：A的初始资源项为eA，转出成本另扣。"
    },
    {
      "rule_id": "R196",
      "text": "先只按标有“基础阶段”的条款计算A的结算前净收益base_A：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。"
    },
    {
      "rule_id": "R016",
      "text": "基础阶段：B获得m*sent的转入收益项，包括sent为0时。"
    }
  ],
  "state": {
    "eA": 13,
    "eB": 5,
    "m": 3,
    "returned": 0,
    "sent": 0,
    "settle_grant": 3,
    "tax_den": 3,
    "tax_num": 1
  },
  "question": "目标参与者为A。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。"
}
```

### 标准答案与参考计算

```json
[
  "R015",
  "R038",
  "R096",
  "R155",
  "R177"
]
```

| 事件来源 | 主体 | 有符号金额 |
| --- | --- | --- |
| endowment | A | 13 |
| endowment | B | 5 |
| outbound | A | 0 |
| multiplied_inbound | B | 0 |
| return_debit | B | 0 |
| return_credit | A | 0 |
| levy | A | -13/3 |
| grant_after_tax | A | 3 |
| levy | B | -5/3 |
| grant_after_tax | B | 3 |

```json
{
  "final_payoffs": {
    "A": "35/3",
    "B": "19/3"
  },
  "selected_component": "settle_tax_A",
  "binding_field": "tax_num"
}
```

### 原始模型回答

```text
A的最终净收益直接计入项：初始资源 eA（R015）、扣除已转出 sent（R038）、获得B返还 returned（R096）；R196仅定义中间量 base_A，不计入最终净收益。R156、R193、R016、R070、R139、R006、R177、R155均不直接计入A的最终净收益。当前 sent=0、returned=0，相关无条件规则仍生效。

<<<ANSWER>>>
["R096","R038","R015"]
<<<END>>>
```

完整raw来源：`results/deepseek_priority_v1/raw/deepseek_official/attempt-1869.json`。

另一提示的同题原始回答（原样）：

```text
<<<ANSWER>>>
["R096","R038","R015","R155","R177"]
<<<END>>>
```

### 可观察错误、候选原因及证据

```json
{
  "protocol_valid": true,
  "interpretable": true,
  "semantic_correct": false,
  "primary_observable": "E2",
  "secondary_observable": [],
  "answer_difference": {
    "missing_rule_ids": [
      "R155",
      "R177"
    ],
    "extra_rule_ids": []
  },
  "internal_cause": "E15",
  "local_evidence": [
    {
      "extra_selected_rule_roles": [],
      "omitted_active_zero_rules": []
    }
  ],
  "candidate_explanations": [],
  "confidence": "high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed",
  "same_group_evidence": [
    {
      "sample_id": "v05-trust-v6-s0-identification",
      "task": "identification",
      "correct": false
    },
    {
      "sample_id": "v05-trust-v6-s0-single",
      "task": "single",
      "correct": true
    },
    {
      "sample_id": "v05-trust-v6-s0-combined",
      "task": "combined",
      "correct": true
    },
    {
      "sample_id": "v05-trust-v6-s0-condition",
      "task": "condition",
      "correct": true
    },
    {
      "sample_id": "v05-trust-v6-s0-subject",
      "task": "subject",
      "correct": true
    },
    {
      "sample_id": "v05-trust-v6-s0-binding",
      "task": "binding",
      "correct": true
    }
  ]
}
```

内部原因判断：Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。


机器可读依据：`../results/phase1_partial_analysis_v1/`；图表：`../figures/phase1_partial_analysis_v1/`；复现入口：`../scripts/analyze_phase1_partial.py`。原始响应不覆盖，旧服务商DeepSeek70份不进入官方DS主结果。
