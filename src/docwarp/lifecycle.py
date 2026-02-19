from __future__ import annotations

import functools
import warnings
from collections.abc import Callable

from .core import DocWarp


class APILifeCycle(DocWarp):
    """DocWarp extension for API lifecycle metadata in Version section."""

    def added(
        self,
        version: str,
        message: str = "",
    ) -> Callable[[Callable[..., object]], Callable[..., object]]:
        return self._version_decorator("added", version, message)

    def changed(
        self,
        version: str,
        message: str = "",
    ) -> Callable[[Callable[..., object]], Callable[..., object]]:
        return self._version_decorator("changed", version, message)

    def deprecated(
        self,
        version: str,
        reason: str = "",
        *,
        warn: bool = True,
    ) -> Callable[[Callable[..., object]], Callable[..., object]]:
        return self._version_decorator("deprecated", version, reason, warn=warn)

    def _version_block(self, version: str, kind: str, message: str) -> str:
        message = (message or "").strip()
        header = f"{version} : {kind}"
        if not message:
            return header
        lines = [line.strip() for line in message.splitlines()]
        indented = "\n".join(f"    {line}" for line in lines)
        return f"{header}\n{indented}"

    def _version_decorator(
        self,
        kind: str,
        version: str,
        message: str,
        warn: bool = False,
    ) -> Callable[[Callable[..., object]], Callable[..., object]]:
        def decorator(func: Callable[..., object]) -> Callable[..., object]:
            target = func
            if kind == "deprecated" and warn:
                @functools.wraps(func)
                def wrapper(*args: object, **kwargs: object) -> object:
                    extra = f" {message}" if message else ""
                    warnings.warn(
                        f"{func.__name__} is deprecated since version {version}.{extra}",
                        DeprecationWarning,
                        stacklevel=2,
                    )
                    return func(*args, **kwargs)

                target = wrapper

            self.ensure_section("Version", "version")
            block = self._version_block(version, kind, message)
            return self._decorate(
                target,
                title="Version",
                key="version",
                block=block,
                prepend=True,
                dedupe=True,
            )

        return decorator
