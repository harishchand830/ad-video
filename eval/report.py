"""Benchmark harness entry point: `make eval`.

Deliberately not part of `make test`. Evals are a quality regression gate with its
own cadence; a test suite that depends on model output is a flaky test suite.
The variants (A/B/C/D) and the frozen fixtures land in F2.
"""

from __future__ import annotations

import sys
from pathlib import Path

BENCHMARKS = Path(__file__).parent / "benchmarks"


def main() -> int:
    """Report how many frozen benchmark fixtures are available."""
    fixtures = sorted(BENCHMARKS.glob("*.json"))
    print(f"benchmark fixtures: {len(fixtures)}")
    if not fixtures:
        print("none yet — the ~20 frozen campaign fixtures land in F2.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
