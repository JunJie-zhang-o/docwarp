from __future__ import annotations

import ast
import importlib.util
import inspect
import pathlib
import types
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import cast

import fire  # type: ignore[import-untyped]


class DecoratorAction(str, Enum):
    KEEP = "keep"
    COMMENT = "comment"
    DELETE = "delete"


VALID_DECORATOR_ACTIONS = tuple(action.value for action in DecoratorAction)
DEFAULT_DECORATOR_PATTERNS = ("added", "changed", "deprecated", "section")
DEFAULT_DECORATOR_PATTERNS_CSV = ",".join(DEFAULT_DECORATOR_PATTERNS)


@dataclass(frozen=True)
class _Edit:
    start: int
    end: int
    replacement: str


@dataclass(frozen=True)
class _FunctionNodeInfo:
    qualname: str
    node: ast.FunctionDef | ast.AsyncFunctionDef


def _line_offsets(source: str) -> list[int]:
    offsets = [0]
    running = 0
    for line in source.splitlines(keepends=True):
        running += len(line)
        offsets.append(running)
    return offsets


def _to_index(offsets: list[int], line: int, col: int) -> int:
    return offsets[line - 1] + col


def _line_col(node: ast.AST) -> tuple[int, int]:
    line = getattr(node, "lineno", None)
    col = getattr(node, "col_offset", None)
    if line is None or col is None:
        raise ValueError("AST node missing position information")
    return line, col


def _end_line_col(node: ast.AST) -> tuple[int, int]:
    line = getattr(node, "end_lineno", None)
    col = getattr(node, "end_col_offset", None)
    if line is None or col is None:
        raise ValueError("AST node missing end position information")
    return line, col


def _iter_function_nodes(tree: ast.Module) -> list[_FunctionNodeInfo]:
    found: list[_FunctionNodeInfo] = []

    def visit(node: ast.AST, class_stack: list[str]) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qualname = ".".join(class_stack + [node.name]) if class_stack else node.name
            found.append(_FunctionNodeInfo(qualname=qualname, node=node))
            return
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                visit(child, class_stack + [node.name])
            return

    for top in tree.body:
        visit(top, [])
    return found


def _collect_runtime_docs(module: types.ModuleType) -> dict[str, str]:
    docs: dict[str, str] = {}

    for name, obj in vars(module).items():
        if (
            inspect.isfunction(obj)
            and obj.__module__ == module.__name__
            and obj.__doc__ is not None
        ):
            docs[name] = obj.__doc__

        if inspect.isclass(obj) and obj.__module__ == module.__name__:
            for member_name, member in vars(obj).items():
                fn = member
                if isinstance(member, (staticmethod, classmethod)):
                    fn = member.__func__
                if inspect.isfunction(fn) and fn.__doc__ is not None:
                    docs[f"{name}.{member_name}"] = fn.__doc__

    return docs


def _decorator_matches(expr: ast.expr, patterns: tuple[str, ...]) -> bool:
    text = ast.unparse(expr)
    return any(pattern in text for pattern in patterns)


def _comment_block(block: str) -> str:
    lines = block.splitlines(keepends=True)
    commented: list[str] = []
    for line in lines:
        if not line.strip():
            commented.append(line)
            continue
        indent_len = len(line) - len(line.lstrip(" \t"))
        indent = line[:indent_len]
        content = line[indent_len:]
        if content.lstrip().startswith("#"):
            commented.append(line)
        else:
            commented.append(f"{indent}# {content}")
    return "".join(commented)


def _rewrite_source(
    source: str,
    docs_by_qualname: dict[str, str],
    *,
    decorator_action: DecoratorAction,
    decorator_patterns: tuple[str, ...],
) -> tuple[str, int, int]:
    tree = ast.parse(source)
    offsets = _line_offsets(source)
    edits: list[_Edit] = []
    updated_docs = 0
    decorator_changes = 0

    for info in _iter_function_nodes(tree):
        node = info.node
        doc = docs_by_qualname.get(info.qualname)
        if doc is None:
            continue

        doc_literal = repr(doc)
        if (
            node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)
        ):
            first_stmt_expr = node.body[0]
            start_line, start_col = _line_col(first_stmt_expr)
            end_line, end_col = _end_line_col(first_stmt_expr)
            start = _to_index(offsets, start_line, start_col)
            end = _to_index(offsets, end_line, end_col)
            replacement = (" " * start_col) + doc_literal
            edits.append(_Edit(start=start, end=end, replacement=replacement))
            updated_docs += 1
        elif node.body:
            first_stmt = cast(ast.stmt, node.body[0])
            first_line, first_col = _line_col(first_stmt)
            insert_at = _to_index(offsets, first_line, 0)
            indent = " " * first_col
            replacement = f"{indent}{doc_literal}\n"
            edits.append(_Edit(start=insert_at, end=insert_at, replacement=replacement))
            updated_docs += 1

        if decorator_action is DecoratorAction.KEEP:
            continue

        for dec in node.decorator_list:
            if not _decorator_matches(dec, decorator_patterns):
                continue
            dec_line, _ = _line_col(dec)
            dec_end_line, _ = _end_line_col(dec)
            start = _to_index(offsets, dec_line, 0)
            end = _to_index(offsets, dec_end_line + 1, 0)
            original = source[start:end]
            if decorator_action is DecoratorAction.COMMENT:
                replacement = _comment_block(original)
            elif decorator_action is DecoratorAction.DELETE:
                replacement = ""
            else:
                raise ValueError(
                    "decorator_action must be one of: "
                    f"{', '.join(VALID_DECORATOR_ACTIONS)}"
                )
            edits.append(_Edit(start=start, end=end, replacement=replacement))
            decorator_changes += 1

    rewritten = source
    for edit in sorted(edits, key=lambda item: item.start, reverse=True):
        rewritten = rewritten[: edit.start] + edit.replacement + rewritten[edit.end :]

    return rewritten, updated_docs, decorator_changes


def _load_module_from_path(path: pathlib.Path, module_name: str | None) -> types.ModuleType:
    name = module_name or f"docwarp_freeze_{path.stem}_{uuid.uuid4().hex[:8]}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def freeze_docstrings(
    path: str,
    *,
    module_name: str | None = None,
    decorator_action: DecoratorAction | str = DecoratorAction.COMMENT,
    decorator_patterns: str = DEFAULT_DECORATOR_PATTERNS_CSV,
    write: bool = True,
) -> dict[str, int | str]:
    """Freeze dynamic decorator-generated docstrings into source code.

    Args:
        path: Python source file path.
        module_name: Optional import name used while executing the file.
        decorator_action: One of keep/comment/delete constants for matched decorators.
        decorator_patterns: Comma-separated decorator-name fragments to match.
            Example: \"added,changed\" will match decorators containing these names.
        write: If False, only return stats without writing.
    """
    try:
        action = (
            decorator_action
            if isinstance(decorator_action, DecoratorAction)
            else DecoratorAction(decorator_action)
        )
    except ValueError as exc:
        raise ValueError(
            "decorator_action must be one of: "
            f"{', '.join(VALID_DECORATOR_ACTIONS)}"
        ) from exc

    file_path = pathlib.Path(path).resolve()
    source = file_path.read_text(encoding="utf-8")
    module = _load_module_from_path(file_path, module_name)
    docs = _collect_runtime_docs(module)
    patterns = tuple(part.strip() for part in decorator_patterns.split(",") if part.strip())

    rewritten, updated_docs, decorator_changes = _rewrite_source(
        source,
        docs,
        decorator_action=action,
        decorator_patterns=patterns,
    )

    if write and rewritten != source:
        file_path.write_text(rewritten, encoding="utf-8")

    return {
        "path": str(file_path),
        "updated_docs": updated_docs,
        "decorator_changes": decorator_changes,
        "written": int(write and rewritten != source),
    }


class FreezeCLI:
    def freeze(
        self,
        path: str,
        module_name: str | None = None,
        decorator_action: str = DecoratorAction.COMMENT.value,
        decorator_patterns: str = DEFAULT_DECORATOR_PATTERNS_CSV,
        write: bool = True,
    ) -> dict[str, int | str]:
        return freeze_docstrings(
            path,
            module_name=module_name,
            decorator_action=decorator_action,
            decorator_patterns=decorator_patterns,
            write=write,
        )


def main() -> None:
    fire.Fire(FreezeCLI)


if __name__ == "__main__":
    main()
