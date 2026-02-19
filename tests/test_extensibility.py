from collections.abc import Callable

from docwarp import APILifeCycle, DocWarp


class SecurityDoc(DocWarp):
    def security(
        self,
        level: str,
        note: str,
    ) -> Callable[[Callable[..., object]], Callable[..., object]]:
        block = f"{level}\n    {note}"
        return self.section("Security", block, key="security", prepend=True)


class ExperimentalLifeCycle(APILifeCycle):
    def experimental(
        self,
        version: str,
        note: str,
    ) -> Callable[[Callable[..., object]], Callable[..., object]]:
        block = self._version_block(version, "experimental", note)

        def decorator(func: Callable[..., object]) -> Callable[..., object]:
            self.ensure_section("Version", "version")
            return self._decorate(
                func,
                title="Version",
                key="version",
                block=block,
                prepend=True,
                dedupe=True,
            )

        return decorator


def test_custom_subclass_injects_custom_section() -> None:
    sec = SecurityDoc()

    @sec.security("high", "validated")
    def fn() -> None:
        """Summary."""

    assert fn.__doc__ is not None
    assert "Security" in fn.__doc__
    assert "high" in fn.__doc__


def test_subclass_extends_lifecycle() -> None:
    life = ExperimentalLifeCycle()

    @life.experimental("2.2.0", "feature flag")
    def fn() -> None:
        """Summary."""

    assert fn.__doc__ is not None
    assert "Version" in fn.__doc__
    assert "2.2.0 : experimental" in fn.__doc__
