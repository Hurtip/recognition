import argparse
import json
import re
import shutil
import tempfile

from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET

import cairosvg
import qrcode

from PIL import ImageFont
from pypdf import PdfReader, PdfWriter

from integrity import write_manifest, verify_manifest


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
OUTPUT = ROOT / "output"

VERIFY_BASE = "https://hurtip.github.io/recognition/verify"

FONT_DIRECTORY = Path(
    "/usr/share/fonts/truetype/dejavu"
)

MODELS = {
    "learning-silver": [
        ("learning/silver.svg", 64),
    ],
    "legacy-silver": [
        ("legacy/silver.svg", 50),
    ],
    "legacy-gold": [
        ("legacy/gold.svg", 50),
    ],
    "legacy-diamond": [
        ("legacy/diamond.svg", 50),
        ("legacy/diamond-back.svg", 60),
    ],
    "genesis": [
        ("genesis/front.svg", 48),
        ("genesis/back.svg", 50),
    ],
}

PLACEHOLDER = re.compile(r"\{\{([A-Z0-9_]+)\}\}")

ID_PATTERN = re.compile(r"HTP-[A-Z0-9-]{1,50}")

USERNAME_PATTERN = re.compile(
    r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?"
)


def validate_data(data):
    required = [
        "model",
        "recognition_id",
        "name",
        "username",
        "issued_at",
    ]

    for key in required:
        value = data.get(key)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Campo obrigatório inválido: {key}"
            )

    if data["model"] not in MODELS:
        raise ValueError("Modelo desconhecido")

    if not ID_PATTERN.fullmatch(data["recognition_id"]):
        raise ValueError("Identificador inválido")

    if not USERNAME_PATTERN.fullmatch(data["username"]):
        raise ValueError("Usuário GitHub inválido")

    if len(data["name"]) > 150:
        raise ValueError("Nome muito extenso")

    date.fromisoformat(data["issued_at"])

    if (
        data["model"] != "genesis"
        and data["recognition_id"].startswith("HTP-GEN-")
    ):
        raise ValueError("Prefixo reservado ao Gênese")

    if data["model"] == "genesis":
        if data["recognition_id"] != "HTP-GEN-0001":
            raise ValueError(
                "O Gênese possui um único identificador oficial"
            )

        if data["username"] != "@J9OOOO":
            raise ValueError(
                "O Gênese é reservado ao primeiro colaborador"
            )


def format_date(value):
    return date.fromisoformat(value).strftime("%d/%m/%Y")


def text_width(text, font_name, size):
    font = ImageFont.truetype(
        str(FONT_DIRECTORY / font_name),
        size * 4
    )

    return font.getlength(text) / 4


def fit_name(name, model):
    if model == "genesis":
        font_name = "DejaVuSerif.ttf"
        maximum_size = 49
        maximum_width = 600

    elif model == "learning-silver":
        font_name = "DejaVuSans-Bold.ttf"
        maximum_size = 40
        maximum_width = 700

    else:
        font_name = "DejaVuSans-Bold.ttf"
        maximum_size = 38
        maximum_width = 620

    for size in range(maximum_size, 17, -1):
        if text_width(name, font_name, size) <= maximum_width:
            return str(size)

    raise ValueError(
        "Nome não cabe no espaço disponível"
    )


def wrap_text(text, max_width, font_size, max_lines):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Texto obrigatório ausente")

    words = text.split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if text_width(
            candidate,
            "DejaVuSans.ttf",
            font_size
        ) <= max_width:
            current = candidate
        else:
            if not current:
                raise ValueError("Palavra muito extensa")

            lines.append(current)
            current = word

            if text_width(
                current,
                "DejaVuSans.ttf",
                font_size
            ) > max_width:
                raise ValueError("Palavra muito extensa")

    if current:
        lines.append(current)

    if len(lines) > max_lines:
        raise ValueError(
            f"Texto excede o limite de {max_lines} linhas"
        )

    return lines + [""] * (max_lines - len(lines))


def create_qr(url, size):
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        border=4
    )

    qr.add_data(url)
    qr.make(fit=True)

    matrix = qr.get_matrix()
    scale = size / len(matrix)

    modules = "".join(
        f"M{x} {y}h1v1h-1z"
        for y, row in enumerate(matrix)
        for x, dark in enumerate(row)
        if dark
    )

    return (
        f'<rect width="{size}" height="{size}" '
        f'fill="#ffffff"/>'
        f'<g transform="scale({scale})">'
        f'<path d="{modules}" fill="#000000"/>'
        f'</g>'
    )


def prepare_fields(data, demo):
    model = data["model"]

    fields = {
        "NAME": data["name"],
        "NAME_FONT_SIZE": fit_name(data["name"], model),
        "USERNAME": data["username"],
        "RECOGNITION_ID": data["recognition_id"],
        "ISSUED_AT": (
            "DEMONSTRAÇÃO"
            if demo
            else format_date(data["issued_at"])
        ),
    }

    if model.startswith("legacy-"):
        lines = wrap_text(
            data.get("tribute", ""),
            max_width=620,
            font_size=13,
            max_lines=2
        )

        fields["TRIBUTE_LINE_1"] = lines[0]
        fields["TRIBUTE_LINE_2"] = lines[1]

    if model == "legacy-diamond":
        lines = wrap_text(
            data.get("history", ""),
            max_width=620,
            font_size=14,
            max_lines=4
        )

        for index, line in enumerate(lines, start=1):
            fields[f"HISTORY_LINE_{index}"] = line

        fields["CONTRIBUTION"] = data.get(
            "contribution", ""
        )

        fields["APPROVED_BY"] = data.get(
            "approved_by", ""
        )

        if not fields["CONTRIBUTION"].strip():
            raise ValueError("Contribuição não informada")

        if not fields["APPROVED_BY"].strip():
            raise ValueError("Responsável não informado")

        if text_width(
            fields["CONTRIBUTION"],
            "DejaVuSans.ttf",
            13
        ) > 620:
            raise ValueError("Referência da contribuição muito extensa")

        if text_width(
            "Responsável: " + fields["APPROVED_BY"],
            "DejaVuSans.ttf",
            10
        ) > 540:
            raise ValueError("Nome do responsável muito extenso")

    if model == "genesis":
        fields["CONTRIBUTION_DATE"] = (
            "02 DE DEZEMBRO DE 2026"
        )

        fields["APPROVED_BY"] = data.get(
            "approved_by", ""
        )

        if not fields["APPROVED_BY"].strip():
            raise ValueError("Responsável não informado")

        if text_width(
            "Responsável: " + fields["APPROVED_BY"],
            "DejaVuSans.ttf",
            8
        ) > 245:
            raise ValueError("Nome do responsável muito extenso")

    return fields


def render_svg(template, fields, qr_size, url, demo):
    source = template.read_text(encoding="utf-8")

    def substitute(match):
        key = match.group(1)

        if key == "QR_CODE":
            return create_qr(url, qr_size)

        if key not in fields:
            raise ValueError(
                f"Campo desconhecido: {key}"
            )

        return escape(str(fields[key]), {
            '"': "&quot;",
            "'": "&apos;",
        })

    source = PLACEHOLDER.sub(substitute, source)

    if re.search(r"\{\{[^{}]+\}\}", source):
        raise ValueError("Campos não preenchidos")

    root = ET.fromstring(source)

    if root.attrib.get("width") != "297mm":
        raise ValueError("Largura inválida")

    if root.attrib.get("height") != "210mm":
        raise ValueError("Altura inválida")

    if demo:
        viewbox = root.attrib["viewBox"].split()
        width = float(viewbox[2])
        height = float(viewbox[3])

        watermark = (
            f'<text x="{width / 2}" y="{height / 2}" '
            f'transform="rotate(-25 {width / 2} {height / 2})" '
            'text-anchor="middle" '
            'font-family="DejaVu Sans" '
            'font-weight="bold" font-size="42" '
            'fill="#ffffff" opacity="0.16">'
            'DEMONSTRAÇÃO</text>'
        )

        source = source.replace(
            "</svg>",
            watermark + "\n</svg>"
        )

    ET.fromstring(source)

    return source.encode("utf-8")


def validate_pdf(path, expected_pages):
    reader = PdfReader(str(path))

    if len(reader.pages) != expected_pages:
        raise ValueError("Quantidade de páginas incorreta")

    for page in reader.pages:
        width = float(page.mediabox.width)
        height = float(page.mediabox.height)

        if abs(width - 841.89) > 1:
            raise ValueError("Largura PDF inválida")

        if abs(height - 595.28) > 1:
            raise ValueError("Altura PDF inválida")


def generate(data, demo=True):
    validate_data(data)

    model = data["model"]
    recognition_id = data["recognition_id"]

    fields = prepare_fields(data, demo)

    if demo:
        url = "https://example.com/recognition-preview"
        destination = OUTPUT / "demo" / recognition_id
    else:
        url = f"{VERIFY_BASE}/{recognition_id}/"
        destination = OUTPUT / "official" / recognition_id

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if destination.exists():
        raise FileExistsError(
            f"Diretório já existente: {destination}"
        )

    with tempfile.TemporaryDirectory(
        dir=destination.parent
    ) as temporary:

        temporary = Path(temporary)
        writer = PdfWriter()

        for index, (relative_path, qr_size) in enumerate(
            MODELS[model]
        ):
            side = "front" if index == 0 else "back"

            svg = render_svg(
                TEMPLATES / relative_path,
                fields,
                qr_size,
                url,
                demo
            )

            png_path = temporary / f"{side}.png"
            pdf_path = temporary / f"{side}.pdf"

            cairosvg.svg2png(
                bytestring=svg,
                write_to=str(png_path),
                output_width=3508,
                output_height=2480
            )

            cairosvg.svg2pdf(
                bytestring=svg,
                write_to=str(pdf_path)
            )

            validate_pdf(pdf_path, 1)

            writer.append(str(pdf_path))

        final_pdf = temporary / f"{recognition_id}.pdf"

        with final_pdf.open("wb") as file:
            writer.write(file)

        writer.close()

        validate_pdf(
            final_pdf,
            len(MODELS[model])
        )

        manifest = write_manifest(
            temporary,
            recognition_id,
            demo
        )

        integrity_results = verify_manifest(
            temporary,
            manifest
        )

        if not all(
            status == "valid"
            for status in integrity_results.values()
        ):
            raise ValueError(
                "Falha na validação de integridade"
            )

        metadata = {
            "integrity_algorithm": "sha256",
            "integrity_manifest": "integrity.json",
            "recognition_id": recognition_id,
            "model": model,
            "demo": demo,
            "verification_url": url,
            "pages": len(MODELS[model]),
        }

        (temporary / "metadata.json").write_text(
            json.dumps(
                metadata,
                ensure_ascii=False,
                indent=2
            ) + "\n",
            encoding="utf-8"
        )

        destination.mkdir()

        try:
            for file in temporary.iterdir():
                shutil.move(
                    str(file),
                    str(destination / file.name)
                )

        except Exception:
            shutil.rmtree(destination)
            raise

    print(f"[OK] Modelo: {model}")
    print(f"[OK] Identificador: {recognition_id}")
    print(f"[OK] Páginas: {len(MODELS[model])}")
    print(
        f"[OK] SHA-256: "
        f"{len(manifest['files'])} arquivos verificados"
    )
    if destination.is_relative_to(ROOT):
        display_path = destination.relative_to(ROOT)
    else:
        display_path = destination

    print(f"[OK] Arquivos: {display_path}")
    if demo:
        print("[AVISO] Documento demonstrativo, sem validade oficial")
    else:
        print("[AVISO] Emissão preparada, aguardando publicação")

    return destination


def main():
    parser = argparse.ArgumentParser(
        description="Hurtip Recognition Generator"
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Arquivo JSON com os dados"
    )

    args = parser.parse_args()

    try:
        data = json.loads(
            args.input.read_text(encoding="utf-8")
        )

        generate(data, demo=True)

    except Exception as error:
        parser.exit(1, f"[ERRO] {error}\n")


if __name__ == "__main__":
    main()
