# REPORT

Data from 2026-12-28. Hosted API runs came from a temporary VM in Singapore (`ap-southeast-1`).
Local runs used one vLLM 0.35.0 server on RunPod, one model at a time.

## The question

When several streaming LLM requests run at the same time, sometimes they do pauses line up.

A long gap between chunks can come from one request (a slow token, maybe network) or from the server pausing several streams together using rate limiting, process batching, etc. Gapcheck separates those cases with two numbers:

- peak overlap: the max number of requests stalled at the same time
- shared stall time: wall-clock seconds where at least two requests were stalled together and above the defined threshold 

Both numbers depend on the threshold, in this case, 100, 175 and 250 ms are used.

## What I ran

Multimodal model is choosen because it aligns with my work at MidBlock, which we currently building the Football AI Studio and need the benchmark first for some models to be used by our platform.
- OpenCode Go Hosted endpoint: `https://opencode.ai/inference/openai/v1`. One model at a time: 
  - `deepseek-v4.1-flash` 
  - `glm-5.3-flash`
  - `qwen3.8-flash`
- Local endpoint: vLLM 0.35.0 on RunPod, one model loaded at a time. Three multimodal checkpoints with <10B parameters to be easily match and fine tuned to special use case:
  - `qwen2.5-vl-7b-awq` from `Qwen/Qwen2.5-VL-7B-Instruct-AWQ`
  - `qwen3-vl-4b-instruct` from `Qwen/Qwen3-VL-4B-Instruct`
  - `gemma-4-e4b-it` from `google/gemma-4-E4B-it`

  For the GPU, we use Nvidia RTX A5000 with 9 vCPUs of Intel(R) Xeon(R) Gold 6342.

  vLLM flags: `--dtype auto --max-model-len 8192 --max-num-seqs 32 --limit-mm-per-prompt '{"image": 4}'`.
  The prompts, frames, concurrency levels and waves were the same as the hosted run case.
- Three workloads per model:
  - `text`: one fixed football prompt, asking for about 220 words on how to defend a 1-0 lead in the last 15 minutes against a team that crosses a lot from wide areas.
  - `vision`: four consecutive frames from a Melbourne Victory vs Persib clip (a player is about to shoot from
    outside the box) plus a prompt asking the model to judge that decision. The prompt asks for
    `Decision: yes/no/unclear`, the main reason, and the better option if answer is no.
  - `mixed`: text and vision requests inside the same wave, alternating by request index. For `C = 9`
    that means 5 text and 4 vision requests in each wave.
- Concurrency `C`:
  - text: `1, 2, 4, 8, 16, 32`
  - vision and mixed: `1, 2, 4, 8, 9, 16, 32`
  - `C = 9` was special and added for vision and mixed to mimic 9 Liga 1 Indonesia matches in one week, as a
    rough maximum concurrency for Midblock AI Video Studio.
- Wave: one wave is one batch of `C` requests released together through a barrier. Each concurrency
  level got 3 waves. For example `C = 32` with 3 waves means 96 requests (16,32,32,32) at that level. Waves are
  repeated measurements of the same load.
- Request settings: `max_tokens=256`, `temperature=0`, `stream=true`, thinking disabled
  (`enable_thinking=false` for Qwen, `thinking.type=disabled` for the hosted non-Qwen models, and
  Gemma's template defaults to thinking off). Timeout was 180s on OpenCode hosted and 300s on local.
- Frames were resized so the longest side is 768 px and saved as JPEG q85 (51-56 KB each, about
  287 KB per vision request body).
- One warmup request per workload kind before measuring on each model. I recorded send time, arrival
  time of every text chunk (`delta.content`), time to first chunk (`ttft`) and gaps between chunks
  (`itls`).
- Each `(deployment, scenario, model, C)` pair is saved as one Gapcheck input file `c<C>.json` with
  arrays `start_times`, `ttfts`, `itls`, `errors`. The three waves are appended in order. Raw files
  for all six models sit under `text/`, `vision/`, `mixed/`, and `summary.csv` and `wave_summary.csv`
  have a `deployment` column (`hosted-api` or `local-vllm`).
- All 3,726 requests in the saved data worked: 1,863 hosted and 1,863 local, 0 errors.
- Full numbers are in `summary.csv` (per concurrency; shared stall and throughput are means across
  waves) and `wave_summary.csv` (per wave). Raw per-wave arrays are in `waves.json`; model answers
  are in `responses.jsonl`.

## Results

Shared stall time at 100 ms, mean across the 3 waves, for the hosted APIs (ms):

| Workload Type | Model | C=1 | C=2 | C=4 | C=8 | C=9 | C=16 | C=32 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| text | deepseek-v4.1-flash | 0 | 1689 | 2691 | 3528 | — | 3924 | 3516 |
| text | glm-5.3-flash | 0 | 870 | 1274 | 1775 | — | 2561 | 623 |
| text | qwen3.8-flash | 0 | 0 | 33 | 48 | — | 44 | 256 |
| vision | deepseek-v4.1-flash | 0 | 0 | 23 | 15 | 149 | 324 | 389 |
| vision | glm-5.3-flash | 0 | 0 | 0 | 0 | 0 | 17 | 35 |
| vision | qwen3.8-flash | 0 | 0 | 0 | 12 | 0 | 16 | 80 |
| mixed | deepseek-v4.1-flash | 0 | 0 | 1624 | 2663 | 3332 | 2390 | 2491 |
| mixed | glm-5.3-flash | 0 | 0 | 24 | 0 | 33 | 67 | 252 |
| mixed | qwen3.8-flash | 0 | 0 | 2 | 24 | 26 | 62 | 177 |

Shared stall time at 100 ms, mean across the 3 waves, for local vLLM (ms):

| Workload Type | Model | C=1 | C=2 | C=4 | C=8 | C=9 | C=16 | C=32 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| text | qwen2.5-vl-7b-awq | 0 | 0 | 0 | 0 | — | 0 | 2.6 |
| text | qwen3-vl-4b-instruct | 0 | 0 | 0 | 0 | — | 0 | 0 |
| text | gemma-4-e4b-it | 0 | 0 | 0 | 0 | — | 2.3 | 41.6 |
| vision | qwen2.5-vl-7b-awq | 0 | 0 | 0 | 0 | 0 | 5.8 | 40.7 |
| vision | qwen3-vl-4b-instruct | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| vision | gemma-4-e4b-it | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| mixed | qwen2.5-vl-7b-awq | 0 | 0 | 0 | 0 | 0 | 0 | 1.4 |
| mixed | qwen3-vl-4b-instruct | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| mixed | gemma-4-e4b-it | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

At 175 ms and 250 ms every local cell had 0.0 ms mean shared stall.

OpenCode Hosted APIs:

![Shared stall time at 100 ms across waves (mean line, min-max band)](stall_overlap.png)

![First-token latency and throughput](latency_throughput.png)

Local vLLM:

![Shared stall time at 100 ms across waves (mean line, min-max band), local vLLM](stall_overlap_local_vllm.png)

![First-token latency and throughput, local vLLM](latency_throughput_local_vllm.png)

The shared stall and throughput charts show the mean across waves, with the min-max wave range as
a band. The TTFT (Time-To-First-Token) panel shows the p50 across all requests at that concurrency and `C = 9` only applies
to vision and mixed to match our special case.

## What stood out

In the OpenCode hosted with text run workflow, `deepseek-v4.1-flash` and `glm-5.3-flash` had big shared stalls once
requests ran together. Peak overlap matched `C` from `C = 2` to `C = 16`, so all streams in a wave
were paused at the same time. 
- DeepSeek's mean shared stall went from 1.7s at `C = 2` to 3.9s at
`C = 16`, then 3.5s at `C = 32`. 
- GLM went from 0.9s to 2.6s at `C = 16`, then dropped to 0.6s at
`C = 32`, with its median chunk count at `C = 32` was 24 versus about 120 at `C = 16`, so the streaming
chunking changed there, became big in higher `C` and the shared stall number is hard to compare directly. 
- `qwen3.8-flash`
stayed low all the way (0.26s mean at `C = 32`, peak overlap of 4).

Hosted vision workflow told a different story. Shared stalls stayed much smaller: 
- at `C = 9`, DeepSeek had
149ms mean shared stall (peak 5), GLM and Qwen had 0ms. 
- at `C = 32`, DeepSeek reached 389ms
(peak 16), Qwen 80ms and GLM 35ms. The vision answers were short (per-model median 241-266
characters and 9-25 chunks).

Hosted mixed traffic was the worst case for DeepSeek. It had 1.6s mean shared stall already at
`C = 4`, 3.3s at `C = 9` (peak of 6) and 2.5s at `C = 32` (peak of 23). Qwen stayed between 0 and 177ms and reached 4.7 ok req/s for thrughput. TTFT p50 in mixed was 1.9-2.6s for DeepSeek, 0.7-1.2s for GLM and 1.3-2.7s for Qwen.

The local vLLM run had very little shared stall. Across 1,863 requests, the highest mean at 100ms threshold
was 41.6ms for `gemma-4-e4b-it` text workflow at `C = 32` (peak overlap of 19), then 40.7ms for
`qwen2.5-vl-7b-awq` vision at `C = 32` (peak overlap of 20). `qwen3-vl-4b-instruct` had 0ms shared
stall in every cell. `qwen2.5-vl-7b-awq` was the fastest local model in all three workloads.

The waves had a wide range in some cells. Hosted DeepSeek text `C = 16` had wave shared stalls from
2.5s to 6.0s (mean 3.9s). On local, gemma text `C = 32` ranged from 0 to 74.5ms and qwen2.5
vision `C = 32` from 31.6 to 53.7ms. With only 3 waves per level, the mean is noisy; the min-max
bands in the charts show that.

## Limitations

- Two small runs with one prompt per workload, one 4-frame clip, 3 waves per concurrency level, one
  temporary VM for hosted APIs and one local vLLM server serving one model at a time.
- The local server was single-tenant and accessed over localhost. It had no auth, gateway or public
  network path. A production deployment with those pieces can behave differently.
- Hosted and local runs use different models, weights and serving stacks, so the comparison shows
  behavior under these deployments.
- `C = 9` is an assumption based on 9 Liga 1 Indonesia matches in one week which we will work on this maximum concurrency.
- Timing is measured on the client at SSE chunk arrival. Network jitter and HTTP buffering are
  included.
- Text and vision answers differ a lot in length, so stall numbers are not directly comparable
  between workloads. Local qwen2.5 vision answers had a median of 111 characters, versus 150-266
  for the other five models.

## Reproduce

```bash
pip install llm-gapcheck
llm-gapcheck run results/2026-12-28/text/deepseek-v4.1-flash/c16.json --threshold-ms 100,175,250
llm-gapcheck run results/2026-12-28/vision/glm-5.3-flash/c32.json --threshold-ms 100,175,250
llm-gapcheck run results/2026-12-28/mixed/deepseek-v4.1-flash/c9.json --threshold-ms 100,175,250
llm-gapcheck run results/2026-12-28/text/gemma-4-e4b-it/c32.json --threshold-ms 100,175,250
llm-gapcheck run results/2026-12-28/vision/qwen2.5-vl-7b-awq/c32.json --threshold-ms 100,175,250
llm-gapcheck run results/2026-12-28/mixed/qwen3-vl-4b-instruct/c9.json --threshold-ms 100,175,250
```

The probe script is not included in this repo, but for the saved raw inputs, wave arrays and model answers are under `results/2026-12-28/`.
