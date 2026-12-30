"""Freeze24 model-only substitutions; offline identity/tokenizer/cost audit.

No inference/client/server startup implementation. Old results are read-only.
"""
import copy
import ctypes
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.staged_4b_offline import gguf_metadata,Native4BTokenizer,render_native4b,install_preparation_guard
from scripts.coverage_execution_common import sha,digest
PARENT=ROOT/'results/staged_reasoning_oracle_v1'
BASELINE=PARENT/'execution24'
OUT=ROOT/'results/staged_reasoning_oracle_4b_v1'
INFO=ROOT/'results/lightweight_thinking_v1/models/qwen3_4b.json'
STORE=Path.home()/'.ollama/models'
MODEL='qwen3:4b'


def read(path):return json.loads(Path(path).read_text(encoding='utf8'))
def jl(path):return [json.loads(x) for x in Path(path).read_text(encoding='utf8').splitlines() if x.strip()]
def stamp():return datetime.now(timezone.utc).isoformat()


def save(name,value):
    path=OUT/name;path.parent.mkdir(parents=True,exist_ok=True)
    assert not path.exists(),f'Already prepared: {path}'
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')


def lines(name,rows):
    path=OUT/name;assert not path.exists()
    path.write_text(''.join(json.dumps(r,ensure_ascii=False,default=str)+'\n' for r in rows),encoding='utf8')


def verify_parent_bytes_only():
    manifest=read(PARENT/'freeze_manifest.json')
    assert all(sha(PARENT/p)==h for p,h in manifest['files'].items())
    assert all(sha(ROOT/p)==h for p,h in manifest['code'].items())
    analysis=read(BASELINE/'analysis/analysis_seal.json')
    assert all(sha(BASELINE/'analysis'/p)==h for p,h in analysis['files'].items())
    assert all(sha(ROOT/p)==h for p,h in analysis['source'].items())
    assert read(BASELINE/'execution_authorization.json')['enabled'] is False
    assert read(BASELINE/'runtime_shutdown.json')['stopped'] is True
    save('parent_integrity_receipt.json',dict(at=stamp(),candidate_files=len(manifest['files']),
        candidate_code=len(manifest['code']),analysis_files=len(analysis['files']),analysis_code=len(analysis['source']),
        all_hashes_match=True,parent_candidate_sha256=sha(PARENT/'freeze_manifest.json'),
        parent_analysis_sha256=sha(BASELINE/'analysis/analysis_seal.json'),
        reference_file_access='Whole-file hash bytes only for preservation; no final-reference JSON parsing',
        parent_execution_closed=True,new17b_calls=0))


def check_model():
    info=read(INFO)
    manifest_path=STORE/'manifests/registry.ollama.ai/library/qwen3/4b'
    manifest=read(manifest_path)
    assert sha(manifest_path)==info['manifest_file_sha256']
    assert manifest==info['manifest']
    assets=[]
    for item in info['files']:
        path=STORE/'blobs'/item['digest'].replace(':','-')
        assert path.stat().st_size==item['bytes']
        value=sha(path);assert value==item['digest'].split(':',1)[1]
        assets.append(dict(path=str(path),digest=item['digest'],bytes=path.stat().st_size,sha256=value,match=True,media_type=item['mediaType']))
    model_item=next(a for a in assets if a['media_type']=='application/vnd.ollama.image.model')
    model_path=Path(model_item['path'])
    metadata,metadata_receipt=gguf_metadata(model_path)
    assert metadata['general.architecture']=='qwen3' and metadata['general.file_type']==15
    assert metadata['general.finetune']=='Thinking' and str(metadata['general.version'])=='2507'
    assert metadata['general.parameter_count']==info['show']['model_info']['general.parameter_count']
    assert info['tag']['details']['quantization_level']==info['show']['details']['quantization_level']=='Q4_K_M'
    template_item=next(a for a in assets if a['media_type']=='application/vnd.ollama.image.template')
    assert Path(template_item['path']).read_text(encoding='utf8')==info['show']['template']
    assert info['show']['template'].endswith('{{- end }}')
    assert '<think>\n' in info['show']['template']
    logical_path=STORE/'blobs'/('sha256-'+info['tag']['digest'])
    assert sha(logical_path)==info['tag']['digest']
    exe=ROOT/'.local-runtimes/ollama-0.40.22/ollama.exe'
    executable_sha=sha(exe)
    old_launch=read(BASELINE/'launch_receipt.json')
    old_preflight=read(BASELINE/'runtime_preflight.json')
    assert executable_sha==old_launch['service_sha256']
    assert old_preflight['version']['version']==info['framework']['version']=='0.40.22'
    info17=read(ROOT/'results/lightweight_thinking_v1/models/qwen3_1.7b.json')
    weights17=next(x for x in info17['files'] if x['mediaType']=='application/vnd.ollama.image.model')
    metadata17,receipt17=gguf_metadata(STORE/'blobs'/weights17['digest'].replace(':','-'))
    tokenizer_keys=('tokenizer.ggml.tokens','tokenizer.ggml.merges','tokenizer.ggml.token_type',
        'tokenizer.ggml.model','tokenizer.ggml.pre','tokenizer.ggml.add_bos_token',
        'tokenizer.ggml.bos_token_id','tokenizer.ggml.eos_token_id','tokenizer.ggml.padding_token_id')
    comparison={k:dict(equal=metadata.get(k)==metadata17.get(k),sha256_4b=digest(metadata.get(k)),sha256_17b=digest(metadata17.get(k))) for k in tokenizer_keys}
    save('tokenizer_metadata_comparison.json',dict(fields=comparison,all_selected_tokenizer_fields_equal=all(x['equal'] for x in comparison.values()),
        metadata_receipt_4b=metadata_receipt,metadata_receipt_17b=receipt17,
        template_equal=info['show']['template']==info17['show']['template']))
    receipt=dict(at=stamp(),model_name=MODEL,logical_model_digest=info['tag']['digest'],
        actual_tag_manifest_path=str(manifest_path),actual_tag_manifest_sha256=sha(manifest_path),
        logical_digest_manifest_blob_path=str(logical_path),logical_digest_verified=True,
        manifest_note='Local tag wrapper SHA differs from logical API model digest; both are verified against the archived identity, not incorrectly forced equal.',
        quantization='Q4_K_M',gguf_general={k:v for k,v in metadata.items() if k.startswith('general.') and k not in ('general.license','general.license.link','general.tags')},
        gguf_native_context=metadata['qwen3.context_length'],gguf_embedding_length=metadata['qwen3.embedding_length'],
        gguf_layer_count=metadata['qwen3.block_count'],assets=assets,metadata=metadata_receipt,
        archived_model_info_path=str(INFO.relative_to(ROOT)),archived_model_info_sha256=sha(INFO),
        model_store=str(STORE),runtime_executable=str(exe),runtime_executable_sha256=executable_sha,
        pinned_service_version='0.40.22',version_evidence='Current executable bytes equal those used by the completed1.7B live0.40.22 preflight and the archived4B version receipt',
        live_service_version_probed_this_round=False,live_version_probe_required_before_authorized_generation=True,
        weight_bytes_hashed=model_item['bytes'],tensor_values_deserialized=0,model_weights_loaded=False,
        service_starts=0,network=0,model_calls=0)
    save('model_identity_receipt.json',receipt)
    return metadata,model_path,receipt


def hardware():
    data=dict(logical_processors=os.cpu_count(),inference_num_thread=8,num_gpu=0,source='Read-only OS APIs; no inference benchmark')
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
            data['processor_name']=winreg.QueryValueEx(key,'ProcessorNameString')[0]
    except OSError as error:data['processor_name_status']=str(error)
    class MemoryStatus(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('total_physical',ctypes.c_ulonglong),
            ('available_physical',ctypes.c_ulonglong),('total_pagefile',ctypes.c_ulonglong),('available_pagefile',ctypes.c_ulonglong),
            ('total_virtual',ctypes.c_ulonglong),('available_virtual',ctypes.c_ulonglong),('extended_virtual',ctypes.c_ulonglong)]
    memory=MemoryStatus();memory.length=ctypes.sizeof(memory)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        data.update(total_physical_bytes=memory.total_physical,available_physical_bytes=memory.available_physical,at=stamp())
    save('hardware_snapshot.json',data)


def metadata_metrics(record):
    """Never inspect response.message or score/correctness for calibration/cost."""
    response=record['response']
    return dict(input_tokens=response.get('prompt_eval_count'),cached_tokens=response.get('prompt_eval_cached_count'),
        output_tokens=response.get('eval_count'),wall_seconds=record.get('wall_seconds'),
        prompt_seconds=response.get('prompt_eval_duration',0)/1e9 if response.get('prompt_eval_duration') is not None else None,
        decode_seconds=response.get('eval_duration',0)/1e9 if response.get('eval_duration') is not None else None,
        load_seconds=response.get('load_duration',0)/1e9 if response.get('load_duration') is not None else None,
        done_reason=response.get('done_reason'),created_at=response.get('created_at'),
        sampled_process_peak_bytes=record.get('peak_process_ram_bytes'),sampled_system_used_peak_bytes=record.get('system_used_ram_peak_sampled_bytes'))


def direct_cost_rows(measurements):
    # Filter the intended task family BEFORE deduplication. A decoupling/E1
    # alias of the same stored response must not shadow its Direct record.
    selected=[r for r in measurements if r['screening'] and r['condition']=='direct' and r['options_match']]
    return list({(r['payload_sha256'],r['created_at']):r for r in selected}.values())


def calibrate_and_cost(tokenizer,expected_options):
    expected_digest=read(INFO)['tag']['digest']
    paths=[p for p in sorted((ROOT/'results/lightweight_thinking_v1/raw').rglob('*.json')) if 'qwen3_4b' in p.parts]
    checks=[];measurements=[];excluded=[]
    for path in paths:
        record=read(path)
        if record.get('status')!='received' or not record.get('response',{}).get('done'):
            excluded.append(dict(path=path.relative_to(ROOT).as_posix(),status=record.get('status'),cost='NA not zero'));continue
        payload=record['payload']
        assert record['model_digest']==expected_digest and payload['model']==MODEL
        assert [m['role'] for m in payload['messages']]==['system','user'] and payload['think'] is True
        actual=len(tokenizer.encode(render_native4b(payload)))
        metrics=metadata_metrics(record)
        checks.append(dict(path=path.relative_to(ROOT).as_posix(),sha256=sha(path),expected=metrics['input_tokens'],actual=actual,match=actual==metrics['input_tokens']))
        measurements.append(dict(path=path.relative_to(ROOT).as_posix(),sha256=sha(path),
            job_id=record.get('job_id'),condition=record.get('condition'),screening='screening' in path.parts,
            combined='-combined' in path.stem,options_match=payload['options']==expected_options,
            payload_sha256=digest(payload),**metrics))
    assert checks and all(c['match'] for c in checks)
    save('tokenizer_calibration_historical4b.json',dict(checks=checks,total=len(checks),matches=sum(c['match'] for c in checks),
        tokenizer_source='Actual4B GGUF vocabulary/merges/control-token metadata',
        native_template_source='Verified2507 template blob; specialized system+user/Thinking=true',
        explicit_think_token_ids={x:tokenizer.vocab[x] for x in ('<think>','</think>')},
        generation_calls=0,service_starts=0,network=0,reference_answers_parsed=False,
        usage_only_not_response_message_or_score=True))
    lines('historical4b_usage_metadata.jsonl',measurements)
    write_time_estimate(measurements,excluded,expected_digest)


def write_time_estimate(measurements,excluded,expected_digest):
    # Deduplicate exact stored-response identities before constructing proxies.
    unique={}
    for row in measurements:
        identity=(row['payload_sha256'],row['created_at'])
        unique.setdefault(identity,row)
    rows=list(unique.values())
    direct=direct_cost_rows(measurements)
    combined=[r for r in direct if r['combined']]
    assert combined
    def stats(items):
        walls=[r['wall_seconds'] for r in items if r['wall_seconds'] is not None]
        rates=[r['output_tokens']/r['decode_seconds'] for r in items if r['decode_seconds'] and r['output_tokens']]
        prompt_rates=[r['input_tokens']/r['prompt_seconds'] for r in items if r['prompt_seconds'] and r['input_tokens']]
        peaks=[r['sampled_process_peak_bytes'] for r in items if r['sampled_process_peak_bytes'] is not None]
        return dict(n=len(items),wall_mean=statistics.mean(walls),wall_median=statistics.median(walls),
            output_tokens_mean=statistics.mean(r['output_tokens'] for r in items),
            decode_tokens_per_second_median=statistics.median(rates),decode_tokens_per_second_min=min(rates),
            prompt_tokens_per_second_median=statistics.median(prompt_rates),
            sampled_process_peak_bytes_max=max(peaks) if peaks else None,
            truncated=sum(r['done_reason']=='length' for r in items))
    direct_stats,combined_stats=stats(direct),stats(combined)
    old=read(BASELINE/'analysis/performance_summary.json')
    output17=sum(old[m]['metrics']['output_tokens']['total'] for m in ('B0','O1'))
    primary_hours=24*combined_stats['wall_mean']/3600
    total_static=sum(x['input_tokens'] for x in jl(OUT/'input_token_measurements24.jsonl'))
    rate=combined_stats['decode_tokens_per_second_median']
    prompt_rate=combined_stats['prompt_tokens_per_second_median']
    same_output_hours=(output17/rate+total_static/prompt_rate)/3600
    cap_scenario_hours=(24*8192/rate+total_static/prompt_rate)/3600
    save('time_and_cpu_feasibility.json',dict(at=stamp(),historical_model=MODEL,historical_digest=expected_digest,
        metadata_rows=len(measurements),deduplicated_response_identities=len(rows),excluded_incomplete=excluded,
        cost_dedup_scope='Select screening Direct first, then deduplicate within that source. Decoupling aliases do not remove Direct observations.',
        filter='Completed native4B Thinking, exact inherited options; screening Direct primary proxies. Not filtered by correctness/protocol/desired benefit.',
        direct_all_tasks=direct_stats,direct_combined_only=combined_stats,
        primary_proxy_hours=primary_hours,primary_stress_hours={'x1.5':primary_hours*1.5,'x2':primary_hours*2},
        same_joint_output_as_saved17b=dict(assumed_output_tokens=output17,hours=same_output_hours),
        all24_reach8192_scenario=dict(assumed_output_tokens=24*8192,hours=cap_scenario_hours),
        observed_4b_benchmark_this_round=False,actual_this_panel_runtime='NA',
        limitation='Historical CPU task/prompt/protocol/cache/load and model trajectories differ. Cap scenario is not a guaranteed wall-time upper bound; no deadline or deployability claim.',
        initial_cpu_feasibility='File/model and historical8-thread CPU execution support running24 after approval; current-panel latency/accuracy/truncation and development-model recommendation remain unknown.',
        new_inference_calls=0,network=0,service_starts=0))


def main():
    assert OUT.exists() and not (OUT/'experiment_config_disabled.json').exists(), 'New directory only; do not overwrite'
    verify_parent_bytes_only()
    install_preparation_guard()
    metadata,model_path,identity=check_model()
    cfg=read(PARENT/'experiment_config_disabled.json')
    cfg.update(model=MODEL,model_digest=identity['logical_model_digest'],approval='PENDING_USER_CONFIRMATION_4B24_ONLY',
        enabled=False,readiness=False,execution_authorized=False,offline_ready=True,
        planned_new4b_calls=24,model_calls_so_far=0,new17b_calls=0,groups=['B0','O1'],model_store=str(STORE),
        pinned_service_version='0.40.22',quantization='Q4_K_M',native_revision='Thinking-2507')
    originals=jl(PARENT/'jobs_frozen_disabled24.jsonl')
    jobs=[];diffs=[]
    for original in originals:
        new=copy.deepcopy(original)
        new.update(job_id='stage4b-'+original['sample_id']+'-'+original['method'],source_job_id=original['job_id'],enabled=False)
        new['payload']['model']=MODEL
        new['payload_sha256']=digest(new['payload'])
        check=copy.deepcopy(new['payload']);check['model']=original['payload']['model']
        assert check==original['payload'] and new['sequence']==original['sequence']
        jobs.append(new)
        diffs.append(dict(source_job_id=original['job_id'],new_job_id=new['job_id'],sample_id=new['sample_id'],method=new['method'],
            sequence=new['sequence'],changed_payload_fields=['model'],messages_exact_equal=True,format_exact_equal=True,
            options_exact_equal=True,old_payload_sha256=original['payload_sha256'],new_payload_sha256=new['payload_sha256']))
    assert len(jobs)==24 and {j['method'] for j in jobs}=={'B0','O1'}
    save('experiment_config_disabled.json',cfg)
    lines('jobs_frozen_disabled24.jsonl',jobs)
    lines('payload_model_only_diff24.jsonl',diffs)
    for name in ('public_targets12.jsonl','oracle_states12.jsonl','oracle_freeze.json','selection_freeze.json',
                 'execution_order_balance.json','evaluation_plan_frozen.json'):
        (OUT/name).write_bytes((PARENT/name).read_bytes())
    save('frozen_data_identity.json',dict(files={name:dict(parent_sha256=sha(PARENT/name),new_sha256=sha(OUT/name),bytes_equal=(PARENT/name).read_bytes()==(OUT/name).read_bytes())
        for name in ('public_targets12.jsonl','oracle_states12.jsonl','oracle_freeze.json','selection_freeze.json','execution_order_balance.json','evaluation_plan_frozen.json')},
        questions_reselected=False,data_modified=False,oracle_regenerated=False,prompt_rewritten=False,methods_added=False))
    tokenizer=Native4BTokenizer(model_path,metadata)
    tokens=[dict(job_id=j['job_id'],sample_id=j['sample_id'],method=j['method'],input_tokens=len(tokenizer.encode(render_native4b(j['payload']))),
        source17b_input_tokens=old['input_tokens']) for j,old in zip(jobs,jl(PARENT/'input_token_measurements24.jsonl'))]
    assert all(r['input_tokens']+8192+256<=16384 for r in tokens)
    lines('input_token_measurements24.jsonl',tokens)
    save('token_summary.json',{m:dict(total=sum(r['input_tokens'] for r in tokens if r['method']==m),
        min=min(r['input_tokens'] for r in tokens if r['method']==m),max=max(r['input_tokens'] for r in tokens if r['method']==m),
        total_delta_from17b=sum(r['input_tokens']-r['source17b_input_tokens'] for r in tokens if r['method']==m)) for m in ('B0','O1')})
    calibrate_and_cost(tokenizer,cfg['options'])
    baseline_index=[]
    for original in originals:
        path=BASELINE/'raw'/(original['job_id']+'.json')
        record=read(path)
        assert record['status']=='received' and record['attempt']==1 and record['payload']==original['payload']
        baseline_index.append(dict(sample_id=original['sample_id'],method=original['method'],source_job_id=original['job_id'],
            source_raw_path=path.relative_to(ROOT).as_posix(),source_raw_sha256=sha(path),source_payload_sha256=original['payload_sha256'],
            outcome_source=(BASELINE/'analysis/scored_rows24.jsonl').relative_to(ROOT).as_posix(),outcome_source_sha256=sha(BASELINE/'analysis/scored_rows24.jsonl'),
            semantic_review_source=(BASELINE/'analysis/semantic_reviews24.jsonl').relative_to(ROOT).as_posix(),semantic_review_source_sha256=sha(BASELINE/'analysis/semantic_reviews24.jsonl'),
            no_replay=True))
    lines('baseline17b_binding24.jsonl',baseline_index)
    save('baseline17b_existing_summary.json',dict(performance=read(BASELINE/'analysis/performance_summary.json'),
        paired=read(BASELINE/'analysis/paired_statistics.json'),status='Reuse existing finalized outcomes; no rerun, no rescoring, no edits',new17b_calls=0))
    hardware()
    save('offline_access_receipt.json',dict(at=stamp(),new_model_generations=0,new17b_generations=0,new4b_generations=0,
        service_starts=0,network_requests=0,tensor_values_deserialized=0,
        reference_answers_parsed=False,final_reference_files='Hash bytes only before audit guard; never parsed or copied to jobs',
        historical4b_inputs='Public payloads and usage/timing/memory metadata only; response.message and scores not inspected for calibration/cost',
        historical17b_inputs='Frozen jobs, raw envelope identity and already finalized aggregate summaries; original outcomes not recomputed',
        runtime_version='Current executable checksum and archived verified live version; fresh live probe deferred to approved startup',
        execution_authorized=False,other_queues_enabled=False))
    print(json.dumps(dict(prepared_jobs=24,model=MODEL,digest=identity['logical_model_digest'],
        max_static_input=max(r['input_tokens'] for r in tokens),historical4b_calibration=read(OUT/'tokenizer_calibration_historical4b.json')['total'],
        time=read(OUT/'time_and_cpu_feasibility.json')['primary_proxy_hours']),ensure_ascii=False))


if __name__=='__main__':main()
