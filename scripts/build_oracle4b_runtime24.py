"""Derive isolated collection-only copies. No historical workers are run/edited."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def main():
    for old,new in [('run_staged_worker24.py','run_oracle4b_worker24.py'),('supervise_staged24.py','supervise_oracle4b24.py')]:
        text=(ROOT/'scripts'/old).read_text(encoding='utf8')
        text=text.replace('staged_execution_common','oracle4b_execution_common').replace('qwen3:1.7b','qwen3:4b')
        text=text.replace('run_staged_worker24.py','run_oracle4b_worker24.py')
        if old.startswith('run_'):
            text=text.replace('from src.answer_protocol import inspect_response','from src.answer_protocol import inspect_response\nfrom scripts.oracle4b_resources import sample as sample_resources')
            text=text.replace("durations else 90","durations else 341")
            text=text.replace("thread=threading.Thread(target=heartbeat,daemon=True);thread.start();heartbeat_progress()",'''thread=threading.Thread(target=heartbeat,daemon=True);thread.start();heartbeat_progress()
    def resource_loop():
        receipt=OUT/'launch_receipt.json'
        if not receipt.exists():return
        service_pid=read(receipt)['service_pid']
        with (OUT/'resource_samples.jsonl').open('a',encoding='utf8') as stream:
            while not done.is_set():
                try:
                    observation=sample_resources(service_pid)
                    with lock:observation.update(at=stamp(),job_id=state.get('current_job'))
                    stream.write(json.dumps(observation,ensure_ascii=False)+'\\n');stream.flush()
                except Exception as exc:save('resource_sampling_notice.json',dict(at=stamp(),error=str(exc),sampling_only=True))
                if done.wait(5):break
    resource_thread=threading.Thread(target=resource_loop,daemon=True);resource_thread.start()''')
            text=text.replace("done.set();thread.join();(OUT/'worker.lock').unlink", "done.set();thread.join();resource_thread.join();(OUT/'worker.lock').unlink")
        else:
            text=text.replace('"""Own only the authorized abstract-Top1 24-call runtime; stop on completion or failure."""',
                '"""Own4B24 only; close service/authorization, never score or auto-analyze."""')
            text=text.replace("seal['analysis_input_hashes']","seal['collection_input_hashes']")
            start=text.index("    store=ROOT/'.local-models/enhancement_qwen17'")
            end=text.index("    with socket.socket() as sock:",start)
            text=text[:start]+'''    identity=read(PLAN/'model_identity_receipt.json')
    store=Path(identity['model_store']);info=read(ROOT/'results/lightweight_thinking_v1/models/qwen3_4b.json')
    assert sha(Path(identity['actual_tag_manifest_path']))==identity['actual_tag_manifest_sha256']
    assert sha(Path(identity['logical_digest_manifest_blob_path']))==config['model_digest']
    for asset in identity['assets']:
        p=Path(asset['path']);assert p.stat().st_size==asset['bytes'] and sha(p)==asset['sha256']
    exe=Path(identity['runtime_executable'])
    assert sha(exe)==identity['runtime_executable_sha256']
''' + text[end:]
            text=text.replace("metadata_requests=metadata,model_generations=0,", "metadata_requests=metadata,model_generations=0,native_revision='Thinking-2507',actual_model_info={k:v for k,v in show.get('model_info',{}).items() if k.startswith('general.') or k in ('qwen3.context_length','qwen3.block_count','qwen3.embedding_length')},")
            text=text.replace("assert show['details']['quantization_level']=='Q4_K_M'", "assert show['details']['quantization_level']=='Q4_K_M'\n        assert show['model_info']['general.finetune']=='Thinking' and str(show['model_info']['general.version'])=='2507'")
            text=text.replace("progress(service_stopped=stopped,status=", "save('analysis_hold.json',dict(analysis_authorized=False,automatic_analysis=False,await_user_completion_feedback=True,collection_complete=complete,at=stamp()))\n        progress(service_stopped=stopped,status=")
        path=ROOT/'scripts'/new
        assert not path.exists(),'Refuse overwriting runtime'
        compile(text,str(path),'exec');path.write_text(text,encoding='utf8')


if __name__=='__main__':main()
