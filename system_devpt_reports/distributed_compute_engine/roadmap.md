# DCE roadmap — unimplemented work only

> Implemented behaviour lives in README/architecture + completion
> report. Items leave this file when shipped and hardware-verified.

## Next up
| Item | Why | Depends on |
|---|---|---|
| Hardware acceptance run (spec §18) on Pi 01 + Pi 02 with measured throughput/memory/load/failure record | Alpha 0.1 cannot be declared complete without it | Pis on Tailscale, tokens provisioned |
| Coordinator suite green + M integration verification (concurrent-claim, lease-expiry retry with injected clock) | DCE core correctness | DeepSeek coordinator return |

## Deferred (spec §22 boundaries — do not build early)
| Item | Note |
|---|---|
| Android resource-reporting agents | separate worker class; after Pi acceptance |
| Native Android inference runtime adapters | runtime interface first (workload registry pattern exists) |
| Additional CPU/GPU runtimes; image/embedding/simulation workloads | measured selection before breadth |
| Local-cluster model pipeline experiments | no pooled-RAM assumptions |
| Worker reputation + contribution accounting | after trusted-private-network operation |
| Internal PIE Compute Credits | after accounting exists |
| Decentralized compute marketplace | last; trust model must prove out first |

## Standing constraints
No arbitrary-code workloads ever (allowlist only); no public bind;
no heavy deps on Pis; scheduler depends on capabilities/requirements,
never on a specific inference framework.
