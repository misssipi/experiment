"""Opt-in Qianwen HTTPS client with durable, conservative attempt accounting.

No oracle imports. Mock transports are engineering tests, never model evidence.
Unknown/failed requests retain their full reservation; no silent paid replay.
"""
from dataclasses import dataclass, field
from contextlib import contextmanager
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

class BudgetError(RuntimeError): pass
class CallError(RuntimeError): pass

@contextmanager
def database(path):
    db=sqlite3.connect(path,timeout=30)
    try:
        with db: yield db
    finally: db.close()

def load_env(path: Path) -> dict:
    values = dict(os.environ)
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line=line.strip()
            if not line or line.startswith('#'): continue
            k,sep,v=line.partition('=')
            if not sep or not k.startswith('LLM_'): raise ValueError('Invalid dotenv entry')
            values.setdefault(k,v.strip().strip('"').strip("'"))
    return values

@dataclass
class Config:
    key: str = field(repr=False)
    base: str = 'https://maas.qianwenaiapi.com/compatible-mode/v1'
    model: str = 'qwen3.7-flash-2026-07-15'
    enabled: bool = False
    phase: str = 'connectivity'
    temperature: float = 0
    max_tokens: int = 2048
    timeout: float = 90
    retries: int = 2
    max_calls: int = 5
    max_cost: Decimal = Decimal('0')
    input_price: Decimal = Decimal('1.2')
    output_price: Decimal = Decimal('4.8')
    rpm: int = 6

    @classmethod
    def from_env(cls, path: Path):
        e=load_env(path)
        if e.get('LLM_PROVIDER','qianwen')!='qianwen': raise ValueError('Provider requires verification')
        if int(e.get('LLM_MAX_CONCURRENCY','1'))!=1: raise ValueError('Only serial dispatch is currently supported')
        return cls(key=e.get('LLM_API_KEY',''),base=e.get('LLM_BASE_URL',cls.base),model=e.get('LLM_MODEL',cls.model),
          enabled=e.get('LLM_ENABLED')=='1',phase=e.get('LLM_PHASE','connectivity'),
          temperature=float(e.get('LLM_TEMPERATURE','0')),max_tokens=int(e.get('LLM_MAX_TOKENS','2048')),
          timeout=float(e.get('LLM_TIMEOUT','90')),retries=int(e.get('LLM_MAX_RETRIES','2')),
          max_calls=int(e.get('LLM_MAX_CALLS','5')),max_cost=Decimal(e.get('LLM_MAX_COST','0')),
          input_price=Decimal(e.get('LLM_INPUT_PRICE','1.2')),output_price=Decimal(e.get('LLM_OUTPUT_PRICE','4.8')),
          rpm=int(e.get('LLM_RPM','6')))

    def validate(self):
        u=urlsplit(self.base)
        if u.scheme!='https' or u.netloc!='maas.qianwenaiapi.com' or u.path.rstrip('/')!='/compatible-mode/v1' or u.query or u.fragment:
            raise ValueError('Unverified endpoint; credentials will not be sent')
        if self.model not in ('qwen3.7-flash','qwen3.7-flash-2026-07-15'): raise ValueError('Unapproved model')
        if not 0<=self.temperature<2 or not 1<=self.max_tokens<=4096 or not 1<=self.rpm<=60 or not 1<=self.timeout<=300 or not 0<=self.retries<=3:
            raise ValueError('Unsafe generation limits')
        if not all(x.is_finite() and x>=0 for x in (self.max_cost,self.input_price,self.output_price)):
            raise ValueError('Invalid budget')
        if self.input_price<Decimal('1.2') or self.output_price<Decimal('4.8'):
            raise ValueError('Reservation rates below verified highest tier')
        if self.phase=='connectivity' and self.max_calls>5: raise ValueError('Connectivity limited to five attempts')
        if self.phase=='ir_feasibility' and (self.max_calls>40 or self.max_cost>Decimal('2')): raise ValueError('IR feasibility ceiling: 40 attempts / 2 CNY')
        if self.phase=='phase1_pilot' and (self.max_calls>160 or self.max_cost>Decimal('5')): raise ValueError('Phase1 pilot ceiling: 160 attempts / 5 CNY; separate authorization required')
        if self.phase=='protocol_retest' and (self.max_calls>60 or self.max_cost>Decimal('2')): raise ValueError('Protocol retest ceiling: 60 attempts / 2 CNY; fresh authorization required')
        if self.phase=='protocol_confirmation' and (self.max_calls>16 or self.max_cost>Decimal('1')): raise ValueError('Separate prompt confirmation ceiling: 16 attempts / 1 CNY; new authorization required')
        if self.phase not in ('connectivity','ir_feasibility','phase1_pilot','protocol_retest','protocol_confirmation'): raise ValueError('Unreviewed phase')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def https_transport(config, payload):
    req=urllib.request.Request(config.base.rstrip('/')+'/chat/completions',
        data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+config.key,'Content-Type':'application/json'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=config.timeout) as response:
        return json.load(response)

class Client:
    def __init__(self, config: Config, directory: Path, transport=https_transport, sleeper=time.sleep):
        config.validate()
        self.c=config;self.transport=transport;self.sleep=sleeper
        directory.mkdir(parents=True,exist_ok=True)
        self.db=directory/'calls.sqlite3'
        self.lock=threading.Lock()
        with database(self.db) as db:
            db.executescript('CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, phase TEXT, cachekey TEXT, reserved TEXT, charged TEXT, status TEXT, stamp REAL, tokens TEXT); CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY, response TEXT);')

    def scrub(self,obj):
        return json.loads(json.dumps(obj,ensure_ascii=False).replace(self.c.key,'[REDACTED]')) if self.c.key else obj

    def complete(self, messages: list, sample_id: str, prompt_version: str, response_format=None):
        c=self.c
        payload=dict(model=c.model,messages=messages,temperature=c.temperature,max_tokens=c.max_tokens,enable_thinking=False,stream=False)
        if response_format is not None: payload['response_format']=response_format
        encoded=json.dumps(payload,sort_keys=True,ensure_ascii=False)
        if c.key and c.key in encoded: raise ValueError('Credential found in request content')
        if len(encoded.encode())>24000: raise ValueError('Smoke prompt byte limit')
        key=hashlib.sha256(json.dumps([c.base,c.model,sample_id,prompt_version,payload],sort_keys=True).encode()).hexdigest()
        with self.lock:
            with database(self.db) as db:
                cached=db.execute('SELECT response FROM cache WHERE key=?',(key,)).fetchone()
            if cached: return {'cache_hit':True,'response':json.loads(cached[0])}
            if not c.enabled or not c.key: raise CallError('API disabled or credential missing')
            # UTF-8 byte count + large framing allowance, priced at highest tier.
            reserve=(Decimal(len(encoded.encode())+8192)*c.input_price+Decimal(c.max_tokens)*c.output_price)/1000000
            for attempt in range(c.retries+1):
                with database(self.db) as db:
                    db.execute('BEGIN IMMEDIATE')
                    rows=db.execute('SELECT reserved,charged,status,stamp FROM calls WHERE phase=?',(c.phase,)).fetchall()
                    if any(r[2]=='pending' for r in rows): raise BudgetError('Unresolved attempt; review before resuming')
                    used=sum((Decimal(r[1] if r[1] is not None else r[0]) for r in rows),Decimal(0))
                    if len(rows)>=c.max_calls or used+reserve>c.max_cost: raise BudgetError('Attempt or reserved cost cap reached')
                    wait=max(0,60/c.rpm-(time.time()-rows[-1][3])) if rows else 0
                    if wait: self.sleep(wait)
                    cur=db.execute('INSERT INTO calls(phase,cachekey,reserved,status,stamp) VALUES(?,?,?,?,?)',(c.phase,key,str(reserve),'pending',time.time()))
                    ident=cur.lastrowid
                try:
                    started=time.perf_counter()
                    raw=self.scrub(self.transport(c,payload))
                    latency=time.perf_counter()-started
                    usage=raw.get('usage',{})
                    inp,out=usage.get('prompt_tokens'),usage.get('completion_tokens')
                    cost=None
                    if type(inp) is int and type(out) is int and inp>=0 and out>=0:
                        cost=(inp*c.input_price+out*c.output_price)/1000000
                    valid=bool(raw.get('choices'))
                    if cost is not None and cost>reserve: cost=None;valid=False
                    with database(self.db) as db:
                        db.execute('UPDATE calls SET charged=?,status=?,tokens=? WHERE id=?',
                            (str(cost) if cost is not None else None,'success' if valid else 'unverified_response',json.dumps(usage),ident))
                        if valid: db.execute('INSERT OR REPLACE INTO cache VALUES(?,?)',(key,json.dumps(raw,ensure_ascii=False)))
                    # Store full sanitized response even when parsing/usage fails.
                    (self.db.parent/f'attempt-{ident}.json').write_text(json.dumps({'request':payload,'response':raw,'sample_id':sample_id,'prompt_version':prompt_version,'latency_seconds':latency,'attempt_id':ident},ensure_ascii=False,indent=2),encoding='utf-8')
                    if not valid: raise CallError('Invalid response; reservation retained')
                    return {'cache_hit':False,'response':raw}
                except (urllib.error.URLError,TimeoutError) as exc:
                    status=exc.code if isinstance(exc,urllib.error.HTTPError) else None
                    (self.db.parent/f'failure-{ident}.json').write_text(json.dumps(dict(attempt_id=ident,sample_id=sample_id,prompt_version=prompt_version,error_type=type(exc).__name__,http_status=status,elapsed_seconds=time.perf_counter()-started,reservation_retained=True)),encoding='utf-8')
                    if isinstance(exc,urllib.error.HTTPError): exc.close()
                    with database(self.db) as db:
                        db.execute('UPDATE calls SET status=? WHERE id=?',(f'error_{status or type(exc).__name__}',ident))
                    if status is not None and status not in (429,500,502,503,504): raise CallError(f'HTTP {status}') from None
                    if attempt>=c.retries: raise CallError('Request failed; reservation retained') from None
                    self.sleep(min(2**attempt,8))

    def report(self):
        with database(self.db) as db:
            rows=db.execute('SELECT reserved,charged,status,tokens FROM calls WHERE phase=?',(self.c.phase,)).fetchall()
        return {'phase':self.c.phase,'network_attempts':len(rows),'successful_responses':sum(r[2]=='success' for r in rows),
          'upper_estimated_cost_cny':str(sum((Decimal(r[1] if r[1] is not None else r[0]) for r in rows),Decimal(0))),
          'usage':[json.loads(r[3]) for r in rows if r[3]],'billing_note':'Conservative estimate, not provider invoice; unknown attempts retain reservation.'}
