---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Lens 2: Coverage Balance

## Summary
Every risk area in `sut-analysis.md` (B1–B10) has at least one property. The balance across assertion types is skewed towards `Always`.

## Risk area → properties
| SUT analysis risk | Properties | Verdict |
| --- | --- | --- |
| B1–B3 precision and offset | 4 | Covered |
| B4 UI display | 1 | Covered |
| B5 key exposure | 1 | Covered |
| B6 HTTPS downgrade | 1 | Covered |
| B7 lenient parsing | 2 | Covered |
| B8 error schema | 1 | Covered |
| B9 duplicate headers | 1 | Covered |
| B10 UI truncation | 1 | Covered |
| Cold start (3.5 s first request) | 0 | **Gap** |
| Latency under burst | 1 | Covered |
| Unknown internal dependency | 1 | Covered, but blocked |
| CORS / OPTIONS 405 | 0 | Not a risk unless cross-origin clients are intended. Noted, not added. |

## Assertion-type balance
`Always` 16, `Unreachable` 1, `AlwaysOrUnreachable` 1, `Sometimes` 1, `Reachable` 1. Liveness is thin: one property. The startup gap is a second liveness candidate.

## Component spread
All properties target the single public service. The conditional compute component has one property. That's appropriate for what's known.
