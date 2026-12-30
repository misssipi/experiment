"""Versioned theoretical token billing. No transport, credentials or Gold.
K=1000 per Qianwen pricing documentation, not 1024. Tier applies to ALL
input/output tokens of one request, selected by total input, including cache.
"""
from decimal import Decimal as D
from datetime import datetime,timezone,timedelta
import json
QWEN='qwen3.7-flash-2026-07-15'
SOURCES={
 QWEN:'https://platform.qianwenai.com/docs/models/qwen3-7-flash',
 'glm-5.1':'https://platform.qianwenai.com/docs/models/glm-5-1',
 'kimi-k2.6':'https://platform.qianwenai.com/docs/models/kimi-k2-6',
 'deepseek-flash':'https://api-docs.deepseek.com/zh-cn/quick_start/pricing/'}
TABLE={QWEN:[(32000,'.2','.8','.04'),(256000,'.6','2.4','.12'),(1000000,'1.2','4.8','.24')],
 'glm-5.1':[(32000,'6','24','1.2'),(200000,'8','28','1.6')],
 'kimi-k2.6':[(229376,'6.5','27','1.3')],
 'deepseek-flash':[(1000000,'2','8','.04')]}

def integer(v,name):
    if type(v)is not int or v<0:raise ValueError('Invalid '+name)
    return v

def tier(model,prompt_tokens):
    n=D(str(prompt_tokens))
    if not n.is_finite() or n<0 or model not in TABLE:raise ValueError('Unknown model or input size')
    for maximum,inp,out,hit in TABLE[model]:
        if n<=maximum:return dict(max_input=maximum,input=D(inp),output=D(out),cached_input=D(hit))
    raise ValueError('Unreviewed context tier')

def cached_tokens(usage,provider):
    inp=integer(usage.get('prompt_tokens'),'input tokens');details=usage.get('prompt_tokens_details') or {}
    signals=[]
    if 'cached_tokens' in details:signals.append(integer(details['cached_tokens'],'cached tokens'))
    if 'prompt_cache_hit_tokens' in usage:signals.append(integer(usage['prompt_cache_hit_tokens'],'cache hit tokens'))
    if signals and (len(set(signals))!=1 or signals[0]>inp):raise ValueError('Conflicting cache usage')
    if provider=='deepseek_official':
        if 'prompt_cache_hit_tokens' not in usage or 'prompt_cache_miss_tokens' not in usage:raise ValueError('Missing official cache usage')
        if integer(usage['prompt_cache_miss_tokens'],'cache miss tokens')+signals[0]!=inp:raise ValueError('Cache hit/miss sum mismatch')
    if details.get('cache_creation_input_tokens',0):raise ValueError('Unexpected explicit cache creation')
    return (signals[0] if signals else 0),bool(signals)

def period(epoch,nonholiday_dates=()):
    dt=datetime.fromtimestamp(epoch,timezone(timedelta(hours=8)))
    in_peak=dt.weekday()<5 and (9<=dt.hour<12 or 14<=dt.hour<18)
    if not in_peak:return D('.5'),'off_peak'
    if dt.date().isoformat() in nonholiday_dates:return D(1),'verified_peak'
    return D(1),'weekday_holiday_not_verified_peak_upper'

def theoretical_cost(model,provider,usage,started=None,ended=None,nonholiday_dates=()):
    expected_provider='deepseek_official' if model=='deepseek-flash' else 'qianwen'
    if provider!=expected_provider:raise ValueError('Model/provider mismatch')
    inp=integer(usage.get('prompt_tokens'),'input tokens');out=integer(usage.get('completion_tokens'),'output tokens')
    hit,cache_known=cached_tokens(usage,provider);rates=tier(model,inp)
    multiplier=D(1);time_basis='no_time_discount'
    if provider=='deepseek_official':
        if started is None or ended is None or ended<started:raise ValueError('Missing actual request time window')
        points=[started,ended];hour=(int(started)//3600+1)*3600
        while hour<ended:points.append(hour);hour+=3600
        choices=[period(t,nonholiday_dates) for t in points];multiplier=max(c[0] for c in choices)
        time_basis=choices[0][1] if len(set(choices))==1 else 'cross_period_upper_rate'
    amount=((inp-hit)*rates['input']+hit*rates['cached_input']+out*rates['output'])*multiplier/1000000
    return dict(theoretical_cny=str(amount),input_tokens=inp,output_tokens=out,cached_input_tokens=hit,
        uncached_input_tokens=inp-hit,cache_usage_known=cache_known,tier_input_max=rates['max_input'],
        rates_cny_per_million={k:str(rates[k]*multiplier) for k in ('input','output','cached_input')},
        time_basis=time_basis,price_source=SOURCES[model],price_verified_date='2026-12-14',
        invoice_verified=False,basis='actual_usage_public_tariff' if cache_known else 'actual_usage_missing_cache_detail_no_discount_upper')

def reservation(model,payload):
    encoded=json.dumps(payload,sort_keys=True,ensure_ascii=False).encode('utf-8')
    if len(encoded)>24000:raise ValueError('Unreviewed request byte size')
    input_envelope=len(encoded)+8192;rates=tier(model,input_envelope)
    amount=(D(input_envelope)*rates['input']+D(2048)*rates['output'])/1000000
    return dict(reserve_cny=str(amount),input_envelope=input_envelope,tier_input_max=rates['max_input'],
        basis='temporary_UTF8_envelope_plus8192_max2048_peak_no_cache_NOT_actual_cost')

def engineering_stop(row):
    if row.get('unexpected_thinking'):return 'unexpected_thinking'
    if row.get('response_model')!=row['model']:return 'model_identity_change'
    u=row.get('usage') or {}
    if any(type(u.get(k))is not int or u[k]<0 for k in ('prompt_tokens','completion_tokens')):return 'missing_usage'
    if row.get('finish_reason')!='stop':return 'truncation_or_unexpected_finish'
    if not isinstance(row.get('response_text'),str) or not row['response_text'].strip():return 'missing_response_content'
    return None
