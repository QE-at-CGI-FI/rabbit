# ui-input-domain-matches-api

## Evidence
UI script: `const n = parseInt(value, 10); if (!n || n < 1) { error }`.
- `1.9` → 1 (silently); `1e3` → 1; `12abc` → 12; `0x1A` → 0 → error; `-3` → error.
- There is no check against 1473. The `max` attribute only affects the browser's spinner and validation styling, so the API's error message is shown instead.

## Open questions
- Does a real browser's `type=number` field turn `12abc` into an empty string first? That would make some cases unreachable from the UI. Not tested in a browser.
