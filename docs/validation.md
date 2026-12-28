# Validation

The numbers here come from running the CLI on the synthetic examples in `examples/`.

## Hand calculation vs program

| Example | Threshold | Stalled requests | Peak overlap | Shared stall time | Program |
|---|---|---|---|---|---|
| `examples/staggered.json` | 100 ms | 4 | 1 | 0 ms | matches |
| `examples/aligned.json` | 100 ms | 4 | 4 | 150 ms | matches |
| `examples/aligned.json` | 175 ms | 4 | 4 | 75 ms | matches |
| `examples/aligned.json` | 250 ms | 0 | 0 | 0 ms | matches |

### Working

- Each request has `ttft = 0.1 s`, gaps `15 x 0.05 s`, then `0.25 s`, then `0.05 s`.
- Chunks 1..16 arrive at 0.10 .. 0.85 s, the long gap is [0.85, 1.10].
- At threshold `T = 0.10 s` the stall interval is `[0.85 + 0.10, 1.10] = [0.95, 1.10]`, 0.15 s long.
- In `aligned` all four requests stall on [0.95, 1.10]. Peak overlap is 4 and shared stall is 0.15 s
  (not 4 x 0.15 s; the same wall-clock second is counted once).
- In `staggered` request starts are 0.3 s apart. That's longer than the 0.15 s stall, so nothing
  overlaps: peak 1, shared 0.
- At `T = 0.175 s` the stall interval for `aligned` shrinks to [1.025, 1.10] (0.075 s).
- At `T = 0.25 s`, `gap > T` is false for a 0.25 s gap, so no stalls.

## What the tests cover

- a failed request (`errors[i]` not null), missing `ttft`, or fewer than two chunks gets skipped
- a gap equal to the threshold is not a stall (`>` is strict)
- the stall starts at `t_k + T`, not at `t_k`
- requests stalled together count once per instant
- touching intervals `[0, 1)` and `[1, 2)` do not count as overlap
- the CLI prints `insufficient data` when no request is eligible

## Not covered

- real `vllm bench serve --save-detailed` output; its JSON shape is different and needs an adapter
- thresholds other than 100 / 175 / 250 ms
- whether overlapping stalls line up with what users feel in a real deployment
