"""Tokenization only with the historical GGUF. No generation or warmup."""
import json
import socket
import subprocess
import sys
import time
import statistics
import itertools
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.fewshot_retrieval import public_question, present, Retriever
from src.envelope_prompt import messages

OUT = ROOT/'results/fewshot_feasibility_v1'
PORT = 11439
def jl(p): return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines()]

def main():
    bank = jl(OUT/'fewshot_example_bank.jsonl'); dev = jl(OUT/'new_development_public.jsonl')
    choices = jl(OUT/'retrieval_all36.jsonl'); byid = {e['example_id']: e for e in bank}
    with socket.socket() as s: s.bind(('127.0.0.1', PORT))
    args = [str(ROOT/'.local-runtimes/ollama-0.40.22/lib/ollama/llama-server.exe'), '-m', str(Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6'), '--host', '127.0.0.1', '--port', str(PORT), '--no-webui', '--no-warmup', '-n', '0', '-c', '512', '-t', '1', '-ngl', '0']
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({})); log = []
    def request(path, data=None):
        assert path in ('/health', '/tokenize')
        req = urllib.request.Request(f'http://127.0.0.1:{PORT}'+path, data=None if data is None else json.dumps(data).encode(), headers={'Content-Type': 'application/json'})
        log.append({'endpoint': path, 'generation': False})
        return json.load(opener.open(req, timeout=30))
    cache = {}
    def tokens(text):
        if text not in cache: cache[text] = len(request('/tokenize', {'content': text, 'add_special': False, 'parse_special': True})['tokens'])
        return cache[text]
    with (OUT/'tokenizer_stdout.log').open('wb') as stdout, (OUT/'tokenizer_stderr.log').open('wb') as stderr:
        proc = subprocess.Popen(args, stdout=stdout, stderr=stderr, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            ready = False
            for _ in range(100):
                if proc.poll() is not None: raise RuntimeError('Tokenizer process exited; inspect log')
                try:
                    request('/health'); ready = True; break
                except Exception: time.sleep(.3)
            assert ready
            # Validate known historical calibration before measuring new text.
            old = json.loads((ROOT/'results/enhancement_phase1_v1/enhancement_phase1_prompt_config.json').read_text(encoding='utf8'))
            assert tokens(old['M2']) == old['extra_tokens']['M2'] == 158
            examples = [{'example_id': e['example_id'], 'answer_only_tokens': tokens(present(e)), 'reasoning_tokens': tokens(present(e, True))} for e in bank]
            lengths = {r['example_id']: r['reasoning_tokens'] for r in examples}
            budgets = {}
            for task in ('identification', 'single', 'combined'):
                es = [e for e in bank if e['task_type'] == task]
                budgets[task] = statistics.median(lengths[a['example_id']]+lengths[b['example_id']]+1 for a,b in itertools.combinations(es, 2) if a['source_state_group_id'] != b['source_state_group_id'])
            retriever = Retriever(bank); matched = []
            for s in dev:
                selections = {m: retriever.retrieve(public_question(s), s['task_type'], m, token_lengths=lengths, pair_budget=budgets[s['task_type']]) for m in ('F1', 'F2', 'F3')}
                actual = {}; rendered_counts = {}
                for m, rows in selections.items():
                    actual[m] = tokens('\n'.join(present(byid[r['example_id']], True) for r in rows))
                    assert abs(actual[m]-budgets[s['task_type']]) <= .05*budgets[s['task_type']]+3
                    base = messages(s, 'direct')
                    block = '\n'.join(present(byid[r['example_id']], True) for r in rows)
                    msgs = [base[0], {'role': 'user', 'content': '以下为两个已解示例：\n'+block}, base[1]]
                    rendered = ''.join('<|im_start|>'+v['role']+'\n'+v['content']+'<|im_end|>\n' for v in msgs)+'<|im_start|>assistant\n<think>\n'
                    rendered_counts[m] = tokens(rendered)
                    assert rendered_counts[m]+8192 <= 16384
                matched.append({'sample_id': s['sample_id'], 'task_type': s['task_type'], 'selections': selections, 'actual_reasoning_block_tokens': actual, 'rendered_input_tokens': rendered_counts, 'pair_token_budget': budgets[s['task_type']]})
            (OUT/'retrieval_budget_matched.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in matched), encoding='utf8')
            pairs = []
            # Serialize proposed message representation explicitly. Counts include ChatML
            # wrappers; exact future Ollama input usage still needs payload/template seal.
            for s, c in zip(dev, choices):
                base = messages(s, 'direct')
                for method, rows in c['selections'].items():
                    es = [byid[r['example_id']] for r in rows]
                    for reason in (False, True):
                        msgs = [base[0], {'role': 'user', 'content': '以下为两个已解示例：\n'+'\n'.join(present(e, reason) for e in es)}, base[1]]
                        rendered = ''.join('<|im_start|>'+m['role']+'\n'+m['content']+'<|im_end|>\n' for m in msgs)+'<|im_start|>assistant\n<think>\n'
                        pairs.append({'sample_id': s['sample_id'], 'method': method, 'form': 'P2' if reason else 'P1', 'example_ids': [e['example_id'] for e in es], 'example_block_tokens': tokens('\n'.join(present(e, reason) for e in es)), 'rendered_input_tokens': tokens(rendered), 'context_with_8192_output': tokens(rendered)+8192})
            result = {'tokenizer': 'historical GGUF llama-server /tokenize; calibration M2=158', 'generation_calls': 0, 'warmup': False, 'examples': examples, 'retrieval_pairs': pairs, 'max_input': max(p['rendered_input_tokens'] for p in pairs), 'min_input': min(p['rendered_input_tokens'] for p in pairs), 'all_fit_16384_with_8192': all(p['context_with_8192_output'] <= 16384 for p in pairs), 'message_layout': 'system Direct, user example block, user target; ChatML explicit serialization; future payload must be sealed before inference', 'not_actual_inference_usage': True}
            result['budget_matched'] = {'pair_budgets_by_task': budgets, 'tolerance': '5% plus at most 3 boundary tokens; joined blocks actually tokenized', 'F2_F3_set_differences': sum({r['example_id'] for r in c['selections']['F2']} != {r['example_id'] for r in c['selections']['F3']} for c in matched)}
            (OUT/'token_budget_measurements.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
        finally:
            proc.terminate()
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait(timeout=10)
            (OUT/'tokenizer_receipt.json').write_text(json.dumps({'args': args, 'pid': proc.pid, 'stopped': proc.poll() is not None, 'generation_calls': 0, 'endpoints': log}, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('examples', 'retrieval_pairs')}, ensure_ascii=False, indent=2))

if __name__ == '__main__': main()
