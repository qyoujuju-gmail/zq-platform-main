"""全局助手子应用导航路径"""
from types import SimpleNamespace

from ai_platform.assistant.tools.builtin.nav_path import (
    app_code_from_page,
    app_prefix_from_page,
    build_navigate_path,
    pick_app_code,
)
from ai_platform.assistant.tools.builtin.search_menus import _flatten_menus


def test_app_prefix_from_page():
    assert app_prefix_from_page({"page_path": "/app/crm/form-render/car"}) == "/app/crm"
    assert (
        app_prefix_from_page({"path": "/app-dev/crm/online-dev/form-manager"})
        == "/app-dev/crm"
    )
    assert app_prefix_from_page({"page_path": "/system/user"}) == ""
    assert app_code_from_page({"page_path": "/app/crm/x"}) == "crm"


def test_build_navigate_path_adds_sub_app_prefix():
    assert (
        build_navigate_path("/form-render/car", app_code="crm")
        == "/app/crm/form-render/car"
    )
    assert build_navigate_path("/system/user") == "/system/user"
    assert (
        build_navigate_path("/app/crm/form-render/car", app_code="other")
        == "/app/crm/form-render/car"
    )


def test_build_navigate_path_keeps_current_dev_prefix():
    page = {"page_path": "/app-dev/crm/dashboard"}
    assert (
        build_navigate_path("/form-render/car", app_code="crm", page=page)
        == "/app-dev/crm/form-render/car"
    )
    assert (
        build_navigate_path("/form-render/car", app_code="erp", page=page)
        == "/app/erp/form-render/car"
    )
    assert (
        build_navigate_path("/system/user", page=page) == "/app-dev/crm/system/user"
    )


def test_pick_app_code():
    assert pick_app_code(["crm"], current_code="") == "crm"
    assert pick_app_code([None, "crm"], current_code="crm") == "crm"
    assert pick_app_code([None], current_code="crm") == "crm"
    assert pick_app_code(["crm", "erp"], current_code="erp") == "erp"
    assert pick_app_code(["crm", "erp"], current_code="") == "crm"
    assert pick_app_code([None, None], current_code="") is None


def test_build_form_path_uses_form_app():
    from ai_platform.assistant.tools.builtin.open_page import _build_form_path

    assert (
        _build_form_path(form_code="car", mode="list", page={}, app_code="crm")
        == "/app/crm/form-render/car"
    )
    assert (
        _build_form_path(
            form_code="car",
            mode="add",
            page={"page_path": "/app-dev/crm/x"},
            app_code="crm",
        )
        == "/app-dev/crm/form-render/car/add"
    )
    assert (
        _build_form_path(
            form_code="car",
            mode="list",
            page={"page_path": "/app-dev/crm/x"},
            app_code="erp",
        )
        == "/app/erp/form-render/car"
    )


def test_flatten_menus_prefixes_sub_app_path():
    menus = [
        SimpleNamespace(
            id="1",
            path="/form-render/car",
            title="车辆管理",
            name="car",
            icon="",
            type="online_form",
            hideInMenu=False,
            is_deleted=False,
            application_id="app-1",
        ),
        SimpleNamespace(
            id="2",
            path="/system/user",
            title="用户管理",
            name="user",
            icon="",
            type="menu",
            hideInMenu=False,
            is_deleted=False,
            application_id=None,
        ),
    ]
    apps = {
        "app-1": SimpleNamespace(code="crm", name="CRM"),
    }
    items = _flatten_menus(menus, apps=apps, page={})
    by_id = {i["id"]: i for i in items}
    assert by_id["1"]["path"] == "/app/crm/form-render/car"
    assert by_id["1"]["app_code"] == "crm"
    assert by_id["1"]["literal_path"] == "/form-render/car"
    assert by_id["2"]["path"] == "/system/user"
    assert "app_code" not in by_id["2"]
