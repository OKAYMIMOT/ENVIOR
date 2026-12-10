"""CLI: python scripts/build_and_test.py <manifest.yaml> [--local] [--live]

--local  serve a static-stack preview on localhost (no Docker/AWS)
--live   run real Playwright (needs `pip install -e .[e2e]` and `playwright install chromium`)
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workers.pipeline import LocalProcessPreview, run_pipeline  # noqa: E402
from workers.provisioning.builder import PreviewManager  # noqa: E402
from workers.testing.visual_e2e import VisualE2ETester  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--expect-text")
    args = ap.parse_args()
    manifest = yaml.safe_load(Path(args.manifest).read_text(encoding="utf-8"))
    backend = LocalProcessPreview() if args.local else PreviewManager(dry_run=True)
    out = Path(tempfile.mkdtemp(prefix="envior-pipeline-"))
    tester = VisualE2ETester(out / "evidence", dry_run=not args.live)
    result = run_pipeline(manifest, out, backend, tester, args.expect_text)
    print(json.dumps(asdict(result), indent=2))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
