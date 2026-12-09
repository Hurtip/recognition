import json
import shutil
import tempfile

from pathlib import Path
from html import escape
from urllib.parse import quote

from validate_registry import (
    validate_registry,
    load_json,
    REGISTRIES,
)


ROOT = Path(__file__).resolve().parents[1]

WEB = ROOT / "web"
SITE = ROOT / "site"
REGISTRY = ROOT / "registry"


def collect_records():
    records = []

    for filename in REGISTRIES:
        path = REGISTRY / filename

        data = load_json(path)

        records.extend(data["recognitions"])

    return sorted(
        records,
        key=lambda item: item["recognition_id"]
    )


def build_verification_page(directory, identifier):
    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    target = "../../?id=" + quote(identifier, safe="")
    target = escape(target, quote=True)

    html = f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport"
          content="width=device-width, initial-scale=1">

    <meta http-equiv="refresh"
          content="0; url={target}">

    <title>Hurtip Recognition</title>
</head>
<body>
    <p>
        <a href="{target}">
            Consultar reconhecimento oficial
        </a>
    </p>
</body>
</html>
'''

    (directory / "index.html").write_text(
        html,
        encoding="utf-8"
    )


def main():
    validate_registry(REGISTRY)

    records = collect_records()

    if SITE.is_symlink():
        raise ValueError(
            "O diretório site não pode ser um link simbólico"
        )

    with tempfile.TemporaryDirectory(
        dir=SITE.parent
    ) as temporary:

        staging = Path(temporary) / "site"

        shutil.copytree(WEB, staging)

        registry = {
            "schema_version": 1,
            "recognitions": records,
        }

        (staging / "registry.json").write_text(
            json.dumps(
                registry,
                ensure_ascii=False,
                indent=2
            ) + "\n",
            encoding="utf-8"
        )

        for record in records:
            identifier = record["recognition_id"]

            build_verification_page(
                staging / "verify" / identifier,
                identifier
            )

        (staging / ".nojekyll").touch()

        backup = Path(temporary) / "previous-site"

        if SITE.exists():
            SITE.rename(backup)

        try:
            staging.rename(SITE)

        except Exception:
            if backup.exists():
                backup.rename(SITE)

            raise

    print("[OK] Site estático gerado")
    print(f"[OK] Registros publicados no build: {len(records)}")
    print(f"[OK] Páginas de verificação: {len(records)}")
    print("[OK] Diretório: site/")


if __name__ == "__main__":
    main()
