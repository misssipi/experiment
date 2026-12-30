"""Read GGUF vocabulary metadata only, never tensors or a model service.

Experimental standard-library Qwen2 BPE implementation. Counts may be used only
after *all* 108 cached V2.1 example counts and 108 pinned payload calibrations
match. Failure leaves exact-token readiness false. No inference implementation.
"""
import struct,unicodedata,re,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.prepare_structure_retrieval import OUT,PILOT,BANK,jl,read,dump,lines,sha
from src.fewshot_retrieval import present

class VocabularyTokenizer:
    def __init__(self,path):
        with path.open('rb') as f:
            def num(fmt):return struct.unpack('<'+fmt,f.read(struct.calcsize(fmt)))[0]
            def string():return f.read(num('Q')).decode('utf8')
            types={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}
            def value(t):
                if t==8:return string()
                if t==9:
                    subtype=num('I');count=num('Q');return [value(subtype) for _ in range(count)]
                return num(types[t])
            assert f.read(4)==b'GGUF';version=num('I');assert version in (2,3)
            tensors=num('Q');count=num('Q');meta={}
            for _ in range(count):
                key=string();meta[key]=value(num('I'))
            self.metadata_bytes=f.tell()
        assert meta['tokenizer.ggml.model']=='gpt2'
        self.pre=meta.get('tokenizer.ggml.pre')
        self.vocab={s:i for i,s in enumerate(meta['tokenizer.ggml.tokens'])}
        self.ranks={tuple(m.split(' ')):i for i,m in enumerate(meta['tokenizer.ggml.merges'])}
        bs=list(range(33,127))+list(range(161,173))+list(range(174,256));cs=bs[:];n=0
        for b in range(256):
            if b not in bs:bs.append(b);cs.append(256+n);n+=1
        self.byte_map=dict(zip(bs,map(chr,cs)))
        self.cache={};self.specials=sorted((t for t in self.vocab if t.startswith('<|') and t.endswith('|>')),key=len,reverse=True)
        self.special_re=re.compile('('+'|'.join(re.escape(s) for s in self.specials)+')')

    @staticmethod
    def pieces(text):
        # Qwen2 pre-tokenizer using Unicode categories, no external regex module.
        letter=lambda c:unicodedata.category(c).startswith('L')
        number=lambda c:unicodedata.category(c).startswith('N')
        i=0
        while i<len(text):
            start=i;rest=text[i:];m=re.match(r"(?i:'s|'t|'re|'ve|'m|'ll|'d)",rest)
            if m:i+=len(m.group());yield text[start:i];continue
            j=i
            if text[j] not in '\r\n' and not letter(text[j]) and not number(text[j]):j+=1
            if j<len(text) and letter(text[j]):
                j+=1
                while j<len(text) and letter(text[j]):j+=1
                i=j;yield text[start:i];continue
            if number(text[i]):i+=1;yield text[start:i];continue
            j=i+(text[i]==' ')
            if j<len(text) and not text[j].isspace() and not letter(text[j]) and not number(text[j]):
                j+=1
                while j<len(text) and not text[j].isspace() and not letter(text[j]) and not number(text[j]):j+=1
                while j<len(text) and text[j] in '\r\n':j+=1
                i=j;yield text[start:i];continue
            j=i
            while j<len(text) and text[j].isspace():j+=1
            if j>i:
                last=max((k for k in range(i,j) if text[k] in '\r\n'),default=-1)
                if last>=0:i=last+1
                elif j<len(text) and j-i>1:i=j-1
                else:i=j
                yield text[start:i];continue
            raise ValueError('Unsupported pretokenizer character')

    def encode(self,text):
        result=[]
        for chunk in self.special_re.split(text):
            if chunk in self.specials:result.append(self.vocab[chunk]);continue
            for piece in self.pieces(chunk):
                if piece not in self.cache:
                    symbols=[self.byte_map[x] for x in piece.encode('utf8')]
                    while len(symbols)>1:
                        pairs=[(self.ranks.get((a,b),10**12),i) for i,(a,b) in enumerate(zip(symbols,symbols[1:]))]
                        rank,i=min(pairs)
                        if rank==10**12:break
                        symbols[i:i+2]=[symbols[i]+symbols[i+1]]
                    self.cache[piece]=[self.vocab[x] for x in symbols]
                result+=self.cache[piece]
        return result

def rendered(payload):
    # Same verified system/user specialization as build_fewshot_v2.render_template.
    ms=[];assert payload['think'] is True
    # Ollama coalesces consecutive messages with the same role using two newlines.
    # This is verified below against all saved actual prompt counts.
    for m in payload['messages']:
        if ms and ms[-1]['role']==m['role']:
            ms[-1]['content']+='\n\n'+m['content']
        else:ms.append(dict(m))
    out='<|im_start|>system\n\n'+ms[0]['content']+'<|im_end|>\n'
    for i,m in enumerate(ms[1:]):
        out+='<|im_start|>user\n'+m['content']+(' /think' if i==len(ms)-2 else '')+'<|im_end|>\n'
    return out+'<|im_start|>assistant\n'
def main():
    path=Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6'
    tok=VocabularyTokenizer(path);cached=read(ROOT/'results/fewshot_feasibility_v21/tokenizer_measurements_v21.json')
    bank={e['example_id']:e for e in jl(BANK)};checks=[]
    for e in cached['examples']:
        got=len(tok.encode(present(bank[e['example_id']],True)));checks.append(dict(id=e['example_id'],expected=e['V21_present_tokens'],actual=got,match=got==e['V21_present_tokens']))
    # Calibration against saved tokenizer serializations, not Ollama usage which
    # may include different BOS/wrapper accounting.
    for job in jl(PILOT/'jobs_frozen.jsonl'):
        raw=read(PILOT/'raw'/(job['job_id']+'.json'));got=len(tok.encode(rendered(job['payload'])))
        checks.append(dict(id=job['job_id'],actual=got,expected=raw['response']['prompt_eval_count'],match=got==raw['response']['prompt_eval_count']))
    ok=all(c['match'] for c in checks)
    dump('offline_vocabulary_tokenizer_calibration.json',dict(pre=tok.pre,metadata_bytes_read=tok.metadata_bytes,tensors_read=0,services_started=0,generation_calls=0,checks=checks,all_match=ok))
    if not ok:
        print('Calibration failed; exact-token status remains NA',sum(c['match'] for c in checks),'/',len(checks));return
    measurements=[]
    for j in jl(OUT/'jobs_frozen_disabled.jsonl'):
        n=len(tok.encode(rendered(j['payload'])));measurements.append(dict(job_id=j['job_id'],sample_id=j['sample_id'],method=j['method'],input_tokens=n,within_context=n+8192+256<=16384))
    lines('exact_input_token_measurements.jsonl',measurements)
    dump('offline_tokenizer_receipt.json',dict(all_216_calibration_match=ok,max_input=max(x['input_tokens'] for x in measurements),all_fit=all(x['within_context'] for x in measurements),generation_calls=0,services_started=0,weights_loaded=False))
    print('Exact offline token counts ready',max(x['input_tokens'] for x in measurements))

if __name__=='__main__':main()
