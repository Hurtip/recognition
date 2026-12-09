import json
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch
from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

import generate_recognition as generator

from integrity import verify_manifest


class GenerationTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)

        self.output = Path(temporary.name)

        redirect = patch.object(
            generator, "OUTPUT", self.output
        )

        redirect.start()
        self.addCleanup(redirect.stop)

    def generate_model(self, model, pages):
        data = {
            "model": model,
            "recognition_id": "HTP-TEST-0001",
            "name": "Participante de teste",
            "username": "@test-user",
            "github_user_id": 1,
            "issued_at": "2026-12-08",
            "approved_by": "Ambiente de testes",
            "tribute": "Contribuicao relevante ao projeto.",
            "history": "Participacao no desenvolvimento coletivo.",
            "contribution": "Contribuicao experimental",
            "evidence": [
                "https://github.com/Hurtip/recognition"
            ]
        }

        if model == "genesis":
            history = json.loads(
                (ROOT / "assets/history/genesis.json")
                .read_text(encoding="utf-8")
            )

            recipient = history["recipient"]

            data.update({
                "recognition_id": history["recognition_id"],
                "name": recipient["public_name"],
                "username": "@" + recipient["github_username"],
                "github_user_id": recipient["github_user_id"],
                "evidence": [
                    history["contribution"]["url"]
                ]
            })

        generator.generate(data, demo=True)

        identifier = data["recognition_id"]

        destination = (
            self.output / "demo" / identifier
        )

        self.assertTrue(destination.is_dir())

        metadata = json.loads(
            (destination / "metadata.json")
            .read_text(encoding="utf-8")
        )

        self.assertIs(metadata["demo"], True)
        self.assertEqual(metadata["pages"], pages)
        self.assertEqual(metadata["model"], model)

        document = PdfReader(
            destination / f"{identifier}.pdf"
        )

        self.assertEqual(len(document.pages), pages)

        for page in document.pages:
            self.assertAlmostEqual(
                float(page.mediabox.width),
                841.89,
                delta=1
            )

            self.assertAlmostEqual(
                float(page.mediabox.height),
                595.28,
                delta=1
            )

        expected = {
            f"{identifier}.pdf",
            "front.pdf",
            "front.png"
        }

        if pages == 2:
            expected.update({
                "back.pdf",
                "back.png"
            })

        manifest = json.loads(
            (destination / "integrity.json")
            .read_text(encoding="utf-8")
        )

        self.assertEqual(
            set(manifest["files"]),
            expected
        )

        results = verify_manifest(
            destination,
            manifest
        )

        self.assertTrue(all(
            status == "valid"
            for status in results.values()
        ))

        for filename in expected:
            if filename.endswith(".png"):
                with Image.open(destination / filename) as image:
                    self.assertEqual(
                        image.size,
                        (3508, 2480)
                    )

            elif filename != f"{identifier}.pdf":
                side = PdfReader(destination / filename)

                self.assertEqual(len(side.pages), 1)

    def test_learning_silver(self):
        self.generate_model("learning-silver", 1)

    def test_legacy_silver(self):
        self.generate_model("legacy-silver", 1)

    def test_legacy_gold(self):
        self.generate_model("legacy-gold", 1)

    def test_legacy_diamond(self):
        self.generate_model("legacy-diamond", 2)

    def test_genesis(self):
        self.generate_model("genesis", 2)


if __name__ == "__main__":
    unittest.main()
