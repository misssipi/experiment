"""Metadata-only GGUF inspection and calibrated native4B prompt specialization.

No model, network or service implementation. Tensor contents are not parsed.
The separately recorded asset checksums may stream whole blobs as bytes.
"""
import json
from pathlib import Path
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.tokenize_structure_offline import VocabularyTokenizer


def gguf_metadata(path):
    with Path(path).open('rb') as file:
        def num(fmt):
            return struct.unpack('<'+fmt,file.read(struct.calcsize(fmt)))[0]
        def string():
            return file.read(num('Q')).decode('utf8')
        types={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}
        def value(kind):
            if kind==8:return string()
            if kind==9:
                subtype,count=num('I'),num('Q')
                return [value(subtype) for _ in range(count)]
            return num(types[kind])
        assert file.read(4)==b'GGUF'
        version=num('I');assert version in (2,3)
        tensor_count,metadata_count=num('Q'),num('Q')
        metadata={}
        for _ in range(metadata_count):
            key=string();metadata[key]=value(num('I'))
        return metadata,dict(version=version,tensor_count=tensor_count,metadata_fields=metadata_count,
            metadata_bytes_parsed=file.tell(),tensor_headers_parsed=0,tensor_values_deserialized=0)


class Native4BTokenizer(VocabularyTokenizer):
    def __init__(self,path,metadata=None):
        super().__init__(Path(path))
        metadata=metadata if metadata is not None else gguf_metadata(path)[0]
        tokens=metadata['tokenizer.ggml.tokens']
        kinds=metadata['tokenizer.ggml.token_type']
        assert len(tokens)==len(kinds)==len(self.vocab)
        # GGUF control/user-defined tokens include <think>, which the older
        # '<|...|>'-only tokenizer did not need for the1.7B template prefix.
        self.specials=sorted({token for token,kind in zip(tokens,kinds) if kind in (3,4)}|set(self.specials),key=lambda s:(-len(s),s))
        assert '<think>' in self.specials and '</think>' in self.specials
        self.special_re=re.compile('('+'|'.join(re.escape(s) for s in self.specials)+')')


def render_native4b(payload):
    """Specialize the verified2507 template to system+user and Thinking=true.

    Strings in payload.messages are unchanged. The prefix is native template
    serialization, not an added reasoning instruction. Calibrated on saved
    native4B prompt_eval_count records before new generation.
    """
    assert payload['think'] is True
    messages=payload['messages']
    assert [m['role'] for m in messages]==['system','user']
    return ('<|im_start|>system\n'+messages[0]['content']+'\n\n<|im_end|>\n'
        +'<|im_start|>user\n'+messages[1]['content']+'<|im_end|>\n'
        +'<|im_start|>assistant\n<think>\n')


def install_preparation_guard():
    def hook(event,args):
        if event.startswith('socket.') or event in ('subprocess.Popen','os.system'):
            raise PermissionError('Offline4B preparation cannot start a service, generation or network')
        if event=='open' and isinstance(args[0],(str,bytes)):
            path=str(args[0]).replace('\\','/').lower()
            if any(x in path for x in ('/offline_reference/','/private_gold/','evaluation_gold','.env')):
                raise PermissionError('Target final references and secrets are not preparation inputs')
    sys.addaudithook(hook)
