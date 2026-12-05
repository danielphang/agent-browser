"""#64: the integration scripts' scratch base must not depend on one user's or one session's path."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = [ROOT / "stealth-check" / "t_abx.py", ROOT / "stealth-check" / "t_profiles.py"]


def _it_base_default(script: Path) -> ast.expr:
    """The default argument of os.environ.get("ABX_IT_BASE", <default>) in the script."""
    for node in ast.walk(ast.parse(script.read_text())):
        if (isinstance(node, ast.Call) and len(node.args) == 2
                and isinstance(node.args[0], ast.Constant) and node.args[0].value == "ABX_IT_BASE"):
            return node.args[1]
    raise AssertionError(f"{script.name}: no os.environ.get('ABX_IT_BASE', ...) found")


def test_it_base_default_is_the_system_temp_dir():
    for script in SCRIPTS:
        default = _it_base_default(script)
        src = ast.unparse(default)
        assert not isinstance(default, ast.Constant), f"{script.name}: hard-coded ABX_IT_BASE default {src}"
        assert "tempfile.gettempdir()" in src and "abx-it" in src, f"{script.name}: default is {src}"
        assert "claude-" not in script.read_text() and "scratchpad" not in script.read_text(), script.name


def test_docs_list_both_integration_scripts():
    for doc in ("README.md", "DESIGN-abx.md"):
        text = (ROOT / doc).read_text()
        for script in SCRIPTS:
            assert f"stealth-check/{script.name}" in text, f"{doc} does not list {script.name}"
