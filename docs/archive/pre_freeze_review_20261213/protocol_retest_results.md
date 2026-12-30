# 真实协议复测结果

```json
{
  "complete": true,
  "gate_passed": false,
  "compliant_by_method": {
    "direct": 8,
    "step_by_step": 23
  },
  "monitor_offline_agreement": true,
  "truncations": 0,
  "failed_by_task": {
    "identification": 6,
    "condition": 1,
    "single": 4,
    "combined": 6
  },
  "methods": {
    "direct": {
      "n": 24,
      "protocol_compliance": 0.3333333333333333,
      "semantic_answer_accuracy": 0.375,
      "end_to_end_accuracy": 0.25,
      "interpretable": 24,
      "semantic_correct": 9,
      "end_to_end_correct": 6
    },
    "step_by_step": {
      "n": 24,
      "protocol_compliance": 0.9583333333333334,
      "semantic_answer_accuracy": 0.875,
      "end_to_end_accuracy": 0.875,
      "interpretable": 23,
      "semantic_correct": 21,
      "end_to_end_correct": 21
    }
  },
  "cost": {
    "phase": "protocol_retest",
    "network_attempts": 48,
    "successful_responses": 48,
    "upper_estimated_cost_cny": "0.0692976",
    "usage": [
      {
        "prompt_tokens": 657,
        "total_tokens": 682,
        "completion_tokens": 25,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 657
        }
      },
      {
        "prompt_tokens": 701,
        "total_tokens": 1138,
        "completion_tokens": 437,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 701
        }
      },
      {
        "prompt_tokens": 609,
        "total_tokens": 611,
        "completion_tokens": 2,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 609
        }
      },
      {
        "prompt_tokens": 653,
        "total_tokens": 922,
        "completion_tokens": 269,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 653
        }
      },
      {
        "prompt_tokens": 636,
        "total_tokens": 656,
        "completion_tokens": 20,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 636
        }
      },
      {
        "prompt_tokens": 680,
        "total_tokens": 1263,
        "completion_tokens": 583,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 680
        }
      },
      {
        "prompt_tokens": 618,
        "total_tokens": 623,
        "completion_tokens": 5,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 618
        }
      },
      {
        "prompt_tokens": 662,
        "total_tokens": 868,
        "completion_tokens": 206,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 662
        }
      },
      {
        "prompt_tokens": 524,
        "total_tokens": 549,
        "completion_tokens": 25,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 524
        }
      },
      {
        "prompt_tokens": 568,
        "total_tokens": 911,
        "completion_tokens": 343,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 568
        }
      },
      {
        "prompt_tokens": 470,
        "total_tokens": 471,
        "completion_tokens": 1,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 470
        }
      },
      {
        "prompt_tokens": 514,
        "total_tokens": 619,
        "completion_tokens": 105,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 514
        }
      },
      {
        "prompt_tokens": 503,
        "total_tokens": 523,
        "completion_tokens": 20,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 503
        }
      },
      {
        "prompt_tokens": 547,
        "total_tokens": 897,
        "completion_tokens": 350,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 547
        }
      },
      {
        "prompt_tokens": 481,
        "total_tokens": 486,
        "completion_tokens": 5,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 481
        }
      },
      {
        "prompt_tokens": 525,
        "total_tokens": 646,
        "completion_tokens": 121,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 525
        }
      },
      {
        "prompt_tokens": 522,
        "total_tokens": 532,
        "completion_tokens": 10,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 522
        }
      },
      {
        "prompt_tokens": 566,
        "total_tokens": 854,
        "completion_tokens": 288,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 566
        }
      },
      {
        "prompt_tokens": 477,
        "total_tokens": 478,
        "completion_tokens": 1,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 477
        }
      },
      {
        "prompt_tokens": 521,
        "total_tokens": 741,
        "completion_tokens": 220,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 521
        }
      },
      {
        "prompt_tokens": 500,
        "total_tokens": 518,
        "completion_tokens": 18,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 500
        }
      },
      {
        "prompt_tokens": 544,
        "total_tokens": 837,
        "completion_tokens": 293,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 544
        }
      },
      {
        "prompt_tokens": 484,
        "total_tokens": 489,
        "completion_tokens": 5,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 484
        }
      },
      {
        "prompt_tokens": 528,
        "total_tokens": 715,
        "completion_tokens": 187,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 528
        }
      },
      {
        "prompt_tokens": 707,
        "total_tokens": 722,
        "completion_tokens": 15,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 707
        }
      },
      {
        "prompt_tokens": 751,
        "total_tokens": 1166,
        "completion_tokens": 415,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 751
        }
      },
      {
        "prompt_tokens": 653,
        "total_tokens": 654,
        "completion_tokens": 1,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 653
        }
      },
      {
        "prompt_tokens": 697,
        "total_tokens": 1004,
        "completion_tokens": 307,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 697
        }
      },
      {
        "prompt_tokens": 685,
        "total_tokens": 703,
        "completion_tokens": 18,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 685
        }
      },
      {
        "prompt_tokens": 729,
        "total_tokens": 1278,
        "completion_tokens": 549,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 729
        }
      },
      {
        "prompt_tokens": 659,
        "total_tokens": 664,
        "completion_tokens": 5,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 659
        }
      },
      {
        "prompt_tokens": 703,
        "total_tokens": 830,
        "completion_tokens": 127,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 703
        }
      },
      {
        "prompt_tokens": 433,
        "total_tokens": 448,
        "completion_tokens": 15,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 433
        }
      },
      {
        "prompt_tokens": 477,
        "total_tokens": 1125,
        "completion_tokens": 648,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 477
        }
      },
      {
        "prompt_tokens": 383,
        "total_tokens": 389,
        "completion_tokens": 6,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 383
        }
      },
      {
        "prompt_tokens": 427,
        "total_tokens": 584,
        "completion_tokens": 157,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 427
        }
      },
      {
        "prompt_tokens": 412,
        "total_tokens": 430,
        "completion_tokens": 18,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 412
        }
      },
      {
        "prompt_tokens": 456,
        "total_tokens": 715,
        "completion_tokens": 259,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 456
        }
      },
      {
        "prompt_tokens": 385,
        "total_tokens": 390,
        "completion_tokens": 5,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 385
        }
      },
      {
        "prompt_tokens": 429,
        "total_tokens": 549,
        "completion_tokens": 120,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 429
        }
      },
      {
        "prompt_tokens": 624,
        "total_tokens": 634,
        "completion_tokens": 10,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 624
        }
      },
      {
        "prompt_tokens": 668,
        "total_tokens": 1031,
        "completion_tokens": 363,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 668
        }
      },
      {
        "prompt_tokens": 571,
        "total_tokens": 580,
        "completion_tokens": 9,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 571
        }
      },
      {
        "prompt_tokens": 615,
        "total_tokens": 910,
        "completion_tokens": 295,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 615
        }
      },
      {
        "prompt_tokens": 613,
        "total_tokens": 639,
        "completion_tokens": 26,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 613
        }
      },
      {
        "prompt_tokens": 657,
        "total_tokens": 1109,
        "completion_tokens": 452,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 657
        }
      },
      {
        "prompt_tokens": 586,
        "total_tokens": 595,
        "completion_tokens": 9,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 586
        }
      },
      {
        "prompt_tokens": 630,
        "total_tokens": 839,
        "completion_tokens": 209,
        "prompt_tokens_details": {
          "cached_tokens": 0,
          "text_tokens": 630
        }
      }
    ],
    "billing_note": "Conservative estimate, not provider invoice; unknown attempts retain reservation."
  },
  "interpretation": "Real protocol test only; changed prompts/background confound old/new score comparisons, no universal cross-model reliability proof"
}
```

原始响应位于results/protocol_retest_v3_raw，未替代旧v0.4严格成绩。费用为保守估算而非服务商账单。
