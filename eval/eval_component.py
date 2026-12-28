"""Score component classification against eval/data/component_gt.json.

How it compares: for each saved issue, run the real ClassificationEngine on title + body
(nothing else), then compare its component with the issue's true_component.

Run:  uv run python eval/eval_component.py            (both splits)
      uv run python eval/eval_component.py --split test
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.agents.classification import ClassificationEngine  # noqa: E402
from src.bug_tracker.domain.entities import Bug  # noqa: E402

GT = Path(__file__).parent / "data" / "component_gt.json"


def evaluate(items: list[dict], engine: ClassificationEngine) -> dict:
    rows = []
    for it in items:
        c = engine.classify(Bug(title=it["title"], description=it["body"]))
        rows.append({**it, "pred": c.component.value, "conf": c.component_confidence})
    n = len(rows)
    correct = sum(r["pred"] == r["true_component"] for r in rows)
    per_class = {}
    for k in sorted({r["true_component"] for r in rows}):
        tp = sum(r["true_component"] == k and r["pred"] == k for r in rows)
        pp = sum(r["pred"] == k for r in rows)
        ap = sum(r["true_component"] == k for r in rows)
        per_class[k] = (tp, pp, ap)
    gated = [r for r in rows if r["conf"] >= 0.7]
    return {"rows": rows, "n": n, "correct": correct, "per_class": per_class,
            "gated": (sum(r["pred"] == r["true_component"] for r in gated), len(gated))}


def report(name: str, res: dict) -> None:
    n, ok = res["n"], res["correct"]
    print(f"\n=== {name}: {ok}/{n} correct = {ok / n:.0%}")
    for k, (tp, pp, ap) in res["per_class"].items():
        prec = f"{tp}/{pp}" if pp else "-"
        print(f"  {k:9} recall {tp}/{ap} = {tp / ap:.0%}   precision {prec}")
    g_ok, g_n = res["gated"]
    if g_n:
        print(f"  confidence >= 70%: {g_ok}/{g_n} correct = {g_ok / g_n:.0%}")
    for repo in dict.fromkeys(r["repo"] for r in res["rows"]):
        sub = [r for r in res["rows"] if r["repo"] == repo]
        print(f"  {repo:50} {sum(r['pred'] == r['true_component'] for r in sub)}/{len(sub)}  "
              f"predicted {dict(Counter(r['pred'] for r in sub).most_common(3))}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test", "all"], default="all")
    args = ap.parse_args()
    data = json.loads(GT.read_text(encoding="utf-8"))
    engine = ClassificationEngine()
    splits = ["dev", "test"] if args.split == "all" else [args.split]
    for s in splits:
        report(s, evaluate([i for i in data["items"] if i["split"] == s], engine))


if __name__ == "__main__":
    main()
