# docwarp

`docwarp` is a lightweight Python library for dynamic docstring section injection.
It keeps NumPy-style section formatting and provides an extensible class-based decorator API.

## Highlights

- `DocWarp` base class for section registration, parsing, and injection
- `APILifeCycle(DocWarp)` for `Version` section decorators: `added`, `changed`, `deprecated`
- Extensible protected hooks so users can inherit and add custom decorators quickly
- Managed with `pdm`

## Install

```bash
pdm add docwarp
```

For development:

```bash
pdm install -d
```

## Quick Start

```python
from docwarp import DocWarp, APILifeCycle

doc = DocWarp(sections=[("Cli Examples", "cli")])
api = APILifeCycle()

@doc.section("Cli Examples", "mycli run --help")
@api.added("1.0.0", "Initial release")
def run() -> None:
    """Run command.

    Returns
    -------
    None
    """
```

## Inheritance Example

```python
from docwarp import DocWarp

class SecurityDoc(DocWarp):
    def security(self, level: str, note: str):
        block = f"{level}\n    {note}"
        return self.section("Security", block, key="security", prepend=True)
```

## Development

```bash
pdm run lint
pdm run typecheck
pdm run test
```

## Examples

```bash
pdm run python examples/basic_usage.py
pdm run python examples/pytest_compat_demo.py
```
