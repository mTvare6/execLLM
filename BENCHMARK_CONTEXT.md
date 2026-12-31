# School comparison handoff

User instruction, 1 Jan 2027: revert the site's comparison changes; retain
context for another agent to implement later. The public page, scripts, styles
and evidence listing have been restored to commit `6466a4e`. Do not reapply the
comparison UI or publish new benchmark charts without the user's direction.

## Requested scope

Compare the site's distributed workloads with llama.cpp, Strata and Magnitude;
include Strata/Magnitude coverage for both Gemma 3 1B metrics. The original Ryzen
machine is unavailable: the user explicitly requested fresh school-hardware
measurements and a survey of all csews160–200 for free machines. Keep historical
Ryzen results distinct from school results.

## Evidence and current work

Private repository: `/home/epestr/scc/inferneon-firmware`, branch
`kd-experiments`, campaign `results/kd-cross-engine-20261231/`.
Read its `README.md`, `WORK_LOG.md`, `GEMMA_REPORT.md` and `latest-status.json`.
The authoritative work log is at the repository root.

Source audit snapshots, complete licenses, per-file hashes, page checks and
draft import scripts are preserved in the campaign's `site-handoff/`. These
drafts are context, not a command to apply site changes. The prior website
implementation is also available in Git history through `29ca942`.

Gemma native runs are complete and validated: 24 timed requests and eight
warmups on csews170, Intel Core i7-13700, four P-core threads, CPU only. Both
engines use the same exact 64/512 prompt IDs and 64 output tokens; generation
rates count **63 timed decode updates** in both engines. No reuse/speculation.
Values below are medians of three timed repeats, in tokens/second.

| Format | Prompt | exec prefill | llama prefill | exec decode | llama decode |
|---|---:|---:|---:|---:|---:|
| Q8 | 64 | 368.14 | 297.58 | 30.55 | 29.07 |
| Q8 | 512 | 363.84 | 324.33 | 29.22 | 28.30 |
| Q4 | 64 | 480.11 | 346.23 | 45.03 | 41.68 |
| Q4 | 512 | 490.20 | 361.83 | 42.28 | 38.74 |

Source data: `gemma-summary.json`, `gemma-runs.csv`, `gemma-school/` and
`gemma-school-raw.tgz` in the private campaign. The native raw archive SHA-256 is
`1c0037ded9b35c82ae5bc67ae5b48835bdb6971fb9769d4bf3401530bfebc401`.
The earlier portable-build baseline is separate and superseded. llama.cpp's
accepted build has verified native AVX-VNNI and matching bundled GCC libraries.
Q8B32/Q4 group-32 and GGUF Q8_0/Q4_0 formats differ. Independent original tensor
identity across the Gemma mirrors is not established; FP32 reference output
differences are retained. This is not a general accuracy benchmark.

## Competitor support audit

- Strata `0ad1f3d24c201765f14a0946cff9b4547b2c0daf`: no Gemma 3,
  dense Qwen3 or Llama 2 family in checked dispatchers/catalogs; advertised
  tensor parallelism is local GPUs. No matching cross-machine CPU path found.
- Magnitude `1691bf504ded3b44e77471c876579bf64304a24b`: Gemma support
  is **Gemma 4**, not Gemma 3. Checked mesh/collectives use local devices with
  P2P or host staging. No matching cross-machine CPU path found. Its Llama
  registration alone does not establish exact 70B admission.
- llama.cpp `08b5e678f21599aaee453a555ee0007fb18d773e`: CPU RPC works
  across physical hosts. A two-node Gemma request matched single-node greedy
  output. Distributed large-model measurements are in progress.

No fabricated Strata/Magnitude timings or zero-height performance bars. Support
claims are specific to these revisions; consult retained sources before updating.

## Distributed campaign: complete

All twelve deployments completed and passed analysis: **36 timed bursts, 48
requests, 1,536 outputs**, plus twelve warmup bursts / sixteen requests. The
detached supervisor has exited. Registered benchmark jobs are stopped on all
eleven hosts used across accepted/rejected attempts; owned control sockets are
closed. VPN/SSH access was recovered and collection is complete.

Each engine/layout uses one correctness warmup and three resident timed bursts.
Fresh states, fixed original prompt IDs, 32 outputs, 31 timed decode updates.
Aggregate throughput uses one primary-controller monotonic barrier-to-all-replies
interval; no cross-host timestamp subtraction. Initialization, snapshots and
collection are excluded. Medians below are tokens/second.

| Model | Deployment | Requests | exec decode/request | llama decode/request | exec aggregate | llama aggregate |
|---|---|---:|---:|---:|---:|---:|
| Qwen3 32B | 2 nodes | 1 | 1.2653 | 0.9673 | 0.9059 | 0.9054 |
| Qwen3 32B | 4 nodes | 1 | 1.6975 | 0.9622 | 0.9573 | 0.9028 |
| Qwen3 32B | 2 × 2 nodes | 2 | 1.2686 | 0.9696 | 1.8066 | 1.8152 |
| Llama 2 70B | 4 nodes | 1 | 0.8842 | 0.4549 | 0.6338 | 0.4379 |
| Llama 2 70B | 8 nodes | 1 | 0.3878 | 0.4500 | 0.3236 | 0.4333 |
| Llama 2 70B | 2 × 4 nodes | 2 | 0.8702 | 0.4548 | 1.2489 | 0.8746 |

- Separate groups nearly double aggregate throughput in **both** engines: Qwen
  exec/llama gains 1.994×/2.005×; Llama 1.971×/1.997×. This is independent
  request capacity, not proof that one request becomes twice as fast.
- Qwen single-request decode gains 1.342× for execLLM at 2→4 nodes; llama.cpp
  stays nearly flat (0.995×). Prefill is slower for execLLM, so its aggregate
  comparison is much closer than decode alone.
- Llama execLLM single-request decode **slows down** at 4→8 nodes (0.439×),
  while llama.cpp remains nearly flat (0.989×). Recorded execLLM decode/blocked
  medians are 35.061/17.105 s at four nodes and 79.929/67.362 s at eight.
  Those totals implicate longer coordinator waits but cannot separate peer
  execution, delivery and scheduling causes.
- Qwen cross-engine greedy output agrees 32/32; Llama has only a nine-token
  common prefix (9/32 position matches). Each engine matches its own references
  across repeats/layouts; execLLM also matches original winning-score bits.
  Quantization/arithmetic differ. Do not imply equal accuracy or bit identity.

Accepted placement:

- Primary controller: csews170, E-core driver/API forwards, no model work.
- Qwen: `[174,171]`, `[174,171,172,169]`, or `[174,171] + [172,169]`.
- Llama single request: `[174,171,173,175]`, then that group plus
  `[166,172,169,200]` for eight nodes.
- Llama concurrent groups: `[174,171,173,175] + [166,172,169,168]` in **both**
  engines. The added-group placement differs by one node from the eight-node
  single-request placement. All are matching-specification i7-13700 / 1 GbE.
- Each model node allows eight P-cores. Each process requests eight compute
  threads. llama.cpp has N plus group-count model processes (coordinator plus
  local RPC worker share a mask); execLLM has N. Helper/service thread counts
  and exact PIDs/affinity are retained. Hidden Q8B32/v1/baseline/chunks4 versus
  Q8_0 CPU RPC layer splitting, both through dedicated owned SSH forwards.
- Model-host guards passed; minimum sampled available RAM 10.89 GiB. There were
  320/69,382 transient busy intervals, below the sustained rejection threshold.
  Primary driver activity is included in aggregate wall time but the separate
  driver is outside model-host resource sampling. Three repeats on a shared LAN
  do not establish a universal speedup.

Rejected setup history relevant to reproduction: csews170 contention, csews199
reboot during staging, csews200 repeated `kswapd0` guard during shard loading,
and csews191 another-account Python load. csews168 replaced the last peer after
full model/binary/library hashes and eligibility checks. Rejected attempts are
not pooled. A first Llama tp8 setup lasted 531 s and hit the first peer’s
300-second idle read limit; remaining execLLM deployments use the existing
1800-second timeout. No inference arithmetic changed. Fresh control SSH
sessions caused polkitd load in a same-host phase control; owned control
connections now reuse sockets, with startup settling and unchanged load guards.

Authoritative private-campaign artifacts:

- `DISTRIBUTED_REPORT.md`: results, scaling, placement and limitations.
- `distributed-summary.json`: exact medians/ranges, per-group rates, resource
  summaries and output consistency; `distributed-runs.csv` retains repetitions.
- `distributed-school-raw.tar.gz`: all accepted/rejected raw records, harnesses,
  settings, TCP/NIC/CPU/memory records and input/source/binary identities.
- `distributed-file-manifest.jsonl`, `distributed-archive.json`: per-file and
  whole-archive SHA-256 verification. Pretrained weights are kept separately.
- `collection-cleanup.json`, `control-ssh-cleanup.json`: verified shutdown.

Extract the raw archive inside the campaign directory before rerunning
`analyze_distributed.py` in a fresh checkout. `COLLECTED` and
`DISTRIBUTED_COMPLETE` are present; analysis passed. Current measurements are
complete; no access blocker remains. The site implementation is deferred to
the other agent, per the user’s instruction.

## Gemma 4 follow-up — compatibility only

The user suggested Gemma 4 to include Magnitude. Checked source confirms a
Magnitude `gemma4` adapter and llama.cpp implementation. Strata's actual
compiled dispatcher returns `Unknown` for `gemma4`. Current execLLM packer
rejects the official E2B and 12B configs: `gemma4_text` and
`gemma4_unified_text` have no importer. No Gemma 4 inference timings exist.

Private evidence: `results/kd-gemma4-check-20270101/README.md`, pinned official
configs, exact packer errors and the compiled Strata dispatch probe. Gemma 4
could broaden a Magnitude/llama.cpp comparison, but execLLM needs architecture
implementation and reference validation first. E2B has about 5.1B parameters
including embeddings; it is not a Gemma 3 1B replacement of the same size.
School SSH is currently unavailable. Existing completed measurements above
are unchanged. Keep this finding as context, without adding timing bars.

## UI cautions for the later agent

Preserve original interactive charts and hardware tooltips. A previous draft
accidentally reused the name `showHardware` for a CPU selector, breaking the
tooltip; use distinct names. Scope numeric chart selectors so support tables
are not charted as timing data. Verify desktop/mobile overflow, both metrics,
both hardware choices, both distributed models, tooltips and evidence hashes.
Do not merge different hardware, portable/native builds, rejected runs or
unmatched arithmetic into a single claimed speedup.
