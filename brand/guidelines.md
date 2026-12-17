# svg-logo-maker logo guidelines

The shape carries the identity; colour adapts to the surface. One rule covers
almost every case: **navy on light, green on dark.**

## What the parts say

| Part | What it is | What it says |
|---|---|---|
| The whole emblem | a fountain pen, seen head-on | something gets drawn here, by hand and on purpose |
| Left side, three steps | pixels | where an image usually starts: a grid, a screenshot, a rough idea |
| Right side, one curve | a vector path | where it ends: one clean line that stays sharp at any size |
| Eye and slit | the pen's breather hole and ink channel | they make the block a pen; the line between the two sides is where one becomes the other |
| Green hyphens | the two hyphens of the name | they split three words that are typed as one, as square as the steps |
| Cut tops of l, m and k | the emblem's curve, again | the name comes from the same tool |
| Navy and green | one colour on light, one on dark | the shape is the identity; the colour adapts |

No letter is hidden in it. The name only describes the tool, so an S or an M
would say nothing about what it does.

In one sentence: **a pen that turns pixels into a drawn line.**

## Construction

The emblem is a square of 16 by 16 units (`icon.svg`: 32 px a unit).

- Left side: three equal steps, 2.13 units each.
- Right side: one curve from the shoulder to the point.
- Slit 1 unit, each leg of the point 1.1 units, eye 3.5 units across.
- The name is as tall as the emblem: the top of "svg" meets the top edge, the
  baseline of "maker" meets the point.
- Gap between emblem and name: 2.6 units.

The letters were drawn for this logo; there is no font to reset them in.

## Minimum size

| | screen | print |
|---|---|---|
| Logo | 96 px wide | 20 mm wide |
| Emblem | 24 px | 8 mm |
| Below 24 px | `favicon-16.svg` | do not use |

The slit is the thinnest part, a sixteenth of the emblem. At 16 px it falls
between two pixels, so `favicon-16.svg` puts it on one and drops a step.

## Clear space

Half the emblem's height on every side.

## Colour

| Role | Hex | On the press (generic coated profile) |
|---|---|---|
| Navy | `#0A1030` | shifts, dE 15: ask for the printer's rich blue-black, or print black |
| Green on white | `#00A056` | prints as itself, dE 0.5 |
| Green on dark | `#1FE08A` | shifts, dE 9: `#8BD4A7` is the nearest that prints |
| Off-white | `#F4F2EE` | paper |

The two greens have one job each. `#1FE08A` is too pale for white (1.7:1), and
`#00A056` is dull on navy.

## Which file on which surface

Lowest contrast of any part, WCAG; the floor for a graphic is 3:1.

| Surface | File | Contrast |
|---|---|---|
| White | `logo.svg` | 3.4:1 (hyphens), 18.6:1 (the rest) |
| Cream, light grey, yellow, pink, light blue | `logo-mono-dark.svg` | 11:1 or more |
| Mid grey `#808080` | `logo-mono-dark.svg` | 4.7:1 |
| Near-black, navy, purple | `logo-reversed.svg` | 5.7:1 or more |
| Strong red, green or blue | `logo-mono-light.svg` | 4.1:1 or more |

In one ink nothing is lost: the steps, the curve and the slit are all shape.

Other colours are welcome on a sticker, a shirt or a release image, as long as
the emblem is one flat colour with 3:1 against its ground. The README, the icon
and the plugin listings stay navy and green.

## Do not

1. Smooth the steps or straighten the curve: the difference between the two sides
   is the idea.
2. Fill the eye or close the slit.
3. Mirror it, or turn it by another angle than the two allowed: tilted by 15°
   (a sticker, the pattern) or by 90°, reading upwards (a spine, a narrow sign).
   The steps come first, then the curve.
4. Give the emblem two colours, a gradient, a shadow or an outline.
5. Set the name in another typeface or on one line.
6. Use the whole logo where a square is wanted: that is `avatar.svg`.

## Regenerating

`logo.svg` is the master. After editing it, from the repository root:

    S=skills/svg-logo-maker/scripts
    sed -e 's/#00A056/#1FE08A/g' -e '/id="icon"/,/<\/g>/s/#0A1030/#1FE08A/' -e 's/#0A1030/#F4F2EE/g' brand/logo.svg > brand/logo-reversed.svg
    sed 's/#00A056/#0A1030/g' brand/logo.svg > brand/logo-mono-dark.svg
    sed 's/#0A1030/#F4F2EE/g' brand/logo-mono-dark.svg > brand/logo-mono-light.svg
    resvg --width 1200 brand/logo.svg brand/logo.png
    resvg --width 1200 brand/logo-reversed.svg brand/logo-dark.png
    resvg --width 256 brand/icon.svg brand/icon-256.png
    resvg --width 512 brand/avatar.svg brand/avatar-512.png
    for s in 16 24; do resvg --width $s brand/favicon-16.svg /tmp/fav-$s.png; done
    for s in 32 48 64 128 256; do resvg --width $s brand/favicon.svg /tmp/fav-$s.png; done
    convert /tmp/fav-{16,24,32,48,64,128,256}.png brand/favicon.ico

The PDF, from the repository root (the mockups need a few minutes and psd-tools):

    out=$(mktemp -d)
    python3 $S/identity.py --brand brand/brand.json --out "$out/identity"
    python3 $S/mockup.py   --brand brand/brand.json --identity-dir "$out/identity" --allow-download --out "$out/mockups" --count 6
    python3 $S/identity.py --brand brand/brand.json --out "$out/identity" --only guidelines
    cp "$out/identity/brand-guidelines.pdf" brand/

Then check:

    python3 $S/check.py --favicon-size 16 brand/*.svg
    python3 $S/contrast.py brand/logo.svg --bg '#FFFFFF'
    python3 $S/contrast.py brand/logo-reversed.svg --bg '#0A1030,#0D1117'
    bash    $S/legibility.sh brand/icon.svg
