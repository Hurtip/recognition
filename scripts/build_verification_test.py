import json
import shutil

from pathlib import Path

from pypdf import PdfWriter

from integrity import calculate_sha256
from build_site import build_verification_page


ROOT = Path(__file__).resolve().parents[1]

TEST_ROOT = ROOT / "output" / "verification-test"

SITE = TEST_ROOT / "site"
DOCUMENTS = TEST_ROOT / "documents"


def create_document(path, title):
    writer = PdfWriter()

    writer.add_blank_page(
        width=841.89,
        height=595.28
    )

    writer.add_metadata({
        "/Title": title,
        "/Author": "Hurtip Recognition - TESTE",
        "/Subject": "Documento fictício sem validade oficial"
    })

    with path.open("wb") as file:
        writer.write(file)

    writer.close()


def file_metadata(path):
    return {
        "sha256": calculate_sha256(path),
        "size_bytes": path.stat().st_size
    }


def create_record(identifier, document, status):
    record = {
        "recognition_id": identifier,
        "model": "learning-silver",
        "name": "Participante fictício",
        "github_username": "test-participant",
        "github_user_id": 1,
        "issued_at": "2026-12-08",
        "approved_by": "Ambiente de testes",
        "evidence": [
            "https://github.com/Hurtip/recognition"
        ],
        "status": status,
        "integrity": {
            "algorithm": "sha256",
            "files": {
                document.name: file_metadata(document)
            }
        }
    }

    if status == "revoked":
        record["revocation"] = {
            "revoked_at": "2026-12-08",
            "reason": "Simulação de revogação",
            "approved_by": "Ambiente de testes"
        }

    return record


def main():
    if TEST_ROOT.is_symlink():
        raise ValueError(
            "Diretório de testes inválido"
        )

    if SITE.exists() or DOCUMENTS.exists():
        raise FileExistsError(
            "Ambiente de testes já existente"
        )

    DOCUMENTS.mkdir(parents=True)

    shutil.copytree(ROOT / "web", SITE)

    original = DOCUMENTS / "original.pdf"
    modified = DOCUMENTS / "modified.pdf"
    revoked = DOCUMENTS / "revoked.pdf"

    create_document(
        original,
        "TESTE - Documento original"
    )

    create_document(
        revoked,
        "TESTE - Documento revogado"
    )

    shutil.copyfile(original, modified)

    # Alterar um byte sem modificar o tamanho.
    with modified.open("r+b") as file:
        file.seek(-1, 2)
        byte = file.read(1)
        file.seek(-1, 2)
        file.write(bytes([byte[0] ^ 1]))

    assert original.stat().st_size == modified.stat().st_size

    assert calculate_sha256(original) != calculate_sha256(modified)

    records = [
        create_record(
            "HTP-TEST-0001",
            original,
            "active"
        ),
        create_record(
            "HTP-TEST-0002",
            revoked,
            "revoked"
        )
    ]

    registry = {
        "schema_version": 1,
        "recognitions": records
    }

    (SITE / "registry.json").write_text(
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
            SITE / "verify" / identifier,
            identifier
        )

    # Identificar visualmente o ambiente de testes.
    index = SITE / "index.html"

    source = index.read_text(encoding="utf-8")

    banner = """
    <div style="
        padding: 12px;
        text-align: center;
        background: #6b421b;
        color: #ffffff;
        font-weight: bold;
    ">
        AMBIENTE DE TESTES — SEM VALIDADE OFICIAL
    </div>
    """

    if source.count("<body>") != 1:
        raise ValueError("Estrutura HTML inesperada")

    source = source.replace(
        "<body>",
        "<body>" + banner,
        1
    )

    index.write_text(source, encoding="utf-8")

    print("[OK] Documento original criado")
    print("[OK] Documento adulterado criado")
    print("[OK] Documento revogado criado")
    print("[OK] Hashes calculados")
    print("[OK] Registro fictício criado")
    print("[OK] Rotas individuais criadas")
    print("[OK] Registros oficiais preservados")
    print()
    print("Ambiente de testes disponível em:")
    print(TEST_ROOT.relative_to(ROOT))


if __name__ == "__main__":
    main()
