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

## Distributed campaign status

Planned accepted matrix: Qwen3 32B at two/four nodes and two concurrent two-node
groups; Llama 2 70B at four/eight nodes and two concurrent four-node groups.
Two engines, one warmup plus three timed bursts per layout: 36 timed bursts,
48 timed requests, 1,536 outputs. Models exceed a single node's 31 GiB RAM.

Final pool: 174/171/173/175/166/172/169/200; Qwen uses 174/171/172/169.
csews170 drives requests without model work. Each model host uses eight P-cores.
execLLM uses fixed-eight hidden shards/v1/baseline workers/chunks4; llama.cpp
uses CPU RPC layer splitting. Both use owned dedicated SSH payload forwards.
Fresh states, 32 outputs, 31 timed decode updates; total throughput uses one
primary-controller monotonic barrier-to-all-replies interval. No cross-host
timestamp subtraction. Initialization and collection are excluded from timing.

At the last successful check, three cases had completed on this pool and the
four-node execLLM Qwen case was initializing. **The full matrix is not yet
collected or validated. Do not publish partial values as final results.**
`DISTRIBUTED_COMPLETE` plus a passing `analyze_distributed.py` are required before
using the final summary. The remote supervisor is detached; local VPN loss does
not establish that it stopped.

Earlier csews170 attempts were rejected by contention guards. csews199 rebooted
during staging and was excluded. Replacement models passed full hashes. Repeated
fresh control SSH sessions caused polkitd load: the corrected same-host phase
control observed median/peak 47.1/54.9% during fresh calls versus 0/13.7% idle.
Control connections now reuse owned sockets with two-hour lifetime and initial
settling; payload forwards and contention guard thresholds are unchanged.

Current access blocker: VPN tunnel absent, SSH to csews170 and csews174 timed out.
User has been asked to reconnect. Restore access, check the registered supervisor
with `status.py`, then finish/collect/analyze/package. Final raw results stay in
the private campaign; this site's changes are deferred to the other agent.

## UI cautions for the later agent

Preserve original interactive charts and hardware tooltips. A previous draft
accidentally reused the name `showHardware` for a CPU selector, breaking the
tooltip; use distinct names. Scope numeric chart selectors so support tables
are not charted as timing data. Verify desktop/mobile overflow, both metrics,
both hardware choices, both distributed models, tooltips and evidence hashes.
Do not merge different hardware, portable/native builds, rejected runs or
unmatched arithmetic into a single claimed speedup.
