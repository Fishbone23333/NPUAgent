from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from retrieval.asset_index import build_asset_index, search_assets, tokenize


class AssetIndexTest(unittest.TestCase):
    def test_tokenize(self) -> None:
        self.assertIn("pass@4", tokenize("Pass@4 correctness"))
        self.assertIn("correctness", tokenize("Pass@4 correctness"))

    def test_build_asset_index(self) -> None:
        docs = build_asset_index(ROOT)

        self.assertGreaterEqual(len(docs), 10)
        self.assertTrue(any(doc.asset_type == "skill" for doc in docs))
        self.assertTrue(any(doc.asset_type == "prompt" for doc in docs))

    def test_search_assets(self) -> None:
        docs = build_asset_index(ROOT)
        results = search_assets(docs, "gelu activation correctness")

        self.assertTrue(results)
        self.assertTrue(any("t1_gelu" in item["path"] or "base_ops" in item["path"] for item in results))


if __name__ == "__main__":
    unittest.main()

