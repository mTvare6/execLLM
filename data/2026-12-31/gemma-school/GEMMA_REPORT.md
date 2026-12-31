# Gemma 3 1B on school hardware

Fresh measurements on csews170, Intel Core i7-13700, four P-core threads (0,2,4,6), Linux. CPU-only, greedy 64-output requests, prefix cache/reuse disabled, no drafting. One warmup and three timed repeats for each precision/prompt/engine. Values are medians. Prompts have exactly matching 64/512 token IDs. All repetitions within each setting matched their own warmup tokens; cross-engine/precision equality is not assumed.

| Precision | Prompt tokens | execLLM prefill tok/s | llama.cpp prefill tok/s | Ratio | execLLM decode tok/s | llama.cpp decode tok/s | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Q8 | 64 | 368.14 | 297.58 | 1.237× | 30.55 | 29.07 | 1.051× |
| Q8 | 512 | 363.84 | 324.33 | 1.122× | 29.22 | 28.30 | 1.033× |
| Q4 | 64 | 480.11 | 346.23 | 1.387× | 45.03 | 41.68 | 1.080× |
| Q4 | 512 | 490.20 | 361.83 | 1.355× | 42.28 | 38.74 | 1.091× |

Decode uses 63 updates after the prefill-produced first token for BOTH engines. execLLM reports 64/output-time in its native reply; raw replies retain that rate, but the table normalizes the denominator. llama.cpp reports predicted_n=64 outputs while its reported rate uses the 63 timed updates; this relation is checked. Prefill uses every actual prompt token. This differs from the historical Ryzen display; those numbers are not pooled.

Resource guard passed; 0/171 sampled intervals had transient foreign CPU activity. Minimum available RAM 26.86 GiB. One engine ran at a time. Detailed arrival tracing and timed PSS scans were not used.

execLLM uses Q8B32 or group-32 Q4 with Q8 embeddings and production fast mode/autotuning. llama.cpp uses Q8_0/Q4_0 GGUF, CPU-only, four generation and prefill threads, batch/ubatch 512, context 1024, one slot. The formats and quantizers differ. The HF mirror and GGUF mirror revisions and complete model/container hashes are retained; identical original tensor bytes across mirrors are not independently established.

Pinned execLLM source: kd-experiments d8e8f5a plus the retained optional return_tokens diagnostics patch; inference arithmetic is unchanged. llama.cpp: 08b5e678f21599aaee453a555ee0007fb18d773e, GCC 15.2, CPU/RPC build. GGML_NATIVE=ON; -march=native and AVX-VNNI compiler macros verified, with identical native binaries and GCC runtimes staged on all selected hosts. Earlier portable-build data is kept separately and is not pooled. Frozen binary hashes and resolved matching GCC C++ libraries are in gemma-school/.

Strata and Magnitude: no Gemma 3 family in the checked revisions; no timing values assigned. See the separate support audit.

Native raw requests, prompt IDs, outputs, process identities, settings, timings, memory/frequency samples and before/after host snapshots are retained in gemma-school/ and gemma-school-raw.tgz. The portable baseline and failed setup attempts are retained separately in gemma-school-portable/ and gemma-school-portable-raw.tgz. The first attempt failed on the documented ready line; the second used an unrecognized sampler name and was rejected. The entire matrix was rerun in a fresh directory with the supported temperature sampler at zero. Effective returned sampler settings and absence of unknown-sampler warnings are checked; fixed-seed repeatability alone is not used as proof of greedy sampling.

FP32 checkpoint reference (separate from timing; prefix match /64 is not an accuracy benchmark):

| Engine | Precision | Prompt | Exact greedy prefix /64 |
|---|---|---|---:|
| execLLM | q8 | prompt64 | 10 |
| llama.cpp | q8 | prompt64 | 16 |
| execLLM | q8 | prompt512 | 0 |
| llama.cpp | q8 | prompt512 | 64 |
| execLLM | q4 | prompt64 | 5 |
| llama.cpp | q4 | prompt64 | 2 |
| execLLM | q4 | prompt512 | 0 |
| llama.cpp | q4 | prompt512 | 0 |
