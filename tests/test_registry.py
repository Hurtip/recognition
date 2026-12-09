import copy
import json
import sys
import tempfile
import unittest

from jsonschema.exceptions import ValidationError

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

from validate_registry import (
    validate_registry,
    expected_files,
    load_json,
)


class RegistryTests(unittest.TestCase):

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)

        self.registry = Path(self.temporary.name)

        for filename in (
            "learning.json",
            "legacy.json",
            "genesis.json"
        ):
            self.write_registry(filename, [])

        self.record = {
            "recognition_id": "HTP-TEST-0001",
            "model": "learning-silver",
            "name": "Participante de teste",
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

        self.add_hashes(self.record)

    def write_registry(self, filename, records):
        (self.registry / filename).write_text(
            json.dumps({
                "schema_version": 1,
                "recognitions": records
            }, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    def add_hashes(self, record):
        record["integrity"]["files"] = {
            filename: {
                "sha256": "a" * 64,
                "size_bytes": 100
            }
            for filename in expected_files(record)
        }

    def genesis_record(self):
        history = load_json(
            ROOT / "assets/history/genesis.json"
        )

        recipient = history["recipient"]

        record = copy.deepcopy(self.record)

        record.update({
            "recognition_id": history["recognition_id"],
            "model": "genesis",
            "name": recipient["public_name"],
            "github_username": recipient["github_username"],
            "github_user_id": recipient["github_user_id"],
            "evidence": [
                history["contribution"]["url"]
            ]
        })

        self.add_hashes(record)

        return record

    def test_empty_registry(self):
        validate_registry(self.registry)

    def test_valid_learning(self):
        self.write_registry(
            "learning.json",
            [self.record]
        )

        validate_registry(self.registry)

    def test_valid_legacy(self):
        for model in (
            "legacy-silver",
            "legacy-gold",
            "legacy-diamond"
        ):
            with self.subTest(model=model):
                record = copy.deepcopy(self.record)
                record["model"] = model

                self.add_hashes(record)

                self.write_registry(
                    "legacy.json",
                    [record]
                )

                validate_registry(self.registry)

    def test_duplicate_identifier(self):
        self.write_registry(
            "learning.json",
            [self.record, self.record]
        )

        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_duplicate_across_registries(self):
        legacy = copy.deepcopy(self.record)
        legacy["model"] = "legacy-silver"

        self.add_hashes(legacy)

        self.write_registry(
            "learning.json",
            [self.record]
        )

        self.write_registry(
            "legacy.json",
            [legacy]
        )

        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_wrong_registry(self):
        self.write_registry(
            "legacy.json",
            [self.record]
        )

        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_missing_file_hash(self):
        del self.record["integrity"]["files"]["front.pdf"]

        self.write_registry(
            "learning.json",
            [self.record]
        )

        with self.assertRaises(ValidationError):
            validate_registry(self.registry)

    def test_valid_genesis(self):
        self.write_registry(
            "genesis.json",
            [self.genesis_record()]
        )

        validate_registry(self.registry)

    def test_genesis_duplicate(self):
        record = self.genesis_record()

        self.write_registry(
            "genesis.json",
            [record, record]
        )

        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_genesis_wrong_identity(self):
        record = self.genesis_record()

        record["github_user_id"] += 1

        self.write_registry(
            "genesis.json",
            [record]
        )

        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_genesis_wrong_evidence(self):
        record = self.genesis_record()

        record["evidence"] = [
            "https://github.com/Hurtip/recognition"
        ]

        self.write_registry(
            "genesis.json",
            [record]
        )

        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_genesis_reserved_identifier(self):
        self.record["recognition_id"] = "HTP-GEN-0001"

        self.add_hashes(self.record)

        self.write_registry(
            "learning.json",
            [self.record]
        )

        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_valid_revocation(self):
        self.record["status"] = "revoked"

        self.record["revocation"] = {
            "revoked_at": "2026-12-08",
            "reason": "Simulacao de teste",
            "approved_by": "Ambiente de testes"
        }

        self.write_registry(
            "learning.json",
            [self.record]
        )

        validate_registry(self.registry)

    def test_invalid_revocation_date(self):
        self.record["status"] = "revoked"

        self.record["revocation"] = {
            "revoked_at": "2026-12-07",
            "reason": "Simulacao de teste",
            "approved_by": "Ambiente de testes"
        }

        self.write_registry(
            "learning.json",
            [self.record]
        )

        with self.assertRaises(ValueError):
            validate_registry(self.registry)


if __name__ == "__main__":
    unittest.main()
