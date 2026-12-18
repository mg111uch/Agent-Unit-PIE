# Agent Availability

States:
| State | Meaning |
|---|---|
| AVAILABLE | Can accept a development turn |
| WORKING | Currently authoring or reviewing |
| RATE_LIMITED | Temporary provider quota restriction |
| UNAVAILABLE | Provider/model unavailable |
| STANDBY | Registered but not currently participating |
| RETIRED | No longer used; history retained |

Current status: recorded in `AGENT_REGISTRY.md`. Update manually after each
exchange until Stage 3 automation. Record rate-limit/unavailability skips in the
participation notes so fair rotation is auditable. Do not equalize handout counts;
value contribution, not volume.
