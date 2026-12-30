"""Run and record real local unit checks, including source hashes."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
def main():
    out=ROOT/'results/formal_candidate_v05';out.mkdir(parents=True,exist_ok=True)
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    with (out/'test_output.txt').open('w',encoding='utf-8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    sources=['scripts/prepare_formal_experiment.py','scripts/run_cross_model_validation.py','scripts/analyze_cross_model_validation.py','scripts/score_protocol_v4.py','src/task_answer_protocol.py','src/formal_batches.py','scripts/audit_confirmation_and_formal_inputs.py','src/answer_protocol.py','src/envelope_prompt.py','src/model_client.py','src/inference_guard.py','src/benchmark_baselines.py','scripts/score_protocol_v3.py','scripts/build_formal_candidate.py','scripts/validate_formal_candidate.py','scripts/run_protocol_retest.py','scripts/run_protocol_confirmation.py','scripts/analyze_protocol_confirmation.py','scripts/run_formal_experiment.py','scripts/analyze_formal_experiment.py','scripts/final_benchmark_audit.py','scripts/release_benchmark_v1.py']
    report=dict(tests_run=result.testsRun,failures=[dict(test=str(t),traceback=e) for t,e in result.failures],errors=[dict(test=str(t),traceback=e) for t,e in result.errors],passed=result.wasSuccessful(),source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},new_real_model_calls=0,fixtures='handwritten engineering fixtures, never model evidence')
    (out/'test_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2));return result.wasSuccessful()
if __name__=='__main__':raise SystemExit(0 if main() else 1)
