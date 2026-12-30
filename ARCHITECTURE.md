# Architecture

    experiment config -> experiment.py -> runner.py -> model (cached)
                                               |
                                          environment (tools, state, grader)
                                               |
                                        trace and totals -> results/

- `models.py`: providers that share the OpenAI chat format. Provider failures raise `ModelError` and are never counted as agent failures.
- `envs.py`: each environment owns its tools, state, grading and diagnosis. It is the tool registry.
- `runner.py`: the only agent loop, with step and tool-call budgets.
- `cache.py`: replay, keyed by model, tools, trial and messages.

Deferred on purpose: a separate agent interface (there is one agent loop) and a non-OpenAI-format adapter.
