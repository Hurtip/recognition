import argparse
import json
import os
import re
import shutil
import tempfile

from datetime import date
from pathlib import Path

from validate_registry import (
    ROOT,
    REGISTRIES,
    load_json,
    validate_registry,
)


REGISTRY = ROOT / "registry"


def revoke(identifier, reason, approved_by):
    validate_registry(REGISTRY)

    if not re.fullmatch(r"HTP-[A-Z0-9-]{1,50}", identifier):
        raise ValueError("Identificador inválido")

    reason = reason.strip()
    approved_by = approved_by.strip()

    if not reason:
        raise ValueError("Motivo obrigatório")

    if not approved_by:
        raise ValueError("Responsável obrigatório")

    for filename in REGISTRIES:
        path = REGISTRY / filename
        data = load_json(path)

        for record in data["recognitions"]:
            if record["recognition_id"] != identifier:
                continue

            if record["status"] == "revoked":
                raise ValueError(
                    "Reconhecimento já revogado"
                )

            revoked_at = date.today().isoformat()

            if revoked_at < record["issued_at"]:
                raise ValueError(
                    "Data de revogação inválida"
                )

            record["status"] = "revoked"

            record["revocation"] = {
                "revoked_at": revoked_at,
                "reason": reason,
                "approved_by": approved_by
            }

            content = json.dumps(
                data,
                ensure_ascii=False,
                indent=2
            ) + "\n"

            # Validar antes de modificar o registro.
            with tempfile.TemporaryDirectory() as temporary:
                staging = Path(temporary) / "registry"

                shutil.copytree(REGISTRY, staging)

                (staging / filename).write_text(
                    content,
                    encoding="utf-8"
                )

                validate_registry(staging)

            temporary_path = None

            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=REGISTRY,
                    delete=False
                ) as file:

                    temporary_path = Path(file.name)

                    file.write(content)
                    file.flush()

                    os.fsync(file.fileno())

                os.chmod(
                    temporary_path,
                    path.stat().st_mode & 0o777
                )

                os.replace(temporary_path, path)

            finally:
                if (
                    temporary_path is not None
                    and temporary_path.exists()
                ):
                    temporary_path.unlink()

            validate_registry(REGISTRY)

            print("[OK] Reconhecimento revogado")
            print(f"[OK] Identificador: {identifier}")
            print(f"[OK] Responsável: {approved_by}")
            print(f"[OK] Data: {revoked_at}")
            print("[OK] Hashes originais preservados")
            print("[OK] Histórico preservado")
            print("[AVISO] Publicação ainda pendente")

            return

    raise ValueError(
        "Reconhecimento não encontrado"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Hurtip Recognition - Revogação"
    )

    parser.add_argument("identifier")

    parser.add_argument(
        "--reason",
        required=True
    )

    parser.add_argument(
        "--approved-by",
        required=True
    )

    parser.add_argument(
        "--confirm",
        required=True
    )

    args = parser.parse_args()

    try:
        if args.confirm != args.identifier:
            raise ValueError(
                "Confirmação incompatível"
            )

        revoke(
            args.identifier,
            args.reason,
            args.approved_by
        )

    except Exception as error:
        parser.exit(1, f"[ERRO] {error}\n")


if __name__ == "__main__":
    main()
