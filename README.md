# Summit Sans

**Summit Sans** is a bespoke brutalist alpine geometric typeface crafted for **[KTwo AI Labs](https://ktwo.dev)** — inspired by **K2 (8,611 m, the Savage Mountain)**, the geometric `K2` lockup, and high-altitude topographic survey sheets.

![Summit Sans Type Specimen](specimen/summit-sans-specimen.png)

## Cuts Included

| Cut | Family Name | Weight | Character | Formats |
| :--- | :--- | :---: | :--- | :--- |
| **Summit Sans Display** | `Summit Sans Display` | `800` | Wide, monolithic K2 headline & wordmark cut | `.ttf`, `.woff2` |
| **Summit Sans Bold** | `Summit Sans` | `700` | Sharp architectural bold for telemetry & titles | `.ttf`, `.woff2` |
| **Summit Sans Regular** | `Summit Sans` | `400` | Crisp geometric alpine sans for UI, tables & prose | `.ttf`, `.woff2` |

## Key Features

- **45° Chiseled Granite Chamfers:** Monolithic octagonal bowls inspired by K2's fractured rock facets and the `ktwo-lockup.svg` geometric `2`.
- **K2 Ridge Diagonals:** Flat-crested peaks on `A`, `M`, `N`, `V`, `W`, and sharp interlocking spurs on `K` and `R`.
- **Tabular Numerals (`0–9`):** Uniform advance width across all digits for aligned benchmark tables, pricing matrices, and survey coordinates.
- **Full Hungarian Language Coverage:** Complete support for `Á É Í Ó Ö Ő Ú Ü Ű` and `á é í ó ö ő ú ü ű` alongside ASCII, currency (`$`, `€`), and technical punctuation (`·`, `–`, `—`, `×`, `°`).
- **Reproducible Open Source Build:** Generated deterministically from pure Python geometry via `fontTools` ([`scripts/build_summit_sans.py`](scripts/build_summit_sans.py)).

## Quick Usage (Web / CSS)

Import [`css/summit-sans.css`](css/summit-sans.css) or copy the `@font-face` rules:

```css
@import url("./css/summit-sans.css");

h1 {
  font-family: "Summit Sans Display", sans-serif;
  color: #f4f7fa;
}

body {
  font-family: "Summit Sans", sans-serif;
  background: #05070a;
  color: #dfe5ec;
}
```

## Rebuild From Source

```bash
pip install fonttools brotli
python scripts/build_summit_sans.py
```

## License

Licensed under the **SIL Open Font License 1.1** — see [`OFL.txt`](OFL.txt). Free for personal, commercial, web, and desktop use.
