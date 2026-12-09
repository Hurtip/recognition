from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "templates" / "legacy"

LEVELS = {
    "silver": {
        "label": "PRATA",
        "background": "#202832",
        "border": "#8493a5",
        "light": "#edf2f7",
        "metal": "#65758b",
        "accent": "#c2cedb",
    },
    "gold": {
        "label": "OURO",
        "background": "#302719",
        "border": "#94702e",
        "light": "#fff0b4",
        "metal": "#94702e",
        "accent": "#e5c36d",
    },
    "diamond": {
        "label": "DIAMANTE",
        "background": "#192c40",
        "border": "#58748e",
        "light": "#f2fcff",
        "metal": "#467da6",
        "accent": "#b9e6ff",
    },
}


def create_emblem(level):
    if level == "diamond":
        return """
        <g stroke="#e1f5ff" stroke-width="0.8">
          <path d="M0 -44L42 -17L0 47L-42 -17Z"
                fill="#85bddd"/>
          <path d="M0 -44L-18 -17H18Z"
                fill="#f2fcff"/>
          <path d="M-42 -17H-18L0 47Z"
                fill="#467da6"/>
          <path d="M42 -17H18L0 47Z"
                fill="#294b70"/>
          <path d="M-18 -17H18L0 47Z"
                fill="#b9e6ff"/>
          <path d="M0 -44L42 -17H18Z"
                fill="#83b6d6"/>
          <path d="M0 -44L-42 -17H-18Z"
                fill="#c4e7f7"/>
        </g>
        """

    return """
    <path d="M0 -46L40 -23V23L0 46L-40 23V-23Z"
          fill="url(#metal)"
          stroke="#ffffff"
          stroke-opacity="0.6"/>

    <path d="M0 -36L31 -18V18L0 36L-31 18V-18Z"
          fill="#141a22"
          stroke="url(#metal)"/>

    <text x="0" y="17"
          text-anchor="middle"
          font-size="46"
          font-weight="bold"
          fill="url(#metal)">H</text>
    """


def create_front(level, colors):
    emblem = create_emblem(level)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="297mm"
     height="210mm"
     viewBox="0 0 720 510"
     font-family="DejaVu Sans">

  <title>Legado Hurtip - {colors["label"]}</title>

  <defs>
    <radialGradient id="background">
      <stop offset="0%"
            stop-color="{colors["background"]}"/>
      <stop offset="100%"
            stop-color="#080c13"/>
    </radialGradient>

    <linearGradient id="metal"
                    x1="0%" y1="0%"
                    x2="100%" y2="100%">
      <stop offset="0%" stop-color="{colors["metal"]}"/>
      <stop offset="35%" stop-color="{colors["light"]}"/>
      <stop offset="65%" stop-color="{colors["metal"]}"/>
      <stop offset="100%" stop-color="{colors["accent"]}"/>
    </linearGradient>

    <pattern id="texture"
             width="24" height="24"
             patternUnits="userSpaceOnUse"
             patternTransform="rotate(45)">
      <path d="M0 0V24"
            stroke="{colors["accent"]}"
            stroke-opacity="0.045"/>
    </pattern>
  </defs>

  <rect width="720" height="510"
        fill="url(#background)"/>

  <rect width="720" height="510"
        fill="url(#texture)"/>

  <rect x="16" y="16"
        width="688" height="478"
        fill="none"
        stroke="{colors["border"]}"/>

  <path d="M16 55V16H55
           M665 16H704V55
           M16 455V494H55
           M665 494H704V455"
        fill="none"
        stroke="url(#metal)"
        stroke-width="2"/>

  <text x="360" y="48"
        text-anchor="middle"
        font-size="13"
        letter-spacing="8"
        fill="{colors["accent"]}">HURTIP</text>

  <g transform="translate(360 120)">
    <circle r="62"
            fill="none"
            stroke="{colors["border"]}"/>

    <circle r="55"
            fill="none"
            stroke="{colors["accent"]}"
            stroke-dasharray="1 5"/>

    {emblem}
  </g>

  <text x="360" y="205"
        text-anchor="middle"
        font-size="38"
        font-weight="bold"
        letter-spacing="6"
        fill="url(#metal)">LEGADO</text>

  <text x="360" y="229"
        text-anchor="middle"
        font-size="10"
        letter-spacing="6"
        fill="{colors["accent"]}">DISTINÇÃO {colors["label"]}</text>

  <path d="M180 246H540"
        stroke="{colors["border"]}"/>

  <path d="M360 242L364 246L360 250L356 246Z"
        fill="{colors["accent"]}"/>

  <text x="360" y="274"
        text-anchor="middle"
        font-size="12"
        fill="#b8c0cc">A Hurtip homenageia</text>

  <text x="360" y="312"
        text-anchor="middle"
        font-size="{{{{NAME_FONT_SIZE}}}}"
        font-weight="bold"
        fill="#f3f5f8">{{{{NAME}}}}</text>

  <text x="360" y="333"
        text-anchor="middle"
        font-size="12"
        fill="{colors["accent"]}">{{{{USERNAME}}}}</text>

  <text x="360" y="361"
        text-anchor="middle"
        font-size="13"
        fill="#d9dfe7">{{{{TRIBUTE_LINE_1}}}}</text>

  <text x="360" y="379"
        text-anchor="middle"
        font-size="13"
        fill="#d9dfe7">{{{{TRIBUTE_LINE_2}}}}</text>

  <text x="360" y="408"
        text-anchor="middle"
        font-size="11"
        font-style="italic"
        fill="{colors["accent"]}">Sua contribuição faz parte da nossa história.</text>

  <path d="M48 426H672"
        stroke="{colors["border"]}"/>

  <text x="48" y="443"
        font-size="8"
        letter-spacing="2"
        fill="{colors["accent"]}">REGISTRO OFICIAL</text>

  <text x="48" y="458"
        font-size="11"
        fill="#edf0f5">{{{{RECOGNITION_ID}}}}</text>

  <text x="48" y="472"
        font-size="9"
        fill="{colors["accent"]}">{{{{ISSUED_AT}}}}</text>

  <text x="360" y="447"
        text-anchor="middle"
        font-size="8"
        letter-spacing="2"
        fill="{colors["accent"]}">CONCEDIDO PELA ORGANIZAÇÃO</text>

  <text x="360" y="465"
        text-anchor="middle"
        font-size="15"
        font-weight="bold"
        letter-spacing="5"
        fill="url(#metal)">HURTIP</text>

  <g transform="translate(622 429)">
    {{{{QR_CODE}}}}
  </g>

  <text x="647" y="488"
        text-anchor="middle"
        font-size="6"
        fill="{colors["accent"]}">VERIFICAR</text>

  <text x="360" y="485"
        text-anchor="middle"
        font-size="7"
        letter-spacing="1"
        fill="{colors["accent"]}">A HURTIP É DO POVO. DE PESSOAS, PARA PESSOAS.</text>

</svg>
'''


def main():
    DESTINATION.mkdir(parents=True, exist_ok=True)

    for level, colors in LEVELS.items():
        path = DESTINATION / f"{level}.svg"

        path.write_text(
            create_front(level, colors),
            encoding="utf-8"
        )

        print(f"[OK] {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
