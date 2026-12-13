# AI assistance record

## 12 November 2026
- Tool: OpenAI Codex.
- Assistance: explained the supplied assignment and feedback; created the repository structure, README, preparation checklist, and documentation templates.
- No simulation implementation, dataset processing, tests, or performance experiments were completed as part of this setup.
- Human review: pending. The group must check the plan against Blackboard updates and course requirements.
- Required syllabus acknowledgment format: not supplied here; obtain it and adapt this record before submission.

Record future AI assistance, verification, and corrections as the project develops.

## 14 November 2026
- Tool: OpenAI Codex.
- Assistance: implemented a sequential simulator, input validation, unit tests, run documentation, and starter Slurm script; downloaded public input snapshots and ran local checks.
- Provisional assumptions are documented in BASELINE_GUIDE.md for human review.
- No parallel implementation or cluster experiment was completed.
- Review the code and results together and adapt this record to the syllabus format.

## 14 November 2026 (2)
- Tool: Claude (Anthropic), used by Theodor-Gabriel David.
- Assistance: reviewed the baseline against the team plan; restructured it into data/fixtures/strengths/simulate/table modules with pandas; one goals array per batch and a seeded random tie-break; 20 × 20 position counts; season weights and Championship conversion for promoted teams; pytest tests; Slurm script using the course environment; docs/BEYOND_THE_COURSE.md.
- Verification: 18 pytest tests passed locally; real-data run of 10,000 seasons checked (probabilities sum to 1 per position).
- To do by the team: review the modelling choices, run the tests and a job on the cluster.
- Later the same day (Claude): pooled promotion factors, backtest script (simple/multi/full models, every matchweek), season-date check for input files, and the final defaults (multi, weight 0.5, Championship off) chosen by the team from the backtest results run locally.

## 17 November 2026 - Task D (Armando Hernandez)
- Tool: OpenAI ChatGPT.
- Assistance: Helped write and debug Python code for performance analysis, calculate speedup, efficiency and Amdahl's serial fraction, create scaling graphs, and improve the written interpretation.
- Prompts: Asked for step-by-step help analyzing Premier League simulation performance, comparing sequential and parallel execution, interpreting profiling results, and correcting the notebook.
- Verification: Checked the results using Slurm job 30371 data, reviewed profiling from job 30261, and verified the notebook outputs.
- Human review: Reviewed the analysis and corrected the explanations based on group feedback.

## 12 December 2026 - README and agent rules (Ana Beatriz Aurrecoechea)
- Tool: Claude (Anthropic).
- Assistance: rewrote the root README from the code and Slurm scripts on `main`; added `slurm/quick_test.sbatch`, `AGENTS.md` and `CLAUDE.md` (rule: update the README whenever code, commands or results change); refreshed `slurm/README.md` and `results/README.md`.
- Verification: 36 tests and the quick test (baseline, pool and array counts identical) passed locally; the fresh-clone run on the cluster is done by Ana.

## 11 Dec 2026 - Weak scaling (Anarella Furoiani)
- Tool: Claude 
- Assistance: helped write and proposed draft options for weak_pool.sbatch and weak_summary.py which were tested and reviewed by me alongside Claude's suggestions
- I chose the experiment settings with the group plan (312,500 seasons per worker, 1–32 workers, 5 repeats), ran the jobs, reviewed the scripts and interpreted.

## 13 December 2026 — Person D job-array preparation (Isabella Lizarraga)
- Tool: ChatGPT (OpenAI), GitHub integration.
- Assistance: drafted the full-size job-array execution and verification guide, a helper to summarize saved Slurm accounting timestamps, synthetic-data unit tests, and reproducibility instructions in the README files.
- Existing `src/array_task.py` and `slurm/array_test.sbatch` were kept unchanged; this entry does not claim that ChatGPT ran any cluster experiments or produced measured results.
- Verification: synthetic test code was prepared; cluster execution, full project test suite and human review remain pending. Record real Slurm job IDs, checks and timings after execution.

## 13 December 2026 — Person D job-array execution and analysis (Isabella Lizárraga)

- Tool: ChatGPT (OpenAI).
- Assistance: ChatGPT provided step-by-step guidance for executing Slurm job arrays, checking job status, verifying results, calculating timing summaries, using Git, and drafting the measured-results section of docs/PERSON_D_JOB_ARRAYS.md.
- Experiments: I personally submitted five Slurm job arrays (45176, 45186, 45198, 45203, 45207), each using four tasks with at most three running simultaneously.
- Verification: I checked that all tasks completed successfully and that all five merged simulations matched the baseline for 10,000,000 seasons per team.
- Results: Completion times were 319, 316, 319, 321, and 320 seconds, giving a median of 319 seconds.
- Human review: I executed the commands on the university cluster and reviewed the resulting outputs. ChatGPT did not execute the experiments. The measured-results report paragraph was drafted with ChatGPT assistance.
