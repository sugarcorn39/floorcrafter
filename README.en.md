# FloorCrafter — Connect figures, create choreography

[日本語](README.md)

Connecting one figure to the next creates choreography. Once a routine or amalgamation exists, dancers then think about floorcraft so they can dance it well on the floor. FloorCrafter is a project to support that whole process.

It represents ballroom dance figures as state transitions and checks whether figures can connect to one another. The project starts with Waltz.

> **This is a prototype.** The data and checkers are still being developed and verified, and the figures added later are drafts that need verification (see "Current status").

## What it provides

| Component | Description |
|---|---|
| Figure database (19 Waltz figures, 21 records) | `data/waltz/figures.json`. Each record holds entry and exit states in a minimal data structure. |
| Strict connection checker | `src/checker.py`. A connection is valid when the exit state of one figure matches the entry state of the next. It also verifies the angles. |
| Soft-constraint connection checker | `src/checker_soft.py`. A prototype in which the stepping foot is mandatory, while position and alignment are evaluated with adjustment costs. |
| Routine search | The checker automatically searches for sequences of figures whose connections work. |

## How it works

The entry and exit of each figure are represented by three items:

| Meaning | Entry | Exit | Examples |
|---|---|---|---|
| Foot to step on next | `in_foot` | `out_foot` | `LF` / `RF` |
| Couple position | `in_pos` | `out_pos` | `Closed`, `PP`, etc. |
| Body alignment, using an eight-direction code | `in_alignment` | `out_alignment` | `DW` (45°), `BLOD` (180°), etc. |

Two figures can connect when the exit of the first figure and the entry of the next figure match on all three items. For records that carry `alignment_change`, angles are also verified with:

```text
(entry angle + alignment_change) mod 360 == exit angle
```

### Example: a canonical loop

These five figures form a closed loop. Every connection has cost 0.

| Order | Figure |
|---|---|
| 1 | Natural Turn (Steps 1–3) |
| 2 | Natural Spin Turn (Steps 4–6, along side of room) |
| 3 | Reverse Turn (Steps 4–6, after Spin Turn) |
| 4 | Whisk |
| 5 | Chasse from Promenade Position |

The exit of figure 5 returns to the entry of figure 1, so the sequence can be repeated. See `examples/canonical-loop.json` for the sample data.

## Usage

FloorCrafter runs with Python 3 and requires no external libraries.

```bash
# Strict checker: checks the canonical loop and invalid examples,
# then shows routine candidates and the number of connections
python3 src/checker.py data/waltz/figures.json

# Soft-constraint checker: shows the same checks with adjustment costs
python3 src/checker_soft.py data/waltz/figures.json
```

See `docs/cli-spec.md` for details. The detailed documents are currently available in Japanese only.

At present, the checkers are prototypes that run a fixed set of checks: the canonical loop, invalid examples, routine candidates, and connection counts. They do not yet accept an arbitrary sequence of figures as command-line arguments. An argument-driven CLI is on the roadmap.

## Data format

Each figure or variation is one record. The core has eight fields: `id`, `name`, and the entry/exit foot, position, and alignment. Only records that need them carry optional fields (`draft`, `alignment_change`, `zone`, and `issue`). Records marked `draft: true` still need verification. See `docs/data-spec.md` and `docs/design-minimal-data-structure.md` for details.

## Current status

- The database contains 19 Waltz figures in 21 records: 6 verified figures (8 records) forming the foundation, plus 13 draft figures (13 records) that still need to be checked against textbooks.
- The strict checker finds **44 connections**. The soft-constraint checker finds **69 connections**: 42 at cost 0, 14 at cost 1, and 13 at cost 2.
- There are **5 pairs** of records with completely identical entry and exit states. They behave the same way for connection checking.
- Two design decisions are still open: the cost of PP → Closed (currently 2) and the alignment tolerance (currently ±45°). See `docs/connection-rules.md` for details.

## Known issues

- **A 45° angle discrepancy in the corner variation of the Spin Turn:** Under the checker's angle rule, the exit should be W, but the recorded exit alignment is DW_AG (135°). The data has not been changed while this awaits confirmation from a textbook or teacher, and the variation is excluded from routine generation.
- See `docs/known-issues.md` for details.

## Roadmap

- An argument-driven CLI for checking figure sequences and searching for routines (`check` / `routines`)
- Support for other dances, such as Tango
- Coordinate conversion for positions on the floor
- Better routine generation using timing, character, difficulty, and similar attributes as an extension in the generation and selection layer

See `docs/roadmap.md` for details.

## Contributing

Corrections to the data and additions of new figures are welcome. See `CONTRIBUTING.md` for how to contribute.

Please do not copy explanatory text directly from textbooks. Figure names and data you have organized yourself are fine.

## License

MIT License. See `LICENSE` for details.
