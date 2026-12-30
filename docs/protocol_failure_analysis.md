# 本轮新增12次：重复解释字符串非法JSON

| 设置 | 协议合规 | 语义答案准确 | 端到端准确 | 可解释响应 | 规范化触发 |
| --- | --- | --- | --- | --- | --- |
| direct | 5/6 | 3/6 | 3/6 | 5 | 0 |
| step_by_step | 5/6 | 3/6 | 3/6 | 5 | 0 |


| 样本 | 提示 | 错误 | 位置 |
| --- | --- | --- | --- |
| ret3-dictator-v1-s5-identification | direct | JSONDecodeError | Invalid control character at: line 7 column 2041 (char 2085) |
| ret3-dictator-v1-s5-identification | step_by_step | JSONDecodeError | Expecting ',' delimiter: line 7 column 1574 (char 1618) |

缺外层0，仍有同题重复invalid_JSON；没有根据末尾Answer片段修复后评分。

---

# 144份旧响应逐题协议审计

旧严格主成绩及原始响应未改写；逐题矩阵由sample_id一一配对生成。类别可重叠，不能相加当人数。

## direct

```json
{
  "n": 72,
  "transition_matrix": {
    "strict_0_content_0": 36,
    "strict_0_content_1": 21,
    "strict_1_content_0": 0,
    "strict_1_content_1": 15
  },
  "nonexclusive_categories": {
    "outer_json_failure": 0,
    "inner_type_error": 30,
    "scalar_list_vs_object": 30,
    "numeric_string_type_mismatch": 0,
    "missing_fields": 2,
    "participant_identifier_mismatch": 0,
    "extra_fields": 2,
    "truncation": 0,
    "content_answer_wrong_under_old_gold": 36,
    "evidenced_content_error": 17,
    "cause_or_task_boundary_uncertain": 36
  }
}
```

## step_by_step

```json
{
  "n": 72,
  "transition_matrix": {
    "strict_0_content_0": 4,
    "strict_0_content_1": 36,
    "strict_1_content_0": 0,
    "strict_1_content_1": 32
  },
  "nonexclusive_categories": {
    "outer_json_failure": 4,
    "inner_type_error": 33,
    "scalar_list_vs_object": 33,
    "numeric_string_type_mismatch": 0,
    "missing_fields": 0,
    "participant_identifier_mismatch": 0,
    "extra_fields": 0,
    "truncation": 0,
    "content_answer_wrong_under_old_gold": 4,
    "evidenced_content_error": 4,
    "cause_or_task_boundary_uncertain": 1
  }
}
```

数值整数与数值字符串均为旧协议允许项，没有将其人为算作错误。不存在输出截断。内容错误证据及不确定性沿用已核验的40条案例；没有解释的数值错误不推测认知成因。标量和对象不一致属于协议故障，不能直接当作规则理解失败。完整逐题记录：results/protocol_v3/old_response_audit.jsonl。


## 本轮48响应前瞻复测

| 设置 | 响应 | Protocol Compliance | Semantic Answer Accuracy | End-to-End Accuracy | 表示恢复 | 可判语义错 | 弃权 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| direct | 24 | 8/24 | 9/24 | 6/24 | 16 | 15 | 0 |
| step_by_step | 24 | 23/24 | 21/24 | 21/24 | 0 | 2 | 1 |

系统性缺少answer外层共16份，另1份非法JSON；全部正确监测。不是原先只检查外层、漏查内层的同一实现错误；现在检查完整形状，但模型仍未遵循已声明输出。既不掩盖失败，也不把裸答案所有错误算作认知错误。详情protocol_retest_results.md。
