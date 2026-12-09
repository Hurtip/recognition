import sys
import tempfile
import unittest

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

from integrity import (
    calculate_sha256,
    build_manifest,
    verify_manifest,
)


class IntegrityTests(unittest.TestCase):

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)

        self.directory = Path(self.temporary.name)
        self.document = self.directory / "original.pdf"

        self.document.write_bytes(b"original-document")

        self.manifest = build_manifest(
            self.directory,
            "HTP-TEST-0001",
            demo=True
        )

    def test_sha256(self):
        self.document.write_bytes(b"abc")

        self.assertEqual(
            calculate_sha256(self.document),
            "ba7816bf8f01cfea414140de5dae2223"
            "b00361a396177a9cb410ff61f20015ad"
        )

    def test_original_document(self):
        results = verify_manifest(
            self.directory,
            self.manifest
        )

        self.assertEqual(
            results["original.pdf"],
            "valid"
        )

    def test_modified_document(self):
        self.document.write_bytes(b"modified-document")

        results = verify_manifest(
            self.directory,
            self.manifest
        )

        self.assertEqual(
            results["original.pdf"],
            "modified"
        )

    def test_same_size_modification(self):
        original = self.document.read_bytes()

        modified = bytes(
            [original[0] ^ 1]
        ) + original[1:]

        self.assertEqual(
            len(original),
            len(modified)
        )

        self.document.write_bytes(modified)

        results = verify_manifest(
            self.directory,
            self.manifest
        )

        self.assertEqual(
            results["original.pdf"],
            "modified"
        )

    def test_missing_document(self):
        self.document.unlink()

        results = verify_manifest(
            self.directory,
            self.manifest
        )

        self.assertEqual(
            results["original.pdf"],
            "missing"
        )

    def test_unregistered_document(self):
        extra = self.directory / "extra.pdf"

        extra.write_bytes(b"unregistered-document")

        results = verify_manifest(
            self.directory,
            self.manifest
        )

        self.assertEqual(
            results["extra.pdf"],
            "unregistered"
        )

    def test_manifest_identity(self):
        self.assertEqual(
            self.manifest["recognition_id"],
            "HTP-TEST-0001"
        )

        self.assertEqual(
            self.manifest["algorithm"],
            "sha256"
        )

        self.assertIs(
            self.manifest["demo"],
            True
        )


if __name__ == "__main__":
    unittest.main()
