import warnings

from docwarp import APILifeCycle


def test_lifecycle_all_entries_in_version_section() -> None:
    api = APILifeCycle()

    @api.changed("2.0.0", "Changed")
    @api.added("1.0.0", "Added")
    def fn() -> None:
        """Summary."""

    assert fn.__doc__ is not None
    assert fn.__doc__.count("Version\n-------") == 1
    assert "2.0.0 : changed" in fn.__doc__
    assert "1.0.0 : added" in fn.__doc__
    assert fn.__doc__.index("2.0.0 : changed") < fn.__doc__.index("1.0.0 : added")


def test_lifecycle_dedupe() -> None:
    api = APILifeCycle()

    @api.added("1.0.0", "Added")
    @api.added("1.0.0", "Added")
    def fn() -> None:
        """Summary."""

    assert fn.__doc__ is not None
    assert fn.__doc__.count("1.0.0 : added") == 1


def test_deprecated_warns() -> None:
    api = APILifeCycle()

    @api.deprecated("3.0.0", "Use new_func", warn=True)
    def fn() -> str:
        """Summary."""
        return "ok"

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        value = fn()

    assert value == "ok"
    assert caught
    assert issubclass(caught[0].category, DeprecationWarning)
    assert "deprecated since version 3.0.0" in str(caught[0].message)
