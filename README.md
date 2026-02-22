# docwarp

[中文说明](README.zh-CN.md)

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

print(run.__doc__)
```

Actual `run.__doc__` output (after decorators):

```text
Run command.

Returns
-------
None

Version
-------
1.0.0 : added
    Initial release

Cli Examples
------------
mycli run --help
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

## CLI: Freeze Dynamic Docs

Use Fire-based CLI to convert decorator-generated docstrings into static source docstrings.

```bash
docwarp-freeze freeze path/to/file.py --decorator_action=comment
```

Options and effects:
- `path` (required): Target Python source file to rewrite.
- `module_name` (optional): Import name used when loading the target module; use this when runtime imports rely on a specific module name.
- `decorator_action=comment|delete|keep`: What to do with matched decorators.
- `decorator_action=comment`: Keep decorators as commented lines (preserve history, disable runtime decorator execution).
- `decorator_action=delete`: Remove matched decorator lines entirely.
- `decorator_action=keep`: Keep decorators unchanged; only freeze generated docstrings into static literals.
- `decorator_patterns="added,changed,deprecated,section"`: Comma-separated substrings used to match decorator expressions. Example: `added,section` matches `@api.added(...)` and `@doc.section(...)`.
- `write=true|false`: Whether to write rewritten source back to file. `false` runs analysis/rewrite in memory and only returns stats.

CLI examples:

```bash
# Freeze docstrings and comment matched decorators
docwarp-freeze freeze demo.py --decorator_action=comment

# Freeze docstrings and delete only lifecycle decorators
docwarp-freeze freeze demo.py --decorator_action=delete --decorator_patterns=added,changed,deprecated

# Dry-run: do not write file, only return counters
docwarp-freeze freeze demo.py --write=false
```
