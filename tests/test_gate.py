import unittest

from tfa import gate
from tfa import memory as mem
from tfa.history import Record
from tfa.relevance import related_files, words
from tfa.retrieve import KeywordRetriever
from tfa.signature import Signature

LOCATOR_FIX = """diff --git a/suite/tests/pages/cart_page.py b/suite/tests/pages/cart_page.py
@@ -3,7 +3,7 @@ class CartPage:
-    CHECKOUT_BUTTON = "[data-test='checkout']"
+    CHECKOUT_BUTTON = "[data-test='checkout-button']"
diff --git a/shop/static/shop.css b/shop/static/shop.css
@@ -1,3 +1,3 @@
-.brand { font-weight: 700; font-size: 20px; }
+.brand { font-weight: 700; font-size: 20px; letter-spacing: 0.5px; }
"""
TEXT_FIX = """diff --git a/suite/tests/test_suites/test_checkout.py b/suite/tests/test_suites/test_checkout.py
@@ -40,7 +40,7 @@ def test_confirmation_screen_content(app):
-    assert "THANK YOU" in header
+    assert "ORDER PLACED" in header
diff --git a/docker-compose.yml b/docker-compose.yml
-# Local Postgres
+# Local Postgres for Lab Shop
"""


def sig(tests=("test_checkout::test_complete_purchase",), errors=("TimeoutError: Page.click: Timeout <n> exceeded.",),
        rerun="all failed again", files=(), server=(), related=()):
    return Signature(tests=sorted(tests), errors=list(errors), rerun=rerun, files=sorted(files),
                     server_errors=list(server), related_files=sorted(related))


class RelevanceTests(unittest.TestCase):
    def test_words_split_and_drop_generic(self):
        self.assertEqual(words("test_sort_by_priceHigh waitForPage CHECKOUT"), {"sort", "price", "high", "checkout"})

    def test_a_change_sharing_the_awaited_element_is_related_and_the_stylesheet_is_not(self):
        rel = related_files(["test_checkout::test_complete_purchase"], ["TimeoutError: Page.click"],
                            ["[data-test='checkout-button']"], LOCATOR_FIX)
        self.assertEqual(list(rel), ["suite/tests/pages/cart_page.py"])

    def test_the_failing_tests_own_file_is_related(self):
        rel = related_files(["test_checkout::test_confirmation_screen_content"], ["AssertionError"], [], TEXT_FIX)
        self.assertEqual(rel, {"suite/tests/test_suites/test_checkout.py": "failing test's own file"})

    def test_nothing_shared_means_nothing_related(self):
        self.assertEqual(related_files(["test_auth::test_login"], ["AssertionError"], [], TEXT_FIX), {})


class GateTests(unittest.TestCase):
    def test_cause_side(self):
        self.assertEqual(gate.cause_side(sig(related=["shop/app.py"])), "app")
        self.assertEqual(gate.cause_side(sig(related=["suite/tests/pages/cart_page.py"])), "test")
        self.assertEqual(gate.cause_side(sig(related=["shop/app.py", "tests/test_x.py"])), "both")
        self.assertIsNone(gate.cause_side(sig()))

    def test_a_near_miss_in_a_deciding_detail_is_not_a_repeat(self):
        now = sig(related=["shop/static/shop.js"])
        self.assertEqual(gate.mismatches(now, sig(related=["suite/tests/test_suites/test_catalog.py"])), ["cause side"])
        self.assertEqual(gate.mismatches(now, sig(related=["shop/static/shop.js"], rerun="all passed")), ["rerun"])
        self.assertEqual(gate.mismatches(now, sig(related=["shop/static/shop.js"], server=["GET /x: some calls failed"])),
                         ["server errors"])

    def test_an_unreadable_detail_never_removes(self):
        self.assertEqual(gate.mismatches(sig(rerun="unknown"), sig(rerun="all passed", related=["shop/app.py"])), [])


class MemoryGateTests(unittest.TestCase):
    def setUp(self):
        self.query = sig(related=["shop/static/shop.js"])
        repeat = Record("hist-repeat", sig(related=["shop/static/shop.js"]), "product_bug", "shop.js sorts wrong", "a")
        near_miss = Record("hist-near", sig(related=["suite/tests/test_suites/test_checkout.py"]), "test_bug",
                           "the test expected the wrong order", "b")
        self.retriever = KeywordRetriever([near_miss, repeat])

    def test_the_near_miss_is_set_aside_and_recorded_not_shown(self):
        m = mem.Memory(self.retriever)
        self.assertEqual([x.record.record_id for x in m.similar(self.query)], ["hist-repeat"])
        self.assertEqual([x.record.record_id for x in m.search(self.query)], ["hist-repeat"])
        self.assertEqual([(x.record.record_id, f) for x, f in m.gated(self.query)], [("hist-near", ["cause side"])])

    def test_without_the_gate_both_are_shown(self):
        m = mem.Memory(self.retriever, gate=False)
        self.assertEqual(sorted(x.record.record_id for x in m.similar(self.query)), ["hist-near", "hist-repeat"])
        self.assertEqual(m.gated(self.query), [])


if __name__ == "__main__":
    unittest.main()
