import copy
import json
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

import build_site as builder

from validate_registry import expected_files


class SiteTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)

        self.directory = Path(temporary.name)
        self.registry = self.directory / "registry"
        self.site = self.directory / "site"

        self.registry.mkdir()

        for filename in builder.REGISTRIES:
            self.write_registry(filename, [])

        for name, value in (
            ("REGISTRY", self.registry),
            ("SITE", self.site)
        ):
            redirect = patch.object(
                builder, name, value
            )

            redirect.start()
            self.addCleanup(redirect.stop)

        self.record = {
            "recognition_id": "HTP-TEST-0001",
            "model": "learning-silver",
            "name": "Participante ficticio",
            "github_username": "test-user",
            "github_user_id": 1,
            "issued_at": "2026-12-08",
            "approved_by": "Ambiente de testes",
            "evidence": [
                "https://github.com/Hurtip/recognition"
            ],
            "status": "active",
            "integrity": {
                "algorithm": "sha256",
                "files": {}
            }
        }

        self.record["integrity"]["files"] = {
            filename: {
                "sha256": "a" * 64,
                "size_bytes": 100
            }
            for filename in expected_files(self.record)
        }

    def write_registry(self, filename, records):
        (self.registry / filename).write_text(
            json.dumps({
                "schema_version": 1,
                "recognitions": records
            }, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    def published_records(self):
        data = json.loads(
            (self.site / "registry.json")
            .read_text(encoding="utf-8")
        )

        self.assertEqual(data["schema_version"], 1)

        return data["recognitions"]

    def test_empty_site(self):
        builder.main()

        self.assertTrue(
            (self.site / "index.html").is_file()
        )

        self.assertEqual(
            self.published_records(),
            []
        )

    def test_required_assets(self):
        builder.main()

        for filename in (
            "index.html",
            "css/style.css",
            "js/verification.js",
            "registry.json",
            ".nojekyll"
        ):
            with self.subTest(filename=filename):
                self.assertTrue(
                    (self.site / filename).is_file()
                )

    def test_active_recognition(self):
        self.write_registry(
            "learning.json",
            [self.record]
        )

        builder.main()

        self.assertEqual(
            self.published_records(),
            [self.record]
        )

    def test_verification_route(self):
        self.write_registry(
            "learning.json",
            [self.record]
        )

        builder.main()

        page = (
            self.site
            / "verify"
            / self.record["recognition_id"]
            / "index.html"
        )

        self.assertTrue(page.is_file())

        content = page.read_text(encoding="utf-8")

        self.assertIn(
            "../../?id=HTP-TEST-0001",
            content
        )

    def test_revoked_recognition(self):
        self.record["status"] = "revoked"

        self.record["revocation"] = {
            "revoked_at": "2026-12-08",
            "reason": "Simulacao",
            "approved_by": "Ambiente de testes"
        }

        self.write_registry(
            "learning.json",
            [self.record]
        )

        builder.main()

        published = self.published_records()[0]

        self.assertEqual(
            published["status"],
            "revoked"
        )

        self.assertEqual(
            published["revocation"],
            self.record["revocation"]
        )

        self.assertEqual(
            published["integrity"],
            self.record["integrity"]
        )

    def test_public_hashes(self):
        self.write_registry(
            "learning.json",
            [self.record]
        )

        builder.main()

        published = self.published_records()[0]

        self.assertEqual(
            published["integrity"],
            self.record["integrity"]
        )

    def test_registry_preserved(self):
        self.write_registry(
            "learning.json",
            [self.record]
        )

        before = {
            path.name: path.read_bytes()
            for path in self.registry.glob("*.json")
        }

        builder.main()

        after = {
            path.name: path.read_bytes()
            for path in self.registry.glob("*.json")
        }

        self.assertEqual(before, after)

    def test_rebuild_removes_obsolete_routes(self):
        self.write_registry(
            "learning.json",
            [self.record]
        )

        builder.main()

        route = (
            self.site / "verify"
            / self.record["recognition_id"]
        )

        self.assertTrue(route.exists())

        self.write_registry("learning.json", [])

        builder.main()

        self.assertFalse(route.exists())
        self.assertEqual(self.published_records(), [])

    def test_invalid_registry_preserves_site(self):
        builder.main()

        original = (
            self.site / "registry.json"
        ).read_bytes()

        self.write_registry(
            "learning.json",
            [self.record, copy.deepcopy(self.record)]
        )

        with self.assertRaises(ValueError):
            builder.main()

        self.assertEqual(
            (self.site / "registry.json").read_bytes(),
            original
        )

    def test_redirect_escapes_html(self):
        directory = self.directory / "redirect"

        builder.build_verification_page(
            directory,
            '<script>alert("test")</script>'
        )

        content = (
            directory / "index.html"
        ).read_text(encoding="utf-8")

        self.assertNotIn("<script>", content)
        self.assertIn("%3Cscript%3E", content)

    def test_symbolic_link_rejected(self):
        target = self.directory / "protected"
        target.mkdir()

        marker = target / "preserve.txt"
        marker.write_text("original", encoding="utf-8")

        self.site.symlink_to(
            target,
            target_is_directory=True
        )

        with self.assertRaises(ValueError):
            builder.main()

        self.assertEqual(
            marker.read_text(encoding="utf-8"),
            "original"
        )


if __name__ == "__main__":
    unittest.main()
