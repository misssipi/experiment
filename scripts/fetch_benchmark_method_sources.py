"""Archive public primary sources; never execute downloaded third-party code."""
import hashlib
import json
from pathlib import Path
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'contrast_sets.pdf':'https://aclanthology.org/2020.findings-emnlp.117.pdf',
 'gsm_symbolic.pdf':'https://proceedings.iclr.cc/paper_files/paper/2025/file/ec2e7a896f8250986b3907f57621ce94-Paper-Conference.pdf',
 'gsm_symbolic_reevaluation_v3.pdf':'https://arxiv.org/pdf/2605.28700v3',
 'math_verify_metric.py.txt':'https://raw.githubusercontent.com/huggingface/Math-Verify/main/src/math_verify/metric.py',
 'math_verify_README.md.txt':'https://raw.githubusercontent.com/huggingface/Math-Verify/main/README.md'}
def main():
    out=ROOT/'references/benchmark_methods_20261213';out.mkdir(parents=True,exist_ok=True);rows=[]
    for name,url in SOURCES.items():
        p=out/name
        try:
            if not p.exists():
                with urllib.request.urlopen(url,timeout=35) as response:data=response.read(25000000)
                if name.endswith('.pdf') and not data.startswith(b'%PDF'):raise ValueError('Not PDF')
                if name.endswith('.pdf') and b'%%EOF' not in data[-2048:]:raise ValueError('Incomplete PDF')
                p.write_bytes(data)
            data=p.read_bytes();rows.append(dict(file=str(p.relative_to(ROOT)).replace('\\','/'),url=url,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),retrieved_date='2026-12-13',status='archived',execution='not executed'))
        except Exception as exc:rows.append(dict(file=name,url=url,status='failed',error_type=type(exc).__name__))
    (out/'manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
