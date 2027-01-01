# Artwork

The rules for the logos and README banners of my projects, so that they look like one family. They don't cover websites or app screens.

`build.py` makes the files for [Wrap](https://github.com/bfren/wrap) and the banner for [Rivendell](https://github.com/bfren/rivendell). [Merlin](https://github.com/bfren/merlin)'s were drawn first, by hand, and are what these rules are taken from.

## Logo

- **Tile:** a 512px square with 112px corners, filled with the project's background colour.
- **Mark:** a few bold, flat shapes that say what the project does. No gradients, outlines, photographs or lettering.
- **Accent:** one amber or orange part, which the eye goes to first: Merlin's eye and beak, Wrap's value, Rivendell's dot.
- **Small sizes:** it must be clear at 32px and recognisable at 16px, because `logo.png` is also the NuGet icon. Look at both before choosing a design.
- **Vector:** the SVG is the source, and never holds an embedded image.

## Colours

Cream `#f4efe6` and amber `#ffb52e` are shared. Each project has its own dark background, and a softer colour for its tagline.

| Project | Background | Second colour | Accent | Tagline |
|---|---|---|---|---|
| Merlin | `#2a0a5e` | `#8f76d6` | `#ffb52e` | `#b9a6e6` |
| Wrap | `#0b2a4a` | `#6fa3d8` | `#ffb52e` | `#a9c8e8` |
| Rivendell | `#123f42` | `#dcebe7` | `#cf7417` | `#a9cfc7` |

A new project needs a background that can't be mistaken for one of these. Rivendell is older than the shared colours, so it keeps its own orange, and a near-white `#f4f8f6` in place of cream.

## Banner

1280x320 with 32px corners, in the background colour. The text is always on the same lines, so that banners line up when stacked:

| | Font | Size | Starts at | Baseline |
|---|---|---|---|---|
| Name | Outfit Bold | 150px | 450 | 176 |
| Tagline | Outfit Regular | 40px | 456 | 236 |

- The art is centred at about 258 from the left. It can run off the top or bottom edge, as Merlin and Rivendell do.
- Line up what you see, not the numbers: Wrap's name starts at 457.3, because a W begins closer to its edge than an M.
- If a letter's tail touches the tagline, shorten the tail and leave the lines where they are, as for the p in Wrap.
- The tagline is a few words saying what the project is, with no full stop.
- Put it at the top of the README, under a plain text title. Use a full link if NuGet shows the README too.

## Files

In the project's `artwork` folder (Rivendell's are in `docs/logo`):

| File | Size |
|---|---|
| `logo.svg`, `logo.png`, `logo@2x.png` | 540px, and 1080px for `@2x` |
| `logo-64x64.png`, `logo-32x32.png` | as named |
| `logo-name.svg`, `.png`, `@2x.png` | the logo and name in Outfit SemiBold, 447px high, and 894px for `@2x` |
| `logo-name-dark.svg`, `.png`, `@2x.png` | the same, for dark backgrounds |
| `banner.svg`, `banner.png` | 1280x320 |

`logo` and `logo-name` also have JPEGs, on white.

## Adding a project

1. Sketch a few marks, and compare them at full size, 32px and 16px beside the other projects.
2. Add the one you choose to `PROJECTS` in `build.py`, and its colours to the table above.
3. Run `python artwork/build.py <project> <output folder>`. The top of the script says what it needs.
4. Look at the banner stacked with the others.

`fonts/` has the three weights of [Outfit](https://github.com/Outfitio/Outfit-Fonts) that the script uses, under the [SIL Open Font License](fonts/OFL.txt).
