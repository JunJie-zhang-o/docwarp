# docwarp

[English README](README.md)

`docwarp` 是一个轻量级 Python 库，用于动态注入 docstring 分节内容。
它保持 NumPy 风格分节格式，并提供可扩展的类装饰器 API。

## 特性

- `DocWarp` 基类：支持分节注册、解析与注入
- `APILifeCycle(DocWarp)`：内置 `Version` 分节装饰器 `added`、`changed`、`deprecated`
- 提供可继承的受保护扩展点，便于快速添加自定义装饰器
- 使用 `pdm` 管理项目

## 安装

```bash
pdm add docwarp
```

开发环境安装：

```bash
pdm install -d
```

## 快速开始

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

`run.__doc__` 实际输出（装饰器生效后）：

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

## 继承扩展示例

```python
from docwarp import DocWarp

class SecurityDoc(DocWarp):
    def security(self, level: str, note: str):
        block = f"{level}\n    {note}"
        return self.section("Security", block, key="security", prepend=True)
```

## 开发

```bash
pdm run lint
pdm run typecheck
pdm run test
```

## 示例

```bash
pdm run python examples/basic_usage.py
pdm run python examples/pytest_compat_demo.py
```

## CLI：冻结动态文档

可以使用基于 Fire 的 CLI，把装饰器生成的动态 docstring 固化为源码中的静态 docstring。

```bash
docwarp-freeze freeze path/to/file.py --decorator_action=comment
```

参数与效果说明：
- `path`（必填）：要处理的 Python 源码文件路径。
- `module_name`（可选）：加载目标文件时使用的模块名；当运行时导入依赖特定模块名时可指定。
- `decorator_action=comment|delete|keep`：对匹配到的装饰器做什么处理。
- `decorator_action=comment`：将匹配装饰器注释掉（保留痕迹，同时避免运行时再次执行装饰器）。
- `decorator_action=delete`：直接删除匹配装饰器行。
- `decorator_action=keep`：保留装饰器不变，只把动态 docstring 固化为静态字符串。
- `decorator_patterns="added,changed,deprecated,section"`：逗号分隔的子串匹配规则。示例：`added,section` 会匹配 `@api.added(...)` 和 `@doc.section(...)`。
- `write=true|false`：是否把改写结果写回文件。`false` 仅执行内存改写并返回统计信息。

CLI 示例：

```bash
# 固化 docstring，并把匹配装饰器注释掉
docwarp-freeze freeze demo.py --decorator_action=comment

# 固化 docstring，并只删除生命周期相关装饰器
docwarp-freeze freeze demo.py --decorator_action=delete --decorator_patterns=added,changed,deprecated

# Dry-run：不写回文件，只看统计结果
docwarp-freeze freeze demo.py --write=false
```
