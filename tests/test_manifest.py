import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from core.manifest import (  # noqa: E402
    compute_paths_sha256,
    extract_ast_metrics,
    get_manifest_path,
    is_stage_fresh,
    load_manifest,
    record_stage,
    resolve_corpus,
)


class ManifestTests(unittest.TestCase):
    def test_resolve_corpus_aliases(self):
        self.assertEqual(resolve_corpus("samhita"), ("samhita", "samhita"))
        self.assertEqual(resolve_corpus("collection"), ("collections", "collections"))
        self.assertEqual(resolve_corpus("purvarchikam"), ("purvarchikam", "Rik"))
        self.assertEqual(resolve_corpus("kpully"), ("kpully", "samhita"))
        self.assertEqual(resolve_corpus("samhita_aranyakam"), ("samhita_aranyakam", "samhita_aranyakam"))
        self.assertEqual(resolve_corpus("bhashyam"), ("bhashyam", "bhashyam"))

    def test_record_stage_idempotent_and_freshness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f1 = root / "sample.txt"
            f1.write_text("ॐ", encoding="utf-8")
            h1 = compute_paths_sha256([f1], repo_root=root)

            # Simulate legacy manifest with bloated artifacts list -> gets upgraded cleanly
            mpath = get_manifest_path("aaranam", repo_root=root)
            mpath.parent.mkdir(parents=True, exist_ok=True)
            mpath.write_text(
                json.dumps({"corpus": "aaranam", "artifacts": {"01_input": [{"name": "x"}]}, "timestamp": "old"}),
                encoding="utf-8",
            )

            _, wrote1 = record_stage(
                "aaranam",
                "ingest",
                hashes={"input_sha256": h1},
                metrics={"pathas": 6, "khandas": 25, "samas": 154},
                extra={"input": "sample.txt"},
                repo_root=root,
            )
            self.assertTrue(wrote1)
            data = load_manifest("aaranam", repo_root=root)
            self.assertNotIn("artifacts", data)
            self.assertNotIn("timestamp", data)
            self.assertTrue(is_stage_fresh("aaranam", "ingest", {"input_sha256": h1}, repo_root=root))

            # Repeat with identical payload -> no write, preserves timestamp
            first_at = data["stages"]["ingest"]["at"]
            _, wrote2 = record_stage(
                "aaranam",
                "ingest",
                hashes={"input_sha256": h1},
                metrics={"pathas": 6, "khandas": 25, "samas": 154},
                extra={"input": "sample.txt"},
                repo_root=root,
            )
            self.assertFalse(wrote2)
            self.assertEqual(load_manifest("aaranam", repo_root=root)["stages"]["ingest"]["at"], first_at)

            # Different hash -> stale check fails, re-recording writes updated hash
            self.assertFalse(is_stage_fresh("aaranam", "ingest", {"input_sha256": "deadbeef"}, repo_root=root))
            _, wrote3 = record_stage(
                "aaranam",
                "ingest",
                hashes={"input_sha256": "deadbeef"},
                repo_root=root,
            )
            self.assertTrue(wrote3)

    def test_extract_ast_metrics(self):
        sample_ast = {
            "supersection": {
                "supersection_1": {
                    "sections": {
                        "section_1": {
                            "subsections": {
                                "sub_1": {"corrected-mantra_sets": [{"corrected-mantra": "ओम्॥ १॥"}]},
                                "sub_2": {"corrected-mantra_sets": [{"corrected-mantra": "अग्ने॥ २॥"}]},
                            }
                        }
                    }
                }
            }
        }
        m = extract_ast_metrics(sample_ast)
        self.assertEqual(m, {"pathas": 1, "khandas": 1, "samas": 2})


if __name__ == "__main__":
    unittest.main()
