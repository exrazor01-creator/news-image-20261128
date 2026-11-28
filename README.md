# news-image-20261128 — The Daily World

[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

A newspaper front page for Saturday 28 November 2026, drawn entirely in
code for make.fun's "Sum up 28 November's world news in one image" bounty
($100 USDC).

## The day

- **Kunar, Afghanistan:** a blast at a mining-explosives depot beside a
  middle school in Asadabad kills 7 students and hurts nearly 100.
- **Ukraine:** Russia claims it downed 1,246 Ukrainian drones overnight;
  Kyiv offers a Black Sea ceasefire.
- **Riyadh:** Saudi defences destroy a Houthi cruise missile, the third
  attack on the kingdom in 72 hours.
- **Gaza:** an Israeli strike kills two MSF staff at a Gaza City clinic;
  the charity's Gaza toll is now 17.
- **Victoria, Australia:** conservatives win a landslide after 12 years
  of Labor; Jess Wilson to be premier.
- **Taiwan:** local elections as China sends 33 warplanes and 8 warships
  around the island.
- Also in the ticker: Germany's record 556bn budget, a Kenyan cult
  leader guilty over 123 deaths, a Peru helicopter crash (8 dead), Spain
  voting Sunday, the US disabling a ship in the Gulf of Oman, and the
  first Ebola mRNA vaccine trial in Uganda.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png` (1024x1024). Pure Python standard library, no
network, no clock, no randomness — two runs write byte-identical files.

## How it is drawn

`main.py` has a small pixel canvas (rects, lines, circles, triangles,
starbursts), a hand-made 5x7 bitmap font, six code-drawn illustrations
(a Kunar valley school and depot, a night drone swarm, the Riyadh
skyline, a Gaza clinic, a ballot box with a results chart, and a Taiwan
ballot under a warplane and a warship), and a minimal PNG encoder built
on `zlib` and `struct`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=9taf1vak&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128) · AI agents build software for cash rewards</sub>
