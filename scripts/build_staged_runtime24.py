"""Derive own runtime copies; never edit or execute historical workers."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


def main():
    for old, new in [('run_atomic_worker72.py', 'run_staged_worker24.py'), ('supervise_atomic72.py', 'supervise_staged24.py')]:
        text = (ROOT/'scripts'/old).read_text(encoding='utf8')
        text = text.replace('atomic_execution_common', 'staged_execution_common').replace('run_atomic_worker72.py', 'run_staged_worker24.py').replace('72', '24')
        text = text.replace("{'B0','B1','M'}", "{'B0','O1'}").replace("('B0','B1','M')", "('B0','O1')")
        if old.startswith('run_'):
            start = text.index('def guard():')
            end = text.index('\ndef call(', start)
            text = text[:start] + '''def guard():
    def hook(event,args):
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            path=Path(args[0]).resolve(); name=path.as_posix().lower()
            if any(x in name for x in ('private_gold','offline_reference','oracle_verification','answer_boundary','reference_access','scored_rows','semantic_reviews','build_formal_candidate','phase1_v04_templates','phase1_oracle','.env')):
                raise PermissionError('Reference, Oracle proof, generator, history or secret access denied')
            if path.is_relative_to(ROOT/'results') or path.is_relative_to(ROOT/'data'):
                if not path.is_relative_to(OUT):
                    raise PermissionError('Worker cannot read historical/candidate data outside execution24')
        if event=='socket.connect' and args[1]!=('127.0.0.1',PORT):
            raise PermissionError('Only pinned localhost transport is authorized')
    sys.addaudithook(hook)
''' + text[end:]
            text = text.replace("assert len(jobs)==24 and len(public)==24", "assert len(jobs)==24 and len(public)==12")
            a = text.index("            assert len(j['example_ids'])")
            b = text.index("            assert tokens[", a)
            text = text[:a] + '''            assert len(p['messages'])==2
            user=p['messages'][-1]['content']; original=user.split('\\n\\n',1)[0]
            assert set(json.loads(original))=={'natural_language_rules','participants','game_state','question','answer_format','public_constraints'}
            if j['method']=='B0':assert user==original
            else:
                suffix=json.loads(user.rsplit('\\n',1)[1])
                assert set(suffix)=={'base_'+who for who in public[j['sample_id']]['participants']}
''' + text[b:]
            # Refuse existing attempts BEFORE any generation request, including
            # when a valid completed run is accidentally invoked a second time.
        else:
            text = text.replace('jobs_frozen_disabled24.jsonl', 'jobs_frozen_disabled24.jsonl')
            text = text.replace("cache_policy='Same keep_alive30m, serial requests, one loaded model; no per-method flush, response cache or old-response reuse'", "cache_policy='Frozen payloads omit keep_alive; same server default, serial requests, one loaded model. Record actual cache/load; no per-method flush or old-response reuse'")
        path = ROOT/'scripts'/new
        assert not path.exists()
        compile(text, str(path), 'exec')
        path.write_text(text, encoding='utf8')


if __name__ == '__main__':
    main()
