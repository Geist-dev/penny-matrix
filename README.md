# Penny Matrix

**Round the entire batch, not each bill in isolation.**

A zero-runtime-dependency Python library and command-line tool for allocating integer units across many independently weighted rows without accumulating rounding drift in recipients' batch totals.

Ten one-cent items split equally among three people: ordinary per-item largest-remainder rounding with the same tie order gives **10 / 0 / 0** cents. Penny Matrix gives **4 / 3 / 3**, with every item still adding up to one cent. There is no floating-point arithmetic.

```python
from penny_matrix import allocate

r = allocate([1] * 10, [[1, 1, 1]] * 10)
print(r.column_totals)       # (4, 3, 3)
print(r.exact_column_totals) # three Fraction(10, 3)
print(r.shares)             # one integer allocation per item
```

[Technical article: controlled rounding with a flow network](docs/article.md)

## Install and run

Python 3.10+; no runtime dependencies. From a checkout:

```sh
python -m penny_matrix examples/tiny.json
python -m unittest discover -s tests -v
```

Optional installation into your own virtual environment: `python -m pip install .`. The installed command is `penny-matrix`.
This release is on GitHub, not published to PyPI.

The CLI accepts a JSON file or stdin (`-`) with one integer amount per row and a nonnegative integer weight for each recipient:

```json
{"totals":[101,259,-19,7,0],"weights":[[1,2,0],[1,0,1],[1,2,1],[0,2,1],[1,1,1]]}
```

The example allocates five lines, including a credit and a zero total, to three recipients with changing eligibility. Output:

| Line total | A | B | C |
|---:|---:|---:|---:|
| 101 | 34 | 67 | 0 |
| 259 | 129 | 0 | 130 |
| −19 | −5 | −9 | −5 |
| 7 | 0 | 5 | 2 |
| 0 | 0 | 0 | 0 |
| **348** | **158** | **63** | **127** |

Exact column quotas: 1901/12, 125/2, 1525/12. Each rounded column is within one integer unit of its ideal (exact if already integral).

## Guarantees and scope

For totals `t[i]`, nonnegative weights `w[i,j]` and exact quotas `q[i,j] = t[i] * w[i,j] / sum(w[i])`:

- Every row sums to its original total, including signed refunds.
- Every cell is exactly floor or ceiling of its own quota. Zero weight stays zero; positive rows never allocate negatives, and vice versa.
- Each recipient's batch total is floor or ceiling of its exact combined quota, even with different weights per row.
- Deterministic for an identical ordered batch, using exact Python fractions and an integral feasible circulation.
- Returns immutable tuples and exact Fraction totals. CLI writes integers and rational strings, with exit code 2 on invalid input.

Amounts are **integer units** of your choice: cents, yen, points, tokens, etc. One unit scale per batch. 1–200 rows, 1–100 columns, up to 40 decimal digits per amount and 15 per weight, at least one positive weight per row. Integer weights only. The library does not choose weights, convert currencies, compute tax, issue payments, guarantee legally acceptable allocations, or replace accounting controls. It finds *a* feasible matrix, not a minimum-error or minimum-change matrix. Altering the batch or reordering recipients can change prior rows. Allocate closed batches only; never silently recompute posted entries.

## Why not split each line independently?

Largest remainder on each row guarantees row balance, a useful feature of existing money libraries. It does not generally guarantee a one-unit bound on each recipient's entire batch. Penny Matrix solves both constraints together. See the [article](docs/article.md) for proof, example and limitations. Controlled rounding itself is a known mathematical technique.

## Tests

Independent exhaustive enumeration on 1,225 two-row cases, 500 seeded random varying-weight signed batches, 200×100 maximum dimensions, large integers, invalid inputs, and CLI checks. See `tests/test_allocation.py`. CI tests Python 3.10, 3.12 and 3.14; consult Actions for actual runner results.

MIT. Created with AI assistance; read and review before integrating into financial systems.
