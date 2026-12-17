# TokenLab — LLM Cost Optimisation Study
**Ahmad Muntaja Zubair | AgenticX Internship — Project 03**

Static dashboard preserving the historical summary from the supplied website. Original raw logs and original benchmark code were not recovered. The included new benchmark uses Ollama and a deterministic synthetic workload, not the original classifier.

## Run a new local experiment
Install Ollama, run `ollama pull qwen2.5:1.5b`, then `python benchmark.py`. It runs four stages on 1,000 matched requests each and saves raw CSV and summary JSON under reports/. Actual token counts and elapsed times are recorded; no monetary savings are inferred. This can take substantial time.

## Measured monetary costs
Fill template.csv using actual provider charge records and independently scored correctness for each matched request, including zero-charge cache/rule hits. Import the completed CSV in the dashboard. IDs must be unique within each stage. The dashboard checks structure, not authenticity of charges. Export the summary CSV. The billed-cost criterion remains incomplete until real evidence is supplied.

## Recommendation
Choose the lowest measured usage or cost among stages losing at most one percentage point of accuracy. Validate on fresh traffic; shorter prompts can lose context, caches can become stale, and rules can misclassify ambiguous tickets.

## Deployment
Upload all files to GitHub repository root; Settings > Pages > main > / (root). Static dashboard needs no local server. The benchmark itself requires local Ollama.
