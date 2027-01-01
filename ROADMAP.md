# Roadmap

Status of each requirement in the project specification. "Done" means implemented and tested.

| Area | Status | Done | Missing |
|---|---|---|---|
| 1. Multi-model | Partial | Groq and Gemini run live; OpenAI and Ollama adapters; budgets, errors, token counts | Latency and cost reports; Anthropic adapter |
| 2. Trajectory grading | Partial | State, selection, argument, efficiency, recovery and safety graders | Per-task expected tool order; state snapshots in traces |
| 3. Security | Partial | Taxonomy, file and database injections, default-deny SQL rules, protected-key guard, audit log, security measures | Direct injection, tool abuse and reliability attacks |
| 4. Statistics and reproducibility | Partial | Wilson and bootstrap intervals, paired permutation test, held-out set, saved configuration | Repeated-trial results, validation set |
| 5. Failure diagnosis | Partial | State-based failure types | Full taxonomy and reports |
| 6. Long-horizon tasks | Not started | | Workflows, failure injection, idempotency |
| 7. Human approval | Not started | Static `approved_keys` only | Request, deny and resume flow |
| 8. Dataset | Partial | 30 tasks (18 development, 12 held-out) | 100 tasks, categories, difficulty levels, validator |
| 9. Cost and performance | Not started | Tokens and timings recorded | Reports, cost estimates |
| 10. Dashboard | Not started | | Streamlit pages |
| 11. Experiment storage | Partial | JSON and JSONL per experiment | SQLite store |
| 12. Public benchmark | Partial | CLI modules, CI, README | Single CLI, contribution guide, methodology, licence |
| Reports and docs | Partial | README, ARCHITECTURE | Methodology, security, experiments, contributing, technical report |

## Constraints of a free-only project

- Live OpenAI and Anthropic results need paid access, so none are claimed. PostgreSQL is not planned.
- 100 tasks x 20 trials x about 4 calls is about 8,000 calls per model and prompt: 80 days at 100 requests a day.
- GPU metrics need access to the serving machine, which a hosted API does not give.
- Multilingual tasks need review by native speakers before results are meaningful.

## Order of work

Phase 2 (tool order, more tasks), 3 (security), 4 (statistics), 5 (diagnosis, long-horizon),
6 (cost, storage), 7 (dashboard), 8 (benchmark release and report), 9 (extensions).
