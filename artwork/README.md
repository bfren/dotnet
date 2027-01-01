# Artwork

The rules for the logos and README banners of my projects, so that they look like one family. They don't cover websites or app screens.

`build.py` makes the files for [Wrap](https://github.com/bfren/wrap), [Rnd](https://github.com/bfren/rnd), [Rqlite](https://github.com/bfren/rqlite), [Jeebs](https://github.com/bfren/jeebs) and [Rivendell](https://github.com/bfren/rivendell), except for the two copies inside Rivendell's app (`Logo.plume` and `favicon.svg`). For [Merlin](https://github.com/bfren/merlin) it makes only the banner and preview image, because Merlin's logo was drawn by hand. That came first, and is what these rules are taken from.

## Logo

- **Tile:** a 512px square with 112px corners, filled with the project's background colour.
- **Mark:** a few bold, flat shapes that say what the project does. No gradients, outlines, photographs or lettering.
- **Dot:** one round amber dot, which links the logos. It is in a different place in each, so that no two look alike: Merlin's eye, the centre in Wrap, low down in Rivendell, the upper left in Rnd, the right in Rqlite, and the lower left in Jeebs.
- **Small sizes:** it must be clear at 32px and recognisable at 16px, because `logo.png` is also the NuGet icon. Look at both before choosing a design.
- **Vector:** the SVG is the source, and never holds an embedded image.
- **Other people's names:** if the project is named after somebody else's, keep away from their logo's shape and colour, and say "unofficial" in the tagline, as Rqlite does.
- **Borrowing:** only Jeebs is built from the other logos, because it is the one that brings the libraries together. Its chevron is Wrap's, its pink and its strips are Rnd's, and the gap round its dot is Rqlite's. Its blue and pink must be exactly theirs, so never brighten them to suit the background. If one of those logos changes, change Jeebs to match.

## Colours

Cream `#f4efe6` is shared. The dot is always amber `#ffb52e`. On something pale, where amber would wash out, put a ring of the background colour round it, as in Rivendell. Each project has its own dark background, and a softer colour for its tagline.

| Project | Background | Second colour | Dot | Tagline |
|---|---|---|---|---|
| Rnd | `#5a1136` | `#f07f9f` | `#ffb52e` | `#f2b3c4` |
| Wrap | `#0b2a4a` | `#6fa3d8` | `#ffb52e` | `#a9c8e8` |
| Rqlite | `#6b2d0c` | `#e08a5b` | `#ffb52e` | `#f0bd9f` |
| Merlin | `#2a0a5e` | `#8f76d6` | `#ffb52e` | `#b9a6e6` |
| Jeebs | `#434220` | `#f07f9f`, `#6fa3d8` | `#ffb52e` | `#d8d6ae` |
| Rivendell | `#123f42` | `#dcebe7` | `#ffb52e` | `#a9cfc7` |

This is also the order to show them in: each comes after the projects it uses, and similar backgrounds are kept apart.

A new project needs a background that can't be mistaken for one of these. Rivendell is older than the shared colours, so it has a near-white `#f4f8f6` in place of cream. Its river shows the page behind it, so its logos come in `light`, `dark`, `black` and `white` versions, and only `light` needs the ring.

## Banner

1280x320 with 32px corners, in the background colour. The text is always on the same lines, so that banners line up when stacked:

| | Font | Size | Starts at | Baseline |
|---|---|---|---|---|
| Name | Outfit Bold | 150px | 450 | 182 |
| Tagline | Outfit Regular | 40px | 456 | 242 |

- The art is centred at about 258 from the left. It runs off at least one edge. If the mark doesn't do that by itself, add something that says more about the project, and leave the logo as it is: Rqlite's rows carry on to the left, Rnd has more confetti, Wrap has a second pair of chevrons round the first, Jeebs has a trail, and Rivendell has trees on the banks. Anything that isn't part of the mark's own pattern is in a faint colour.
- Line up what you see, not the numbers: Wrap's name starts at 457.3, because a W begins closer to its edge than an M.
- If a letter's tail touches the tagline, shorten the tail and leave the lines where they are, as for the p in Wrap and the q in Rqlite.
- The tagline is a few words saying what the project is, with no full stop.
- Put it at the top of the README, under a plain text title. Use a full link if NuGet shows the README too.

## Preview image

GitHub shows this when somebody shares a link to the repository. It is as well as the banner, not in place of it: it is taller, and isn't in the README.

- 1280x640 with square corners, because the site showing it may crop or round it.
- The same art, 1.4 to 2 times the size, with the name at 150px on a baseline of 342 and the tagline at 42px on 404. Jeebs's tagline is too long for that, so it is 36px. Both start 120px further right than in the banner.
- GitHub doesn't read it from the repository. Upload `preview.png` in Settings, under "Social preview", and again whenever it changes.

## Files

In the project's `artwork` folder (Rivendell's are in `docs/logo`):

| File | Size |
|---|---|
| `logo.svg`, `logo.png`, `logo@2x.png` | 540px, and 1080px for `@2x` |
| `logo-64x64.png`, `logo-32x32.png` | as named |
| `logo-name.svg`, `.png`, `@2x.png` | the logo and name in Outfit SemiBold, 447px high, and 894px for `@2x` |
| `logo-name-dark.svg`, `.png`, `@2x.png` | the same, for dark backgrounds |
| `banner.svg`, `banner.png` | 1280x320 |
| `preview.svg`, `preview.png` | 1280x640 |

`logo` and `logo-name` also have JPEGs, on white.

## Adding a project

1. Sketch a few marks, and compare them at full size, 32px and 16px beside the other projects.
2. Add the one you choose to `PROJECTS` in `build.py`, and its colours to the table above.
3. Run `python artwork/build.py <project> <output folder>`. The top of the script says what it needs.
4. Look at the banner stacked with the others.

`fonts/` has the three weights of [Outfit](https://github.com/Outfitio/Outfit-Fonts) that the script uses, under the [SIL Open Font License](fonts/OFL.txt).
