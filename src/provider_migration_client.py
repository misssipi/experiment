"""Versioned provider adapters; no oracle access and no implicit authorization.

Offline fixture transports are tests, never research responses. Failed/unknown
attempts retain reservations. The original frozen client is left untouched.
"""
from dataclasses import dataclass, replace
from decimal import Decimal as D
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.error
from urllib.parse import urlsplit

from src.model_client import Config, Client, database, https_transport, CallError, BudgetError

QIANWEN = 'https://maas.qianwenaiapi.com/compatible-mode/v1'
DEEPSEEK = 'https://api.deepseek.com'
RATES = {
    ('deepseek_official', 'deepseek-flash'): ('2', '8'),
    ('qianwen', 'qwen3.7-flash-2026-07-15'): ('1.2', '4.8'),
    ('qianwen', 'glm-5.1'): ('8', '28'),
    ('qianwen', 'kimi-k2.6'): ('6.5', '27'),
}


def credentials(root: Path, provider: str) -> str:
    """Read only the intended provider's variable; never fall back across keys."""
    name = 'DEEPSEEK_API_KEY' if provider == 'deepseek_official' else 'LLM_API_KEY'
    if name in os.environ:
        return os.environ[name]
    path = root / ('.env.deepseek' if provider == 'deepseek_official' else '.env')
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            key, sep, value = line.strip().partition('=')
            if sep and key == name:
                return value.strip().strip('"').strip("'")
    return ''


@dataclass
class ProviderConfig(Config):
    provider: str = 'deepseek_official'
    advertised_version: str = 'DeepSeek-V4.1-Flash-1017'
    experiment_hash: str = ''

    def validate(self):
        rates = RATES.get((self.provider, self.model))
        expected = DEEPSEEK if self.provider == 'deepseek_official' else QIANWEN
        if rates is None or self.base != expected or urlsplit(self.base).query:
            raise ValueError('Unverified provider/model/endpoint')
        if len(self.experiment_hash) != 64 or any(c not in '0123456789abcdef' for c in self.experiment_hash):
            raise ValueError('Experiment hash required')
        if self.phase not in ('migration_compat', 'migration_formal'):
            raise ValueError('Unreviewed migration scope')
        if not 1 <= self.max_calls <= 7000 or not D(0) <= self.max_cost <= D(150):
            raise ValueError('Migration ceiling exceeded')
        if self.temperature != 0 or self.max_tokens != 2048:
            raise ValueError('Frozen generation parameters differ')
        if self.input_price < D(rates[0]) or self.output_price < D(rates[1]):
            raise ValueError('Reservation below peak, highest known tariff')
        # Retain the frozen general safety checks, without changing its whitelist.
        probe = Config(**{k: getattr(self, k) for k in Config.__dataclass_fields__})
        probe = replace(probe, base=QIANWEN, model='qwen3.7-flash-2026-07-15',
                        phase='ir_feasibility', max_calls=1, max_cost=D(0),
                        input_price=max(self.input_price, D('1.2')),
                        output_price=max(self.output_price, D('4.8')))
        probe.validate()


def payload_for(config, messages):
    result = dict(model=config.model, messages=messages, temperature=0,
                  max_tokens=2048, stream=False)
    if config.provider == 'deepseek_official':
        result['thinking'] = {'type': 'disabled'}
    else:
        result['enable_thinking'] = False
    # No response_format: keep the frozen terminal-answer protocol unchanged.
    return result


def cache_key(config, payload, sample_id, prompt_version):
    identity = [config.provider, config.base, config.model, config.advertised_version,
                config.experiment_hash, config.phase, sample_id, prompt_version, payload]
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


class ProviderClient(Client):
    """Same conservative ledger semantics; actual provider wire payload is saved."""
    def complete(self, messages, sample_id, prompt_version, response_format=None):
        if response_format is not None:
            raise ValueError('Native JSON mode would change frozen output protocol')
        c = self.c
        payload = payload_for(c, messages)
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        if c.key and c.key in encoded:
            raise ValueError('Credential in request content')
        if len(encoded.encode()) > 24000:
            raise ValueError('Request exceeds reviewed byte limit')
        key = cache_key(c, payload, sample_id, prompt_version)
        with self.lock:
            with database(self.db) as db:
                cached = db.execute('SELECT response FROM cache WHERE key=?', (key,)).fetchone()
            if cached:
                return dict(cache_hit=True, response=json.loads(cached[0]))
            if not c.enabled or not c.key:
                raise CallError('API disabled or provider credential missing')
            reserve = (D(len(encoded.encode()) + 8192)*c.input_price + D(2048)*c.output_price)/1000000
            for attempt in range(c.retries + 1):
                with database(self.db) as db:
                    db.execute('BEGIN IMMEDIATE')
                    rows = db.execute('SELECT reserved,charged,status,stamp FROM calls WHERE phase=?', (c.phase,)).fetchall()
                    if any(r[2] == 'pending' for r in rows):
                        raise BudgetError('Unresolved attempt: manual reconciliation required')
                    used = sum((D(r[1] if r[1] is not None else r[0]) for r in rows), D(0))
                    if len(rows) >= c.max_calls or used + reserve > c.max_cost:
                        raise BudgetError('Provider attempt/cost cap reached')
                    if rows:
                        self.sleep(max(0, 60/c.rpm - (time.time() - rows[-1][3])))
                    ident = db.execute('INSERT INTO calls(phase,cachekey,reserved,status,stamp) VALUES(?,?,?,?,?)',
                        (c.phase, key, str(reserve), 'pending', time.time())).lastrowid
                started = time.perf_counter()
                try:
                    raw = self.scrub(self.transport(c, payload))
                    usage = raw.get('usage') or {}
                    inp, out = usage.get('prompt_tokens'), usage.get('completion_tokens')
                    cost = (D(inp)*c.input_price + D(out)*c.output_price)/1000000 if all(type(x) is int and x >= 0 for x in (inp, out)) else None
                    valid = bool(raw.get('choices')) and cost is not None and cost <= reserve
                    record = dict(provider=c.provider, base_url=c.base, request=payload, response=raw,
                        sample_id=sample_id, prompt_version=prompt_version, cache_key=key,
                        experiment_hash=c.experiment_hash, advertised_version=c.advertised_version,
                        attempt_id=ident, latency_seconds=time.perf_counter()-started,
                        recorded_at_epoch=time.time(), cost_is_peak_upper_estimate=True)
                    # Raw response first; a crash leaves a pending reservation, never a silent replay.
                    (self.db.parent/f'attempt-{ident}.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
                    with database(self.db) as db:
                        db.execute('UPDATE calls SET charged=?,status=?,tokens=? WHERE id=?',
                            (str(cost) if valid else None, 'success' if valid else 'unverified_response', json.dumps(usage), ident))
                        if valid:
                            db.execute('INSERT INTO cache VALUES(?,?)', (key, json.dumps(raw, ensure_ascii=False)))
                    if not valid:
                        raise CallError('Invalid response/usage: reservation retained')
                    return dict(cache_hit=False, response=raw)
                except (urllib.error.URLError, TimeoutError) as exc:
                    status = exc.code if isinstance(exc, urllib.error.HTTPError) else None
                    record = dict(attempt_id=ident, provider=c.provider, sample_id=sample_id,
                        error_type=type(exc).__name__, http_status=status,
                        elapsed_seconds=time.perf_counter()-started, reservation_retained=True)
                    (self.db.parent/f'failure-{ident}.json').write_text(json.dumps(record), encoding='utf-8')
                    if isinstance(exc, urllib.error.HTTPError):
                        exc.close()
                    with database(self.db) as db:
                        db.execute('UPDATE calls SET status=? WHERE id=?', (f'error_{status or type(exc).__name__}', ident))
                    if status is not None and status not in (429, 500, 502, 503, 504):
                        raise CallError(f'HTTP {status}: reservation retained') from None
                    if attempt >= c.retries:
                        raise CallError('Request failed: reservation retained') from None
                    self.sleep(min(2**attempt, 8))
                except CallError:
                    raise
                except Exception as exc:
                    # Save only class, never a potentially secret-bearing response/error text.
                    (self.db.parent/f'failure-{ident}.json').write_text(json.dumps(dict(
                        attempt_id=ident, provider=c.provider, error_type=type(exc).__name__,
                        reservation_retained=True, requires_manual_reconciliation=True)), encoding='utf-8')
                    raise CallError('Unknown response/persistence failure: pending reservation retained') from None
