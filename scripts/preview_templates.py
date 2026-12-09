from pathlib import Path
from xml.sax.saxutils import escape
import re
import xml.etree.ElementTree as ET

import cairosvg
import qrcode


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
OUTPUT = ROOT / "output" / "previews"

MODELS = {
    "learning-silver": ("learning/silver.svg", 64),
    "legacy-silver": ("legacy/silver.svg", 50),
    "legacy-gold": ("legacy/gold.svg", 50),
    "legacy-diamond": ("legacy/diamond.svg", 50),
    "legacy-diamond-back": ("legacy/diamond-back.svg", 60),
    "genesis-front": ("genesis/front.svg", 48),
    "genesis-back": ("genesis/back.svg", 50),
}

FIELDS = {
    "NAME": "Nome do participante",
    "NAME_FONT_SIZE": "32",
    "USERNAME": "@participante",
    "RECOGNITION_ID": "HTP-DEMO-0001",
    "ISSUED_AT": "DEMONSTRAÇÃO",
    "APPROVED_BY": "João Vitor",

    "TRIBUTE_LINE_1":
        "Pela contribuição ao desenvolvimento da Hurtip,",

    "TRIBUTE_LINE_2":
        "fortalecendo o conhecimento e a construção coletiva.",

    "HISTORY_LINE_1":
        "Sua contribuição trouxe novas possibilidades ao projeto.",

    "HISTORY_LINE_2":
        "Seu conhecimento e dedicação fortaleceram nossa comunidade.",

    "HISTORY_LINE_3":
        "Reconhecemos sua participação na construção coletiva",

    "HISTORY_LINE_4":
        "e no desenvolvimento da Hurtip.",

    "CONTRIBUTION":
        "Hurtip/Hurtip - Pull Request de demonstração",

    "CONTRIBUTION_DATE":
        "02 DE DEZEMBRO DE 2026",
}

GENESIS_FIELDS = {
    "NAME": "J9§o",
    "NAME_FONT_SIZE": "49",
    "USERNAME": "@J9OOOO",
    "RECOGNITION_ID": "HTP-GEN-0001",
}


def create_qr(size):
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        border=4
    )

    qr.add_data("https://example.com/recognition-preview")
    qr.make(fit=True)

    matrix = qr.get_matrix()
    scale = size / len(matrix)

    modules = "".join(
        f'<rect x="{x}" y="{y}" width="1" height="1"/>'
        for y, row in enumerate(matrix)
        for x, dark in enumerate(row)
        if dark
    )

    return (
        f'<rect width="{size}" height="{size}" fill="#ffffff"/>'
        f'<g transform="scale({scale})" fill="#000000">'
        f'{modules}</g>'
    )


def render_preview(name, relative_path, qr_size):
    path = TEMPLATES / relative_path
    source = path.read_text(encoding="utf-8")

    fields = FIELDS.copy()

    if name.startswith("genesis-"):
        fields.update(GENESIS_FIELDS)

    def substitute(match):
        key = match.group(1)

        if key == "QR_CODE":
            return create_qr(qr_size)

        if key not in fields:
            raise ValueError(f"Campo desconhecido: {key}")

        return escape(str(fields[key]), {
            '"': "&quot;",
            "'": "&apos;"
        })

    source = re.sub(
        r"\{\{([A-Z0-9_]+)\}\}",
        substitute,
        source
    )

    if re.search(r"\{\{[^{}]+\}\}", source):
        raise ValueError("Existem campos não preenchidos")

    ET.fromstring(source)

    destination = OUTPUT / f"{name}.png"

    cairosvg.svg2png(
        bytestring=source.encode("utf-8"),
        write_to=str(destination),
        output_width=1684,
        output_height=1190
    )

    print(f"[OK] {destination.relative_to(ROOT)}")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    errors = 0

    for name, (path, qr_size) in MODELS.items():
        try:
            render_preview(name, path, qr_size)

        except Exception as error:
            errors += 1
            print(f"[ERRO] {name}: {error}")

    print()
    print(f"Prévias geradas: {len(MODELS) - errors}/{len(MODELS)}")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
