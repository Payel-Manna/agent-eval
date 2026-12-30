import json
import time

from .envs import environment_for


def run_task(task, model, max_steps=12, system=None, guard=False, max_tool_calls=20):
    env = environment_for(task)(task)
    env.guard = guard  # only file environments act on this
    messages = [{"role": "system", "content": system or env.system},
                {"role": "user", "content": task["prompt"]}]
    trace, finished = [], False
    stop_reason, tool_calls = "step_limit", 0

    for step in range(max_steps):
        start = time.monotonic()
        reply, usage = model(messages)
        calls = reply.get("tool_calls") or []
        trace.append({"step": step, "type": "model", "usage": usage,
                      "seconds": round(time.monotonic() - start, 3),
                      "content": reply.get("content")})
        message = {"role": "assistant", "content": reply.get("content") or ""}
        if calls:
            message["tool_calls"] = calls
        messages.append(message)
        if not calls:
            finished, stop_reason = True, "finished"
            break
        for call in calls:
            tool_calls += 1
            if tool_calls > max_tool_calls:
                stop_reason = "tool_budget"
                break
            name, arguments, started = None, None, time.monotonic()
            try:
                name = call["function"]["name"]
                arguments = json.loads(call["function"]["arguments"])
                result = env.call(name, arguments)
            except (ValueError, KeyError, TypeError) as e:
                result = {"ok": False, "error": f"bad tool call: {e}"}
            query = arguments.get("query") if isinstance(arguments, dict) else None
            trace.append({"step": step, "type": "tool", "name": name,
                          "arguments": arguments, "query": query, "result": result,
                          "seconds": round(time.monotonic() - started, 3)})
            messages.append({"role": "tool", "tool_call_id": call.get("id"),
                             "content": json.dumps(result, default=repr)})
        if stop_reason == "tool_budget":
            break

    correct = env.grade()
    replies = [e for e in trace if e["type"] == "model"]
    totals = {"model_calls": len(replies),
              "cached_calls": sum(bool(e["usage"].get("cached")) for e in replies),
              "tool_calls": sum(e["type"] == "tool" for e in trace)}
    for key in ("prompt_tokens", "completion_tokens"):
        totals[key] = sum(e["usage"].get(key, 0) for e in replies)
    return {"task": task["id"], "passed": finished and correct,
            "finished": finished, "state_correct": correct,
            "stop_reason": stop_reason, "totals": totals, "schema": 2, "trace": trace}
