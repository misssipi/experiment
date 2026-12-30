"""Prepare an independent full-A path adapter; no Gold contents are read."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    s=(ROOT/'scripts/analyze_parallel_formal.py').read_text(encoding='utf-8')
    replacements={"OUT=ROOT/'results/formal_provider_v2_parallel'":"OUT=ROOT/'results/formal_a_v4'",
       'configs/formal_v1_provider_v2/cohort_requests.jsonl':'configs/formal_a_v4/cohort_requests.jsonl',
       'formal-provider-v2-parallel':'formal-A-v4-actual-billing',"retained=138":"retained=174",
       '138份既有其他模型结果保留':'174份既有正式结果保留','新6156已完成':'新6120已完成',
       '138份既有其他模型结果':'174份既有正式结果','figures/formal_provider_v2':'figures/formal_a_v4',
       'results/formal_provider_v2_parallel/scored/':'results/formal_a_v4/scored/'}
    for a,b in replacements.items():s=s.replace(a,b)
    # Existing supplemental estimates remain explicitly peak/no-cache, not invoice.
    s=s.replace('原文档/原始响应未被此分析覆盖。','原始响应未被此分析覆盖；旧报告在覆盖前归档。实际Token价档/缓存/时段账本另见rolling_budget.json，与峰值无缓存描述性估算分列。')
    (ROOT/'scripts/analyze_formal_a_v4.py').write_text(s,encoding='utf-8')
if __name__=='__main__':main()
