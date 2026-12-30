"""Rolling monetary forecasts only; no answer correctness or Gold inputs."""
from collections import defaultdict
from decimal import Decimal as D
from src.formal_a_tariffs import tier
def size(r):return sum(len(m['content'].encode('utf-8')) for m in r['messages'])
def forecast(requests,completed,calibration):
    done={r['request_id']:r for r in completed};request_map={r['request_id']:r for r in requests}
    observed=defaultdict(list)
    for r in completed:
        if r['request_id'] in request_map:observed[r['model']+'|'+r['method']].append(r)
    estimates=defaultdict(lambda:dict(remaining=0,expected=D(0),reasonable_conservative=D(0)))
    for r in requests:
        if r['request_id'] in done:continue
        key=r['model']+'|'+r['method'];c=calibration[key];aa=observed[key]
        if len(aa)>=20:
            ins=[D(a['usage']['prompt_tokens']) for a in aa];ots=[D(a['usage']['completion_tokens']) for a in aa]
            bs=[D(size(request_map[a['request_id']])) for a in aa]
            ratio=sum(ins)/sum(bs);maxratio=max(i/b for i,b in zip(ins,bs));outmean=sum(ots)/len(aa);p95=sorted(ots)[int(.95*(len(ots)-1))];meanbytes=sum(bs)/len(bs)
        else:ratio,maxratio,outmean,p95,meanbytes=(D(c[f]) for f in ('ratio','maxratio','outmean','p95','meanbytes'))
        b=D(size(r));scale=max(D(1),b/meanbytes);ei=b*ratio;eo=min(D(2048),outmean*scale)
        ci=b*maxratio*D('1.25')+64;co=min(D(2048),max(p95,outmean*D('1.5'))*scale*D('1.25'))
        p=tier(r['model'],ei);q=tier(r['model'],ci);v=estimates[r['provider']];v['remaining']+=1
        v['expected']+=(ei*p['input']+eo*p['output'])/1000000
        v['reasonable_conservative']+=(ci*q['input']+co*q['output'])/1000000*D('1.1')
    groups={}
    for k,aa in observed.items():
        if not aa:continue
        groups[k]=dict(responses=len(aa),mean_input_tokens=str(sum(D(a['usage']['prompt_tokens']) for a in aa)/len(aa)),mean_output_tokens=str(sum(D(a['usage']['completion_tokens']) for a in aa)/len(aa)),
          mean_theoretical_cny=str(sum(D(a['billing']['theoretical_cny']) for a in aa)/len(aa)),theoretical_completed_cny=str(sum(D(a['billing']['theoretical_cny']) for a in aa)))
    return dict(per_provider={k:{f:str(x) if isinstance(x,D) else x for f,x in v.items()} for k,v in estimates.items()},observed_cells=groups,
        billing_note='Future expectation and reasonable scenario; neither actual invoice nor whole-run funding requirement. No cache/time discount assumed for future.')
