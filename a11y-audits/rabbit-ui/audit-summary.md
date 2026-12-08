# Accessibility audit: Rabbit Explorer (`/rabbit-ui`)

| | |
| --- | --- |
| URL | https://api-production-d3790.up.railway.app/rabbit-ui |
| Source | `main.py` (`rabbit_ui()`, inline HTML/CSS/JS) |
| Date | 2026-12-08 |
| Standard | WCAG 2.2 AA (EN 301 549 clause 9) |
| Tools | axe-core 4.10.2 (injected from cdnjs), playwright-cli 0.1.13 (Chromium), skill scripts `page-info.js`, `focus-probe.js`, `keyboard-walk.sh`; contrast computed by hand from the CSS |
| States tested | initial load; valid result (n=8 → 34); client-side error (n=0); server error (n=1474); 320 px viewport |
| Failed / skipped | Nothing failed. pa11y and Lighthouse were not run because axe loaded without problems. |

## Verdict: **not AA-ready yet** (but close)

- Critical findings: **0** ✅
- BLOCKS-USAGE findings: **0** ✅
- Serious findings: **5** ❌ (limit is 3)
- Main journey by keyboard only: **works** ✅ (type a number, then Enter or Tab → Enter). The focus-loss issue (F1) makes it awkward.

Each fix is small; the effort estimate is about 2.5 h in total and all changes go in one function in `main.py`.
axe on its own reports only 2 moderate best-practice issues. Most of the findings below come from the keyboard, state and contrast checks.

## POUR overview

| Principle | SC | Finding | Impact | EN 301 549 |
| --- | --- | --- | --- | --- |
| Perceivable | 1.3.1 Info & relationships | F6 "Output" label not associated | moderate | 9.1.3.1 |
| Perceivable | 1.4.3 Contrast (minimum) | F4 empty/loading text 1.83:1; placeholder 4.13:1 | serious | 9.1.4.3 |
| Perceivable | 1.4.11 Non-text contrast | F3 input border 1.58:1 | serious | 9.1.4.11 |
| Operable | 2.1.1 Keyboard | F5 scrollable code block has no tabindex (narrow screens, non-Chromium) | serious | 9.2.1.1 |
| Operable | 2.4.3 Focus order | F1 focus drops to `<body>` after the button is pressed | serious | 9.2.4.3 |
| Operable | 2.4.7 Focus visible | F7 input focus shown only by a 1px colour change | moderate | 9.2.4.7 |
| Understandable | 3.3.1 Error identification | F9 field not marked invalid | moderate | 9.3.3.1 |
| Understandable | 3.3.2 Labels or instructions | F8 range 1–1473 not stated | moderate | 9.3.3.2 |
| Robust | 4.1.3 Status messages | F2 result/errors not announced | serious | 9.4.1.3 |
| (best practice) | — | F10 no `<main>` / landmarks | moderate | — |

**Passes worth noting:** `lang="en"`, page title, h1 → h2 outline, input has a programmatic label, the button has a name, there is no positive tabindex and no keyboard trap (the tab cycle is input → button → browser chrome), and there is no horizontal page scroll at 320 px.
axe returned 2 "incomplete" contrast results on gradients. They were resolved by computing both ends of each gradient: h1 is 6.99:1 and 7.48:1, and the button's white text is 5.70:1 and 5.17:1. **Both pass.**

## Priorities (impact × severity ÷ effort)

| # | ID | Finding | Impact | User impact | Effort | Priority |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | F2 | Output not a live region: results and errors are silent | serious | IMPAIRS | 0.25 h | 56 |
| 2 | F3 | Input border contrast 1.58:1 | serious | IMPAIRS | 0.25 h | 56 |
| 3 | F4 | "—" / "…" text contrast 1.83:1 | serious | IMPAIRS | 0.25 h | 56 |
| 4 | F5 | `<pre>` scroll region not focusable | serious | IMPAIRS | 0.25 h | 56 |
| 5 | F6 | Orphan "Output" `<label>` | moderate | IMPAIRS | 0.25 h | 32 |
| 6 | F7 | Weak input focus indicator (`outline: none`) | moderate | IMPAIRS | 0.25 h | 32 |
| 7 | F8 | Range 1–1473 not communicated up front | moderate | IMPAIRS | 0.25 h | 32 |
| 8 | F1 | Keyboard focus lost when button is disabled | serious | IMPAIRS | 0.5 h | 28 |
| 9 | F9 | No `aria-invalid` / `aria-describedby` on error | moderate | MINOR | 0.25 h | 16 |
| 10 | F10 | No `<main>` landmark | moderate | MINOR | 0.25 h | 16 |

F1 and F2 together have the biggest real-world effect. A screen reader user who presses the button hears nothing and is moved to the top of the page.
Fix those two first, whatever the formula says.

## User impact

- **Screen reader users:** F2 (result silent), F1 (context lost), F6 (output has no name), F9, F10. Also: `rabbit.py` is obfuscated code. A screen reader reads it as a long run of symbols, and that cannot be fixed without changing what the exercise is.
- **Keyboard / motor:** F1 (focus jumps to the top), F5 (code cannot be scrolled in Safari at narrow widths), F7.
- **Low vision:** F3 (the field is hard to find on the card), F4 (the "…" loading text is almost invisible), F7.
- **Cognitive:** F8 (the limit is only discovered from an error message).
- Colour blindness: errors are given as text, not by red alone ✅. Vestibular: only 0.2 s hover/press transitions, no `prefers-reduced-motion` needed. Deaf/HoH: no media.

## Coverage limits: what this audit did *not* verify

- No real screen reader pass (VoiceOver/NVDA/JAWS); announcements are inferred from the DOM.
- Browser zoom at 200%/400% and text-spacing overrides (1.4.12) were not tested. The 320 px viewport was used as a proxy for reflow.
- Only Chromium was used. F5 matters mainly in Safari, which was not run.
- Windows High Contrast / forced-colours mode was not tested.
- Slow and failed network states were not tested (e.g. "Network error: …" and a long "Running…" phase).
- Automated and scripted checks are not a conformance claim.

See `remediation.md` for copy-paste fixes and `violations.json` for the raw data.
