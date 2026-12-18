"""Single-request PyTorch inference for the pinned Qwen2.5-7B-Instruct Q4_0 release.

Use the two ModelScope Qwen/Qwen2.5-7B-Instruct-GGUF shards and the base
Qwen/Qwen2.5-7B-Instruct tokenizer. No network, answer keys or response cache.
"""
from pathlib import Path
import hashlib, json, os, struct, sys, time
import numpy as np
import torch
import torch.nn.functional as F
import triton
import triton.language as tl
import gguf
from tokenizers import Tokenizer
from jinja2 import Template

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "qwen2.5-7b-instruct-q4_0-00001-of-00002.gguf": "09cda9ec3aff8b5d3a760ddd16d26351e2dbf01f5c4ad4d05e18ac666708a6a2",
    "qwen2.5-7b-instruct-q4_0-00002-of-00002.gguf": "db92b5c30da42fbfa33af1c501f4be6fcba1c85348d879d794b475154c0fe564",
    "tokenizer.json": "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
    "tokenizer_config.json": "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583",
}
LIMIT = 640
NEW = 192

def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while part := f.read(4 << 20):
            h.update(part)
    return h.hexdigest()

def tensors(path):
    # Skip tokenizer metadata without materializing the entire vocabulary.
    with open(path, 'rb') as f:
        def number(fmt='Q'):
            return struct.unpack('<'+fmt, f.read(struct.calcsize('<'+fmt)))[0]
        def string():
            return f.read(number()).decode()
        def skip(t):
            if t == 9:
                subtype, count = number('I'), number()
                for _ in range(count):
                    skip(subtype)
            elif t == 8:
                f.seek(number(), 1)
            else:
                f.seek([1,1,2,2,4,4,4,1,0,0,8,8,8][t], 1)
        assert f.read(4) == b'GGUF' and number('I') == 3
        n = number()
        for _ in range(number()):
            string()
            skip(number('I'))
        items = []
        for _ in range(n):
            name = string()
            shape = tuple(reversed([number() for _ in range(number('I'))]))
            items.append((name, shape, number('I'), number()))
        base = (f.tell()+31)//32*32
        for name, shape, kind, off in items:
            if kind == 0:
                data = np.memmap(path, 'float32', 'c', base+off, shape)
            else:
                assert kind in (2,14)
                width = shape[1]//32*18 if kind == 2 else shape[1]//256*210
                data = np.memmap(path, 'uint8', 'c', base+off, (shape[0],width))
            yield name, kind, data

@triton.jit
def _unpack(W, Scale, Result, N: tl.constexpr):
    j = tl.program_id(0)*512 + tl.arange(0,512)
    b = j//32
    raw = tl.load(W+b*18+2+j%16)
    quant = tl.where(j%32 < 16, raw & 15, raw >> 4).to(tl.int32)-8
    tl.store(Result+j, quant.to(tl.float32)*tl.load(Scale+b*9))

@triton.jit
def _mv(W, Scale, X, Y, N: tl.constexpr, B: tl.constexpr):
    i = tl.program_id(0)
    j = tl.arange(0,B)
    accum = tl.full((B,),0.,tl.float32)
    for k in range(0, N//2, B):
        h = k+j
        b = i*(N//32)+h//16
        active = h < N//2
        a = tl.load(W+b*18+2+h%16, active, 0)
        s = tl.load(Scale+b*9, active, 0.).to(tl.float32)
        start = (h//16)*32+h%16
        x0 = tl.load(X+start, active, 0.).to(tl.float32)
        x1 = tl.load(X+start+16, active, 0.).to(tl.float32)
        accum += s*((((a & 15).to(tl.int32))-8)*x0+((a >> 4).to(tl.int32)-8)*x1)
    tl.store(Y+i,tl.sum(accum,0))

def unpack(w):
    n = w.size(1)//18*32
    res = torch.empty((w.size(0),n), device=w.device, dtype=torch.float16)
    assert res.numel()%512 == 0
    _unpack[(res.numel()//512,)](w,w.view(torch.float16),res,n)
    return res

def linear(x, w):
    if x.size(0) > 1:
        return F.linear(x.half(),unpack(w)).float()
    y = torch.empty((1,w.size(0)),device=w.device,dtype=torch.float32)
    _mv[(w.size(0),)](w,w.view(torch.float16),x.contiguous(),y,x.size(1),512)
    return y

def verify_kernel():
    for n in [3584,18944]:
        ref = np.random.default_rng(18).normal(size=(16,n)).astype('f')/50
        typ = gguf.GGMLQuantizationType.Q4_0
        raw = gguf.quants.quantize(ref,typ)
        w = torch.from_numpy(raw).cuda()
        r = torch.from_numpy(gguf.quants.dequantize(raw,typ)).cuda()
        torch.testing.assert_close(unpack(w),r.half(),atol=0,rtol=0)
        x = torch.randn(1,n,device='cuda')
        torch.testing.assert_close(linear(x,w),F.linear(x,r),atol=.0001,rtol=.0001)
    print('Q4_0 reductions and unpacking verified',flush=True)

class Coordinator:
    @torch.inference_mode()
    def __init__(self):
        assert 'miniconda3/envs/pytorch' in sys.executable and 'microsoft' in os.uname().release.lower()
        root = Path(os.environ['QWEN_DIR'])
        verify_kernel()
        for f, h in FILES.items():
            assert digest(root/f)==h,f
        self.tok = Tokenizer.from_file(str(root/'tokenizer.json'))
        self.chat = Template(json.loads((root/'tokenizer_config.json').read_text())['chat_template'])
        prompt = ROOT/'data/system_prompt.txt'
        self.system = prompt.read_text()
        self.meta = dict(model='Qwen/Qwen2.5-7B-Instruct-GGUF',files=FILES,quantization='Q4_0',
                         decoding='greedy',temperature=None,top_p=None,max_new_tokens=NEW,
                         prompt_sha256=digest(prompt),inference_sha256=digest(__file__),
                         triton=triton.__version__,gpu=torch.cuda.get_device_name())
        self.w = {}
        for f in list(FILES)[:2]:
            for name,kind,arr in tensors(root/f):
                if name == 'token_embd.weight':
                    self.emb = torch.from_numpy(arr)
                elif name == 'output.weight':
                    assert kind==14
                    self.head = torch.empty((152064,3584),device='cuda',dtype=torch.float16)
                    for i in range(0,len(arr),1024):
                        mat = gguf.quants.dequantize(arr[i:i+1024],gguf.GGMLQuantizationType.Q6_K)
                        self.head[i:i+len(mat)].copy_(torch.from_numpy(mat))
                else:
                    self.w[name] = torch.from_numpy(arr).cuda()
        assert len(self.w)==337
        pos = torch.arange(LIMIT,device='cuda')
        self.pos = pos
        phase = torch.outer(pos.float(),1e6**(-torch.arange(64,device='cuda')/64.))
        self.cs,self.sn = phase.cos()[:,None],phase.sin()[:,None]
        self.cache = torch.zeros((28,2,LIMIT,4,128),device='cuda',dtype=torch.float16)
        print('Loaded verified shards',torch.cuda.mem_get_info(),flush=True)

    def step(self,ids,start):
        x = unpack(self.emb[ids].cuda()).float()
        length = x.size(0)
        stop = start+length
        def rotate(a):
            p,q = a.view(length,-1,128).chunk(2,dim=-1)
            c,s = self.cs[start:stop],self.sn[start:stop]
            return torch.cat([p*c-q*s,p*s+q*c],-1).half()
        def norm(v,key):
            return F.rms_norm(v,(3584,),self.w[key+'.weight'],eps=1.e-6)
        for i in range(28):
            prefix = f'blk.{i}.'
            def proj(a,k,bias=False):
                y = linear(a,self.w[prefix+k+'.weight'])
                return y+self.w[prefix+k+'.bias'] if bias else y
            a = norm(x,prefix+'attn_norm')
            q = rotate(proj(a,'attn_q',True)).transpose(0,1)[None]
            k,v = self.cache[i]
            k[start:stop] = rotate(proj(a,'attn_k',True))
            v[start:stop] = proj(a,'attn_v',True).view(length,4,128)
            z = F.scaled_dot_product_attention(q,k[:stop].transpose(0,1)[None],
                     v[:stop].transpose(0,1)[None],is_causal=(length>1),enable_gqa=True)
            x = x+proj(z[0].transpose(0,1).reshape(length,-1),'attn_output')
            a = norm(x,prefix+'ffn_norm')
            x = x+proj(F.silu(proj(a,'ffn_gate'))*proj(a,'ffn_up'),'ffn_down')
        logits = F.linear(norm(x[-1:],'output_norm').half(),self.head)
        assert torch.isfinite(logits).all()
        return logits.argmax().item()

    @torch.inference_mode()
    def generate(self,command):
        msg = [dict(role='system',content=self.system),dict(role='user',content=command)]
        prompt = self.chat.render(messages=msg,add_generation_prompt=True)
        tokens = self.tok.encode(prompt,add_special_tokens=False).ids
        assert len(tokens)+NEW <= LIMIT
        out = []
        offset = 0
        for _ in range(NEW):
            t = self.step(tokens,offset)
            offset += len(tokens)
            if t in (151645,151643):
                break
            out.append(t)
            tokens = [t]
        raw = self.tok.decode(out,skip_special_tokens=False)
        try:
            seq = json.loads(raw.replace('```json','').replace('```','').strip())
        except ValueError:
            seq = None
        return seq,raw,out,t

if __name__=='__main__':
    if '--kernel' in sys.argv:
        verify_kernel()
    else:
        bot=Coordinator()
        t=time.monotonic()
        print(bot.generate('现在请去初始点。'))
        print('seconds',time.monotonic()-t)
