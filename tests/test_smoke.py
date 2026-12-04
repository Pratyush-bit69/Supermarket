import collections
import importlib
import py_compile
import re
import sys
import types
from pathlib import Path
from unittest import mock

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
MAIN_PY = REPO_ROOT / "main.py"
KV_FILE = REPO_ROOT / "mainscreen.kv"
SCHEMA_SQL = REPO_ROOT / "schema.sql"


def _import_main_without_gui_or_db():
    """Import main.py with lightweight stubs for Kivy/KivyMD/MySQL to verify deferred DB connection."""
    stub_modules = {}

    # Track whether mysql.connector.connect is called at import time
    connect_mock = mock.MagicMock(side_effect=AssertionError("MySQL connect must not run at import time"))
    mc_mod = types.ModuleType("mysql.connector")
    mc_mod.connect = connect_mock
    mysql_pkg = types.ModuleType("mysql")
    mysql_pkg.connector = mc_mod
    stub_modules["mysql"] = mysql_pkg
    stub_modules["mysql.connector"] = mc_mod

    for name in (
        "kivy",
        "kivy.lang",
        "kivy.metrics",
        "kivy.properties",
        "kivymd",
        "kivymd.app",
        "kivymd.uix",
        "kivymd.uix.list",
        "kivymd.uix.menu",
        "kivymd.uix.pickers",
        "kivymd.uix.scrollview",
    ):
        stub_modules[name] = types.ModuleType(name)

    stub_modules["kivy.lang"].Builder = mock.MagicMock()
    stub_modules["kivy.metrics"].dp = lambda x: x
    stub_modules["kivy.properties"].ObjectProperty = lambda *a, **k: None
    stub_modules["kivy.properties"].StringProperty = lambda *a, **k: ""
    stub_modules["kivymd.app"].MDApp = type("MDApp", (), {})
    stub_modules["kivymd.uix.list"].OneLineIconListItem = type("OneLineIconListItem", (), {})
    stub_modules["kivymd.uix.menu"].MDDropdownMenu = mock.MagicMock()
    stub_modules["kivymd.uix.pickers"].MDDatePicker = mock.MagicMock()
    stub_modules["kivymd.uix.scrollview"].MDScrollView = type("MDScrollView", (), {})

    sys.modules.pop("main", None)
    with mock.patch.dict(sys.modules, stub_modules):
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        mod = importlib.import_module("main")
    assert connect_mock.call_count == 0
    return mod


def test_main_py_compiles():
    py_compile.compile(str(MAIN_PY), doraise=True)


def test_billing_auth_and_mapping_logic():
    main_mod = _import_main_without_gui_or_db()

    # Empty table max(id) guard
    assert main_mod.next_id_from_max([(None,)]) == 1
    assert main_mod.next_id_from_max([]) == 1
    assert main_mod.next_id_from_max([(5,)]) == 6

    # Supplier mapping aligns 1..8 sequentially
    assert [main_mod.SUPPLIER_ID_BY_INDEX[str(i)] for i in range(8)] == list(range(1, 9))

    # Billing logic
    assert main_mod.calculate_line_total(50.0, 3) == 150.0
    with pytest.raises(ValueError):
        main_mod.calculate_line_total(50.0, 0)
    assert main_mod.calculate_discounted_bill([100.0, 50.0], 10) == 135.0
    assert main_mod.calculate_discounted_bill([100.0], 0) == 100.0
    assert main_mod.calculate_discounted_bill([100.0], 150) == 0.0

    # Auth verification with constant-time compare and unset password check
    ok, msg = main_mod.verify_admin_credentials("admin", "secret", "admin", "")
    assert not ok
    assert "ADMIN_PASSWORD" in msg

    ok, _ = main_mod.verify_admin_credentials("admin", "wrong", "admin", "secret")
    assert not ok

    ok, _ = main_mod.verify_admin_credentials("admin", "secret", "admin", "secret")
    assert ok


def test_kv_sanity_and_security():
    kv_text = KV_FILE.read_text(encoding="utf-8")

    # No duplicate widget ids
    ids = re.findall(r"^\s*id\s*:\s*([A-Za-z0-9_]+)\s*$", kv_text, flags=re.MULTILINE)
    duplicates = [k for k, count in collections.Counter(ids).items() if count > 1]
    assert duplicates == [], f"Duplicate KV ids found: {duplicates}"

    # Drawer locked on login screen
    assert "enable_swiping: screen_manager.current != 'login'" in kv_text

    # IconListItem implements IconLeftWidget
    assert "IconLeftWidget:" in kv_text

    # No invalid icon property on MDRaisedButton
    lines = kv_text.splitlines()
    for idx, line in enumerate(lines):
        if line.strip() == "MDRaisedButton:":
            indent = len(line) - len(line.lstrip())
            j = idx + 1
            while j < len(lines):
                nxt = lines[j]
                if nxt.strip() and (len(nxt) - len(nxt.lstrip())) <= indent:
                    break
                assert not re.match(r"^\s*icon\s*:", nxt), f"Invalid icon prop on MDRaisedButton at line {j + 1}"
                j += 1

    # DisplayPromo and deletepromo Back buttons return to 'promo'
    for screen_name in ("DisplayPromo", "deletepromo"):
        m = re.search(rf'name:\s*"{screen_name}"(.*?)(?=\n\s*MDScreen:|\n\s*MDNavigationDrawer:|\Z)', kv_text, re.S)
        assert m, f"Missing screen {screen_name}"
        assert "root.screen_manager.current = 'promo'" in m.group(1)

    # Bill label is on-screen
    assert '"center_x": 0.5' in kv_text
    assert "1.2" not in kv_text

    # Schema SQL exists and defines all tables
    sql_text = SCHEMA_SQL.read_text(encoding="utf-8").lower()
    for table in ("department", "supplier", "employees", "customer", "product", "promo"):
        assert f"create table if not exists {table}" in sql_text
