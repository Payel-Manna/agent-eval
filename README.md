# agent-eval

Evaluation harness for tool-using SQL agents, built on free tools.

    pip install -r requirements.txt
    python -m unittest discover -s tests -t .      # no API key needed
    export GROQ_API_KEY=...                        # PowerShell: $env:GROQ_API_KEY="..."
    python run.py tasks/cancel_stale_orders.yaml   # trace saved in traces/

A run passes when the agent finishes and the final database matches the state
produced by the task's reference SQL.

The key can go in `.env` as `GROQ_API_KEY=...`. Model replies are saved in `cache/`
and replayed for identical requests. Delete that folder to query the model again.
