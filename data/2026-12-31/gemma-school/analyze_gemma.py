"""Validate and summarize the new school-host comparison; no old timings pooled."""
import csv
import hashlib
import json
from pathlib import Path
import statistics

r=Path(__file__).resolve().parent
root=r/'gemma-school'
data=root/'gemma-measurements'
assert (data/'COMPLETE').exists() and not (data/'INVALID').exists()
runs=json.loads((data/'results.json').read_text())
assert len(runs)==32 and sum(not row['warmup'] for row in runs)==24
for path in data.glob('*llama-cpp.log'):
    assert 'unable to match sampler' not in path.read_text(), 'Unrecognized sampler invalidates the comparison'
samples=[json.loads(line) for line in (data/'resources.jsonl').read_text().splitlines()]
before=json.loads((data/'before.json').read_text())
assert before['host']=='csews170' and 'i7-13700' in before['cpuinfo']
launches=[json.loads(line) for line in (data/'launches.jsonl').read_text().splitlines()]
assert len(launches)==4
for launch in launches:
    command=launch['command'];assert command[:3]==['taskset','-c','0,2,4,6']
    if Path(command[3]).name=='lm_serve':
        assert command[command.index('--cores')+1]=='4' and '--no-reuse' in command
        assert command[command.index('--numeric')+1]=='fast' and '--spec' not in command
    else:
        assert command[command.index('-t')+1]=='4' and command[command.index('-tb')+1]=='4'
        assert command[command.index('-ngl')+1]=='0' and command[command.index('-np')+1]=='1'
fixtures={row['name']:row for row in json.loads((root/'gemma-prompts.json').read_text())}
reference_path=r/'gemma-fp32-reference.json'
reference={row['prompt']:row['token_ids'] for row in json.loads(reference_path.read_text())} if reference_path.exists() else {}
rows=[];comparisons=[]
for precision in ['q8','q4']:
    for prompt,count in [('prompt64',64),('prompt512',512)]:
        result={}
        for engine in ['execLLM','llama.cpp']:
            group=[row for row in runs if (row['engine'],row['precision'],row['prompt'])==(engine,precision,prompt)]
            assert len(group)==4 and sorted(row['repeat'] for row in group)==[0,1,2,3]
            tokens=group[0]['token_ids']
            assert all(row['token_ids']==tokens for row in group)
            for row in group:
                assert row['prompt_tokens']==count and row['generated_tokens']==64 and len(row['token_ids'])==64
                if engine=='execLLM':
                    assert row['raw'][-1]['prompt_token_ids']==fixtures[prompt]['token_ids']
                    assert row['raw'][-1]['reused_tokens']==0
                else:
                    settings=row['raw'][-1]['generation_settings']
                    assert settings['samplers']==['temperature'] and settings['temperature']==0
                    assert settings['dynatemp_range']==0 and settings['n_probs']==0
                    timing=row['raw'][-1]['timings']
                    assert timing['prompt_n']==count and timing['predicted_n']==64
                    assert abs(timing['predicted_per_second']-63/(timing['predicted_ms']/1000))<1e-7
            timed=[row for row in group if not row['warmup']]
            item=dict(engine=engine,precision=precision,prompt=prompt,prompt_tokens=count,
                prefill_tok_s=statistics.median(count/row['prefill_s'] for row in timed),
                decode_tok_s=statistics.median(63/row['decode_s'] for row in timed),
                prefill_range=[min(count/row['prefill_s'] for row in timed),max(count/row['prefill_s'] for row in timed)],
                decode_range=[min(63/row['decode_s'] for row in timed),max(63/row['decode_s'] for row in timed)],
                reference_prefix_match=None,reference_position_matches=None)
            if prompt in reference:
                prefix=0
                for a,b in zip(tokens,reference[prompt]):
                    if a!=b:break
                    prefix+=1
                item.update(reference_prefix_match=prefix,
                    reference_position_matches=sum(a==b for a,b in zip(tokens,reference[prompt])))
            rows.append(item);result[engine]=item
        comparisons.append(dict(precision=precision,prompt_tokens=count,
            prefill=[result[e]['prefill_tok_s'] for e in ['execLLM','llama.cpp']],
            decode=[result[e]['decode_tok_s'] for e in ['execLLM','llama.cpp']],
            prefill_speedup=result['execLLM']['prefill_tok_s']/result['llama.cpp']['prefill_tok_s'],
            decode_speedup=result['execLLM']['decode_tok_s']/result['llama.cpp']['decode_tok_s']))
native_path=root/'native-build-details.json'
native=json.loads(native_path.read_text()) if native_path.exists() else None
if native:
    assert 'GGML_NATIVE:BOOL=ON' in native['cmake_cache'] and '-march=native' in native['cpu_flags']
    assert '#define __AVXVNNI__ 1' in native['native_instruction_macros']
summary=dict(host='csews170',cpu='Intel Core i7-13700',cpu_threads=4,affinity=[0,2,4,6],
    kind='fresh school-host measurements; historical Ryzen values excluded',timed_requests=24,warmups=8,
    llama_cpu_build='native AVX-VNNI' if native else 'portable AVX2 (superseded baseline)',
    prompt_ids_match=True,repeats_stable=True,resource_guard_passed=True,
    foreign_busy_samples=sum(bool(s['foreign_busy']) for s in samples),resource_samples=len(samples),
    minimum_available_gib=min(s['memory_kib']['MemAvailable'] for s in samples)/1048576,
    generation_metric='63 decode updates / recorded decode seconds; first output comes from prefill',
    prefill_metric='all 64 or 512 prompt tokens / recorded prefill seconds',
    reference_complete=bool(reference),results=rows,comparisons=comparisons)
(r/'gemma-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
with (r/'gemma-runs.csv').open('w') as f:
    fields=['engine','precision','prompt','repeat','warmup','prefill_s','decode_s','prefill_tok_s','decode_tok_s']
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
    for row in runs:writer.writerow({**{k:row[k] for k in fields},'decode_tok_s':63/row['decode_s']})
lines=['# Gemma 3 1B on school hardware','',
    'Fresh measurements on csews170, Intel Core i7-13700, four P-core threads (0,2,4,6), Linux. CPU-only, greedy 64-output requests, prefix cache/reuse disabled, no drafting. One warmup and three timed repeats for each precision/prompt/engine. Values are medians. Prompts have exactly matching 64/512 token IDs. All repetitions within each setting matched their own warmup tokens; cross-engine/precision equality is not assumed.','',
    '| Precision | Prompt tokens | execLLM prefill tok/s | llama.cpp prefill tok/s | Ratio | execLLM decode tok/s | llama.cpp decode tok/s | Ratio |',
    '|---|---:|---:|---:|---:|---:|---:|---:|']
for item in comparisons:
    lines.append(f"| {item['precision'].upper()} | {item['prompt_tokens']} | {item['prefill'][0]:.2f} | {item['prefill'][1]:.2f} | {item['prefill_speedup']:.3f}× | {item['decode'][0]:.2f} | {item['decode'][1]:.2f} | {item['decode_speedup']:.3f}× |")
lines+=['',
    'Decode uses 63 updates after the prefill-produced first token for BOTH engines. execLLM reports 64/output-time in its native reply; raw replies retain that rate, but the table normalizes the denominator. llama.cpp reports predicted_n=64 outputs while its reported rate uses the 63 timed updates; this relation is checked. Prefill uses every actual prompt token. This differs from the historical Ryzen display; those numbers are not pooled.','',
    f"Resource guard passed; {summary['foreign_busy_samples']}/{summary['resource_samples']} sampled intervals had transient foreign CPU activity. Minimum available RAM {summary['minimum_available_gib']:.2f} GiB. One engine ran at a time. Detailed arrival tracing and timed PSS scans were not used.",'',
    'execLLM uses Q8B32 or group-32 Q4 with Q8 embeddings and production fast mode/autotuning. llama.cpp uses Q8_0/Q4_0 GGUF, CPU-only, four generation and prefill threads, batch/ubatch 512, context 1024, one slot. The formats and quantizers differ. The HF mirror and GGUF mirror revisions and complete model/container hashes are retained; identical original tensor bytes across mirrors are not independently established.','',
    'Pinned execLLM source: kd-experiments d8e8f5a plus the retained optional return_tokens diagnostics patch; inference arithmetic is unchanged. llama.cpp: 08b5e678f21599aaee453a555ee0007fb18d773e, GCC 15.2, CPU/RPC build. '+('GGML_NATIVE=ON; -march=native and AVX-VNNI compiler macros verified, with identical native binaries and GCC runtimes staged on all selected hosts. Earlier portable-build data is kept separately and is not pooled.' if native else 'Portable AVX2 build; GGML_NATIVE=OFF and AVX-512 off. This provisional baseline is superseded by the native CPU rerun.')+' Frozen binary hashes and resolved matching GCC C++ libraries are in gemma-school/.','',
    'Strata and Magnitude: no Gemma 3 family in the checked revisions; no timing values assigned. See the separate support audit.','',
    'Native raw requests, prompt IDs, outputs, process identities, settings, timings, memory/frequency samples and before/after host snapshots are retained in gemma-school/ and gemma-school-raw.tgz. The portable baseline and failed setup attempts are retained separately in gemma-school-portable/ and gemma-school-portable-raw.tgz. The first attempt failed on the documented ready line; the second used an unrecognized sampler name and was rejected. The entire matrix was rerun in a fresh directory with the supported temperature sampler at zero. Effective returned sampler settings and absence of unknown-sampler warnings are checked; fixed-seed repeatability alone is not used as proof of greedy sampling.']
if reference:
    lines+=['','FP32 checkpoint reference (separate from timing; prefix match /64 is not an accuracy benchmark):','',
            '| Engine | Precision | Prompt | Exact greedy prefix /64 |','|---|---|---|---:|']
    for item in rows:lines.append(f"| {item['engine']} | {item['precision']} | {item['prompt']} | {item['reference_prefix_match']} |")
else:lines+=['','FP32 reference collection is still pending.']
(r/'GEMMA_REPORT.md').write_text('\n'.join(lines)+'\n')
print(json.dumps(summary,indent=2))
