"""Offline observable differences only; frozen parser/equality remain authoritative."""
from src.task_answer_protocol import inspect_response
from src.answer_protocol import canonical


def differences(sample, text, reference):
    parsed = inspect_response(sample, text)
    if not parsed['interpretable']:
        return dict(observable_tags=['unparseable_abstention'], internal_cause='cannot_reliably_attribute', evidence={})
    actual, expected = parsed['answer'], canonical(sample, reference)
    task = sample['task_type']
    tags, evidence = [], {}
    if actual != expected:
        if task in ('identification', 'dependency'):
            missing, extra = sorted(set(expected)-set(actual)), sorted(set(actual)-set(expected))
            if missing:
                tags.append(task+'_missing_rule_ids')
            if extra:
                tags.append(task+'_extra_rule_ids')
            evidence.update(missing_rule_ids=missing, extra_rule_ids=extra)
        elif task == 'combined':
            who = [p for p in sample['participants'] if actual[p] != expected[p]]
            tags.append('combined_participant_payoff_mismatch')
            evidence.update(mismatched_participants=who,
                            payoff_deltas={p:str(actual[p]-expected[p]) for p in who},
                            expected_total=str(sum(expected.values())), predicted_total=str(sum(actual.values())))
        else:
            tags.append({'condition':'condition_truth_mismatch', 'subject':'subject_identity_mismatch',
                         'binding':'bound_value_mismatch', 'single':'single_payoff_value_mismatch'}.get(task,task+'_answer_mismatch'))
            evidence.update(expected=str(expected), predicted=str(actual))
            if task in ('single', 'binding'):
                evidence['numeric_delta'] = str(actual-expected)
    return dict(observable_tags=tags, evidence=evidence,
                internal_cause='cannot_reliably_attribute_from_answer_difference_alone')
