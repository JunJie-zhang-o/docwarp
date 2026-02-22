from __future__ import annotations

import textwrap
from pathlib import Path

from docwarp.cli import freeze_docstrings


def _write_sample(path: Path) -> None:
    path.write_text(
        textwrap.dedent(
            """
            from docwarp import APILifeCycle

            api = APILifeCycle()


            @api.added("1.0.0", "Initial release")
            def sample():
                '''Summary.'''
                return None
            """
        ),
        encoding="utf-8",
    )


def test_freeze_comment_mode(tmp_path: Path) -> None:
    file_path = tmp_path / "demo_comment.py"
    _write_sample(file_path)

    result = freeze_docstrings(str(file_path), decorator_action="comment")
    content = file_path.read_text(encoding="utf-8")

    assert result["updated_docs"] == 1
    assert result["decorator_changes"] == 1
    assert "# @api.added" in content
    assert "Version\\n-------\\n1.0.0 : added" in content


def test_freeze_delete_mode(tmp_path: Path) -> None:
    file_path = tmp_path / "demo_delete.py"
    _write_sample(file_path)

    result = freeze_docstrings(str(file_path), decorator_action="delete")
    content = file_path.read_text(encoding="utf-8")

    assert result["updated_docs"] == 1
    assert result["decorator_changes"] == 1
    assert "@api.added" not in content
    assert "Version\\n-------\\n1.0.0 : added" in content
