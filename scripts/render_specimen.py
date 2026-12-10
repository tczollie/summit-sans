"""Render the official KTwo AI Labs Summit Sans type specimen poster (SVG + PNG)."""
import pathlib
import resvg_py

ROOT = pathlib.Path(r"C:\dev\summit-sans")
SPEC_DIR = ROOT / "specimen"
SPEC_DIR.mkdir(parents=True, exist_ok=True)

K2_PATH = (
    "M1141.5,774.1 730.8,8 347.3,500.4 193.1,730.1 90.6,730.1 "
    "376.5,304.1 423.4,365.1 451.4,329.2 374,228.8 8,774.1 "
    "216.6,774.1 378.5,532.8 560.1,774.1 615.2,774.1 406.2,496.4 "
    "724,88.4 1068,730.1 977.9,730.1 725.8,236.3 518.9,499.1 "
    "727.2,774.1ZM749.1,730.1 574.5,499.6 717.9,317.6 928.5,730.1Z"
)

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1280" viewBox="0 0 1920 1280">
  <rect width="1920" height="1280" fill="#05070A"/>
  <!-- Top KTwo AI Labs Survey Header -->
  <g transform="translate(96,68) scale(0.042)">
    <path fill="#F4F7FA" fill-rule="evenodd" d="{K2_PATH}"/>
  </g>
  <text x="160" y="96" font-family="Summit Sans" font-weight="700" font-size="26" fill="#F4F7FA" letter-spacing="1.5">KTWO AI LABS</text>
  <text x="1824" y="94" text-anchor="end" font-family="Summit Sans" font-weight="400" font-size="18" fill="#9AA5B3" letter-spacing="2.8">K2 · 8,611 M · TYPE SPECIMEN v1.0</text>
  <line x1="96" y1="128" x2="1824" y2="128" stroke="#242C36" stroke-width="1.5"/>

  <!-- Hero Display Cut -->
  <text x="96" y="176" font-family="Summit Sans" font-weight="400" font-size="16" fill="#7A8594" letter-spacing="3.0">SUMMIT SANS DISPLAY (800 · EXTENDED)</text>
  <text x="96" y="294" font-family="Summit Sans Display" font-weight="400" font-size="112" fill="#F4F7FA">SUMMIT SANS</text>
  <text x="96" y="394" font-family="Summit Sans Display" font-weight="400" font-size="82" fill="#C3CBD6">ANAMATI ONE · K2 8611M</text>
  <line x1="96" y1="436" x2="1824" y2="436" stroke="#1E242D" stroke-width="1"/>

  <!-- Bold Cut -->
  <text x="96" y="478" font-family="Summit Sans" font-weight="400" font-size="16" fill="#7A8594" letter-spacing="3.0">SUMMIT SANS BOLD (700 · HEADLINES &amp; TELEMETRY)</text>
  <text x="96" y="544" font-family="Summit Sans" font-weight="700" font-size="52" fill="#F4F7FA">ABCDEFGHIJKLMNOPQRSTUVWXYZ</text>
  <text x="96" y="610" font-family="Summit Sans" font-weight="700" font-size="48" fill="#DFE5EC">abcdefghijklmnopqrstuvwxyz</text>
  <text x="96" y="676" font-family="Summit Sans" font-weight="700" font-size="46" fill="#C3CBD6">0123456789  $0.12 / $0.40  14.3%  40.0%  -69.1</text>
  <line x1="96" y1="714" x2="1824" y2="714" stroke="#1E242D" stroke-width="1"/>

  <!-- Regular Cut -->
  <text x="96" y="756" font-family="Summit Sans" font-weight="400" font-size="16" fill="#7A8594" letter-spacing="3.0">SUMMIT SANS REGULAR (400 · SURVEY UI, TABLES &amp; BODY)</text>
  <text x="96" y="818" font-family="Summit Sans" font-weight="400" font-size="44" fill="#F4F7FA">ABCDEFGHIJKLMNOPQRSTUVWXYZ</text>
  <text x="96" y="878" font-family="Summit Sans" font-weight="400" font-size="44" fill="#DFE5EC">abcdefghijklmnopqrstuvwxyz</text>
  <text x="96" y="938" font-family="Summit Sans" font-weight="400" font-size="38" fill="#9AA5B3">0123456789 · () [] / - – — : ; , . ! ? @ # $ € % &amp; * + = ×</text>
  <line x1="96" y1="976" x2="1824" y2="976" stroke="#1E242D" stroke-width="1"/>

  <!-- Full Hungarian Language Coverage -->
  <text x="96" y="1018" font-family="Summit Sans" font-weight="400" font-size="16" fill="#7A8594" letter-spacing="3.0">FULL HUNGARIAN DIACRITICS (Á É Í Ó Ö Ő Ú Ü Ű)</text>
  <text x="96" y="1080" font-family="Summit Sans" font-weight="700" font-size="44" fill="#F4F7FA">Árvíztűrő tükörfúrógép · ÁÉÍÓÖŐÚÜŰ áéíóöőúüű</text>
  <text x="96" y="1136" font-family="Summit Sans" font-weight="400" font-size="30" fill="#C3CBD6">Kétségtelenül szép a helység — szállítmány, millióan, ügyekért felelős, alumínium.</text>

  <line x1="96" y1="1186" x2="1824" y2="1186" stroke="#242C36" stroke-width="1"/>
  <text x="96" y="1226" font-family="Summit Sans" font-weight="400" font-size="18" fill="#7A8594">SIL Open Font License 1.1 · Designed for KTwo AI Labs (ktwo.dev)</text>
  <text x="1824" y="1226" text-anchor="end" font-family="Summit Sans" font-weight="400" font-size="18" fill="#9AA5B3">github.com/tczollie/summit-sans</text>
</svg>
'''

(SPEC_DIR / "summit-sans-specimen.svg").write_text(svg, encoding="utf-8")
png = resvg_py.svg_to_bytes(
    svg_string=svg,
    width=1920,
    height=1280,
    font_dirs=[str(ROOT / "fonts" / "ttf")],
)
(SPEC_DIR / "summit-sans-specimen.png").write_bytes(png)
print("Rendered specimen:", len(png), "bytes")
