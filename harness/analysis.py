"""Statistics for repeated trials, with the task as the unit of evidence.

    python -m harness.analysis              # latest folder in results/
    python -m harness.analysis results/<id>

Trials of one task are not independent, so intervals and tests resample or
sign-flip whole tasks, never single runs.
"""
import itertools
import json
import random
import statistics
import sys
from pathlib import Path

SEED, SAMPLES = 42, 10_000


def bootstrap(values, samples=SAMPLES, seed=SEED):
    """95% percentile interval for the mean. Assumes tasks are a random sample."""
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(samples))
    return means[int(0.025 * samples)], means[int(0.975 * samples) - 1]


def sign_flip_test(differences, samples=SAMPLES, seed=SEED):
    """Two-sided paired permutation test of "neither side is better".

    Assumes each task's difference was equally likely to have either sign.
    """
    observed = abs(sum(differences))
    if len(differences) <= 16:  # every assignment of signs
        signs = itertools.product((1, -1), repeat=len(differences))
    else:
        rng = random.Random(seed)
        signs = ([rng.choice((1, -1)) for _ in differences] for _ in range(samples))
    hits = total = 0
    for flips in signs:
        total += 1
        hits += abs(sum(s * d for s, d in zip(flips, differences))) >= observed - 1e-9
    return hits / total


def load(folder):
    """{(model, variant): {task: {trial: (passed, tool call sequence)}}}"""
    groups = {}
    for line in (Path(folder) / "results.jsonl").read_text().splitlines():
        row = json.loads(line)
        if "passed" in row:
            path = json.dumps([[e.get("name"), e.get("arguments")]
                               for e in row["trace"] if e["type"] == "tool"], sort_keys=True)
            groups.setdefault((row["model"], row["variant"]), {}).setdefault(
                row["task"], {})[row["trial"]] = (row["passed"], path)
    return groups


def rates(tasks):
    return {name: statistics.fmean(p for p, _ in trials.values()) for name, trials in tasks.items()}


def compare(first, second):
    """Paired comparison on the tasks and trial numbers that both sides completed."""
    differences = []
    for task in sorted(first.keys() & second.keys()):
        shared = first[task].keys() & second[task].keys()
        if shared:
            differences.append(statistics.fmean(second[task][t][0] - first[task][t][0]
                                                for t in shared))
    if not differences:
        return None
    low, high = bootstrap(differences)
    return {"tasks": len(differences), "differing": sum(d != 0 for d in differences),
            "mean": statistics.fmean(differences), "low": low, "high": high,
            "p": sign_flip_test(differences)}


def report(folder):
    groups = load(folder)
    for (model, variant), tasks in groups.items():
        values = list(rates(tasks).values())
        counts = [len(t) for t in tasks.values()]
        low, high = bootstrap(values)
        varied = [n for n, t in tasks.items() if len({p for p, _ in t.values()}) > 1]
        same_path = sum(len({path for _, path in t.values()}) == 1 for t in tasks.values())
        print(f"\n{model} | {variant}  ({len(tasks)} tasks, {min(counts)}-{max(counts)} trials)")
        print(f"  pass rate {statistics.fmean(values):.0%} (95% CI {low:.0%} to {high:.0%}), "
              f"median task {statistics.median(values):.0%}, "
              f"sd across tasks {statistics.pstdev(values):.2f}")
        print(f"  tasks whose result varied between trials: {', '.join(varied) or 'none'}")
        print(f"  tasks with identical tool calls in every trial: {same_path}/{len(tasks)}")

    print("\nPaired comparisons (second minus first)")
    for (a, first), (b, second) in itertools.combinations(groups.items(), 2):
        if a[0] != b[0] and a[1] != b[1]:
            continue  # change one thing at a time: the prompt or the model
        found = compare(first, second)
        if found:
            label = f"{a[0]}: {a[1]} -> {b[1]}" if a[0] == b[0] else f"{a[1]}: {a[0]} -> {b[0]}"
            print(f"  {label}\n    {found['mean']:+.0%} (95% CI {found['low']:+.0%} to "
                  f"{found['high']:+.0%}), {found['differing']}/{found['tasks']} tasks differ, "
                  f"p={found['p']:.3f}")


if __name__ == "__main__":
    report(sys.argv[1] if len(sys.argv) > 1 else sorted(Path("results").iterdir())[-1])
