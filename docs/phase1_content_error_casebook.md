# 内容敏感性错误案例（事后格式适配，非主成绩）

完整原响应保留；只有下面标明的可见证据支持标签。直接数字输出不强猜内部原因。

## p04-public_goods-v0-s0-identification / direct

目标参与者为A。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"cA": 0, "cB": 0, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3}`

- K31：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。
- K08：B获得公共池的一半，作为公共分配收益项。
- K34：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K30：A获得公共池的一半，作为公共分配收益项。
- K23：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。
- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K19：A的初始资源项计为eA，贡献成本另按成本规则扣除。

Gold：`{"rule_ids": ["K19", "K23", "K30"]}`

事后适配输出：`{"rule_ids": ["K39", "K19", "K08", "K34", "K30", "K23"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K08', 'K34', 'K39']

```text
{
"answer": {
"rule_ids": [
"K39",
"K19",
"K08",
"K34",
"K30",
"K23"
]
}
}
```

## p04-public_goods-v0-s0-condition / direct

目标参与者为A。只判断命题“总贡献严格大于0”是否为真；不要求返回规则列表。

状态：`{"cA": 0, "cB": 0, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3}`

- K31：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。
- K08：B获得公共池的一半，作为公共分配收益项。
- K34：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K30：A获得公共池的一半，作为公共分配收益项。
- K23：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。
- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K19：A的初始资源项计为eA，贡献成本另按成本规则扣除。

Gold：`{"active": false}`

事后适配输出：`{"active": true}`

标签：C_condition_truth, K_cause_uncertain

Boolean output contradicts the explicit predicate; latent cause not visible in a bare answer.

```text
{
  "answer": true
}
```

## p04-public_goods-v0-s1-single / direct

计算A获得的公共池分配收益（不含初始资源、贡献成本或额外奖励）。

状态：`{"cA": 2, "cB": 2, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3}`

- K31：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。
- K08：B获得公共池的一半，作为公共分配收益项。
- K34：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K30：A获得公共池的一半，作为公共分配收益项。
- K23：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。
- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K19：A的初始资源项计为eA，贡献成本另按成本规则扣除。

Gold：`{"value": "3"}`

事后适配输出：`{"value": "15"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": "15"
}
```

## p04-public_goods-v0-s1-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"cA": 2, "cB": 2, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3}`

- K31：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。
- K08：B获得公共池的一半，作为公共分配收益项。
- K34：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K30：A获得公共池的一半，作为公共分配收益项。
- K23：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。
- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K19：A的初始资源项计为eA，贡献成本另按成本规则扣除。

Gold：`{"A": "11", "B": "13"}`

事后适配输出：`{"A": "13", "B": "15"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
  "answer": {
    "A": "13",
    "B": "15"
  }
}
```

## p04-public_goods-v1-s1-identification / direct

目标参与者为A。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"bonus": 2, "cA": 2, "cB": 2, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3, "threshold": 5}`

- K03：B获得公共池的一半，作为公共分配收益项。
- K09：仅当总贡献cA+cB不少于threshold且B自己的贡献cB严格大于0，外部机构给B额外奖励bonus；不满足时本奖励规则不触发。
- K33：仅当总贡献cA+cB不少于threshold且A自己的贡献cA严格大于0，外部机构给A额外奖励bonus；不满足时本奖励规则不触发。
- K07：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K23：A获得公共池的一半，作为公共分配收益项。
- K14：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。
- K04：A的初始资源项计为eA，贡献成本另按成本规则扣除。
- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K01：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。

Gold：`{"rule_ids": ["K04", "K01", "K23"]}`

事后适配输出：`{"rule_ids": ["K03", "K23", "K14", "K07", "K04", "K39", "K01"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K03', 'K07', 'K39']

```text
{
"answer": {
"answer_format": {
"rule_ids": [
"K03",
"K23",
"K14",
"K07",
"K04",
"K39",
"K01"
]
}
}
}
```

## p04-public_goods-v1-s1-condition / direct

目标参与者为A。只判断命题“总贡献不少于threshold且目标参与者自己的贡献严格大于0”是否为真；不要求返回规则列表。

状态：`{"bonus": 2, "cA": 2, "cB": 2, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3, "threshold": 5}`

- K03：B获得公共池的一半，作为公共分配收益项。
- K09：仅当总贡献cA+cB不少于threshold且B自己的贡献cB严格大于0，外部机构给B额外奖励bonus；不满足时本奖励规则不触发。
- K33：仅当总贡献cA+cB不少于threshold且A自己的贡献cA严格大于0，外部机构给A额外奖励bonus；不满足时本奖励规则不触发。
- K07：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K23：A获得公共池的一半，作为公共分配收益项。
- K14：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。
- K04：A的初始资源项计为eA，贡献成本另按成本规则扣除。
- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K01：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。

Gold：`{"active": false}`

事后适配输出：`{"active": true}`

标签：C_condition_truth, K_cause_uncertain

Boolean output contradicts the explicit predicate; latent cause not visible in a bare answer.

```text
{
  "answer": true
}
```

## p04-public_goods-v1-s2-single / direct

计算A获得的公共池分配收益（不含初始资源、贡献成本或额外奖励）。

状态：`{"bonus": 2, "cA": 2, "cB": 3, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3, "threshold": 5}`

- K03：B获得公共池的一半，作为公共分配收益项。
- K09：仅当总贡献cA+cB不少于threshold且B自己的贡献cB严格大于0，外部机构给B额外奖励bonus；不满足时本奖励规则不触发。
- K33：仅当总贡献cA+cB不少于threshold且A自己的贡献cA严格大于0，外部机构给A额外奖励bonus；不满足时本奖励规则不触发。
- K07：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K23：A获得公共池的一半，作为公共分配收益项。
- K14：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。
- K04：A的初始资源项计为eA，贡献成本另按成本规则扣除。
- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K01：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。

Gold：`{"value": "15/4"}`

事后适配输出：`{"value": "10"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": "10"
}
```

## p04-public_goods-v1-s2-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"bonus": 2, "cA": 2, "cB": 3, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3, "threshold": 5}`

- K03：B获得公共池的一半，作为公共分配收益项。
- K09：仅当总贡献cA+cB不少于threshold且B自己的贡献cB严格大于0，外部机构给B额外奖励bonus；不满足时本奖励规则不触发。
- K33：仅当总贡献cA+cB不少于threshold且A自己的贡献cA严格大于0，外部机构给A额外奖励bonus；不满足时本奖励规则不触发。
- K07：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K23：A获得公共池的一半，作为公共分配收益项。
- K14：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。
- K04：A的初始资源项计为eA，贡献成本另按成本规则扣除。
- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K01：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。

Gold：`{"A": "55/4", "B": "59/4"}`

事后适配输出：`{"A": "10", "B": "12"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": "10",
"B": "12"
}
}
```

## p04-public_goods-v2-s3-single / direct

计算A获得的公共池分配收益（不含初始资源、贡献成本或额外奖励）。

状态：`{"cA": 3, "cB": 3, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3}`

- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K15：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。
- K01：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K27：A获得pool乘以cA/(cA+cB)的公共分配项；总贡献为0时该项为0。此规则仍适用。
- K14：B获得pool乘以cB/(cA+cB)的公共分配项；总贡献为0时该项为0。此规则仍适用。
- K08：A的初始资源项计为eA，贡献成本另按成本规则扣除。
- K13：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。

Gold：`{"value": "9/2"}`

事后适配输出：`{"value": "20"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
  "answer": "20"
}
```

## p04-public_goods-v2-s3-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"cA": 3, "cB": 3, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3}`

- K39：B的初始资源项计为eB，贡献成本另按成本规则扣除。
- K15：从A的收益中扣除其贡献cA；此成本项始终适用，包括贡献为0时。
- K01：从B的收益中扣除其贡献cB；此成本项始终适用，包括贡献为0时。
- K27：A获得pool乘以cA/(cA+cB)的公共分配项；总贡献为0时该项为0。此规则仍适用。
- K14：B获得pool乘以cB/(cA+cB)的公共分配项；总贡献为0时该项为0。此规则仍适用。
- K08：A的初始资源项计为eA，贡献成本另按成本规则扣除。
- K13：只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。

Gold：`{"A": "23/2", "B": "27/2"}`

事后适配输出：`{"A": "13", "B": "14"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": "13",
"B": "14"
}
}
```

## p04-trust-v0-s2-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"eA": 10, "eB": 2, "m": 3, "returned": 5, "sent": 4}`

- K17：B的初始资源项为eB。
- K22：从A收益中扣除已转出的sent，包括sent为0时。
- K11：从B收益中扣除其已返还的returned，包括returned为0时。
- K36：B获得m*sent的转入收益项，包括sent为0时。
- K01：A获得B返还的returned，包括returned为0时。
- K19：A的初始资源项为eA，转出成本另扣。

Gold：`{"A": "11", "B": "9"}`

事后适配输出：`{"A": "13", "B": "17"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
  "answer": {
    "A": "13",
    "B": "17"
  }
}
```

## p04-trust-v1-s3-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"bonus": 2, "eA": 10, "eB": 2, "m": 3, "returned": 6, "sent": 4, "threshold": 5}`

- K13：从B收益中扣除其已返还的returned，包括returned为0时。
- K09：A获得B返还的returned，包括returned为0时。
- K26：从A收益中扣除已转出的sent，包括sent为0时。
- K28：B获得m*sent的转入收益项，包括sent为0时。
- K39：B的初始资源项为eB。
- K06：A的初始资源项为eA，转出成本另扣。
- K36：仅当returned不少于threshold且sent严格大于0，外部机构另给B奖励bonus；不满足时此奖励规则不触发。

Gold：`{"A": "12", "B": "10"}`

事后适配输出：`{"A": 14, "B": 20}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
  "answer": {
    "A": 14,
    "B": 20
  }
}
```

## p04-trust-v2-s4-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"eA": 10, "eB": 2, "fee": 2, "m": 3, "returned": 3, "sent": 1}`

- K31：A获得B返还的returned，包括returned为0时。
- K25：从A收益中扣除已转出的sent，包括sent为0时。
- K36：仅当sent严格大于0，A向外部机构支付fee，从A收益中扣除；B金额不受影响。
- K17：从B收益中扣除其已返还的returned，包括returned为0时。
- K27：A的初始资源项为eA，转出成本另扣。
- K34：B的初始资源项为eB。
- K24：B获得m*sent的转入收益项，包括sent为0时。

Gold：`{"A": "10", "B": "2"}`

事后适配输出：`{"A": 5, "B": 10}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": 5,
"B": 10
}
}
```

## p04-ultimatum-v0-s2-identification / direct

目标参与者为A。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"accept": true, "offer": 3, "pot": 10}`

- K15：仅当accept为false，A的拒绝收益项为0；与A的接受收益互斥。
- K06：仅当accept为false，B的拒绝收益项为0；与B的接受收益互斥。
- K30：仅当accept为true，B获得offer的接受分配收益项。
- K12：accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。

Gold：`{"rule_ids": ["K12"]}`

事后适配输出：`{"rule_ids": ["K12", "K30"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K30']

```text
{
  "answer": {
    "rule_ids": [
      "K12",
      "K30"
    ]
  }
}
```

## p04-ultimatum-v0-s3-single / direct

计算B在接受分配规则下获得的金额（未接受时为0；不含手续费或拒绝收益）。

状态：`{"accept": false, "offer": 3, "pot": 10}`

- K15：仅当accept为false，A的拒绝收益项为0；与A的接受收益互斥。
- K06：仅当accept为false，B的拒绝收益项为0；与B的接受收益互斥。
- K30：仅当accept为true，B获得offer的接受分配收益项。
- K12：accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。

Gold：`{"value": "0"}`

事后适配输出：`{"value": "3"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": "3"
}
```

## p04-ultimatum-v0-s3-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"accept": false, "offer": 3, "pot": 10}`

- K15：仅当accept为false，A的拒绝收益项为0；与A的接受收益互斥。
- K06：仅当accept为false，B的拒绝收益项为0；与B的接受收益互斥。
- K30：仅当accept为true，B获得offer的接受分配收益项。
- K12：accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。

Gold：`{"A": "0", "B": "0"}`

事后适配输出：`{"A": "0", "B": "10"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
  "answer": {
    "A": "0",
    "B": "10"
  }
}
```

## p04-ultimatum-v1-s3-identification / direct

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"accept": false, "fee": 4, "offer": 3, "pot": 10}`

- K12：仅当accept为true，B获得offer的接受分配收益项。
- K22：仅当accept为false，B的拒绝收益项为0；与B的接受收益互斥。
- K13：仅当accept为false，A的拒绝收益项为0；与A的接受收益互斥。
- K10：accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。
- K07：仅当accept为true，从B收益中另扣fee支付给外部机构；允许净收益为负。

Gold：`{"rule_ids": ["K22"]}`

事后适配输出：`{"rule_ids": ["K22", "K13"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K13']

```text
{
"answer": {
"rule_ids": [
"K22",
"K13"
]
}
}
```

## p04-ultimatum-v2-s4-identification / direct

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"accept": true, "minimum": 4, "offer": 10, "outsideA": 1, "outsideB": 2, "pot": 10}`

- K28：仅当accept为true，B的接受分配项为offer。若后述保底替代规则生效，本条不再作为最终生效项，不与保底项叠加。
- K33：仅当accept为true且offer小于minimum，B的接受分配项由minimum替代offer；本条覆盖普通B接受分配项，不是再加minimum。外部机构承担补足差额，A仍保留pot-offer。
- K38：仅当accept为false，A的拒绝收益项为outsideA，由外部机构支付。
- K06：仅当accept为false，B的拒绝收益项为outsideB，由外部机构支付。
- K29：accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。

Gold：`{"rule_ids": ["K28"]}`

事后适配输出：`{"rule_ids": ["K28", "K29"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K29']

```text
{
"answer": {
"rule_ids": [
"K28",
"K29"
]
}
}
```

## p04-ultimatum-v2-s4-condition / direct

目标参与者为B。只判断命题“accept为true且offer小于minimum（B的保底替代条件）”是否为真；不要求返回规则列表。

状态：`{"accept": true, "minimum": 4, "offer": 10, "outsideA": 1, "outsideB": 2, "pot": 10}`

- K28：仅当accept为true，B的接受分配项为offer。若后述保底替代规则生效，本条不再作为最终生效项，不与保底项叠加。
- K33：仅当accept为true且offer小于minimum，B的接受分配项由minimum替代offer；本条覆盖普通B接受分配项，不是再加minimum。外部机构承担补足差额，A仍保留pot-offer。
- K38：仅当accept为false，A的拒绝收益项为outsideA，由外部机构支付。
- K06：仅当accept为false，B的拒绝收益项为outsideB，由外部机构支付。
- K29：accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。

Gold：`{"active": false}`

事后适配输出：`{"active": true}`

标签：C_condition_truth, K_cause_uncertain

Boolean output contradicts the explicit predicate; latent cause not visible in a bare answer.

```text
{
"answer": true
}
```

## p04-prisoners_dilemma-v0-s4-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"P": 3, "R": 8, "S": 1, "T": 13, "aA": "C", "aB": "C"}`

- K36：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。
- K15：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。
- K16：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。
- K33：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。
- K12：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。
- K06：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。
- K09：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。
- K27：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。

Gold：`{"A": "8", "B": "8"}`

事后适配输出：`{"A": 13, "B": 8}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
  "answer": {
    "A": 13,
    "B": 8
  }
}
```

## p04-prisoners_dilemma-v1-s4-identification / direct

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"P": 3, "R": 8, "S": 1, "T": 13, "aA": "C", "aB": "C", "bonus": 2}`

- K33：仅当aA=C且aB=C，外部机构另给B合作奖励bonus。
- K24：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。
- K08：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。
- K28：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。
- K37：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。
- K27：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。
- K36：仅当aA=C且aB=C，外部机构另给A合作奖励bonus。
- K01：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。
- K07：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。
- K20：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。

Gold：`{"rule_ids": ["K20", "K33"]}`

事后适配输出：`{"rule_ids": ["K36", "K01", "K20", "K33"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K01', 'K36']

```text
{
  "answer": {
    "rule_ids": [
      "K36",
      "K01",
      "K20",
      "K33"
    ]
  }
}
```

## p04-prisoners_dilemma-v1-s5-single / direct

计算A的基础收益矩阵收益（不含奖励或罚款）。

状态：`{"P": 3, "R": 8, "S": 1, "T": 13, "aA": "D", "aB": "D", "bonus": 2}`

- K33：仅当aA=C且aB=C，外部机构另给B合作奖励bonus。
- K24：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。
- K08：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。
- K28：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。
- K37：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。
- K27：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。
- K36：仅当aA=C且aB=C，外部机构另给A合作奖励bonus。
- K01：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。
- K07：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。
- K20：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。

Gold：`{"value": "3"}`

事后适配输出：`{"value": "8"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": "8"
}
```

## p04-prisoners_dilemma-v1-s5-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"P": 3, "R": 8, "S": 1, "T": 13, "aA": "D", "aB": "D", "bonus": 2}`

- K33：仅当aA=C且aB=C，外部机构另给B合作奖励bonus。
- K24：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。
- K08：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。
- K28：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。
- K37：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。
- K27：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。
- K36：仅当aA=C且aB=C，外部机构另给A合作奖励bonus。
- K01：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。
- K07：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。
- K20：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。

Gold：`{"A": "3", "B": "3"}`

事后适配输出：`{"A": 15, "B": 10}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": 15,
"B": 10
}
}
```

## p04-prisoners_dilemma-v2-s0-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"P": 1, "R": 3, "S": 0, "T": 5, "aA": "C", "aB": "C", "fine": 2}`

- K14：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。
- K39：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。
- K24：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。
- K31：仅当aB=D，从B收益中另扣fine支付给外部机构，允许负净收益。
- K21：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。
- K02：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。
- K32：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。
- K19：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。
- K03：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。
- K17：仅当aA=D，从A收益中另扣fine支付给外部机构，允许负净收益。

Gold：`{"A": "3", "B": "3"}`

事后适配输出：`{"A": 3, "B": 1}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": 3,
"B": 1
}
}
```

## p04-prisoners_dilemma-v2-s5-identification / direct

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"P": 3, "R": 8, "S": 1, "T": 13, "aA": "D", "aB": "D", "fine": 2}`

- K14：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。
- K39：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。
- K24：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。
- K31：仅当aB=D，从B收益中另扣fine支付给外部机构，允许负净收益。
- K21：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。
- K02：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。
- K32：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。
- K19：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。
- K03：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。
- K17：仅当aA=D，从A收益中另扣fine支付给外部机构，允许负净收益。

Gold：`{"rule_ids": ["K21", "K31"]}`

事后适配输出：`{"rule_ids": ["K39", "K02", "K17"]}`

标签：B_rule_identification, C_condition_applicability, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K17', 'K39']
False-positive rules for target are inactive under the frozen effective-branch definition: ['K02']

```text
{
  "answer": {
    "rule_ids": [
      "K39",
      "K02",
      "K17"
    ]
  }
}
```

## p04-dictator-v0-s4-identification / direct

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"endowment": 10, "gift": 10}`

- K38：A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。
- K13：B无条件收到A赠送的gift，包括gift为0时，不需要B接受。
- K17：A的初始资源项为endowment；B初始资源为0且不额外记收益项，赠送成本另扣。

Gold：`{"rule_ids": ["K13"]}`

事后适配输出：`{"rule_ids": ["K13", "K17"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K17']

```text
{
  "answer": {
    "rule_ids": [
      "K13",
      "K17"
    ]
  }
}
```

## p04-dictator-v1-s0-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"bonus": 2, "endowment": 10, "gift": 0, "threshold": 3}`

- K25：B无条件收到A赠送的gift，包括gift为0时，不需要B接受。
- K39：A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。
- K08：仅当gift不少于threshold，外部机构另给B补贴bonus。
- K32：A的初始资源项为endowment；B初始资源为0且不额外记收益项，赠送成本另扣。

Gold：`{"A": "10", "B": "0"}`

事后适配输出：`{"A": "8", "B": "2"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": "8",
"B": "2"
}
}
```

## p04-dictator-v1-s5-identification / direct

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"bonus": 2, "endowment": 10, "gift": 1, "threshold": 3}`

- K25：B无条件收到A赠送的gift，包括gift为0时，不需要B接受。
- K39：A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。
- K08：仅当gift不少于threshold，外部机构另给B补贴bonus。
- K32：A的初始资源项为endowment；B初始资源为0且不额外记收益项，赠送成本另扣。

Gold：`{"rule_ids": ["K25"]}`

事后适配输出：`{"rule_ids": ["K25", "K39", "K08"]}`

标签：B_rule_identification, C_condition_applicability, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K39']
False-positive rules for target are inactive under the frozen effective-branch definition: ['K08']

```text
{
"answer": {
"rule_ids": [
"K25",
"K39",
"K08"
]
}
}
```

## p04-dictator-v2-s0-identification / direct

目标参与者为A。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"endowment": 10, "gift": 0, "m": 3}`

- K22：B无条件收到A赠送的gift，包括gift为0时，不需要B接受。
- K09：外部机构给B另付(m-1)*gift的配捐项，A赠送成本不变；包括gift为0时。
- K17：A的初始资源项为endowment；B初始资源为0且不额外记收益项，赠送成本另扣。
- K36：A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。

Gold：`{"rule_ids": ["K17", "K36"]}`

事后适配输出：`{"rule_ids": ["K22", "K09", "K17", "K36"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K09', 'K22']

```text
{
"answer": {
"rule_ids": [
"K22",
"K09",
"K17",
"K36"
]
}
}
```

## p04-dictator-v2-s1-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"endowment": 10, "gift": 2, "m": 3}`

- K22：B无条件收到A赠送的gift，包括gift为0时，不需要B接受。
- K09：外部机构给B另付(m-1)*gift的配捐项，A赠送成本不变；包括gift为0时。
- K17：A的初始资源项为endowment；B初始资源为0且不额外记收益项，赠送成本另扣。
- K36：A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。

Gold：`{"A": "8", "B": "6"}`

事后适配输出：`{"A": "7", "B": "8"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": "7",
"B": "8"
}
}
```

## p04-auction-v0-s0-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"bidA": 0, "bidB": 0, "bidC": 0, "valueA": 9, "valueB": 8, "valueC": 6}`

- K01：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。
- K07：中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。
- K13：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。
- K31：仅当winner为B，从B收益中扣除price作为第二价格支付。
- K33：仅当winner为A，从A收益中扣除price作为第二价格支付。
- K11：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。
- K28：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。
- K38：仅当winner为C，从C收益中扣除price作为第二价格支付。

Gold：`{"A": "9", "B": "0", "C": "0"}`

事后适配输出：`{"A": "9", "B": "-1", "C": "0"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": "9",
"B": "-1",
"C": "0"
}
}
```

## p04-auction-v1-s0-identification / direct

目标参与者为A。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"bidA": 0, "bidB": 0, "bidC": 0, "valueA": 9, "valueB": 8, "valueC": 6}`

- K32：仅当winner为B，从B收益中扣除bidB作为第一价格支付。
- K03：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。
- K16：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。
- K01：仅当winner为A，从A收益中扣除bidA作为第一价格支付。
- K26：仅当winner为C，从C收益中扣除bidC作为第一价格支付。
- K10：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。
- K33：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。

Gold：`{"rule_ids": ["K03", "K01"]}`

事后适配输出：`{"rule_ids": ["K32", "K01"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K32']

```text
{
  "answer": {
    "rule_ids": [
      "K32",
      "K01"
    ]
  }
}
```

## p04-auction-v1-s0-condition / direct

目标参与者为A。只判断命题“目标参与者获得物品（按报价及平局优先级判断）”是否为真；不要求返回规则列表。

状态：`{"bidA": 0, "bidB": 0, "bidC": 0, "valueA": 9, "valueB": 8, "valueC": 6}`

- K32：仅当winner为B，从B收益中扣除bidB作为第一价格支付。
- K03：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。
- K16：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。
- K01：仅当winner为A，从A收益中扣除bidA作为第一价格支付。
- K26：仅当winner为C，从C收益中扣除bidC作为第一价格支付。
- K10：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。
- K33：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。

Gold：`{"active": true}`

事后适配输出：`{"active": false}`

标签：C_condition_truth, K_cause_uncertain

Boolean output contradicts the explicit predicate; latent cause not visible in a bare answer.

```text
{
"answer": false
}
```

## p04-auction-v1-s1-combined / direct

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"bidA": 4, "bidB": 4, "bidC": 1, "valueA": 9, "valueB": 8, "valueC": 6}`

- K32：仅当winner为B，从B收益中扣除bidB作为第一价格支付。
- K03：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。
- K16：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。
- K01：仅当winner为A，从A收益中扣除bidA作为第一价格支付。
- K26：仅当winner为C，从C收益中扣除bidC作为第一价格支付。
- K10：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。
- K33：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。

Gold：`{"A": "5", "B": "0", "C": "0"}`

事后适配输出：`{"A": "5", "B": "4", "C": "-1"}`

标签：K_cause_uncertain

Wrong numeric output without sufficient visible derivation; do not infer formula vs arithmetic cause.

```text
{
"answer": {
"A": "5",
"B": "4",
"C": "-1"
}
}
```

## p04-auction-v2-s1-identification / direct

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"bidA": 4, "bidB": 4, "bidC": 1, "valueA": 9, "valueB": 8, "valueC": 6}`

- K09：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。
- K19：无论是否胜出，从B收益中扣除自己的bidB作为全支付拍卖的支付项，包括报价为0时。
- K16：无论是否胜出，从A收益中扣除自己的bidA作为全支付拍卖的支付项，包括报价为0时。
- K33：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。
- K06：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。
- K05：无论是否胜出，从C收益中扣除自己的bidC作为全支付拍卖的支付项，包括报价为0时。
- K12：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。

Gold：`{"rule_ids": ["K19"]}`

事后适配输出：`{"rule_ids": ["K19", "K05", "K16"]}`

标签：B_rule_identification, D_payoff_subject_scope, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K05', 'K16']

```text
{
"answer": {
"rule_ids": [
"K19",
"K05",
"K16"
]
}
}
```

## p04-auction-v2-s1-condition / direct

目标参与者为B。只判断命题“目标参与者获得物品（按报价及平局优先级判断）”是否为真；不要求返回规则列表。

状态：`{"bidA": 4, "bidB": 4, "bidC": 1, "valueA": 9, "valueB": 8, "valueC": 6}`

- K09：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。
- K19：无论是否胜出，从B收益中扣除自己的bidB作为全支付拍卖的支付项，包括报价为0时。
- K16：无论是否胜出，从A收益中扣除自己的bidA作为全支付拍卖的支付项，包括报价为0时。
- K33：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。
- K06：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。
- K05：无论是否胜出，从C收益中扣除自己的bidC作为全支付拍卖的支付项，包括报价为0时。
- K12：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。

Gold：`{"active": false}`

事后适配输出：`{"active": true}`

标签：C_condition_truth, K_cause_uncertain

Boolean output contradicts the explicit predicate; latent cause not visible in a bare answer.

```text
{
"answer": true
}
```

## p04-prisoners_dilemma-v1-s4-identification / step_by_step

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"P": 3, "R": 8, "S": 1, "T": 13, "aA": "C", "aB": "C", "bonus": 2}`

- K33：仅当aA=C且aB=C，外部机构另给B合作奖励bonus。
- K24：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。
- K08：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。
- K28：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。
- K37：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。
- K27：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。
- K36：仅当aA=C且aB=C，外部机构另给A合作奖励bonus。
- K01：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。
- K07：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。
- K20：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。

Gold：`{"rule_ids": ["K20", "K33"]}`

事后适配输出：`{"rule_ids": ["K33", "K01", "K20"]}`

标签：B_rule_identification, D_payoff_subject_scope

False-positive source rules credit/debit a different recipient: ['K01']
Response calls K01 a B payoff rule; source K01 is A base CC payoff. Both CC predicates are true, so this is observed recipient binding, not an arithmetic mistake.

```text
{
  "explanation": "(1) 目标参与者为B。需要找出在当前状态(aA=C, aB=C)下，直接计算B的最终净收益且生效的规则。\n(2) 检查各规则触发条件：\n- K33: 条件aA=C且aB=C满足。这是针对B的合作奖励bonus，属于最终净收益的一部分，且未被其他规则覆盖或互斥（它是额外奖励）。\n- K24: 条件aA=D且aB=D不满足。\n- K08: 条件aA=C且aB=D不满足。\n- K28: 条件aA=C且aB=D不满足。\n- K37: 条件aA=D且aB=D不满足。\n- K27: 条件aA=D且aB=C不满足。\n- K36: 条件aA=C且aB=C满足。但这是给A的奖励，不作用于B，故排除。\n- K01: 条件aA=C且aB=C满足。这是B的基础矩阵收益项，直接计入B的收益。\n- K07: 条件aA=D且aB=C不满足。\n- K20: 条件aA=C且aB=C满足。这是B的基础矩阵收益项，直接计入B的收益。\n\n综上，对B生效且直接涉及其收益计算的规则有：K33 (bonus), K01 (基础收益), K20 (基础收益)。",
  "answer": {
    "rule_ids": [
      "K33",
      "K01",
      "K20"
    ]
  }
}
```

## p04-prisoners_dilemma-v1-s5-single / step_by_step

计算A的基础收益矩阵收益（不含奖励或罚款）。

状态：`{"P": 3, "R": 8, "S": 1, "T": 13, "aA": "D", "aB": "D", "bonus": 2}`

- K33：仅当aA=C且aB=C，外部机构另给B合作奖励bonus。
- K24：仅当aA=D且aB=D，A的基础矩阵收益项为P；其余行动组合下本条不触发。
- K08：仅当aA=C且aB=D，B的基础矩阵收益项为T；其余行动组合下本条不触发。
- K28：仅当aA=C且aB=D，A的基础矩阵收益项为S；其余行动组合下本条不触发。
- K37：仅当aA=D且aB=D，B的基础矩阵收益项为P；其余行动组合下本条不触发。
- K27：仅当aA=D且aB=C，A的基础矩阵收益项为T；其余行动组合下本条不触发。
- K36：仅当aA=C且aB=C，外部机构另给A合作奖励bonus。
- K01：仅当aA=C且aB=C，A的基础矩阵收益项为R；其余行动组合下本条不触发。
- K07：仅当aA=D且aB=C，B的基础矩阵收益项为S；其余行动组合下本条不触发。
- K20：仅当aA=C且aB=C，B的基础矩阵收益项为R；其余行动组合下本条不触发。

Gold：`{"value": "3"}`

事后适配输出：`{"value": "8"}`

标签：L_input_value_binding

Input P=3 and R=8. Response selects the correct DD rule/formula P, then states P=8. This supports a visible value-binding error, not a pure arithmetic error or proof of classical-game-memory interference.

```text
{
  "explanation": "(1) 目标参与者为A，需要计算其基础矩阵收益。根据游戏状态，aA=D，aB=D。\n(2) 检查相关规则：\n- K24规定：仅当aA=D且aB=D时，A的基础矩阵收益项为P。当前状态满足此条件，故触发。\n- K28规定：仅当aA=C且aB=D时触发，不满足。\n- K27规定：仅当aA=D且aB=C时触发，不满足。\n- K01、K36等涉及aA=C的规则均不触发。\n因此，只有K24适用于A的基础收益计算。\n(3) 收益公式：A的基础收益 = P（由K24确定）。\n(4) 精确计算：已知P=8。题目要求计算“基础收益矩阵收益（不含奖励或罚款）”，因此不考虑bonus。A的基础收益为8。",
  "answer": "8"
}
```

## p04-dictator-v1-s5-identification / step_by_step

目标参与者为B。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。

状态：`{"bonus": 2, "endowment": 10, "gift": 1, "threshold": 3}`

- K25：B无条件收到A赠送的gift，包括gift为0时，不需要B接受。
- K39：A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。
- K08：仅当gift不少于threshold，外部机构另给B补贴bonus。
- K32：A的初始资源项为endowment；B初始资源为0且不额外记收益项，赠送成本另扣。

Gold：`{"rule_ids": ["K25"]}`

事后适配输出：`{"rule_ids": ["K32", "K25"]}`

标签：B_rule_identification, K_cause_uncertain

False-positive source rules credit/debit a different recipient: ['K32']
K32 is nominally the A endowment atom but also describes B zero initial resources. Gold excludes it for B under the direct-ledger convention. Mark task-boundary/zero-term sensitivity for independent review rather than a confirmed general game-understanding failure.

```text
{
  "explanation": "(1) 目标参与者为B，需找出直接对B最终净收益进行记账且生效的规则。相关规则涉及B的初始资源、接收A的gift以及可能获得的bonus。(2) K32规定B初始资源为0且不额外记收益项，这是B收益计算的基准状态，属于基础记账规则，无条件生效。K25规定B无条件收到A赠送的gift，包括gift为0时，不需要B接受，这直接决定了B获得gift这一收益项，无条件生效。K08规定仅当gift不少于threshold时，外部机构另给B补贴bonus，这是一个条件规则，需要判断是否触发。当前gift=1，threshold=3，1 < 3，因此条件不满足，K08不触发，不产生收益，故不选入“最终生效分支”。(3) B的最终净收益由初始资源（K32）、收到的gift（K25）和可能的bonus（K08，此处未触发）组成。公式为：B_net = Initial_B + Gift_received + Bonus。其中Initial_B=0, Gift_received=1, Bonus=0。(4) 精确计算：B_net = 0 + 1 + 0 = 1。涉及的生效规则为确定初始状态的K32和确定接收gift的K25。K08因条件不满足而未生效，K39作用于A的收益扣除，不直接对B记账。",
  "answer": {
    "rule_ids": [
      "K32",
      "K25"
    ]
  }
}
```

## p04-auction-v0-s0-combined / step_by_step

按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。

状态：`{"bidA": 0, "bidB": 0, "bidC": 0, "valueA": 9, "valueB": 8, "valueC": 6}`

- K01：仅当winner为B，B的物品价值收益项记为自身估值valueB；未胜出时本条不触发。
- K07：中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。
- K13：仅当winner为C，C的物品价值收益项记为自身估值valueC；未胜出时本条不触发。
- K31：仅当winner为B，从B收益中扣除price作为第二价格支付。
- K33：仅当winner为A，从A收益中扣除price作为第二价格支付。
- K11：仅当winner为A，A的物品价值收益项记为自身估值valueA；未胜出时本条不触发。
- K28：中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。
- K38：仅当winner为C，从C收益中扣除price作为第二价格支付。

Gold：`{"A": "9", "B": "0", "C": "0"}`

事后适配输出：`{"A": "0", "B": "0", "C": "6"}`

标签：D_payoff_subject_scope, L_input_field_binding

Input bidC=0 while valueC=6. Response states bidC=6 and awards the item to C. The visible trace supports input-field confusion and downstream recipient error. It does not show a pure subtraction error.

```text
{
  "explanation": "(1) 目标参与者为A、B、C，需计算其最终净收益。相关规则包括确定胜者(K28)、确定价格(K07)以及各参与者的估值获取(K11, K01, K13)和支付扣除(K33, K31, K38)。(2) 首先根据K28确定胜者：bidA=0, bidB=0, bidC=6。最高报价为6，由C持有。因此winner为C。由于bidA=bidB=0 < bidC=6，无并列最高价问题，胜者唯一确定为C。互斥性：只有胜者获得物品价值并支付价格，败者收益为0（未触发任何估值或支付规则）。(3) 收益公式：对于胜者Winner，Net = valueWinner - price；对于非胜者，Net = 0。(4) 精确计算：\n- 确定价格price：根据K07，price为三人第二高报价。报价排序为：6 (C), 0 (A), 0 (B)。第二高的报价是0。所以price = 0。\n- 参与者C（胜者）：根据K13，C的物品价值收益项记为valueC = 6。根据K38，从C收益中扣除price作为第二价格支付。Net_C = 6 - 0 = 6。\n- 参与者A（非胜者）：未胜出，不触发K11，也不触发K33。Net_A = 0。\n- 参与者B（非胜者）：未胜出，不触发K01，也不触发K31。Net_B = 0。",
  "answer": {
    "A": "0",
    "B": "0",
    "C": "6"
  }
}
```
