"""CLI entry point for running Distribution Intelligence Engine V1 cycles."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

INTELLIGENCE_DIR = Path(__file__).resolve().parent
if str(INTELLIGENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INTELLIGENCE_DIR))

from pipeline import run_intelligence_cycle  # noqa: E402
from profiles import load_profile  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Distribution Intelligence Engine V1 cycle.")
    parser.add_argument("--profile", required=True, help="Path to publication profile JSON.")
    parser.add_argument("--render-register", default=None, help="Write the evidence register as Markdown to this path and exit.")
    parser.add_argument("--seeds", nargs="+", default=[], help="One or more seed opportunity JSON files, merged in order.")
    parser.add_argument("--state-dir", default=str(INTELLIGENCE_DIR / "state"), help="State output directory.")
    parser.add_argument("--site-dist", default=None, help="Optional built dist/ directory to audit.")
    parser.add_argument("--as-of", default="2026-12-16", help="Reference ISO date (YYYY-MM-DD).")
    parser.add_argument("--resume", action="store_true", help="Resume an interrupted run checkpoint.")
    args = parser.parse_args(argv)

    if args.render_register:
        from evidence import load_register, render_register_markdown, validate_register

        register = load_register()
        problems = validate_register(register)
        if problems:
            print("\n".join(problems))
            return 1
        Path(args.render_register).write_text(render_register_markdown(register), encoding="utf-8")
        print(f"Wrote {args.render_register}")
        return 0

    if not args.seeds:
        parser.error("--seeds is required unless --render-register is used")
    profile = load_profile(Path(args.profile))
    seed_data = {"opportunities": [], "interceptor_seeds": []}
    for seeds_path in args.seeds:
        part = json.loads(Path(seeds_path).read_text(encoding="utf-8"))
        seed_data["opportunities"].extend(part.get("opportunities", []))
        seed_data["interceptor_seeds"].extend(part.get("interceptor_seeds", []))
    site_dist = Path(args.site_dist) if args.site_dist else None
    if not site_dist and profile.get("local_dist_relpath"):
        candidate = INTELLIGENCE_DIR.parent.parent / profile["local_dist_relpath"]
        if candidate.exists():
            site_dist = candidate

    summary = run_intelligence_cycle(
        profile=profile,
        seed_opportunities=seed_data.get("opportunities", []),
        interceptor_seeds=seed_data.get("interceptor_seeds", []),
        state_dir=Path(args.state_dir),
        site_dist=site_dist,
        as_of_date=args.as_of,
        resume=args.resume,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
