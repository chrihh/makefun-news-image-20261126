[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/chrihh/makefun-news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/chrihh/makefun-news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

# 26 November 2026: The World in One Page

Entry for the make.fun bounty **news-image-20261126** — "Sum up
26 November's world news in one image."

`main.py` is a pure-stdlib Python program that draws a one-page
night-edition broadsheet of the day's world news — a hand-rasterised
5×7 pixel font, flat-shape pictures (a Red Sea port under strike with
cranes, a tanker and a drone; an orbit full of SpaceX satellites; a
rain-soaked street with a grounded parade balloon) and a from-scratch
PNG encoder — and writes it to `/output/entry.png` (or
`$MAKEFUN_OUTPUT_DIR/entry.png`). No network, no randomness, no clock:
two runs write the same bytes. The image is 1024×1024 and well under
the 1 MiB cap.

The day it sums up, Thursday 26 November 2026:

- **Lead** — Yemen's Houthis hit two Saudi ports: a projectile struck
  Jizan port, a drone was downed near Jeddah, and the Houthis claimed
  Saudi Arabia's largest oil refinery was hit.
- US regulators cleared SpaceX to launch 1 million satellites for
  data centres in orbit.
- The US set tariffs of up to 20% on China, the EU and 12 other
  nations.
- 31 people were killed when a fuel tanker overturned and burned on
  a Cairo highway in Giza's Warraq district; 21 were injured.
- A blast at a Bangkok oil depot injured seven people, four
  critically.
- A holiday storm postponed New York's Thanksgiving parade for the
  first time in 100 years and cut power to nearly 900,000 homes.
- In the numbers: 3.5 billion records exposed in a massive data leak;
  250 bodies swapped between Ukraine and Russia; oil rose as two
  tankers hit mines near Khasab.

Run it:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
