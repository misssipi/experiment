"""Complete-only local collection integrity check, without scoring or network."""
from pathlib import Path
import hashlib, json
from decimal import Decimal as D

ROOT = Path(__file__).resolve().parents[1]


def verify(actual, new, policy):
    def read(path):
        return json.loads(path.read_text(encoding='utf-8'))

    if len(actual) != 2098 or len({(r['method'], r['sample_id']) for r in actual}) != 2098:
        raise ValueError('Full unique collection required')
    manifest = read(ROOT / 'data/benchmark_v1/freeze_manifest.json')
    hashes = {}
    for group in ('scoring_source_hashes', 'inference_source_hashes', 'public_artifact_sha256', 'private_artifact_sha256'):
        for name, digest in manifest[group].items():
            if name in hashes and hashes[name] != digest:
                raise ValueError('Conflicting frozen hash')
            hashes[name] = digest
    mismatches = [name for name, digest in hashes.items()
                  if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    if mismatches:
        raise ValueError('Frozen file integrity failure: '+','.join(mismatches))
    from src.formal_a_tariffs import theoretical_cost
    response_ids = []
    receipts = []
    for row in new:
        path = ROOT / row['source_raw_path']
        raw = read(path)
        response = raw['response']
        if (raw['request_id'] != row['request_id'] or raw['sample_id'] != row['sample_id']
                or raw['provider'] != 'deepseek_official' or response['usage'] != row['usage']
                or response['choices'][0]['message']['content'] != row['response_text']):
            raise ValueError('Saved record and raw transport disagree')
        billing = theoretical_cost(row['model'], row['provider'], row['usage'], raw['started_epoch'],
                                   raw['timestamp'], policy['verified_nonholiday_dates'])
        if D(billing['theoretical_cny']) != D(row['billing']['theoretical_cny']):
            raise ValueError('Successful token settlement differs on independent recomputation')
        if not response.get('id'):
            raise ValueError('Missing provider response identity')
        response_ids.append(response['id'])
        receipts.append(dict(request_id=row['request_id'], response_id=response['id'],
                             source_raw_path=row['source_raw_path'], sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    if len(set(response_ids)) != len(response_ids):
        raise ValueError('Repeated provider response identity')
    result = dict(passed=True, frozen_paths=len(hashes), frozen_hashes=hashes, new_raw_checked=len(new),
                  source_consistency=True, theoretical_fee_recomputed=True, duplicate_response_ids=0,
                  Gold_answers_used=False, request_receipts=receipts)
    path = ROOT / 'results/deepseek_priority_v1/terminal_integrity.json'
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result
