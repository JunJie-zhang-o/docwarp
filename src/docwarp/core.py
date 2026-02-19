from __future__ import annotations

import re
import textwrap
from collections import OrderedDict
from collections.abc import Callable

from docstring_parser import DocstringStyle, compose, parse
from docstring_parser.numpydoc import NumpydocParser, Section

SectionMap = OrderedDict[str, str]


class DocWarp:
    """Base class for docstring parsing and section injection."""

    _AUTO_INSERT_BEFORE = ("Notes", "Examples", "References", "See Also")

    def __init__(
        self,
        sections: list[tuple[str, str]] | None = None,
        *,
        strict_sections: bool = False,
        style_default: str = "auto",
    ) -> None:
        self.strict_sections = strict_sections
        self.style_default = style_default
        self._parser = NumpydocParser()
        self._sections: dict[str, str] = {}
        self.register_section("Version", "version")
        for title, key in sections or []:
            self.register_section(title, key)

    def register_section(self, title: str, key: str) -> None:
        """Register a section title/key pair for the NumPy parser."""
        normalized = self._normalize_title(title)
        if normalized in self._sections:
            return
        self._parser.add_section(Section(title, key))
        self._sections[normalized] = key

    def ensure_section(self, title: str, key: str | None = None) -> str:
        """Ensure section exists and return its key."""
        normalized = self._normalize_title(title)
        existing_key = self._sections.get(normalized)
        if existing_key:
            return existing_key
        if key is None:
            if self.strict_sections:
                raise ValueError(f"Section '{title}' is not registered")
            key = self._make_key_from_title(title)
        self.register_section(title, key)
        return key

    def parse_doc_sections(self, doc: str | None, *, style: str = "auto") -> SectionMap:
        """Parse docstring into ordered section mapping.

        Returns an ``OrderedDict`` keyed by section title and optional ``__summary__``.
        """
        normalized_doc = self._normalize_doc(doc)
        if not normalized_doc:
            return OrderedDict()

        if style == "numpy" or (style == "auto" and self._looks_like_numpy(normalized_doc)):
            return self._parse_numpy_sections(normalized_doc)

        if style == "auto":
            return self._parse_with_docstring_parser(normalized_doc)

        raise ValueError(f"Unsupported style '{style}'")

    def get_section(self, doc: str | None, title: str) -> str | None:
        sections = self.parse_doc_sections(doc, style=self.style_default)
        wanted = self._normalize_title(title)
        for section_title, content in sections.items():
            if self._normalize_title(section_title) == wanted:
                return content
        return None

    def has_section(self, doc: str | None, title: str) -> bool:
        return self.get_section(doc, title) is not None

    def section(
        self,
        title: str,
        content: str,
        *,
        key: str | None = None,
        prepend: bool = False,
        dedupe: bool = True,
    ) -> Callable[[Callable[..., object]], Callable[..., object]]:
        """Decorator to inject custom section content."""

        def decorator(func: Callable[..., object]) -> Callable[..., object]:
            resolved_key = self._resolve_key_for_injection(title, key)
            return self._decorate(
                func,
                title=title,
                key=resolved_key,
                block=content,
                prepend=prepend,
                dedupe=dedupe,
            )

        return decorator

    def _decorate(
        self,
        func: Callable[..., object],
        *,
        title: str,
        key: str,
        block: str,
        prepend: bool,
        dedupe: bool,
    ) -> Callable[..., object]:
        """Protected extension point for subclass decorators."""
        self.ensure_section(title, key)
        normalized_doc = self._normalize_doc(func.__doc__)
        sections = self._parse_numpy_sections(normalized_doc)

        existing = self._find_section(sections, title)
        normalized_block = self._normalize_block(block)
        if existing is None:
            sections[title] = normalized_block
            sections = self._reorder_new_section(sections, title)
        else:
            merged = self._merge_blocks(
                existing[1],
                normalized_block,
                prepend=prepend,
                dedupe=dedupe,
            )
            sections[existing[0]] = merged

        func.__doc__ = self._render_sections_map(sections)
        return func

    def _merge_blocks(self, existing: str, block: str, *, prepend: bool, dedupe: bool) -> str:
        """Merge content blocks while optionally deduplicating."""
        existing_norm = self._normalize_block(existing)
        block_norm = self._normalize_block(block)
        if not existing_norm:
            return block_norm

        if dedupe and self._contains_block(existing_norm, block_norm):
            return existing_norm

        if prepend:
            return f"{block_norm}\n\n{existing_norm}"
        return f"{existing_norm}\n\n{block_norm}"

    def _format_section(self, title: str, body: str) -> str:
        """Format one NumPy-style section."""
        normalized_body = self._normalize_block(body)
        return f"{title}\n{'-' * len(title)}\n{normalized_body}"

    def _normalize_block(self, text: str) -> str:
        """Normalize indentation and trim surrounding blank lines."""
        cleaned = textwrap.dedent(text or "")
        return cleaned.strip("\n")

    def _make_key_from_title(self, title: str) -> str:
        key = re.sub(r"[^a-z0-9]+", "_", title.strip().lower())
        return key.strip("_") or "section"

    def _resolve_key_for_injection(self, title: str, key: str | None) -> str:
        normalized = self._normalize_title(title)
        existing_key = self._sections.get(normalized)
        if existing_key:
            return existing_key
        if key is not None:
            self.register_section(title, key)
            return key
        if self.strict_sections:
            raise ValueError(f"Section '{title}' is not registered")
        auto_key = self._make_key_from_title(title)
        self.register_section(title, auto_key)
        return auto_key

    def _normalize_doc(self, doc: str | None) -> str:
        if not doc:
            return ""
        return textwrap.dedent(doc).strip("\n")

    def _normalize_title(self, title: str) -> str:
        return title.strip().lower()

    def _looks_like_numpy(self, doc: str) -> bool:
        return re.search(r"(?m)^\S[^\n]*\n-{3,}\s*$", doc) is not None

    def _parse_numpy_sections(self, doc: str) -> SectionMap:
        result: SectionMap = OrderedDict()
        if not doc:
            return result

        lines = doc.splitlines()
        headers: list[tuple[int, str]] = []
        for i in range(len(lines) - 1):
            if lines[i].strip() and re.fullmatch(r"-{3,}\s*", lines[i + 1] or ""):
                headers.append((i, lines[i].strip()))

        if not headers:
            result["__summary__"] = doc
            return result

        first_header_line = headers[0][0]
        summary = "\n".join(lines[:first_header_line]).strip("\n")
        if summary:
            result["__summary__"] = summary

        for idx, (line_no, title) in enumerate(headers):
            content_start = line_no + 2
            content_end = headers[idx + 1][0] if idx + 1 < len(headers) else len(lines)
            content = "\n".join(lines[content_start:content_end]).strip("\n")
            result[title] = content

        return result

    def _parse_with_docstring_parser(self, doc: str) -> SectionMap:
        parsed = parse(doc, style=DocstringStyle.AUTO)
        _ = compose(parsed, style=DocstringStyle.AUTO)

        result: SectionMap = OrderedDict()
        summary_parts = [
            part for part in [parsed.short_description, parsed.long_description] if part
        ]
        if summary_parts:
            result["__summary__"] = "\n\n".join(summary_parts)

        if parsed.params:
            lines = []
            for item in parsed.params:
                name = item.arg_name or "arg"
                type_name = item.type_name or "Any"
                lines.append(f"{name} : {type_name}")
                if item.description:
                    lines.append(f"    {item.description}")
            result["Parameters"] = "\n".join(lines)

        if parsed.returns:
            ret = parsed.returns
            lines = [ret.type_name or "Any"]
            if ret.description:
                lines.append(f"    {ret.description}")
            result["Returns"] = "\n".join(lines)

        return result

    def _find_section(self, sections: SectionMap, title: str) -> tuple[str, str] | None:
        wanted = self._normalize_title(title)
        for current_title, content in sections.items():
            if self._normalize_title(current_title) == wanted:
                return current_title, content
        return None

    def _reorder_new_section(self, sections: SectionMap, inserted_title: str) -> SectionMap:
        anchors = {self._normalize_title(name) for name in self._AUTO_INSERT_BEFORE}
        items = list(sections.items())
        inserted_idx = next(i for i, item in enumerate(items) if item[0] == inserted_title)
        inserted = items.pop(inserted_idx)

        target_idx = None
        for i, (title, _) in enumerate(items):
            if self._normalize_title(title) in anchors:
                target_idx = i
                break

        if target_idx is None:
            items.append(inserted)
        else:
            items.insert(target_idx, inserted)

        return OrderedDict(items)

    def _contains_block(self, existing: str, block: str) -> bool:
        existing_parts = [part.strip() for part in re.split(r"\n\s*\n", existing) if part.strip()]
        candidate = block.strip()
        return candidate in existing_parts

    def _render_sections_map(self, sections: SectionMap) -> str:
        parts: list[str] = []

        summary = sections.get("__summary__", "").strip("\n")
        if summary:
            parts.append(summary)

        for title, body in sections.items():
            if title == "__summary__":
                continue
            parts.append(self._format_section(title, body))

        return "\n\n".join(parts).strip("\n")
