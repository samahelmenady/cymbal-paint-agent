# Frontend asset requirements

All visual elements currently use CSS shapes, catalog-provided color values, and
Lucide icons. The asset directories contain no fabricated product photography
or random stock imagery. Temporary UI placeholders are CSS swatches/illustration
shapes until supplied assets are available.

| Required asset name | Extension | Recommended dimensions / ratio | Intended content | Exact destination | UI placement |
| --- | --- | --- | --- | --- | --- |
| `cymbal-paint-studio-mark` | `.svg` preferred; `.png` fallback | SVG viewBox 48×48; PNG 192×192, 1:1 transparent | Approved brand mark only | `frontend/src/assets/logos/cymbal-paint-studio-mark.svg` | Header brand mark, browser/favicon variant may be derived after approval |
| `sample-matte-product` | `.webp` preferred; `.jpg` fallback | 900×1100, 9:11 portrait | Actual approved Sample Matte product/can or finish image | `frontend/src/assets/product-images/sample-matte-product.webp` | Product card image, replaces synthetic CSS color swatch only after real catalog association |
| `sample-gloss-product` | `.webp` preferred; `.jpg` fallback | 900×1100, 9:11 portrait | Actual approved Sample Gloss product/can or finish image | `frontend/src/assets/product-images/sample-gloss-product.webp` | Product card image |
| `room-interior-light` | `.webp` preferred; `.jpg` fallback | 1440×960, 3:2 landscape | Licensed/owner-provided bright neutral painted room | `frontend/src/assets/room-images/room-interior-light.webp` | Optional project/room preview; not used by current UI |
| `room-interior-warm` | `.webp` preferred; `.jpg` fallback | 1440×960, 3:2 landscape | Licensed/owner-provided warm neutral painted room | `frontend/src/assets/room-images/room-interior-warm.webp` | Optional inspiration and room visualizer |
| `icon-app` | `.svg` | 64×64, 1:1 | Approved monochrome brush/paint mark | `frontend/src/assets/icons/icon-app.svg` | Favicon/PWA app icon; not currently included |
| `empty-room-illustration` | `.svg` preferred; `.webp` fallback | SVG viewBox 320×220; raster 640×440, 16:11 | Simple custom line illustration for an empty room plan | `frontend/src/assets/illustrations/empty-room-illustration.svg` | Optional empty room state |
| `assistant-welcome-illustration` | `.svg` preferred; `.webp` fallback | SVG viewBox 480×320; raster 960×640, 3:2 | Abstract, brand-approved paint palette still life, no product claims | `frontend/src/assets/illustrations/assistant-welcome-illustration.svg` | Optional onboarding/welcome panel |

## Placeholder behavior

- Product cards currently show swatches from the catalog's `colors` field. Color
  names without valid hex values are rendered as a letter swatch—not as an
  invented exact color match.
- The hero artwork uses CSS circles; it does not pretend to depict a real room or
  product.
- Missing real asset files do not break the interface. Add only authorized
  images and preserve source/licensing information in a small asset manifest
  before rendering them.
- Product image records should come from verified catalog source URLs or a
  reviewed local product image association, not from name-based guesses.
