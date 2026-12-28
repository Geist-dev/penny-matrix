# Stop paying the same person the rounding penny

A small case: ten independent one-unit charges are shared equally by three people. Rounding each row downward loses the entire ten units. Largest remainder closes each row, but when the tie order is fixed it can put all ten units in the same column. The exact column quota is 10/3 everywhere; totals 10, 0, 0 are far from that ideal.

This article demonstrates **controlled rounding of a batch**, using integer minor units and rational weights. It is not a new rounding theorem. The problem is familiar in expense software: [Cashew issue #980](https://github.com/jameskokoska/Cashew/issues/980) documents mismatching displayed split totals. [Centsplit](https://github.com/asadfromearth/centsplit) describes largest remainder for single allocations; the [Rust billing matrix function](https://docs.rs/billing/latest/billing/fn.split_matrix.html) documents its per-row method and distinguishes it from strict whole-matrix column bounds. Their documentation is the comparison here; we have not benchmarked either implementation.

## From quotas to flow

Let each cell's exact quota be q. Start at its floor; each fractional cell is then eligible to receive exactly one extra unit. (For a negative quota, floor is the more negative integer, so adding one approaches zero.)

A row needs precisely its integer input amount minus the sum of its cell floors. A column needs at least floor(sum of exact quotas) minus its base total, and at most ceiling(sum of exact quotas) minus its base total.

Build a network: source → rows with fixed row demands; row → column with capacity 1 only for fractional cells; column → sink with lower and upper bounds as above. Add sink → source. Subtract lower bounds and solve the resulting balance problem with a super-source and super-sink. This is the standard integral-flow approach to matrix rounding (see [MIT 6.046J practice quiz](https://ocw.mit.edu/courses/6-046j-design-and-analysis-of-algorithms-spring-2012/dd6edc22be239cbe8ea0221012c245de_MIT6_046JS12_quiz2prac_sol.pdf#page=6)).

Why is a feasible integer solution available? Each cell's fractional part is itself a feasible *fractional* flow: the row demands are integers because row totals are integers, and column fractional sums lie within the calculated integer bounds. Every edge capacity and lower bound in the transformed network is integral. An integral maximum flow can therefore satisfy all the balance demands. Adding the resulting zero/one decisions to cell floors gives the promised integer matrix. The implementation uses exact Fraction arithmetic, not converted floats, and independently checks the three output constraints.

## Reproduce the difference

Run `python -m penny_matrix examples/tiny.json`. Ten unit rows produce columns 4,3,3 rather than 10,0,0 with a fixed-tie per-row allocator. Both methods conserve the sum of each row; only the former also bounds the error of each column to less than one unit (or zero for an exact integer quota).

The varying-weight example includes one negative line. Its totals are 348 units; column quotas 1901/12, 125/2 and 1525/12 are rounded to 158, 63 and 127. All five row amounts still reconcile. No recipient is assigned a nonzero amount on a row where they have zero weight.

## Verification

Run `python -m unittest discover -s tests -v`. The test suite checks returned matrices against independently enumerated feasible possibilities for 1,225 signed two-row/three-column cases. It adds 500 deterministic random batches, a 200×100 all-fractional-cell case, huge integer inputs and CLI error behavior.

## What this does not solve

The algorithm returns *one* feasible assignment. It does not minimize rounding error across all individual cells or choose which recipients should pay. A changed batch can change earlier allocations, and repeated separate batches can accumulate drift, so persist finalized entries. The whole batch must use the same integer unit. No tax, foreign exchange, accounting compliance or payment processing is implied. For real deployments, test your rules with your own inputs and get domain review.

This is a small standalone implementation with disclosed AI assistance. It is intended as a reproducible engineering example and a reusable primitive for developers, not a claim of market novelty.
