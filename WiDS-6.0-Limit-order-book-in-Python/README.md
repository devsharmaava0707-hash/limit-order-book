# Limit Order Book in Python (WiDS 6.0)

Build the matching engine of a small exchange, test it against golden traces, benchmark it, then ask whether its order flow can predict prices.

| Week | You build | Check with |
|---|---|---|
| 1 | Limit and market orders, FIFO, cancel, top, depth | `python grade.py --tier 1` |
| 2 | IOC, FOK, passive modify, plus two tests of your own | `python grade.py --tier 2` |
| 3 | Benchmark at three sizes (stretch: profile and optimise) | `python bench.py` |
| 4 | Research notebook: do imbalance and OFI predict price moves? | `python -m research.check_replay` |

4 weeks, 6 to 8 hours a week. Python 3.10+. The engine uses only the standard library; Week 4 adds NumPy, pandas, Matplotlib and scikit-learn (`python -m pip install -r requirements-research.txt`). Lessons and weekly guides are on the [project hub](https://tinyurl.com/WiDS-2026).

## Start

1. Extract this folder and open it in your editor.
2. Run `python grade.py --tier 1`. It fails with "not implemented yet" until you write `lob/book.py`. That is expected.
3. Read `docs/SPECIFICATION.md` and `docs/DESIGN.md`, then start Week 1.

## Where things are

```
lob/book.py       YOU WRITE THIS
lob/              types, events, exchange, CLI (provided, do not edit)
grade.py          the grader (do not edit)
traces/           test inputs and expected outputs (do not edit)
tests/            example unit tests; add your own
bench.py          Week 3 benchmark
research/         Week 4 simulator, recorder, features, replay check
notebooks/        Week 4 notebook template
docs/             specification, design guide, completion criteria
assignments/      what to hand in each week
templates/        design notes and report formats
```

## Working

- Run one trace: `python grade.py --only t1_basic`. Use `-v` for more detail. A trace passes only if every event and the book state after every command match.
- Prices are integer ticks and quantities are whole units. No floats.
- Matching is price-time priority, and trades happen at the resting order's price. Exact event order is in `docs/SPECIFICATION.md`.
- Keep a dated copy of your folder each week (or use Git if you already do).
- Write your own code. Discuss ideas freely, but do not copy another mentee's `book.py`.
- Stuck for 45 minutes? Ask in the batch channel or a doubt session.
- Week 4: never use future data or the simulator's hidden fair value in a feature.
