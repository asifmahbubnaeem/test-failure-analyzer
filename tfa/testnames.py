"""Test ids from JUnit reports, whatever wrote them.

pytest writes classname "tests.test_suites.test_cart" (a dotted module) and name "test_x[chromium]".
Playwright Test (TypeScript/JavaScript) writes classname "delete-article.spec.ts" (a file) and name
"Delete Article › user can delete their own article". Both arrive as "classname::name".
"""

from __future__ import annotations

import re

JS_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
_PARAM = re.compile(r"\[.*\]$")


def split(test_id: str) -> tuple[str, str]:
    module, _, name = test_id.rpartition("::")
    return module, name


def is_js(module: str) -> bool:
    return module.endswith(JS_EXT)


def module_file(module: str) -> str:
    """The test's file, as a path relative to the tested code."""
    return module if is_js(module) else module.replace(".", "/") + ".py"


def module_basename(module: str) -> str:
    """'tests.test_suites.test_cart' -> 'test_cart.py'; 'e2e/cart.spec.ts' -> 'cart.spec.ts'."""
    return module.rsplit("/", 1)[-1] if is_js(module) else module.rsplit(".", 1)[-1] + ".py"


def short_module(module: str) -> str:
    """For short ids: 'test_cart' (pytest) or 'cart.spec.ts' (Playwright)."""
    return module.rsplit("/", 1)[-1] if is_js(module) else module.rsplit(".", 1)[-1]


def title(name: str) -> str:
    """The test's own title: the last part of a Playwright 'Describe › test' name, no [param]."""
    return _PARAM.sub("", re.split(r"\s+[›>]\s+", name)[-1]).strip()
