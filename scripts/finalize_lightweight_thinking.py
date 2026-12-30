"""Offline completion audit; include failed/interrupted attempts in cost disclosure."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_thinking_v1'
def main():
    receipt=json.loads((OUT/'all_complete.json').read_text(encoding='utf-8'));assert receipt['completed']
    manifests=[OUT/'preservation_before.json',*sorted((OUT/'resume_archive').glob('*/received_hashes.json'))]
    for manifest in manifests:
        hashes=json.loads(manifest.read_text(encoding='utf-8'))
        assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in hashes.items()),str(manifest)
    failed=[json.loads(p.read_text(encoding='utf-8')) for p in (OUT/'transport_failures').rglob('*.json')]
    interrupted=[json.loads(p.read_text(encoding='utf-8')) for p in (OUT/'interrupted_attempts').rglob('*.json')]
    p=OUT/'experiment_totals.json';totals=json.loads(p.read_text(encoding='utf-8'))
    measured=sum(r.get('wall_seconds',0) for r in failed)
    totals.update(successful_unique_generations=totals['unique_model_calls'],recorded_transport_failures=len(failed),
        interrupted_unreturned_attempts=len(interrupted),recorded_request_attempts=totals['unique_model_calls']+len(failed)+len(interrupted),
        measured_failed_request_seconds=measured,measured_success_and_failure_seconds=totals['inference_wall_seconds']+measured,
        incomplete_attempt_token_usage='unknown; successful token counts are lower bounds on all attempted generation',
        pipeline_elapsed_scope='last resume segment only; excludes earlier segments and paused intervals')
    p.write_text(json.dumps(totals,indent=2),encoding='utf-8')
    note='\n\n## 完成审计与运行口径\n\n728份逻辑响应已收到，按payload/digest去重为700次成功生成；另有2次已记录工程失败及2次未返回响应的中断，共704次已记录请求尝试。成功响应累计墙钟37.01小时，工程失败另计约30.16分钟；两次中断的完整耗时及Token未知，不能按零计。Token表仅包含成功响应，pipeline_elapsed_seconds仅覆盖最后一次续跑段。全部728份请求think=true，其中724份返回非空thinking文本（去重后697/700）；无思考文本的合法响应保留，不重采样。\n\n框架固定Ollama0.40.22；系统升级后用项目独立便携版本及localhost:11435续跑，模型digest、推理payload及评分保持一致。Thinking与旧Non-Thinking的采样温度和预算不同，不能将成绩差完全归因于Thinking开关。旧响应及冻结公开文件哈希复核通过；模型推理和资源监控已结束。\n'
    for name in ('lightweight_model_screening_report','capability_decoupling_report','local_vs_global_translation_report','lightweight_error_analysis','primary_model_selection','algorithm_design_evidence'):
        p=ROOT/'docs'/(name+'.md');s=p.read_text(encoding='utf-8')
        s=s.replace('本轮共700次实际本地模型调用','本轮共700次成功本地模型生成（失败及中断另计，见完成审计）')
        if '## 完成审计与运行口径' not in s:s+=note
        p.write_text(s,encoding='utf-8')
    (OUT/'completion_audit.json').write_text(json.dumps({'completed':True,'old_and_resumed_received_hashes_unchanged':True,'hash_manifests_verified':len(manifests),'paid_api_calls':0,'balance_calls':0,'recorded_request_attempts':totals['recorded_request_attempts']},indent=2),encoding='utf-8')
    print(json.dumps(totals))
if __name__=='__main__':main()
