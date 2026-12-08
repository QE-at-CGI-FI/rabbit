# Remediation: Rabbit Explorer (`/rabbit-ui`)

All fixes go in `rabbit_ui()` in `main.py`. The HTML is an f-string there, so **literal `{` `}` in CSS/JS must be doubled**.
The snippets below are already written that way so they can be pasted straight in.

---

## 1. Live region, output name, error wiring (F2, F6, F9): 4.1.3, 1.3.1, 3.3.1

**Context:** `#output` is a plain `<div>`. Its text changes to the result or to an error with no announcement. The `<label>Output</label>` above it has no `for=` and labels nothing.
The input never gets marked as invalid.

Before (`main.py:207-210`):
```html
<div>
  <label>Output</label>
  <div class="output-box empty" id="output">—</div>
</div>
```

After:
```html
<div>
  <span class="label" id="output-label">Output</span>
  <output class="output-box empty" id="output" for="n-input"
          aria-labelledby="output-label" aria-live="polite" aria-atomic="true">—</output>
</div>
```
Add `.label` to the existing `label {{ … }}` rule (`label, .label {{ … }}`) so it looks the same.
`<output>` has an implicit `role="status"`. The explicit `aria-live="polite"` is there for older screen readers.

On the input, point at the output so errors are read with the field:
```html
<input type="number" id="n-input" min="1" max="1473" required
       aria-describedby="n-hint output" placeholder="e.g. 8" />
```

In `runRabbit()`, set and clear the invalid state:
```js
const input = document.getElementById('n-input');
// on client- or server-side error:
input.setAttribute('aria-invalid', 'true');
// on success:
input.removeAttribute('aria-invalid');
```
Confidence **0.95**.

## 2. Keep keyboard focus on the button (F1): 2.4.3

**Context:** `btn.disabled = true` while the request runs. A disabled element cannot hold focus, so Chromium moves focus to `<body>`.
Verified: after Tab → Enter on the button, `document.activeElement` is `BODY`. A screen reader user is moved back to the top of the page.

Before (`main.py:236-237`, `257-258`):
```js
btn.disabled = true;
btn.textContent = 'Running…';
…
btn.disabled = false;
btn.textContent = 'Ask the rabbit';
```

After: block re-entry without removing focus:
```js
async function runRabbit() {{
  const btn = document.getElementById('run-btn');
  if (btn.getAttribute('aria-disabled') === 'true') return;
  …
  btn.setAttribute('aria-disabled', 'true');
  btn.textContent = 'Running…';
  …
  }} finally {{
    btn.removeAttribute('aria-disabled');
    btn.textContent = 'Ask the rabbit';
  }}
}}
```
CSS: change `button:disabled` to `button[aria-disabled="true"] {{ opacity: 0.5; cursor: progress; }}`.
Confidence **0.9**.

## 3. Contrast (F3, F4): 1.4.11, 1.4.3

| Element | Current | Ratio | Proposed | New ratio |
| --- | --- | --- | --- | --- |
| Input border vs card `#1e1e2e` | `#3d3d5c` | 1.58:1 ❌ (3:1) | `#6b6b99` | 3.27:1 ✅ |
| `.output-box.empty` text ("—", "…") on `#0f0f1a` | `#3d3d5c` | 1.83:1 ❌ (4.5:1) | `#8b8bb3` | 5.84:1 ✅ |
| Input placeholder on `#0f0f1a` (UA default) | `#757575` | 4.13:1 ❌ (4.5:1) | `#8b8bb3` | 5.84:1 ✅ |

```css
input[type="number"] {{ border: 1px solid #6b6b99; }}
input[type="number"]::placeholder {{ color: #8b8bb3; opacity: 1; }}
.output-box {{ border-color: #6b6b99; }}            /* keep the two boxes consistent */
.output-box.empty {{ color: #8b8bb3; font-size: 0.95rem; font-weight: 400; }}
```
Confidence **0.95**. The ratios were computed from the CSS hex values, and the placeholder colour was read from computed style.
These colours already pass and need no change: the h1 gradient (6.99–7.48:1), button text (5.17–5.70:1), labels (6.4:1), subtitle (7.42:1), result (7.48:1), error text (6.88:1) and code (9.97:1).

## 4. Focus indicator (F7): 2.4.7

**Context:** `input[type="number"] {{ outline: none; }}`. Focus is shown only by the 1px border changing from `#3d3d5c` to `#a78bfa`.

```css
input[type="number"]:focus-visible,
button:focus-visible,
pre:focus-visible {{
  outline: 2px solid #a78bfa;   /* 6.03:1 vs card #1e1e2e */
  outline-offset: 2px;
}}
```
Remove `outline: none;` from `input[type="number"]`, or leave it and rely on the more specific `:focus-visible` rule above.
Confidence **0.95**.

## 5. Instructions: range (F8): 3.3.2

**Context:** `max="1473"` exists, but users only find out about it from the error "n is too large; maximum supported value is 1473."
The only instruction, "Enter a positive integer", sits in the placeholder and disappears once the user types.

```html
<label for="n-input">Input</label>
<p class="hint" id="n-hint">A whole number from 1 to 1473.</p>
<input type="number" id="n-input" min="1" max="1473" required aria-describedby="n-hint output" … />
```
```css
.hint {{ font-size: 0.8rem; color: #94a3b8; margin: -0.25rem 0 0.5rem; }}   /* 6.4:1 on card */
```
Confidence **0.9**. Wording follows the server's 422 messages.

## 6. Scrollable code block (F5): 2.1.1

**Context:** `pre {{ overflow-x: auto; }}`. Below about 768 px the obfuscated script scrolls horizontally (axe `scrollable-region-focusable` at 320 px).
Chromium makes scrollers focusable automatically, but Safari does not.

```html
<pre id="code-display" tabindex="0" role="region" aria-labelledby="code-title">{rabbit_code}</pre>
…
<h2 id="code-title" style="margin-left:0.5rem;">rabbit.py</h2>
```
Confidence **0.9**. The focus style comes from section 4.

## 7. Landmarks (F10): best practice

```html
<body>
  <main>
    <h1>What does the rabbit return?</h1>
    …
  </main>
</body>
```
Because `body` is a flex column, add `main {{ display: contents; }}`. Alternatively, move the body's flex rules onto `main` (`width: 100%`).
Optionally use `<section aria-labelledby=…>` for the two cards. Confidence **0.95**.

## 8. Decorative dots: no change needed

The three `.dot` `<div>`s have no content and are ignored by assistive technology. ✅ Leave them as they are.

---

## Manual test checklist

- [ ] Tab through the page: input → button → code block (narrow) → browser. Every stop has a clearly visible ring.
- [ ] Type `8`, press Enter in the field: "34" is announced. Do the same with Tab → Enter on the button: it is announced and **focus stays on the button**.
- [ ] Enter `0` and then `1474`: the error is announced, the field is reported as "invalid", and the hint "1 to 1473" is read on focus.
- [ ] VoiceOver (Cmd+F5): the rotor (Ctrl+Opt+U) lists the main landmark and headings h1, h2, h2. The output is read as "Output, 34".
- [ ] NVDA/JAWS on Windows: same as above, and also check forced-colours / High Contrast mode.
- [ ] Browser zoom 200% and 400%: nothing is clipped, and the form stays usable.
- [ ] 320 px width: the code block scrolls with the arrow keys once focused, **in Safari**.
- [ ] No mouse at all: the complete journey works.
- [ ] Throttle the network to "Slow 3G": "Running…" is shown and the button cannot be triggered twice.
