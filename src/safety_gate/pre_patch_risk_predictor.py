from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class PatchRiskFinding:
    code: str
    severity: str  # "BLOCK" | "WARN"
    symbol: str
    line: int
    message: str


@dataclass(frozen=True)
class PrePatchRiskReport:
    target: str
    safe_to_apply: bool
    findings: tuple[PatchRiskFinding, ...]
    affects_execution: bool = False


def _collect_imported_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.add(alias.asname or alias.name)
    return names


def predict_python_patch_risks(
    source: str,
    target: str = "<memory>",
    required_symbols_in_returns: Iterable[tuple[str, str]] = (),
) -> PrePatchRiskReport:
    """Predict static/semantic regressions before writing or committing a Python patch."""
    findings: list[PatchRiskFinding] = []

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return PrePatchRiskReport(
            target=target,
            safe_to_apply=False,
            findings=(
                PatchRiskFinding(
                    code="SYNTAX_ERROR",
                    severity="BLOCK",
                    symbol="<module>",
                    line=exc.lineno or 1,
                    message=str(exc.msg),
                ),
            ),
        )

    imported = _collect_imported_names(tree)
    module_defined: set[str] = set()
    for top in tree.body:
        if isinstance(top, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            module_defined.add(top.name)
        elif isinstance(top, ast.Assign):
            for t in top.targets:
                if isinstance(t, ast.Name):
                    module_defined.add(t.id)
        elif isinstance(top, ast.AnnAssign) and isinstance(top.target, ast.Name):
            module_defined.add(top.target.id)
    builtins_names = {
        "True", "False", "None", "round", "len", "min", "max", "sum", "abs",
        "float", "int", "str", "bool", "dict", "list", "set", "tuple",
        "isinstance", "getattr", "hasattr", "enumerate", "zip", "any", "all",
    }

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                if func.value.id == "math" and "math" not in imported:
                    findings.append(
                        PatchRiskFinding(
                            code="MISSING_IMPORT_MATH",
                            severity="BLOCK",
                            symbol=func.attr,
                            line=node.lineno,
                            message="Uses math.* without importing math",
                        )
                    )
                if func.value.id == "hashlib" and "hashlib" not in imported:
                    findings.append(
                        PatchRiskFinding(
                            code="MISSING_IMPORT_HASHLIB",
                            severity="BLOCK",
                            symbol=func.attr,
                            line=node.lineno,
                            message="Uses hashlib.* without importing hashlib",
                        )
                    )
                if func.value.id == "json" and "json" not in imported:
                    findings.append(
                        PatchRiskFinding(
                            code="MISSING_IMPORT_JSON",
                            severity="BLOCK",
                            symbol=func.attr,
                            line=node.lineno,
                            message="Uses json.* without importing json",
                        )
                    )

        if isinstance(node, ast.FunctionDef):
            assigned: set[str] = set()
            args_names = {a.arg for a in node.args.args}
            for child in ast.walk(node):
                if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                    assigned.add(child.id)
                elif isinstance(child, ast.Assign):
                    for t in child.targets:
                        if isinstance(t, ast.Name):
                            assigned.add(t.id)

            for child in ast.walk(node):
                if isinstance(child, ast.Return) and child.value is not None:
                    used_names = {
                        n.id for n in ast.walk(child.value)
                        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                    }
                    defined = imported | module_defined | builtins_names | args_names | assigned
                    for sym in sorted(used_names - defined):
                        findings.append(
                            PatchRiskFinding(
                                code="UNBOUND_RETURN_SYMBOL",
                                severity="BLOCK",
                                symbol=sym,
                                line=child.lineno,
                                message=f"Return in {node.name} references unbound symbol '{sym}'",
                            )
                        )

    normalized_required: list[tuple[str, str]] = []
    for item in required_symbols_in_returns:
        if isinstance(item, (tuple, list)) and len(item) == 2:
            normalized_required.append((str(item[0]), str(item[1])))
    for func_name, sym_name in normalized_required:
        matched = False
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == func_name:
                fn_src = ast.get_source_segment(source, node) or ""
                if sym_name in fn_src:
                    matched = True
                break
        if not matched:
            findings.append(
                PatchRiskFinding(
                    code="MISSING_CONTRACT_SYMBOL",
                    severity="WARN",
                    symbol=sym_name,
                    line=1,
                    message=f"Expected '{sym_name}' inside {func_name}",
                )
            )

    has_blocker = any(f.severity == "BLOCK" for f in findings)
    return PrePatchRiskReport(
        target=target,
        safe_to_apply=not has_blocker,
        findings=tuple(findings),
    )


def predict_file_risk(path: str | Path) -> PrePatchRiskReport:
    p = Path(path)
    required: list[tuple[str, str]] = (
        [("certify_external_strategy", "cert_hash")]
        if p.name == "strategy_certifier.py"
        else []
    )
    return predict_python_patch_risks(
        source=p.read_text(encoding="utf-8"),
        target=str(p),
        required_symbols_in_returns=required,
    )
