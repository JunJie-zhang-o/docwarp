from docwarp import DocWarp


def test_section_auto_register_when_not_strict() -> None:
    doc = DocWarp(strict_sections=False)

    @doc.section("Cli Examples", "tool run")
    def fn() -> None:
        """Summary.

        Returns
        -------
        None
        """

    assert fn.__doc__ is not None
    assert "Cli Examples" in fn.__doc__
    assert "tool run" in fn.__doc__


def test_strict_section_requires_registration() -> None:
    doc = DocWarp(strict_sections=True)

    try:
        @doc.section("Security", "high")
        def fn() -> None:
            """Summary."""
    except ValueError as exc:
        assert "not registered" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_parse_doc_sections_numpy() -> None:
    doc = DocWarp()
    content = """Summary line.

Parameters
----------
x : int
    value

Returns
-------
int
    result
"""
    sections = doc.parse_doc_sections(content, style="numpy")
    assert sections["__summary__"] == "Summary line."
    assert "Parameters" in sections
    assert "Returns" in sections


def test_get_has_section_case_insensitive() -> None:
    doc = DocWarp()
    content = """Summary.

Notes
-----
Something
"""
    assert doc.has_section(content, "notes") is True
    assert doc.get_section(content, "NOTES") == "Something"


def test_section_inserted_before_notes() -> None:
    doc = DocWarp()

    @doc.section("Security", "high")
    def fn() -> None:
        """Summary.

Notes
-----
existing
"""

    assert fn.__doc__ is not None
    assert fn.__doc__.index("Security") < fn.__doc__.index("Notes")
