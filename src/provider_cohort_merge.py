"""Provider-aware result assembly only; no answers or oracle imports."""
def identity(r):return r['provider'],r['model'],r['method'],r['sample_id']
def merge_cohort(expected,retained,new,require_complete=True):
    order=[identity(r)for r in expected];actual={}
    expected_keys=set(order)
    if len(expected_keys)!=len(order):raise ValueError('Duplicate expected request')
    for r in retained+new:
        key=identity(r)
        if r['model']=='deepseek-v4.1-flash-1017':raise ValueError('Archived DeepSeek cannot enter official cohort')
        if key in actual or key not in expected_keys:raise ValueError('Duplicate/unknown provider response')
        actual[key]=r
    if require_complete and set(actual)!=set(order):raise ValueError('Incomplete formal cohort')
    return [actual[k]for k in order if k in actual]
