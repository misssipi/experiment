"""Input isolation and authorization checks only; contains no inference client."""
import hashlib
import json
from pathlib import Path
import sys


def install_input_guard(root, bundle):
    root, bundle = Path(root).resolve(), Path(bundle).resolve()
    allowed = {(bundle / n).resolve() for n in (
        'jobs_frozen_disabled24.jsonl', 'experiment_config_disabled.json', 'freeze_manifest.json')}

    def hook(event, args):
        if event != 'open' or not isinstance(args[0], (str, bytes)):
            return
        path = Path(args[0]).resolve()
        if path.is_relative_to(root / 'results') or path.is_relative_to(root / 'data'):
            # Outputs may be written only in a separately authorized execution
            # directory; this preparation has no such directory or authorization.
            if path not in allowed:
                raise PermissionError('Stage worker may read only frozen inputs; all references/history/proofs denied')
    sys.addaudithook(hook)


def load_authorized_jobs(root, bundle):
    bundle = Path(bundle)
    install_input_guard(root, bundle)
    cfg = json.loads((bundle / 'experiment_config_disabled.json').read_text(encoding='utf8'))
    if not all(cfg.get(k) is True for k in ('enabled', 'readiness', 'execution_authorized')):
        raise PermissionError('Offline candidate only: explicit user execution authorization pending')
    manifest = json.loads((bundle / 'freeze_manifest.json').read_text(encoding='utf8'))
    for name in ('jobs_frozen_disabled24.jsonl', 'experiment_config_disabled.json'):
        actual = hashlib.sha256((bundle / name).read_bytes()).hexdigest()
        if actual != manifest['files'][name]:
            raise ValueError('Frozen input hash mismatch')
    return [json.loads(x) for x in (bundle / 'jobs_frozen_disabled24.jsonl').read_text(encoding='utf8').splitlines()]
