"""FP32 checkpoint reference, separate from timed comparisons."""
import json
from pathlib import Path
import time
import torch
from transformers import AutoModelForCausalLM

root=Path(__file__).resolve().parent
torch.set_num_threads(4)
torch.set_num_interop_threads(1)
model=AutoModelForCausalLM.from_pretrained(root/'gemma-inputs/hf',local_files_only=True,
    trust_remote_code=False,torch_dtype=torch.float32,attn_implementation='eager').eval()
rows=[]
for fixture in json.loads((root/'gemma-prompts.json').read_text()):
    ids=torch.tensor([fixture['token_ids']],dtype=torch.long)
    with torch.inference_mode():
        output=model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),
            max_new_tokens=64,do_sample=False,use_cache=True,pad_token_id=0)
    tokens=output[0,ids.shape[1]:].tolist()
    rows.append(dict(prompt=fixture['name'],token_ids=tokens,
        scope='FP32 checkpoint greedy reference; not a performance sample or general quality benchmark'))
(root/'gemma-fp32-reference.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
