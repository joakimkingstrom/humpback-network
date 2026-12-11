# Humpback network branding

Logos for the Humpback network: three humpback whales swimming nose to tail in a circle, each
with its long near flipper out and the far one just showing behind the body,
a pod passing things along. It is kept apart from the Humpback server's fin-and-waves mark
on purpose: the network is the protocol, not one server.

> **Not under CC BY or MIT.** Everything in this folder (apart from the fonts) is under the
> [Humpback Network Brand Licence](LICENSE): use the logos, unchanged, for the Humpback
> network and to refer to it or show compatibility, but not as the logo of anything else.

## The marks

| | Name | Use |
| --- | --- | --- |
| ![](svg/humpback-network-p3-dark.svg) | **Pod seal** (P3) | The main logo. The pod inside a hand-drawn ring. |
| ![](svg/humpback-network-p1-dark.svg) | **Pod ring** (P1) | Optional. No ring, for tight spaces and the one-line header. |
| ![](svg/humpback-network-p2-dark.svg) | **Pod badge** (P2) | Optional. A solid disc, for favicons and stickers. |

Each mark comes in four versions:

- `dark`: colour, for navy or other very dark backgrounds. These are the only versions with
  white flippers.
- `light`: colour, for white or light backgrounds.
- `navy` and `white`: one colour, for when only one ink is available.

## Lockups and headers

- `lockup`: the main lockup. Pod seal, then "humpback" in Bricolage Grotesque ExtraBold over
  "NETWORK" in Lexend.
- `stacked`: the same lockup with the name below the seal.
- `oneline`: a website header. Pod ring, then "humpback network" in Lexend.

## Files

```
svg/        vector logos, lockups, app icons and favicon.svg
png/        the same at common sizes (marks at 1024 px, app icons 32–1024 px)
favicon.ico 16, 32 and 48 px, from the pod badge
animated/   the swimming marks: CSS-animated SVGs, plus GIF previews on navy and white
fonts/      Bricolage Grotesque and Lexend, with their SIL OFL licences
```

## Animated

In `animated/` the whales swim round the circle, one lap every 18 seconds. They swim like
humpbacks, not dolphins: the tail bends up and down in big, slow strokes that grow smoothly
along the tail stock into the flukes, the body rises and falls a little with each stroke, and
the long flippers sweep slowly forward and back like wings, with the flipper on the far side
showing a little behind the body. The loop is seamless.

The SVGs animate with SMIL, so they play in browsers both inline and as `<img>`. They show a
still instead if the viewer has asked their system to reduce motion. The GIFs (256 px) are for
places that don't play SVG animation.

## Colours

| | Hex | Use |
| --- | --- | --- |
| Navy | `#0B1C2C` | Dark background, one-colour ink |
| Teal | `#4FD1C5` | Whales on dark, rings, "NETWORK" |
| Deep teal | `#278681` | Whales on light |
| Foam | `#EAF4F4` | Flippers on dark, text on dark |
| White | `#FFFFFF` | Light background |

## Fonts

- [Bricolage Grotesque](https://fonts.google.com/specimen/Bricolage+Grotesque), weight 800,
  for "humpback" in the lockups.
- [Lexend](https://fonts.google.com/specimen/Lexend) for "NETWORK", the one-line header
  and web text.

Both are under the SIL Open Font License; the text in the logo files is already converted to
outlines, so the fonts don't need to be installed to use the logos.

## Regenerating

```sh
pip install skia-pathops fonttools uharfbuzz pillow   # and rsvg-convert for the PNGs and GIFs
python3 branding/generate.py   # svg/, png/, favicon.ico
python3 branding/animate.py    # animated/
```
