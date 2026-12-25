"""Gate only tests for optional, repository-local plug-in directories."""
from importlib import import_module
from pathlib import Path
from unittest import SkipTest


PLUGIN_ROOT = Path(__file__).resolve().parents[1] / "plugins"


def has_plugin(name):
    return (PLUGIN_ROOT / name).is_dir()


def require_plugin(name):
    if not has_plugin(name):
        raise SkipTest(f"Local plug-in not installed: {name}")


def optional_plugins(*names):
    # Missing dependencies or broken imports in installed plug-ins must fail.
    return [
        import_module("plugins." + name.replace("/", ".") + ".plugin").plugin
        for name in names if has_plugin(name)
    ]
