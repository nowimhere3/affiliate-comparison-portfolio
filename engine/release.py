"""Cross-platform release builder for Cloudflare Workers Static Assets & portable hosts."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from go_redirect import build_route_table, export_adapters, render_cloudflare_worker  # noqa: E402
from offers import load_offers  # noqa: E402

SITES = ("stack-ledger", "cabin-brief")


def sync_tree(src: Path, dst: Path) -> None:
    """Replace dst contents with a clean copy of src."""
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def resolve_offers_path(temp_dir: Path) -> Path:
    """Locate private offers config from env/local private file, else safe template."""
    env_path = os.environ.get("OFFERS_CONFIG")
    if env_path:
        p = Path(env_path)
        if not p.exists():
            raise FileNotFoundError(f"OFFERS_CONFIG file not found: {p}")
        return p

    env_json = os.environ.get("OFFERS_JSON")
    if env_json and env_json.strip():
        tmp = temp_dir / "offers_env.json"
        tmp.write_text(env_json, encoding="utf-8")
        return tmp

    private_path = REPO_ROOT / ".private" / "offers.json"
    if private_path.exists():
        return private_path

    return ENGINE_DIR / "templates" / "offers.example.json"


def refresh_worker_script(site: str) -> Path:
    """Generate deploy/<site>/src/worker.js using ONLY non-secret inactive default routes."""
    template_offers = load_offers(ENGINE_DIR / "templates" / "offers.example.json")
    default_routes = build_route_table(template_offers, site)
    worker_path = REPO_ROOT / "deploy" / site / "src" / "worker.js"
    worker_path.parent.mkdir(parents=True, exist_ok=True)
    worker_path.write_text(render_cloudflare_worker(default_routes), encoding="utf-8")
    return worker_path


def build_site_release(
    site: str,
    *,
    origin: str = "",
    allow_indexing: bool = False,
    export_portable: Path | None = None,
) -> dict:
    """Build, validate, and package one site for Cloudflare Workers or portable hosting."""
    if site not in SITES:
        raise ValueError(f"Unknown site {site!r}; expected one of {SITES}")

    site_dir = REPO_ROOT / "sites" / site
    dist_dir = site_dir / "dist"
    deploy_public = REPO_ROOT / "deploy" / site / "public"

    with tempfile.TemporaryDirectory() as tmp:
        offers_path = resolve_offers_path(Path(tmp))
        # Validate offers before building site assets.
        allow_test = os.environ.get("ALLOW_TEST_HOSTS") == "1"
        load_offers(offers_path, allow_test_hosts=allow_test)

        child_env = os.environ.copy()
        child_env["OFFERS_CONFIG"] = str(offers_path)

        cmd = [sys.executable, "build.py"]
        clean_origin = origin.strip().rstrip("/")
        if clean_origin:
            cmd.append(clean_origin)
        if allow_indexing:
            cmd.append("--allow-indexing")

        subprocess.run(cmd, cwd=site_dir, env=child_env, check=True)
        subprocess.run([sys.executable, str(ENGINE_DIR / "check_html.py"), str(dist_dir)], env=child_env, check=True)

        sync_tree(dist_dir, deploy_public)
        worker_path = refresh_worker_script(site)

        portable_dir = None
        if export_portable is not None:
            portable_dir = export_adapters(offers_path, export_portable, site, allow_test_hosts=allow_test)
            sync_tree(dist_dir, portable_dir / "public")

    return {
        "site": site,
        "origin": clean_origin or "(preview)",
        "allow_indexing": bool(clean_origin and allow_indexing),
        "deploy_public": str(deploy_public),
        "worker_script": str(worker_path),
        "portable_export": str(portable_dir) if portable_dir else None,
        "robots_txt": (dist_dir / "robots.txt").read_text(encoding="utf-8").strip().splitlines(),
        "has_sitemap": (dist_dir / "sitemap.xml").exists(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and package sites for zero-cost release")
    parser.add_argument("--site", required=True, choices=[*SITES, "all"])
    parser.add_argument("--origin", default=None, help="HTTPS root URL (defaults to SITE_ORIGIN env)")
    parser.add_argument("--allow-indexing", action="store_true", help="Authorize search indexing & sitemap")
    parser.add_argument("--export-portable", default=None, help="Optional directory to export cPanel/Nginx/CF bundles")
    args = parser.parse_args(argv)

    site_list = list(SITES) if args.site == "all" else [args.site]
    allow_idx = args.allow_indexing or (os.environ.get("ALLOW_INDEXING") == "1")
    export_root = Path(args.export_portable).resolve() if args.export_portable else None

    results = []
    for s in site_list:
        env_key = "STACK_LEDGER_ORIGIN" if s == "stack-ledger" else "CABIN_BRIEF_ORIGIN"
        site_origin = args.origin if args.origin is not None else (os.environ.get("SITE_ORIGIN") or os.environ.get(env_key) or "")
        results.append(
            build_site_release(
                s,
                origin=site_origin,
                allow_indexing=allow_idx,
                export_portable=export_root,
            )
        )

    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
