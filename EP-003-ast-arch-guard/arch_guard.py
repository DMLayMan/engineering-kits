#!/usr/bin/env python3
"""Zero-dependency Python AST Architecture Guard with baseline.json Ratchet."""

from __future__ import annotations

import argparse
import ast
import json
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Set, Tuple


@dataclass(frozen=True)
class Violation:
    rule_id: str
    file: str
    imported: str
    line: int
    message: str

    def fingerprint(self) -> str:
        # Line-number independent so harmless formatting edits don't break baseline matching
        return f"{self.rule_id}|{self.file}|{self.imported}"


def _extract_imports(py_file: Path) -> List[Tuple[str, int]]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    found: List[Tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((alias.name, node.lineno))
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append((node.module, node.lineno))
    return found


def _matches_prefix(target: str, prefix: str) -> bool:
    return target == prefix or target.startswith(prefix + ".")


def scan_repository(root: Path, rules: List[Dict[str, str]]) -> List[Violation]:
    violations: List[Violation] = []
    for py_file in sorted(root.rglob("*.py")):
        rel = py_file.relative_to(root)
        module_path = ".".join(rel.with_suffix("").parts)
        imports = _extract_imports(py_file)
        for rule in rules:
            if not _matches_prefix(module_path, rule["source_prefix"]):
                continue
            for imp_name, lineno in imports:
                if _matches_prefix(imp_name, rule["forbidden_import_prefix"]):
                    violations.append(
                        Violation(
                            rule_id=rule["id"],
                            file=str(rel.as_posix()),
                            imported=imp_name,
                            line=lineno,
                            message=rule["message"],
                        )
                    )
    return violations


def load_baseline(baseline_path: Path) -> Set[str]:
    if not baseline_path.exists():
        return set()
    data = json.loads(baseline_path.read_text(encoding="utf-8"))
    return set(data.get("known_violations", []))


def save_baseline(baseline_path: Path, violations: List[Violation]) -> None:
    payload = {
        "schema_version": 1,
        "known_violations": sorted({v.fingerprint() for v in violations}),
    }
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def evaluate_ratchet(
    violations: List[Violation], baseline_fps: Set[str]
) -> Dict[str, List[Dict[str, object]]]:
    current_fps = {v.fingerprint() for v in violations}
    new_violations = [asdict(v) for v in violations if v.fingerprint() not in baseline_fps]
    retired_debt = sorted(baseline_fps - current_fps)
    return {
        "new_violations": new_violations,
        "retired_debt": retired_debt,
        "total_current": len(violations),
        "baseline_count": len(baseline_fps),
    }


def _run_demo() -> None:
    rules = json.loads((Path(__file__).parent / "arch_rules.json").read_text(encoding="utf-8"))["rules"]
    with tempfile.TemporaryDirectory(prefix="arch_guard_demo_") as tmp:
        root = Path(tmp) / "src"
        for sub in ("api", "domain", "infra"):
            (root / sub).mkdir(parents=True, exist_ok=True)

        # Legacy violation already sitting in the repo before adopting arch-guard
        (root / "api" / "legacy_orders.py").write_text("import infra.db\n", encoding="utf-8")
        (root / "domain" / "billing.py").write_text("def calc_total(x: int) -> int:\n    return x\n", encoding="utf-8")

        baseline_path = Path(tmp) / "baseline.json"
        initial = scan_repository(root, rules)
        save_baseline(baseline_path, initial)
        print(f"[1] Captured {len(initial)} legacy violation(s) into baseline.json -> CI PASSES")

        # Now simulate an AI coding agent adding a shortcut import from domain -> infra
        (root / "domain" / "billing.py").write_text(
            "from infra.redis_client import get_cache\n\ndef calc_total(x: int) -> int:\n    return x\n",
            encoding="utf-8",
        )
        after = scan_repository(root, rules)
        result = evaluate_ratchet(after, load_baseline(baseline_path))
        print("[2] After AI PR introduces domain -> infra.redis_client leak:")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        assert len(result["new_violations"]) == 1, "Expected ratchet to block the newly introduced leak!"
        print("[3] Ratchet verdict: BLOCKED (exit 1) — legacy debt tolerated, new architectural decay rejected.")


def main() -> int:
    parser = argparse.ArgumentParser(description="AST Architecture Guard with baseline.json Ratchet")
    parser.add_argument("--demo", action="store_true", help="Run self-contained ratchet simulation")
    parser.add_argument("--root", type=Path, help="Python source root directory")
    parser.add_argument("--rules", type=Path, default=Path(__file__).parent / "arch_rules.json")
    parser.add_argument("--baseline", type=Path, default=Path("baseline.json"))
    parser.add_argument("--update-baseline", action="store_true")
    args = parser.parse_args()

    if args.demo:
        _run_demo()
        return 0
    if not args.root:
        parser.print_help()
        return 2

    rules = json.loads(args.rules.read_text(encoding="utf-8"))["rules"]
    violations = scan_repository(args.root, rules)
    if args.update_baseline:
        save_baseline(args.baseline, violations)
        print(f"[ok] Updated {args.baseline} with {len(violations)} known violation(s).")
        return 0

    res = evaluate_ratchet(violations, load_baseline(args.baseline))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 1 if res["new_violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
