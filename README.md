# TokenLab V2 · LLM token usage benchmark
**Ahmad Muntaja Zubair | AgenticX Internship — Project 03**

[Open the dashboard](https://ahmadmuntaja975-ops.github.io/TokenLab-V2/) · [Read the benchmark](./benchmark.py)

How many tokens can a support ticket classifier save while keeping accuracy within one percentage point of its baseline?

| Stage | Change | What to check |
| --- | --- | --- |
| 0 | Baseline prompt | Reference accuracy and token count |
| 1 | Shorter prompt | Whether removing instructions increases errors |
| 2 | Exact-match cache | How many repeated tickets skip inference |
| 3 | Rule-based routing | Whether clear cases can bypass the model safely |

The dashboard preserves a historical summary. The original logs and classifier code were unavailable. The included Ollama benchmark runs a separate synthetic experiment.

## Run a new local experiment
With Ollama running, start with a small preview from the repository root.

```sh
ollama pull qwen2.5:1.5b
python benchmark.py --limit 20
```

Run `python benchmark.py` for the full experiment. It runs four stages on 1,000 matched requests each and saves raw CSV and summary JSON under reports/. Actual token counts and elapsed times are recorded; no monetary savings are inferred. This can take substantial time.

## Measured monetary costs
Fill template.csv using actual provider charge records and independently scored correctness for each matched request, including zero-charge cache/rule hits. Import the completed CSV in the dashboard. IDs must be unique within each stage. The dashboard checks structure, not authenticity of charges. Export the summary CSV. The billed-cost criterion remains incomplete until real evidence is supplied.

## Recommendation
Choose the lowest measured usage or cost among stages losing at most one percentage point of accuracy. Validate on fresh traffic; shorter prompts can lose context, caches can become stale, and rules can misclassify ambiguous tickets.

## Deployment
Upload all files to GitHub repository root; Settings > Pages > main > / (root). Static dashboard needs no local server. The benchmark itself requires local Ollama.
