#!/usr/bin/env python3
"""Run DNA's Dyn unit test suites directly against production modules via dyn.dcf."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
# Keep editors off the desktop display; see tests/private_display.py.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
import private_display  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DYN = os.environ.get("DYN", "dyn")
for suite in ("objects", "buffer", "files", "layout", "motion", "pattern", "settings", "workspace", "lsp", "servers"):
    out_dir = ROOT / "build" / f"test-{suite}"
    out_dir.mkdir(parents=True, exist_ok=True)
    for mode in ("debug", "release"):
        binary = out_dir / f"test-{mode}"
        subprocess.run(["python3", str(ROOT / "scripts/compile.py"), DYN, "build", str(ROOT / "tests" / suite), f"--{mode}", "--no-cache", "--output", str(binary)], check=True)
        with tempfile.TemporaryDirectory(prefix="dna-tests-") as temporary:
            fixtures = Path(temporary)
            (fixtures / "link.txt").symlink_to("sample.txt")
            os.mkfifo(fixtures / "pipe.txt")
            (fixtures / "binary.txt").write_bytes(b"bad\0text")
            # One byte past buffer.Capacity; sparse, so creating it is free.
            with open(fixtures / "large.txt", "wb") as large:
                large.truncate(268435456)
            # The debug buffer suite takes ~8 s locally; shared CI runners
            # have taken 27 s to over 60 s for the same code, so allow a wide
            # margin.
            subprocess.run([str(binary)], cwd=temporary, check=True, timeout=180)
        print(f"PASS {suite} ({mode})", flush=True)
