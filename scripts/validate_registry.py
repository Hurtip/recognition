import json
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema import FormatChecker


ROOT = Path(__file__).resolve().parents[1]

SCHEMA = ROOT / "schemas" / "recognition.schema.json"

REGISTRIES = {
    "learning.json": {
        "learning-silver",
    },
    "legacy.json": {
        "legacy-silver",
        "legacy-gold",
        "legacy-diamond",
    },
    "genesis.json": {
        "genesis",
    },
}


def load_json(path):
    def reject_duplicates(pairs):
        result = {}

        for key, value in pairs:
            if key in result:
                raise ValueError(
                    f"Chave JSON duplicada: {key}"
                )

            result[key] = value

        return result

    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=reject_duplicates
    )


def expected_files(record):
    recognition_id = record["recognition_id"]

    files = {
        f"{recognition_id}.pdf",
        "front.pdf",
        "front.png",
    }

    if record["model"] in {
        "legacy-diamond",
        "genesis",
    }:
        files.update({
            "back.pdf",
            "back.png",
        })

    return files


def validate_registry(registry_dir=ROOT / "registry"):
    schema = load_json(SCHEMA)

    Draft202012Validator.check_schema(schema)

    validator = Draft202012Validator(
        schema,
        format_checker=FormatChecker()
    )

    identifiers = set()
    total = 0

    for filename, allowed_models in REGISTRIES.items():
        path = registry_dir / filename

        data = load_json(path)

        validator.validate(data)

        records = data["recognitions"]

        if filename == "genesis.json" and len(records) > 1:
            raise ValueError(
                "O Gênese permite apenas um registro"
            )

        for record in records:
            recognition_id = record["recognition_id"]
            model = record["model"]

            if recognition_id in identifiers:
                raise ValueError(
                    f"Identificador duplicado: {recognition_id}"
                )

            if model not in allowed_models:
                raise ValueError(
                    f"Modelo incompatível com {filename}"
                )

            if model == "genesis":
                if recognition_id != "HTP-GEN-0001":
                    raise ValueError(
                        "Identificador Gênese inválido"
                    )

                history = load_json(
                    ROOT / "assets" / "history" / "genesis.json"
                )

                recipient = history["recipient"]

                if (
                    record["github_user_id"]
                    != recipient["github_user_id"]
                ):
                    raise ValueError(
                        "Identidade permanente do Gênese inválida"
                    )

                if (
                    history["contribution"]["url"]
                    not in record["evidence"]
                ):
                    raise ValueError(
                        "Evidência histórica do Gênese ausente"
                    )

            elif recognition_id.startswith("HTP-GEN-"):
                raise ValueError(
                    "Prefixo reservado ao Gênese"
                )

            registered_files = set(
                record["integrity"]["files"]
            )

            if registered_files != expected_files(record):
                raise ValueError(
                    f"Arquivos incompatíveis: {recognition_id}"
                )

            if record["status"] == "revoked":
                if (
                    record["revocation"]["revoked_at"]
                    < record["issued_at"]
                ):
                    raise ValueError(
                        "Revogação anterior à emissão"
                    )

            identifiers.add(recognition_id)
            total += 1

        print(
            f"[OK] {filename}: "
            f"{len(records)} reconhecimento(s)"
        )

    print()
    print(f"[OK] Total de registros: {total}")
    print("[OK] Nenhum identificador duplicado")
    print("[OK] Registros oficiais válidos")


def main():
    try:
        validate_registry()

    except Exception as error:
        print(f"[ERRO] {error}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
