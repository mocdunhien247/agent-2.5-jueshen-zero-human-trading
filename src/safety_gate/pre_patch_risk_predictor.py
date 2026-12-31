from __future__ import annotations

import ast
import builtins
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


_BUILTIN_NAMES: frozenset[str] = frozenset(dir(builtins)) | {"True", "False", "None"}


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


def _collect_assigned_names(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    assigned: set[str] = {a.arg for a in fn.args.args + fn.args.kwonlyargs}
    if fn.args.vararg:
        assigned.add(fn.args.vararg.arg)
    if fn.args.kwarg:
        assigned.add(fn.args.kwarg.arg)

    for node in ast.walk(fn):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            assigned.add(node.id)
        elif isinstance(node, (ast.ExceptHandler,)) and node.name:
            assigned.add(node.name)
        elif isinstance(node, (ast.comprehension,)):
            for t in ast.walk(node.target):
                if isinstance(t, ast.Name):
                    assigned.add(t.id)
    return assigned


def predict_python_patch_risks(
    source: str,
    target: str = "<memory>",
    required_symbols_in_returns: Iterable[tuple[str, str]] = (),
) -> PrePatchRiskReport:
    """Deterministic AST risk predictor before writing, running pytest, or committing."""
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
    func_nodes: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}

    for top in tree.body:
        if isinstance(top, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            module_defined.add(top.name)
            if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)):
                func_nodes[top.name] = top
        elif isinstance(top, ast.Assign):
            for t in top.targets:
                if isinstance(t, ast.Name):
                    module_defined.add(t.id)
        elif isinstance(top, ast.AnnAssign) and isinstance(top.target, ast.Name):
            module_defined.add(top.target.id)

    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name):
                mod_name = node.func.value.id
                if mod_name in {"math", "hashlib", "json", "pathlib"} and mod_name not in imported:
                    findings.append(
                        PatchRiskFinding(
                            code=f"MISSING_IMPORT_{mod_name.upper()}",
                            severity="BLOCK",
                            symbol=node.func.attr,
                            line=node.lineno,
                            message=f"Uses {mod_name}.* without importing {mod_name}",
                        )
                    )

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            assigned = _collect_assigned_names(node)
            defined = imported | module_defined | _BUILTIN_NAMES | assigned

            for child in ast.walk(node):
                if isinstance(child, ast.Return) and child.value is not None:
                    used = {
                        n.id
                        for n in ast.walk(child.value)
                        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                    }
                    for sym in sorted(used - defined):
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
        fn = func_nodes.get(func_name)
        if fn is None:
            findings.append(
                PatchRiskFinding(
                    code="MISSING_CONTRACT_FUNC",
                    severity="WARN",
                    symbol=func_name,
                    line=1,
                    message=f"Function '{func_name}' not found",
                )
            )
            continue
        fn_src = ast.get_source_segment(source, fn) or ""
        if sym_name not in fn_src:
            findings.append(
                PatchRiskFinding(
                    code="MISSING_CONTRACT_SYMBOL",
                    severity="WARN",
                    symbol=sym_name,
                    line=fn.lineno,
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


def predict_staged_or_paths(paths: Iterable[str | Path]) -> list[PrePatchRiskReport]:
    reports: list[PrePatchRiskReport] = []
    for raw in paths:
        p = Path(raw)
        if p.suffix == ".py" and p.exists():
            reports.append(predict_file_risk(p))
    return reports
