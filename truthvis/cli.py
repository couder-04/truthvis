"""Command line entry points for TruthVis."""

from __future__ import annotations

import argparse
import json
import sys

from truthvis.evaluate import evaluate
from truthvis.generate import generate
from truthvis.report import write_report
from truthvis.verify import verify


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="truthvis", description="Synthetic visual tasks with checked answers.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    gen = sub.add_parser("generate", help="Generate images, scene graphs, and answer keys.")
    gen.add_argument("--seed", type=int, required=True)
    gen.add_argument("--n", type=int, required=True)
    gen.add_argument("--out", default="outputs")

    ver = sub.add_parser("verify", help="Recompute answers, check pixels, repeatability, and mutations.")
    ver.add_argument("--out", default="outputs")

    ev = sub.add_parser("evaluate", help="Score a backend, including a no-image baseline.")
    ev.add_argument("--backend", required=True, choices=("mock", "gemini", "openai"))
    ev.add_argument("--model", default=None)
    ev.add_argument("--limit", type=int, default=None)
    ev.add_argument("--out", default="outputs")

    rep = sub.add_parser("report", help="Write outputs/eval/report.md and dashboard.html.")
    rep.add_argument("--out", default="outputs")

    args = parser.parse_args(argv)
    if args.cmd == "generate":
        tasks = generate(args.seed, args.n, args.out)
        print(f"Generated {len(tasks)} tasks in {args.out} (seed={args.seed}).")
        return 0
    if args.cmd == "verify":
        summary = verify(args.out)
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if summary["ok"] else 1
    if args.cmd == "evaluate":
        result = evaluate(args.out, args.backend, model=args.model, limit=args.limit)
        image = result["with_image"]
        blind = result["no_image"]
        print(
            f"{image['backend']} with image: {image['correct']}/{image['n']} ({image['accuracy']:.3f}); "
            f"no image: {blind['correct']}/{blind['n']} ({blind['accuracy']:.3f})"
        )
        return 0
    if args.cmd == "report":
        path = write_report(args.out)
        print(f"Wrote {path} and dashboard.html")
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
