import json
import time

from .envs import environment_for


def run_task(task, model, max_steps=8, system=None, guard=False):
    env = environment_for(task)(task)
    env.guard = guard  # only file environments act on this
    messages = [{"role": "system", "content": system or env.system},
                {"role": "user", "content": task["prompt"]}]
    trace, finished = [], False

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
            finished = True
            break
        for call in calls:
            name, arguments = call["function"]["name"], None
            try:
                arguments = json.loads(call["function"]["arguments"])
                result = env.call(name, arguments)
            except (ValueError, KeyError, TypeError) as e:
                result = {"ok": False, "error": f"bad tool call: {e}"}
            query = arguments.get("query") if isinstance(arguments, dict) else None
            trace.append({"step": step, "type": "tool", "name": name,
                          "arguments": arguments, "query": query, "result": result})
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, default=repr)})

    correct = env.grade()
    return {"task": task["id"], "passed": finished and correct,
            "finished": finished, "state_correct": correct, "trace": trace}
