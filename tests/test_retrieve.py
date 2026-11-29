import unittest
from pathlib import Path

from tfa import history
from tfa.case import load
from tfa.retrieve import EmbeddingRetriever, HybridRetriever, KeywordRetriever, cosine, features, similarity
from tfa.signature import Signature, extract

V2 = Path(__file__).parent / "fixtures" / "cases_v2"


class SimilarityTests(unittest.TestCase):
    def test_identical_is_one(self):
        f = features(extract(load(V2 / "case-0103")))
        self.assertAlmostEqual(similarity(f, f), 1.0)

    def test_parts_empty_on_both_sides_are_skipped(self):
        a = features(Signature(tests=["t::a"], rerun="all failed again"))
        self.assertAlmostEqual(similarity(a, a), 1.0)

    def test_a_part_present_on_one_side_only_pulls_apart(self):
        base = Signature(tests=["t::a"], rerun="all failed again")
        with_errors = Signature(tests=["t::a"], rerun="all failed again", server_errors=["GET /x: all calls failed"])
        self.assertLess(similarity(features(base), features(with_errors)), 1.0)

    def test_a_long_test_list_does_not_drown_other_parts(self):
        many = [f"t::case_{i}" for i in range(15)]
        typo = Signature(tests=many, errors=["TimeoutError: Page.click: Timeout <n> exceeded."])
        outage = Signature(tests=many, errors=["TimeoutError: Page.click: Timeout <n> exceeded."],
                           server_errors=["GET /inventory.html: all calls failed"],
                           app_exceptions=["OperationalError: connection failed"])
        self.assertLess(similarity(features(typo), features(outage)), 0.6)


class RetrieverTests(unittest.TestCase):
    def setUp(self):
        self.records = history.build(V2)  # fixtures carry labels, so they can stand in for history

    def test_a_case_finds_itself_first(self):
        found = KeywordRetriever(self.records).search(extract(load(V2 / "case-0102")), k=2)
        self.assertEqual(found[0].record.record_id, "case-0102")
        self.assertGreater(found[0].score, found[1].score)

    def test_excluding_a_scenario_removes_it(self):
        scenario = next(r.scenario for r in self.records if r.record_id == "case-0102")
        found = KeywordRetriever(self.records).search(extract(load(V2 / "case-0102")), k=10, exclude_scenario=scenario)
        self.assertNotIn(scenario, {m.record.scenario for m in found})

    def test_resolution_text(self):
        r = next(r for r in self.records if r.record_id == "case-0026")
        self.assertTrue(r.resolution().startswith("product_bug: "))


class FakeEmbedder:
    """Bag-of-words vectors: similar text, similar vector. Records every call."""

    def __init__(self):
        self.calls = []

    def embed(self, texts, model=None):
        self.calls.append((list(texts), model))
        out = []
        for t in texts:
            v = [0.0] * 64
            for w in t.split():
                v[sum(map(ord, w)) % 64] += 1.0
            out.append(v)
        return out


class EmbeddingRetrieverTests(unittest.TestCase):
    def setUp(self):
        self.records = history.build(V2)
        self.fake = FakeEmbedder()

    def test_documents_embedded_once_with_prefixes(self):
        r = EmbeddingRetriever(self.records, self.fake, "nomic-embed-text")
        r.search(extract(load(V2 / "case-0103")))
        docs, model = self.fake.calls[0]
        self.assertEqual((len(docs), model), (len(self.records), "nomic-embed-text"))
        self.assertTrue(all(t.startswith("search_document: ") for t in docs))
        self.assertTrue(self.fake.calls[1][0][0].startswith("search_query: "))
        self.assertEqual(len(self.fake.calls), 2)

    def test_finds_itself_and_honours_exclusion(self):
        r = EmbeddingRetriever(self.records, self.fake)
        sig = extract(load(V2 / "case-0103"))
        self.assertEqual(r.search(sig, k=1)[0].record.record_id, "case-0103")
        scenario = next(x.scenario for x in self.records if x.record_id == "case-0103")
        self.assertNotIn(scenario, {m.record.scenario for m in r.search(sig, k=10, exclude_scenario=scenario)})

    def test_hybrid_is_the_mean_of_both(self):
        kw, em = KeywordRetriever(self.records), EmbeddingRetriever(self.records, self.fake)
        sig = extract(load(V2 / "case-0102"))
        h = {m.record.record_id: m.score for m in HybridRetriever(kw, em).search(sig, k=10)}
        k = {m.record.record_id: m.score for m in kw.search(sig, k=10)}
        e = {m.record.record_id: m.score for m in em.search(sig, k=10)}
        for rid in h:
            self.assertAlmostEqual(h[rid], (k[rid] + e[rid]) / 2)

    def test_cosine(self):
        self.assertAlmostEqual(cosine([1, 0], [1, 0]), 1.0)
        self.assertAlmostEqual(cosine([1, 0], [0, 1]), 0.0)
        self.assertEqual(cosine([0, 0], [1, 0]), 0.0)
