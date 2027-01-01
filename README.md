✦︎✦︎✦︎ Meta Apollo Logos //

# ★⋆˙ POST-APOLLO // TOY BOX

![](BUILD/assets/design/chassis/focus-rail.svg)

![Post-Apollo // Toy Box](./BUILD/assets/design/toy-box-banner.svg)

> **STATE //** active \~\~ **VIEW //** playful utilities / experiments

The playful and experimental side of the Post-Apollo Family — exploring the relationship between people, machines, curiosity, and play. A computer is more than work, code, efficiency, or productivity; there's no contradiction between productivity and play, and we take the relationship between user and pc seriously enough to make room for fun.

**FAMILY //** [META APOLLO LOGOS](https://github.com/kudokudo1/Meta-Apollo-Logos) · [DEV EXP](https://github.com/kudokudo1/The-Post-Apollo-Dev-Exp) · [FOREST](https://github.com/kudokudo1/The-Post-Apollo-Forest-Project) · [POST-APOLLO PROJECT](https://github.com/kudokudo1/The-Post-Apollo-Project)

**RULES //** [Syntagma // shared operator and AI working rules](https://github.com/kudokudo1/Meta-Apollo-Logos-Syntagma/blob/main/AGENTS.md) · [Meta Apollo design grammar](https://github.com/kudokudo1/Meta-Apollo-Logos/blob/main/MODEL/Repo-Design-Language.md) · [Local technical documentation](./MODEL/README.md)

### 🧭 MAP // REPOSITORY

![](BUILD/assets/design/chassis/nav-rail.svg)

// [🧭 ATLAS](./ATLAS/) \~\~ // [✮˙๋࣭⭑ MODEL](./MODEL/) \~\~ // [🖨 BUILD](./BUILD/) \~\~ // [⚒ DEV](./DEV/) \~\~ // [🖳 OPERATE](./OPERATE/) \~\~ // [⊹ ࣪ℼ˖ EVIDENCE](./EVIDENCE/) \~\~ // [࣪⋅˚🕮‧₊˚ ARCHIVE](./ARCHIVE/)

---

### ★⋆˙ CORE // PLAY IS PART OF THE MACHINE

The seven-room layer organizes meaning without turning Toybox into a sterile utility repository. Local scripts, inventories, and external references keep their existing roles.

---

A home for the deliberately playful parts of the Post-Apollo environment.

Toybox contains terminal toys, visual nonsense, screensavers, experiments,
and other things that may not be productive but are intentionally part of
the machine.

## Current toys

Locally preserved:

- `pipes.sh`
- Hollywood launcher
- `toybox-animation` (locally pinned CLI Kit renderer)

Externally installed:

- cbonsai
- astroterm
- cmatrix
- figlet
- Hollywood

## Ownership model

Local scripts and wrappers are preserved directly in `bin/`.

Fedora-managed applications are recorded by exact package version rather
than copying system binaries into Git.

Clean upstream source checkouts are recorded by repository and commit rather
than vendoring an entire third-party Git repository. A small explicitly
reviewed renderer excerpt may be retained locally with its separate license
and exact source receipt, as with CLI Kit below.

## Current live locations

    ~/.local/bin/pipes.sh
    ~/.local/bin/hollywood
    ~/.local/opt/hollywood

## Baseline hashes

    pipes.sh:
    59ba9cdb0620054e80fb0af981a6ecbe24478a35548dc356f0db082c3dd89de0

    hollywood launcher:
    983b97199b0ebe065b705b5e01f5703b51b475f59174181d7583645e488e84fb

## Development policy

Preserve first, clean later.

Future Toybox entries may include additional terminal art, animations,
screensavers, novelty commands, visual experiments, and small interactive
toys.

## CLI Kit // local terminal animations

Toy Box now carries a deliberately bounded [CLI Kit](https://github.com/benjilx/cli-kit)
renderer by **Ben Gordon (Benji)**. The original MIT-covered source excerpt
and notice are kept in [lib/vendor/cli_kit](lib/vendor/cli_kit/PROVENANCE.md),
pinned to commit `83e2afdfcef84feacfdcffc7ce8b6fbb4daf3f3a`. This is not
a vendored whole upstream command suite.

Run from the Toy Box checkout; Python 3.8+ standard library only on Linux,
no npm, package installation, repeated download, or shell configuration:

```sh
./bin/toybox-animation list
./bin/toybox-animation preview searching --seconds 3
./bin/toybox-animation preview hearts --seconds 3
./bin/toybox-animation preview sleigh --seconds 3
./bin/toybox-animation frame water --done 3 --total 10
printf '1\n3\n5\n' | ./bin/toybox-animation progress hearts 5
./bin/toybox-animation run runningTests -- python3 -B tests/test_toybox_animation.py
```

- **34 spinners**, **52 single-line progress styles**, and **10 two-line
  braille toys**: 96 real imported renderer styles. List names with `list`.
- `preview` is a deliberate timed demonstration, not a claim about an actual job.
  `progress` consumes actual completed counts; incomplete input does not imply success.
- `run` executes only the explicit argv following `--`, without a shell.
  It targets noninteractive batch commands, preserves the command exit status,
  relays child output, and retires the animated overlay when output begins so
  logs are not erased. Interactive programs/PTY-dependent prompts should run
  directly. No secret, network, destructive or interactive upstream command
  wrappers are exposed. Caller-selected commands retain their normal effects.
- The same executable works in terminal shells, Kitty or Zellij panes. Plain
  pipes and `TERM=dumb` use non-animated text; no ANSI output into redirected
  data. `NO_COLOR` disables ANSI colors. Live status fits the current terminal
  width; the two-line demonstration uses the terminal's alternate screen and
  restores it when finished or interrupted.

The [operation notes](OPERATE/cli-kit.md) show the Python API, exact lifecycle,
limitations and off-device test command. Additional upstream styles are not
silently installed or claimed by this initial import.
