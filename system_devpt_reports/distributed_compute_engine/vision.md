# DCE vision — where Alpha 0.1 sits

## The problem
PIE's cognition (kernel) increasingly wants compute that a single
laptop supplies unreliably: simulations, backtests, inference for
twins/models. Owned edge devices (Pis now, phones later) are idle
most of the time. DCE turns owned hardware into a private, managed
compute pool — without a marketplace, without exposing anything
publicly, and without making workers carry big dependencies.

## Boundary that does not move
PIE Kernel owns cognition: planning, decomposition, memory, decisions.
DCE owns resources: registration, scheduling, execution, delivery.
DCE never becomes a second cognitive engine, and workers never accept
arbitrary code — work enters only as reviewed, allowlisted workload
types with bounded inputs. This boundary is what makes untrusted-ish
edge execution safe to grow.

## Trajectory (each step evidence-gated, spec §22)
1. **Alpha 0.1 (now):** reliable distributed task execution on 2 Pis —
   prove register→claim→execute→result→retry end-to-end with measured
   numbers, plus hardware acceptance on real devices.
2. **Measured workload selection:** add workload types (image/embedding/
   simulation/data-processing) behind the same execution interface;
   scheduler learns from performance history (still rule-first).
3. **Android worker class:** resource-reporting agents on phones;
   native runtime adapters behind workload interfaces — a separate
   worker class, not a port of the Pi agent.
4. **Local-cluster experiments:** model pipeline experiments across
   devices (no pooled-memory assumptions, no tensor parallelism on
   1GB Pis without evidence it fits).
5. **Trusted private networks → wider pools:** reputation/contribution
   accounting, internal compute credits, and only then marketplace
   questions — each gated on the trust model actually working.

## Non-goals (standing)
No distributed training in this line; no public compute marketplace;
no cryptocurrency; no memory pooling across devices; no ML-based
scheduling until rule-based scheduling has measured baselines to beat.
