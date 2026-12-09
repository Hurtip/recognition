import argparse
import json
import os
import shutil
import tempfile

from pathlib import Path
from datetime import date

from generate_recognition import generate, validate_data
from integrity import verify_manifest

from validate_registry import (
    ROOT,
    SCHEMA,
    REGISTRIES,
    load_json,
    expected_files,
    validate_registry,
)

from jsonschema import Draft202012Validator, FormatChecker


REGISTRY = ROOT / "registry"
OFFICIAL = ROOT / "output" / "official"
HISTORY = ROOT / "assets" / "history" / "genesis.json"


def encode_json(data):
    return json.dumps(
        data,
        ensure_ascii=False,
        indent=2
    ) + "\n"


def registry_filename(model):
    for filename, models in REGISTRIES.items():
        if model in models:
            return filename

    raise ValueError("Modelo desconhecido")


def ensure_available(identifier):
    for filename in REGISTRIES:
        data = load_json(REGISTRY / filename)

        for record in data["recognitions"]:
            if record["recognition_id"] == identifier:
                raise ValueError(
                    f"Reconhecimento já registrado: {identifier}"
                )


def validate_identity(data):
    validate_data(data)

    if type(data.get("github_user_id")) is not int:
        raise ValueError("Identidade GitHub inválida")

    if data["github_user_id"] < 1:
        raise ValueError("Identidade GitHub inválida")

    approved_by = data.get("approved_by")

    if not isinstance(approved_by, str) or not approved_by.strip():
        raise ValueError("Responsável não informado")

    if data["issued_at"] != date.fromisoformat(
        data["issued_at"]
    ).isoformat():
        raise ValueError("Formato de data inválido")

    if date.fromisoformat(data["issued_at"]) > date.today():
        raise ValueError("Data de emissão futura")

    if data["model"] == "genesis":
        history = load_json(HISTORY)
        recipient = history["recipient"]

        if data["recognition_id"] != history["recognition_id"]:
            raise ValueError("Identificador histórico inválido")

        if data["github_user_id"] != recipient["github_user_id"]:
            raise ValueError("Identidade histórica inválida")

        if data["username"] != "@" + recipient["github_username"]:
            raise ValueError("Usuário histórico inválido")

        if data["name"] != recipient["public_name"]:
            raise ValueError("Nome público histórico inválido")

        if history["contribution"]["url"] not in data.get(
            "evidence", []
        ):
            raise ValueError("Evidência histórica ausente")


def create_record(data, files):
    return {
        "recognition_id": data["recognition_id"],
        "model": data["model"],
        "name": data["name"],
        "github_username": data["username"][1:],
        "github_user_id": data["github_user_id"],
        "issued_at": data["issued_at"],
        "approved_by": data["approved_by"],
        "evidence": data["evidence"],
        "status": "active",
        "integrity": {
            "algorithm": "sha256",
            "files": files,
        },
    }


def validate_candidate(record):
    filename = registry_filename(record["model"])

    with tempfile.TemporaryDirectory() as temporary:
        staging = Path(temporary) / "registry"

        shutil.copytree(REGISTRY, staging)

        path = staging / filename
        data = load_json(path)

        data["recognitions"].append(record)

        path.write_text(
            encode_json(data),
            encoding="utf-8"
        )

        validate_registry(staging)


def prepare(data):
    validate_registry()
    validate_identity(data)

    identifier = data["recognition_id"]

    ensure_available(identifier)

    # Validar os campos antes de gerar documentos.
    provisional = create_record(data, {})

    provisional["integrity"]["files"] = {
        filename: {
            "sha256": "0" * 64,
            "size_bytes": 1
        }
        for filename in expected_files(provisional)
    }

    validate_candidate(provisional)

    destination = generate(data, demo=False)

    manifest = load_json(destination / "integrity.json")

    if manifest.get("demo") is not False:
        raise ValueError("Manifesto demonstrativo não permitido")

    if manifest.get("recognition_id") != identifier:
        raise ValueError("Manifesto incompatível")

    record = create_record(data, manifest["files"])

    validate_candidate(record)

    with (destination / "record.json").open(
        "x", encoding="utf-8"
    ) as file:
        file.write(encode_json(record))

    print()
    print("[OK] Documentos preparados")
    print("[OK] Registro candidato validado")
    print("[OK] Registro oficial ainda não alterado")
    print(f"[OK] Diretório: {destination}")


def register(identifier):
    validate_registry()

    if not identifier.startswith("HTP-"):
        raise ValueError("Identificador inválido")

    import re

    if not re.fullmatch(r"HTP-[A-Z0-9-]{1,50}", identifier):
        raise ValueError("Identificador inválido")

    ensure_available(identifier)

    directory = OFFICIAL / identifier

    record = load_json(directory / "record.json")
    manifest = load_json(directory / "integrity.json")
    metadata = load_json(directory / "metadata.json")

    if record["recognition_id"] != identifier:
        raise ValueError("Identificador incompatível")

    if manifest.get("recognition_id") != identifier:
        raise ValueError("Manifesto incompatível")

    if metadata.get("recognition_id") != identifier:
        raise ValueError("Metadados incompatíveis")

    if manifest.get("demo") is not False:
        raise ValueError("Manifesto demonstrativo")

    if metadata.get("demo") is not False:
        raise ValueError("Documento demonstrativo")

    if metadata.get("model") != record["model"]:
        raise ValueError("Modelo incompatível")

    if record["status"] != "active":
        raise ValueError("Emissão deve iniciar como ativa")

    expected_url = (
        "https://hurtip.github.io/recognition/verify/"
        f"{identifier}/"
    )

    if metadata.get("verification_url") != expected_url:
        raise ValueError("Endereço de verificação inválido")

    if record["integrity"]["files"] != manifest["files"]:
        raise ValueError("Hashes incompatíveis")

    results = verify_manifest(directory, manifest)

    if not results or not all(
        status == "valid"
        for status in results.values()
    ):
        raise ValueError("Falha na integridade dos documentos")

    validate_candidate(record)

    filename = registry_filename(record["model"])
    path = REGISTRY / filename

    data = load_json(path)
    data["recognitions"].append(record)

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=REGISTRY,
            delete=False
        ) as file:
            temporary = Path(file.name)

            file.write(encode_json(data))
            file.flush()
            os.fsync(file.fileno())

        os.chmod(temporary, path.stat().st_mode & 0o777)
        os.replace(temporary, path)

    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()

    validate_registry()

    print("[OK] Reconhecimento registrado localmente")
    print("[OK] Integridade confirmada")
    print("[AVISO] Publicação no GitHub ainda pendente")


def main():
    parser = argparse.ArgumentParser(
        description="Hurtip Recognition - Emissão controlada"
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    preparation = commands.add_parser("prepare")
    preparation.add_argument("input", type=Path)

    registration = commands.add_parser("register")
    registration.add_argument("identifier")
    registration.add_argument(
        "--confirm",
        required=True
    )

    args = parser.parse_args()

    try:
        if args.command == "prepare":
            prepare(load_json(args.input))

        elif args.command == "register":
            if args.confirm != args.identifier:
                raise ValueError(
                    "Confirmação do identificador incompatível"
                )

            register(args.identifier)

    except Exception as error:
        parser.exit(1, f"[ERRO] {error}\n")


if __name__ == "__main__":
    main()
