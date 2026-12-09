import argparse
import json

from pathlib import Path

from integrity import verify_manifest


STATUS_LABELS = {
    "valid": "[OK] Íntegro",
    "modified": "[ERRO] Modificado",
    "missing": "[ERRO] Ausente",
    "invalid": "[ERRO] Arquivo inválido",
    "unregistered": "[ERRO] Não registrado",
}


def main():
    parser = argparse.ArgumentParser(
        description="Hurtip Recognition Integrity Verification"
    )

    parser.add_argument(
        "directory",
        type=Path,
        help="Diretório dos documentos"
    )

    parser.add_argument(
        "--manifest",
        type=Path,
        help="Manifesto de referência confiável"
    )

    args = parser.parse_args()

    directory = args.directory

    manifest_path = (
        args.manifest
        or directory / "integrity.json"
    )

    try:
        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        results = verify_manifest(
            directory,
            manifest
        )

        print("HURTIP RECOGNITION")
        print("Verificação de integridade")
        print()

        print(
            f"Identificador: "
            f"{manifest['recognition_id']}"
        )

        print("Algoritmo: SHA-256")
        print()

        for filename, status in results.items():
            print(
                f"{STATUS_LABELS[status]}: {filename}"
            )

        valid = sum(
            status == "valid"
            for status in results.values()
        )

        print()
        print(
            f"Arquivos íntegros: {valid}/{len(results)}"
        )

        if manifest.get("demo"):
            print("[AVISO] Registro demonstrativo")

        print(
            "[INFO] Integridade relativa ao manifesto informado."
        )

        return 0 if valid == len(results) else 1

    except Exception as error:
        print(f"[ERRO] {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
