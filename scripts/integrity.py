import hashlib
import hmac
import json
import re

from pathlib import Path


ALGORITHM = "sha256"

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".png",
}

HASH_PATTERN = re.compile(r"[a-f0-9]{64}")

BUFFER_SIZE = 1024 * 1024


def calculate_sha256(path):
    path = Path(path)

    digest = hashlib.sha256()

    with path.open("rb") as file:
        while chunk := file.read(BUFFER_SIZE):
            digest.update(chunk)

    return digest.hexdigest()


def build_manifest(directory, recognition_id, demo=True):
    directory = Path(directory)

    files = {}

    for path in sorted(directory.iterdir()):
        if path.is_symlink():
            raise ValueError(
                f"Link simbólico não permitido: {path.name}"
            )

        if not path.is_file():
            continue

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        files[path.name] = {
            "sha256": calculate_sha256(path),
            "size_bytes": path.stat().st_size,
        }

    if not files:
        raise ValueError(
            "Nenhum documento encontrado para verificação"
        )

    return {
        "schema_version": 1,
        "recognition_id": recognition_id,
        "algorithm": ALGORITHM,
        "demo": demo,
        "files": files,
    }


def write_manifest(directory, recognition_id, demo=True):
    directory = Path(directory)

    manifest = build_manifest(
        directory,
        recognition_id,
        demo
    )

    destination = directory / "integrity.json"

    with destination.open("x", encoding="utf-8") as file:
        json.dump(
            manifest,
            file,
            ensure_ascii=False,
            indent=2
        )

        file.write("\n")

    return manifest


def verify_file(path, expected_hash):
    if not isinstance(expected_hash, str):
        raise ValueError("Hash inválido")

    if not HASH_PATTERN.fullmatch(expected_hash):
        raise ValueError("Hash SHA-256 inválido")

    actual_hash = calculate_sha256(path)

    return hmac.compare_digest(
        actual_hash,
        expected_hash
    )


def verify_manifest(directory, manifest):
    directory = Path(directory)

    if manifest.get("schema_version") != 1:
        raise ValueError("Versão de manifesto incompatível")

    if manifest.get("algorithm") != ALGORITHM:
        raise ValueError("Algoritmo não suportado")

    files = manifest.get("files")

    if not isinstance(files, dict) or not files:
        raise ValueError("Manifesto sem documentos")

    results = {}

    for filename, metadata in files.items():
        if (
            Path(filename).name != filename
            or filename in {".", ".."}
            or "/" in filename
            or "\\" in filename
            or Path(filename).suffix.lower()
                not in SUPPORTED_EXTENSIONS
        ):
            raise ValueError(
                f"Nome de arquivo inválido: {filename}"
            )

        path = directory / filename

        if path.is_symlink():
            results[filename] = "invalid"
            continue

        if not path.is_file():
            results[filename] = "missing"
            continue

        if path.stat().st_size != metadata["size_bytes"]:
            results[filename] = "modified"
            continue

        if not verify_file(path, metadata["sha256"]):
            results[filename] = "modified"
            continue

        results[filename] = "valid"

    for path in directory.iterdir():
        if (
            path.suffix.lower() in SUPPORTED_EXTENSIONS
            and path.name not in files
        ):
            results[path.name] = "unregistered"

    return results
