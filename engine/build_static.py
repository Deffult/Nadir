"""Write the rule data the browser needs, plus the shared case table.

Run automatically by run.sh and by the parity test.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "app" / "static"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def build() -> dict:
    from engine.evaluator import catalog

    data_dir = STATIC / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    catalog_path = data_dir / "catalog.json"
    catalog_path.write_text(json.dumps(catalog(), ensure_ascii=False, indent=2), encoding="utf-8")

    sys.path.insert(0, str(ROOT / "tests"))
    from cases import CASES  # noqa: PLC0415

    cases_path = ROOT / "tests" / "cases.json"
    cases_path.write_text(json.dumps(CASES, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"catalog": str(catalog_path), "cases": str(cases_path), "rules": len(catalog()["rules"])}


if __name__ == "__main__":
    result = build()
    for key in ("catalog", "cases"):
        result[key] = str(Path(result[key]).relative_to(ROOT))
    print(f"compiled {result['rules']} rules to {result['catalog']} and {result['cases']}")
