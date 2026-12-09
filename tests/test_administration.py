import copy
import json
import sys
import tempfile
import unittest

from pathlib import Path
from datetime import date
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

import issue_recognition as issuance
import revoke_recognition as revocation
import generate_recognition as generator

from integrity import verify_manifest
from validate_registry import load_json, validate_registry


class AdministrationTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)

        self.directory = Path(temporary.name)
        self.registry = self.directory / "registry"
        self.output = self.directory / "output"
        self.official = self.output / "official"

        self.registry.mkdir()

        for filename in issuance.REGISTRIES:
            (self.registry / filename).write_text(
                json.dumps({
                    "schema_version": 1,
                    "recognitions": []
                }),
                encoding="utf-8"
            )

        patches = [
            patch.object(
                issuance, "REGISTRY", self.registry
            ),
            patch.object(
                issuance, "OFFICIAL", self.official
            ),
            patch.object(
                revocation, "REGISTRY", self.registry
            ),
            patch.object(
                generator, "OUTPUT", self.output
            ),
            patch.object(
                issuance,
                "validate_registry",
                side_effect=lambda directory=self.registry:
                    validate_registry(directory)
            )
        ]

        for item in patches:
            item.start()
            self.addCleanup(item.stop)

        self.data = {
            "model": "learning-silver",
            "recognition_id": "HTP-TEST-0001",
            "name": "Participante ficticio",
            "username": "@test-user",
            "github_user_id": 1,
            "issued_at": date.today().isoformat(),
            "approved_by": "Ambiente de testes",
            "evidence": [
                "https://github.com/Hurtip/recognition"
            ]
        }

        self.identifier = self.data["recognition_id"]

        self.destination = (
            self.official / self.identifier
        )

    def records(self):
        return load_json(
            self.registry / "learning.json"
        )["recognitions"]

    def test_prepare_without_registration(self):
        issuance.prepare(self.data)

        self.assertTrue(self.destination.exists())
        self.assertEqual(self.records(), [])

        metadata = load_json(
            self.destination / "metadata.json"
        )

        self.assertIs(metadata["demo"], False)
        self.assertEqual(metadata["pages"], 1)

        manifest = load_json(
            self.destination / "integrity.json"
        )

        results = verify_manifest(
            self.destination,
            manifest
        )

        self.assertEqual(len(results), 3)

        self.assertTrue(all(
            status == "valid"
            for status in results.values()
        ))

    def test_registration(self):
        issuance.prepare(self.data)
        issuance.register(self.identifier)

        records = self.records()

        self.assertEqual(len(records), 1)

        self.assertEqual(
            records[0]["recognition_id"],
            self.identifier
        )

        self.assertEqual(
            records[0]["status"],
            "active"
        )

    def test_duplicate_registration(self):
        issuance.prepare(self.data)
        issuance.register(self.identifier)

        with self.assertRaises(ValueError):
            issuance.register(self.identifier)

        self.assertEqual(len(self.records()), 1)

    def test_duplicate_preparation(self):
        issuance.prepare(self.data)

        with self.assertRaises(
            (ValueError, FileExistsError)
        ):
            issuance.prepare(self.data)

        self.assertEqual(self.records(), [])

    def test_modified_document_rejected(self):
        issuance.prepare(self.data)

        document = self.destination / "front.pdf"

        content = document.read_bytes()

        document.write_bytes(
            bytes([content[0] ^ 1]) + content[1:]
        )

        with self.assertRaises(ValueError):
            issuance.register(self.identifier)

        self.assertEqual(self.records(), [])

    def test_invalid_identity(self):
        self.data["github_user_id"] = 0

        with self.assertRaises(ValueError):
            issuance.prepare(self.data)

        self.assertFalse(self.destination.exists())

    def test_revocation_preserves_integrity(self):
        issuance.prepare(self.data)
        issuance.register(self.identifier)

        original = copy.deepcopy(self.records()[0])

        revocation.revoke(
            self.identifier,
            "Simulacao de revogacao",
            "Ambiente de testes"
        )

        updated = self.records()[0]

        self.assertEqual(updated["status"], "revoked")

        self.assertEqual(
            updated["integrity"],
            original["integrity"]
        )

        self.assertEqual(
            updated["recognition_id"],
            original["recognition_id"]
        )

        self.assertEqual(
            updated["issued_at"],
            original["issued_at"]
        )

    def test_duplicate_revocation(self):
        issuance.prepare(self.data)
        issuance.register(self.identifier)

        revocation.revoke(
            self.identifier,
            "Primeira revogacao",
            "Ambiente de testes"
        )

        with self.assertRaises(ValueError):
            revocation.revoke(
                self.identifier,
                "Segunda revogacao",
                "Ambiente de testes"
            )

    def test_unknown_revocation(self):
        with self.assertRaises(ValueError):
            revocation.revoke(
                "HTP-TEST-9999",
                "Simulacao",
                "Ambiente de testes"
            )

    def test_empty_revocation_reason(self):
        with self.assertRaises(ValueError):
            revocation.revoke(
                self.identifier,
                "",
                "Ambiente de testes"
            )


if __name__ == "__main__":
    unittest.main()
