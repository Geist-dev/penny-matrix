"""Exact batch allocation with per-row and per-column rounding bounds."""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from math import floor, ceil

__version__ = "1.0.0"


@dataclass(frozen=True)
class Allocation:
    """Immutable result. Columns follow the caller's recipient order."""
    shares: tuple[tuple[int, ...], ...]
    column_totals: tuple[int, ...]
    exact_column_totals: tuple[Fraction, ...]


@dataclass
class _Edge:
    to: int
    reverse: int
    capacity: int


class _Flow:
    def __init__(self, size):
        self.adj = [[] for _ in range(size)]

    def edge(self, u, v, capacity):
        a = _Edge(v, len(self.adj[v]), capacity)
        b = _Edge(u, len(self.adj[u]), 0)
        self.adj[u].append(a)
        self.adj[v].append(b)
        return a

    def send(self, source, sink, target):
        total = 0
        while total < target:
            level = [-1] * len(self.adj)
            level[source] = 0
            queue = deque([source])
            while queue:
                u = queue.popleft()
                for e in self.adj[u]:
                    if e.capacity and level[e.to] < 0:
                        level[e.to] = level[u] + 1
                        queue.append(e.to)
            if level[sink] < 0:
                break
            pos = [0] * len(self.adj)

            def push(u, amount):
                if u == sink:
                    return amount
                while pos[u] < len(self.adj[u]):
                    e = self.adj[u][pos[u]]
                    if e.capacity and level[e.to] == level[u] + 1:
                        sent = push(e.to, min(amount, e.capacity))
                        if sent:
                            e.capacity -= sent
                            self.adj[e.to][e.reverse].capacity += sent
                            return sent
                    pos[u] += 1
                return 0

            while total < target:
                sent = push(source, target - total)
                if not sent:
                    break
                total += sent
        return total


def allocate(totals, weights):
    """Allocate signed integer totals with one nonnegative integer weight row per total.

    Each row sums exactly to its input total. Each cell AND column total lies
    between floor and ceiling of its exact proportional quota. Zero weight
    always yields zero. Deterministic for the same ordered batch; does not
    optimize total error or promise consistency between different batches.
    Supports up to 200 rows, 100 columns, and 40 decimal digits per total and 15 per weight.
    """
    totals = tuple(totals)
    weights = tuple(tuple(row) for row in weights)
    if not 1 <= len(totals) <= 200 or len(weights) != len(totals):
        raise ValueError("Provide 1–200 totals and exactly one weight row per total")
    m, n = len(totals), len(weights[0])
    if not 1 <= n <= 100 or any(len(row) != n for row in weights):
        raise ValueError("Weight rows must have the same 1–100 columns")
    if any(type(x) is not int or abs(x) >= 10**40 for x in totals):
        raise ValueError("Totals must be signed integers with at most 40 digits")
    if any(type(w) is not int or not 0 <= w < 10**15 for row in weights for w in row):
        raise ValueError("Weights must be nonnegative integers with at most 15 digits")
    if any(sum(row) == 0 for row in weights):
        raise ValueError("Every weight row needs at least one positive weight")

    quota = [[Fraction(t * w, denominator) for w in row]
             for t, row, denominator in zip(totals, weights, map(sum, weights))]
    base = [[floor(q) for q in row] for row in quota]
    need = [t - sum(row) for t, row in zip(totals, base)]
    exact = tuple(sum(row[j] for row in quota) for j in range(n))
    low = [floor(exact[j]) - sum(row[j] for row in base) for j in range(n)]
    high = [ceil(exact[j]) - sum(row[j] for row in base) for j in range(n)]

    # Feasible circulation: S -> rows -> columns -> T -> S.
    # Convert every lower bound into a node imbalance, then satisfy the
    # imbalances via a super-source and super-sink.
    s, t = m + n, m + n + 1
    ss, tt = t + 1, t + 2
    network = _Flow(tt + 1)
    balance = [0] * (t + 1)

    def bounded(u, v, minimum, maximum):
        balance[u] -= minimum
        balance[v] += minimum
        return network.edge(u, v, maximum - minimum)

    cells = []
    for i, count in enumerate(need):
        bounded(s, i, count, count)
        for j in range(n):
            if quota[i][j].denominator != 1:
                cells.append((i, j, bounded(i, m+j, 0, 1)))
    for j in range(n):
        bounded(m+j, t, low[j], high[j])
    bounded(t, s, 0, sum(need))
    demand = 0
    for v, b in enumerate(balance):
        if b > 0:
            network.edge(ss, v, b)
            demand += b
        elif b < 0:
            network.edge(v, tt, -b)
    if network.send(ss, tt, demand) != demand:
        raise ArithmeticError("Internal error: feasible circulation was not found")
    for i, j, e in cells:
        base[i][j] += 1 - e.capacity
    matrix = tuple(tuple(row) for row in base)
    columns = tuple(sum(row[j] for row in matrix) for j in range(n))
    # Fail closed if implementation invariants are ever violated.
    if (any(sum(row) != t for row, t in zip(matrix, totals))
        or any(not floor(q) <= x <= ceil(q) for values, qs in zip(matrix, quota) for x, q in zip(values, qs))
        or any(not floor(q) <= x <= ceil(q) for x, q in zip(columns, exact))):
        raise ArithmeticError("Internal error: allocation invariant violated")
    return Allocation(matrix, columns, exact)
