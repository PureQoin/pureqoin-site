# PureQoin brand kit

Served at `https://pureqoin.com/brand/`. Free to use when writing about PureQoin.
Do not alter the mark or use it to suggest an endorsement, an exchange listing or
a token sale (there is none: PureQoin is a test network).

## Files

| File | Use |
|---|---|
| `logo.svg` / `logo-128h.png` / `logo-256h.png` | Mark + wordmark, on light backgrounds |
| `logo-on-dark.svg` / `logo-on-dark-128h.png` / `logo-on-dark-256h.png` | Mark + wordmark, on dark backgrounds |
| `mark.svg` / `mark-512.png` / `mark-1024.png` | Mark alone (avatars, app icons), on light backgrounds |
| `mark-on-dark.svg` / `mark-on-dark-512.png` / `mark-on-dark-1024.png` | Mark alone, on dark backgrounds |
| `favicon.svg`, `apple-touch-icon.png` (180 px) | Browser and home-screen icons |

The wordmark is outlined (no font needed). Rebuild everything with
`tools/make_brand.py` (see its header), then the PNGs with `rsvg-convert`.

## The mark

A rounded square holding a ring and an orange stroke: a **Q** that is also a
**magnifier**, for "verify it yourself" (every node checks every signature).
Built on a 32-unit grid: square radius 7, ring centre (15,15) radius 8 stroke 3,
orange stroke from (19,19) to (25,25), width 3.5, round caps.

* Clear space: at least half the mark's width on every side.
* Minimum size: 16 px (mark), 96 px wide (logo).
* Don't recolour the ring or square, rotate, stretch, outline, add effects, or
  put the dark mark on a dark background (use the `-on-dark` files).

## Colour

One accent, otherwise neutral greys. Orange marks the one thing that matters in
a view (a number, "now", the anchor).

| Name | Hex | Role |
|---|---|---|
| Signal orange | `#ff4f00` | Accent; the mark's stroke |
| Orange text (light) | `#c23a00` | Accent-coloured text on light backgrounds (readable) |
| Orange text (dark) | `#ff7a3d` | Accent-coloured text on dark backgrounds |
| Ink | `#0d0d0e` | Text, mark square (light) |
| Paper | `#ececee` | Text and mark square on dark |
| Aluminium | `#e9eaec` | Page background (light) |
| Night | `#141517` | Page background (dark) |
| Panel | `#f7f7f8` / `#1c1d20` | Cards (light / dark) |
| Muted | `#55585e` / `#a3a6ad` | Secondary text (light / dark) |
| Rule | `#c9cbcf` / `#33353a` | Lines and borders (light / dark) |

## Type

* **Geist** 700 for the wordmark and headings, 400/500 for text.
* **Geist Mono** for commands, addresses and numbers in code.
* Both are SIL Open Font License 1.1 (Vercel); available from Google Fonts.

## Illustration

Thin line drawings (1.6 px at 1×) in Ink, one element in Signal orange, no
gradients, no shadows, no coins or rockets.

## Voice

Plain and exact: say what has been measured, what is modelled, and what is not
done yet. Test PQN has no value; never imply otherwise.
