"""Make fixed chat inputs of exactly 64 and 512 model-token positions."""
import itertools
import json
from pathlib import Path
from transformers import AutoTokenizer

root=Path(__file__).resolve().parent
tokenizer=AutoTokenizer.from_pretrained(root/'gemma-inputs/hf',local_files_only=True,
                                       trust_remote_code=False)
base='Write an extended fantasy story of at least 2000 words about a voyage. Start with Chapter One and keep writing. Here are details to incorporate:'
words=[' island',' harbor',' maps',' sailor',' moon',' wind',' ship',' forest',' gold',' storm',' night',' sea']
fixtures=[]
for target in [64,512]:
    content=base
    def ids(text):return tokenizer.apply_chat_template([{'role':'user','content':text}],
                                                      tokenize=True,add_generation_prompt=True)
    for word in itertools.cycle(words):
        current=ids(content)
        if len(current)==target:break
        assert len(current)<target
        candidate=content+word
        if len(ids(candidate))>target:candidate=content+' a'
        assert len(ids(candidate))<=target
        content=candidate
    messages=[{'role':'user','content':content}]
    token_ids=ids(content)
    assert len(token_ids)==target
    fixtures.append(dict(name=f'prompt{target}',prompt_tokens=target,messages=messages,
        rendered=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True),
        token_ids=token_ids))
(root/'gemma-prompts.json').write_text(json.dumps(fixtures,indent=2)+'\n')
print([(f['name'],f['prompt_tokens']) for f in fixtures])
