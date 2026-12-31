"""Require enum annotations for lifecycle-status fields and parameters."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src"
NONE_NAMES = {"None", "NoneType"}


def is_status_name(name: str) -> bool:
    normalized = name.lower()
    if normalized.endswith("_code"):
        return False
    return (
        normalized == "status"
        or normalized.startswith("status_")
        or normalized.endswith("_status")
    )


def enum_types(trees: dict[Path, ast.Module]) -> set[str]:
    found: set[str] = set()
    for tree in trees.values():
        enum_bases = {"Enum", "StrEnum"}
        enum_modules = {"enum"}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "enum":
                enum_bases.update(
                    alias.asname or alias.name
                    for alias in node.names
                    if alias.name in {"Enum", "StrEnum"}
                )
            elif isinstance(node, ast.Import):
                enum_modules.update(
                    alias.asname or alias.name
                    for alias in node.names
                    if alias.name == "enum"
                )

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if any(
                isinstance(base, ast.Name) and base.id in enum_bases
                or isinstance(base, ast.Attribute)
                and base.attr in {"Enum", "StrEnum"}
                and isinstance(base.value, ast.Name)
                and base.value.id in enum_modules
                for base in node.bases
            ):
                found.add(node.name)
    return found


def enum_names_for(tree: ast.Module, known_types: set[str]) -> set[str]:
    names = set(known_types)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in known_types:
                    names.add(alias.asname or alias.name)
    return names


def is_none_type(annotation: ast.expr) -> bool:
    return (
        isinstance(annotation, ast.Constant) and annotation.value is None
    ) or (isinstance(annotation, ast.Name) and annotation.id in NONE_NAMES)


def is_enum_annotation(annotation: ast.expr, names: set[str]) -> bool:
    if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
        try:
            annotation = ast.parse(annotation.value, mode="eval").body
        except SyntaxError:
            return False

    if isinstance(annotation, ast.Name):
        return annotation.id in names
    if isinstance(annotation, ast.Attribute):
        return annotation.attr in names
    if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
        sides = (annotation.left, annotation.right)
        return any(is_enum_annotation(side, names) for side in sides) and all(
            is_enum_annotation(side, names) or is_none_type(side) for side in sides
        )
    if isinstance(annotation, ast.Subscript):
        wrapper = annotation.value.id if isinstance(annotation.value, ast.Name) else ""
        args = (
            list(annotation.slice.elts)
            if isinstance(annotation.slice, ast.Tuple)
            else [annotation.slice]
        )
        if wrapper in {"Annotated", "Mapped"} and args:
            return is_enum_annotation(args[0], names)
        if wrapper == "Optional" and len(args) == 1:
            return is_enum_annotation(args[0], names)
        if wrapper == "Union":
            return any(is_enum_annotation(arg, names) for arg in args) and all(
                is_enum_annotation(arg, names) or is_none_type(arg) for arg in args
            )
    return False


def check_file(path: Path, tree: ast.Module, known_types: set[str]) -> list[str]:
    names = enum_names_for(tree, known_types)
    failures: list[str] = []

    def check(name: str, annotation: ast.expr | None, line: int) -> None:
        if is_status_name(name) and (
            annotation is None or not is_enum_annotation(annotation, names)
        ):
            rendered = ast.unparse(annotation) if annotation is not None else "missing annotation"
            failures.append(
                f"{path}:{line}: {name} must use an Enum/StrEnum annotation, found {rendered}"
            )

    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name):
                check(node.target.id, node.annotation, node.lineno)
            elif isinstance(node.target, ast.Attribute):
                check(node.target.attr, node.annotation, node.lineno)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
            if node.args.vararg:
                arguments.append(node.args.vararg)
            if node.args.kwarg:
                arguments.append(node.args.kwarg)
            for argument in arguments:
                check(argument.arg, argument.annotation, argument.lineno)

    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        annotated_fields = {
            child.target.id
            for child in node.body
            if isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name)
        }
        for child in node.body:
            if isinstance(child, ast.Assign):
                for target in child.targets:
                    if isinstance(target, ast.Name) and target.id not in annotated_fields:
                        check(target.id, None, child.lineno)

    return failures


def main() -> int:
    trees: dict[Path, ast.Module] = {}
    for path in SOURCE_ROOT.rglob("*.py"):
        trees[path] = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    known_types = enum_types(trees)
    failures = [
        failure
        for path, tree in trees.items()
        for failure in check_file(path, tree, known_types)
    ]
    if failures:
        print("Lifecycle status fields must use enum types:")
        print("\n".join(failures))
        return 1

    print(f"Status enum rule passed across {len(trees)} backend source files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
