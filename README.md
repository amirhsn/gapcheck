# Gapcheck

Do concurrent LLM streams stall at the same time?

When a streaming request pauses, that pause can come from a slow token in that request or from the
backend pausing several streams together. Gapcheck reads streaming logs (`start_times`, `ttfts`,
`itls`, `errors`) and reports, for each stall threshold:

- peak overlap: the largest number of requests stalled in the same moment
- shared stall time: wall-clock seconds where at least two requests were stalled together
- stalled requests and per-request stalled seconds

## Results

### Synthetic examples

There are two synthetic examples in `examples/`. Each of the four requests has 15 gaps of 50 ms and
one gap of 250 ms:

| Workload | Threshold | Stalled requests | Peak overlap | Shared stall time |
|---|---|---|---|---|
| `examples/staggered.json` | 100 ms | 4 | 1 | 0 ms |
| `examples/aligned.json` | 100 ms | 4 | 4 | 150 ms |
| `examples/aligned.json` | 175 ms | 4 | 4 | 75 ms |
| `examples/aligned.json` | 250 ms | 0 | 0 | 0 ms |

The gap histogram is identical, only the timing is different. In `aligned` all four requests stall
together; in `staggered` the stalls never overlap. `docs/validation.md` has the hand calculation.

### Hosted API run (2026-12-28)

I ran three hosted multimodal APIs from a temporary VM in Singapore with three workloads: a text
prompt, four consecutive match frames plus a prompt, and a mixed wave with both text and vision
requests. Each concurrency level `C` has 3 waves. One wave is one batch of `C` requests released
together through a barrier, so `C = 16` with 3 waves means 48 requests. All 1,863 requests in this
run worked.

Shared stall time at the 100 ms threshold, mean per wave:

| Workload | Model | C=8 | C=9 | C=16 | C=32 |
|---|---|---:|---:|---:|---:|
| text | deepseek-v4.1-flash | 3.53 s | — | 3.92 s | 3.52 s |
| text | glm-5.3-flash | 1.78 s | — | 2.56 s | 0.62 s |
| text | qwen3.8-flash | 0.05 s | — | 0.04 s | 0.26 s |
| vision | deepseek-v4.1-flash | 15 ms | 149 ms | 324 ms | 389 ms |
| vision | glm-5.3-flash | 0 ms | 0 ms | 17 ms | 35 ms |
| vision | qwen3.8-flash | 12 ms | 0 ms | 16 ms | 80 ms |
| mixed | deepseek-v4.1-flash | 2.66 s | 3.33 s | 2.39 s | 2.49 s |
| mixed | glm-5.3-flash | 0 ms | 33 ms | 67 ms | 252 ms |
| mixed | qwen3.8-flash | 24 ms | 26 ms | 62 ms | 177 ms |

`C = 9` was added for vision and mixed to mimic 9 Liga 1 Indonesia matches in one week, as a rough
maximum concurrency for Midblock AI Video Studio. Vision answers are much shorter than text answers
(about 240-270 characters versus 1.2-1.4k), so do not compare those two rows as equal workloads.

### Local vLLM run (2026-12-28)

Same day I ran the same probe on RunPod against vLLM 0.35.0 with three open multimodal checkpoints,
one at a time: `qwen2.5-vl-7b-awq` (`Qwen/Qwen2.5-VL-7B-Instruct-AWQ`), `qwen3-vl-4b-instruct`
(`Qwen/Qwen3-VL-4B-Instruct`), and `gemma-4-e4b-it` (`google/gemma-4-E4B-it`). The prompts, frames,
concurrency levels and 3 waves were the same. All 1,863 local requests worked too.

Shared stall time at the 100 ms threshold, mean per wave (ms):

| Workload | Model | C=8 | C=9 | C=16 | C=32 |
|---|---|---:|---:|---:|---:|
| text | qwen2.5-vl-7b-awq | 0 | — | 0 | 2.6 |
| text | qwen3-vl-4b-instruct | 0 | — | 0 | 0 |
| text | gemma-4-e4b-it | 0 | — | 2.3 | 41.6 |
| vision | qwen2.5-vl-7b-awq | 0 | 0 | 5.8 | 40.7 |
| vision | qwen3-vl-4b-instruct | 0 | 0 | 0 | 0 |
| vision | gemma-4-e4b-it | 0 | 0 | 0 | 0 |
| mixed | qwen2.5-vl-7b-awq | 0 | 0 | 0 | 1.4 |
| mixed | qwen3-vl-4b-instruct | 0 | 0 | 0 | 0 |
| mixed | gemma-4-e4b-it | 0 | 0 | 0 | 0 |

At 175 and 250 ms every local cell had 0.0 ms mean shared stall. At `C = 32`, TTFT p50 was 183-435 ms
for text, 470-548 ms for vision and 254-444 ms for mixed; throughput was 6.5-10.3, 19.0-31.1 and
6.8-11.1 ok req/s. The local server was single-tenant and accessed over localhost, so part of the
difference from hosted is just the serving path. Even so, the seconds-long shared stalls from the
hosted text and mixed runs did not show up here.

The full report, all four charts, raw JSON, wave data and model answers are in
[`results/2026-12-28/REPORT.md`](results/2026-12-28/REPORT.md).

## Quickstart

Install from PyPI:

```bash
pip install llm-gapcheck
llm-gapcheck run examples/aligned.json --threshold-ms 100,175,250
llm-gapcheck run examples/staggered.json --threshold-ms 100 --json
```

Or work from a checkout:

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/llm-gapcheck run examples/aligned.json --threshold-ms 100,175,250
.venv/bin/llm-gapcheck run examples/staggered.json --threshold-ms 100 --json
.venv/bin/pytest
```

The PyPI package ships the same CLI, and `python -m llm_gapcheck` work too if you prefer that.

```text
$ llm-gapcheck run examples/aligned.json --threshold-ms 100,175,250
requests: 4 total, 4 eligible

threshold_ms   peak_overlap   shared_stall_ms   stalled_requests
-------------  ------------   ---------------   ----------------
        100.0             4             150.0                  4
        175.0             4              75.0                  4
        250.0             0               0.0                  0
```

## Input format

```json
{
  "start_times": [0.0, 0.3],
  "ttfts": [0.1, 0.1],
  "itls": [[0.05, 0.25, 0.05], [0.05, 0.25, 0.05]],
  "errors": [null, null]
}
```

- all times are in seconds; all four lists have one entry per request;
- `ttfts[i]` is the time from sending request `i` to its first chunk;
- `itls[i]` is the gaps between consecutive chunks after the first one;
- `errors[i]` is `null` for a healthy request, an error string otherwise.

## How it works

Chunks for a request arrive at `start + ttft`, then `+ itl_1`, `+ itl_2`, and so on. With threshold
`T`, a gap `g > T` between two chunks makes the request stalled on `[t_k + T, t_{k+1}]`. Only the
part of the gap after the threshold counts. Gapcheck feeds all stall intervals into a sweep line over
`(start, end)` events. Peak overlap is the highest active count; shared stall time sums the segments
where at least two intervals are active. A request is skipped if it has an error, no `ttft`, or fewer
than two chunks.

`T` is not something the system knows, it's your choice. Pass a few values:
`--threshold-ms 100,175,250`.

## Limitations

- The real data is two small runs with 3 workloads and 3 waves per concurrency level: hosted APIs
  from one temporary VM in Singapore, and local vLLM on RunPod serving one model at a time. Treat
  it as an early signal, not a full production load test.
- Hosted and local runs use different models, weights and serving stacks. The local server is
  single-tenant on localhost, so differences between the two show deployment behavior, not a clean
  model ranking.
- `vllm bench serve --save-detailed` uses a different JSON shape. It needs a small adapter before it
  can be fed in directly.
- "Stalled" is only a rule on gaps between chunks. It doesn't tell you if a user felt it or which
  backend component caused it.

## License

MIT (see `LICENSE`).
