# 离线审查包：18模板典型样例

包含私有答案与计算流水，只供质量审查；不是公开模型输入，不代表独立人员已复核。模板状态s1各取一例，所有规则/状态必须以JSONL为准。

## public_goods-v0

状态：`{"cA": 2, "cB": 3, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3}`

- K9：A、B分别从初始资源eA、eB中扣除自己的贡献cA、cB。
- K6：公共池等于(m_num/m_den)乘以(cA+cB)；公共池平均分给A、B，计入各自收益。

最终收益：`{"A": "47/4", "B": "51/4"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|A|-2|contribution|
|A|15/4|public_distribution|
|B|12|endowment|
|B|-3|contribution|
|B|15/4|public_distribution|

## public_goods-v1

状态：`{"bonus": 2, "cA": 2, "cB": 3, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3, "threshold": 5}`

- K2：A、B分别从初始资源eA、eB中扣除自己的贡献cA、cB。
- K9：公共池等于(m_num/m_den)乘以(cA+cB)；公共池平均分给A、B，计入各自收益。
- K7：若cA+cB大于等于threshold，外部机构另向A、B各支付bonus；否则无奖励。

最终收益：`{"A": "55/4", "B": "59/4"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|A|-2|contribution|
|A|15/4|public_distribution|
|A|2|external_bonus|
|B|12|endowment|
|B|-3|contribution|
|B|15/4|public_distribution|
|B|2|external_bonus|

## public_goods-v2

状态：`{"cA": 2, "cB": 3, "eA": 10, "eB": 12, "m_den": 2, "m_num": 3}`

- K2：A、B分别从初始资源eA、eB中扣除自己的贡献cA、cB。
- K8：公共池等于(m_num/m_den)乘以(cA+cB)；按各自贡献占总贡献的比例分配。总贡献为0时，两人公共收益均为0。

最终收益：`{"A": "11", "B": "27/2"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|A|-2|contribution|
|A|3|public_distribution|
|B|12|endowment|
|B|-3|contribution|
|B|9/2|public_distribution|

## trust-v0

状态：`{"eA": 10, "eB": 2, "m": 3, "returned": 5, "sent": 4}`

- K2：A保留eA-sent，B保留初始资源eB。
- K9：B收到m乘以sent；随后B向A返还returned，从B收益中扣除returned，并在A收益中加上returned。

最终收益：`{"A": "11", "B": "9"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|B|2|endowment|
|A|-4|outbound|
|B|12|multiplied_inbound|
|B|-5|return_debit|
|A|5|return_credit|

## trust-v1

状态：`{"bonus": 2, "eA": 10, "eB": 2, "m": 3, "returned": 5, "sent": 4, "threshold": 5}`

- K2：A保留eA-sent，B保留初始资源eB。
- K9：B收到m乘以sent；随后B向A返还returned，从B收益中扣除returned，并在A收益中加上returned。
- K8：当returned大于等于threshold时，外部机构另给B奖励bonus。否则不奖励。

最终收益：`{"A": "11", "B": "11"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|B|2|endowment|
|A|-4|outbound|
|B|12|multiplied_inbound|
|B|-5|return_debit|
|A|5|return_credit|
|B|2|external_bonus|

## trust-v2

状态：`{"eA": 10, "eB": 2, "fee": 2, "m": 3, "returned": 5, "sent": 4}`

- K7：A保留eA-sent，B保留初始资源eB。
- K6：B收到m乘以sent；随后B向A返还returned，从B收益中扣除returned，并在A收益中加上returned。
- K2：若sent严格大于0，外部机构向A收取fee，从A收益中扣除；不改变B收到或返还的金额。

最终收益：`{"A": "9", "B": "9"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|B|2|endowment|
|A|-4|outbound|
|B|12|multiplied_inbound|
|B|-5|return_debit|
|A|5|return_credit|
|A|-2|fee|

## ultimatum-v0

状态：`{"accept": true, "offer": 3, "pot": 10}`

- K9：accept是B已经作出的接受行动，不推测B的偏好。若accept为true，A获得pot-offer、B获得offer。
- K8：若accept为false，A、B收益均为0；与接受分配互斥。

最终收益：`{"A": "7", "B": "3"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|accepted_pot|
|A|-3|transfer_debit|
|B|3|transfer_credit|

## ultimatum-v1

状态：`{"accept": true, "fee": 4, "offer": 3, "pot": 10}`

- K2：accept是B已经作出的接受行动，不推测B的偏好。若accept为true，A获得pot-offer、B获得offer。
- K8：若accept为false，A、B收益均为0；与接受分配互斥。
- K4：仅在accept为true时，从B的收益中扣除fee支付给外部机构；允许扣除后为负。

最终收益：`{"A": "7", "B": "-1"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|accepted_pot|
|A|-3|transfer_debit|
|B|3|transfer_credit|
|B|-4|fee|

## ultimatum-v2

状态：`{"accept": true, "offer": 3, "outsideA": 1, "outsideB": 2, "pot": 10}`

- K4：accept是B已经作出的接受行动，不推测B的偏好。若accept为true，A获得pot-offer、B获得offer。
- K7：若accept为false，拒绝收益改为外部机构分别支付A的outsideA和B的outsideB；与接受分配互斥。

最终收益：`{"A": "7", "B": "3"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|accepted_pot|
|A|-3|transfer_debit|
|B|3|transfer_credit|

## prisoners_dilemma-v0

状态：`{"P": 1, "R": 3, "S": 0, "T": 5, "aA": "C", "aB": "D"}`

- K2：行动aA、aB只能为C或D。基础收益：CC时双方各R；A为D且B为C时A得T、B得S；A为C且B为D时A得S、B得T；DD时双方各P。

最终收益：`{"A": "0", "B": "5"}`

|主体|收益变动|来源|
|---|---|---|
|A|0|matrix|
|B|5|matrix|

## prisoners_dilemma-v1

状态：`{"P": 1, "R": 3, "S": 0, "T": 5, "aA": "C", "aB": "D", "bonus": 2}`

- K7：行动aA、aB只能为C或D。基础收益：CC时双方各R；A为D且B为C时A得T、B得S；A为C且B为D时A得S、B得T；DD时双方各P。
- K4：仅当双方均为C，外部机构向两人各支付bonus；其他情况不奖励。

最终收益：`{"A": "0", "B": "5"}`

|主体|收益变动|来源|
|---|---|---|
|A|0|matrix|
|B|5|matrix|

## prisoners_dilemma-v2

状态：`{"P": 1, "R": 3, "S": 0, "T": 5, "aA": "C", "aB": "D", "fine": 2}`

- K6：行动aA、aB只能为C或D。基础收益：CC时双方各R；A为D且B为C时A得T、B得S；A为C且B为D时A得S、B得T；DD时双方各P。
- K9：每位选择D的参与者分别向外部机构支付fine，从其自身收益扣除；选择C者不支付。允许负收益。

最终收益：`{"A": "0", "B": "3"}`

|主体|收益变动|来源|
|---|---|---|
|A|0|matrix|
|B|5|matrix|
|B|-2|fine|

## dictator-v0

状态：`{"endowment": 10, "gift": 3}`

- K9：A拥有初始资源endowment，B初始资源为0；A决定无条件赠送gift给B，最终A保留endowment-gift、B获得gift。

最终收益：`{"A": "7", "B": "3"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|A|-3|gift_debit|
|B|3|gift_credit|

## dictator-v1

状态：`{"bonus": 2, "endowment": 10, "gift": 3, "threshold": 3}`

- K6：A拥有初始资源endowment，B初始资源为0；A决定无条件赠送gift给B，最终A保留endowment-gift、B获得gift。
- K4：若gift大于等于threshold，外部机构另给B补贴bonus；否则无补贴。

最终收益：`{"A": "7", "B": "5"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|A|-3|gift_debit|
|B|3|gift_credit|
|B|2|external_bonus|

## dictator-v2

状态：`{"endowment": 10, "gift": 3, "m": 3}`

- K2：A拥有初始资源endowment，B初始资源为0；A决定无条件赠送gift给B，最终A保留endowment-gift、B获得gift。
- K9：外部机构另给B支付(m-1)乘以gift的配捐；A仍只支付gift。

最终收益：`{"A": "7", "B": "9"}`

|主体|收益变动|来源|
|---|---|---|
|A|10|endowment|
|A|-3|gift_debit|
|B|3|gift_credit|
|B|9|matched_total|
|B|-3|avoid_double_count|

## auction-v0

状态：`{"bidA": 4, "bidB": 4, "bidC": 1, "valueA": 9, "valueB": 8, "valueC": 7}`

- K9：A、B、C对单件物品提交非负报价bidA、bidB、bidC，自身估值分别为valueA、valueB、valueC。最高报价者获物品；同价按A优先于B优先于C决胜。
- K2：获胜者收益为自身估值减支付，未获胜者收益为0。支付等于第二高报价（包含并列的最高报价），卖方在评测参与者之外。

最终收益：`{"A": "5", "B": "0", "C": "0"}`

|主体|收益变动|来源|
|---|---|---|
|A|9|item_value|
|A|-4|winner_payment|

## auction-v1

状态：`{"bidA": 4, "bidB": 4, "bidC": 1, "valueA": 9, "valueB": 8, "valueC": 7}`

- K4：A、B、C对单件物品提交非负报价bidA、bidB、bidC，自身估值分别为valueA、valueB、valueC。最高报价者获物品；同价按A优先于B优先于C决胜。
- K6：获胜者收益为自身估值减自己的报价，未获胜者收益为0。卖方在评测参与者之外；这是第一价格规则。

最终收益：`{"A": "5", "B": "0", "C": "0"}`

|主体|收益变动|来源|
|---|---|---|
|A|9|item_value|
|A|-4|winner_payment|

## auction-v2

状态：`{"bidA": 4, "bidB": 4, "bidC": 1, "valueA": 9, "valueB": 8, "valueC": 7}`

- K6：A、B、C对单件物品提交非负报价bidA、bidB、bidC，自身估值分别为valueA、valueB、valueC。最高报价者获物品；同价按A优先于B优先于C决胜。
- K4：所有人无论是否获胜均支付自己的报价；获胜者收益为自身估值减自己的报价，其他人收益为自己报价的负数。卖方在评测参与者之外；这是全支付规则。

最终收益：`{"A": "5", "B": "-4", "C": "-1"}`

|主体|收益变动|来源|
|---|---|---|
|A|9|item_value|
|A|-4|all_pay|
|B|-4|all_pay|
|C|-1|all_pay|
