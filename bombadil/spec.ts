// Bombadil specification for the rabbit UI (/rabbit-ui).
//
// Each exported property maps to a property in scratchbook/property-catalog.md
// (slug in brackets). Only the properties a user can observe through the
// browser are here; the API-only ones are covered by tests/ and k6/.
//
// How the oracle works: the first time the extractor runs on a page, it wraps
// window.fetch and Response.prototype.json. The wrapper records, for every
// /rabbit/{n} request, what was in the input field when the request was sent,
// which n was sent, the status, and the raw response text. The raw text keeps
// the API's exact digits, which JSON.parse loses above 2^53. The page itself
// is not changed: the wrapper calls the originals and returns the same values.

import { always, eventually, now } from "@antithesishq/bombadil";
import {
  actions,
  extract,
  getFingerprint,
  registerCustomAction,
  weighted,
} from "@antithesishq/bombadil/browser";
import { reload } from "@antithesishq/bombadil/browser/defaults/actions";

// Default properties, except noHttpErrorCodes: the UI gets 422 for values
// above 1473 by design, so every out-of-range input would be reported.
export {
  noConsoleErrors,
  noUncaughtExceptions,
  noUnhandledPromiseRejections,
} from "@antithesishq/bombadil/browser/defaults/properties";

const MAX_N = 1473;

type Sent = { n: string; typed: string };
type Answer = { n: string; status: number; raw: string };
type Probe = { sent: Sent[]; lastAnswer: Answer | null };

// ---------------------------------------------------------------- extractors

const probe = extract((state): Probe | null => {
  const w = state.window as any;
  if (!w.__rabbitProbe) {
    const record: Probe = { sent: [], lastAnswer: null };
    const meta = new WeakMap<Response, string>();
    const originalFetch = w.fetch.bind(w);
    w.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input instanceof Request ? input.url : input);
      const match = url.match(/\/rabbit\/([^/?#]*)/);
      if (!match) return originalFetch(input, init);
      const field = state.document.getElementById("n-input") as HTMLInputElement | null;
      const n = decodeURIComponent(match[1]);
      record.sent.push({ n, typed: field?.value ?? "" });
      const response: Response = await originalFetch(input, init);
      meta.set(response, n);
      return response;
    };
    const originalJson = w.Response.prototype.json;
    w.Response.prototype.json = async function (this: Response) {
      const n = meta.get(this);
      if (n === undefined) return originalJson.call(this);
      const raw = await this.text();
      // Recorded right before the page writes the output, so lastAnswer is
      // always the answer the output box is about to show.
      record.lastAnswer = { n, status: this.status, raw };
      return JSON.parse(raw);
    };
    w.__rabbitProbe = record;
  }
  const p = w.__rabbitProbe as Probe;
  return { sent: p.sent.slice(-1), lastAnswer: p.lastAnswer };
});

const output = extract((state) => {
  const el = state.document.getElementById("output");
  if (!el) return null;
  const kind = el.classList.contains("error")
    ? "error"
    : el.classList.contains("empty")
      ? "empty"
      : "result";
  return { text: el.textContent ?? "", kind };
});

const running = extract((state) => {
  const btn = state.document.getElementById("run-btn") as HTMLButtonElement | null;
  return btn?.disabled ?? false;
});

const field = extract((state) => {
  const el = state.document.getElementById("n-input") as HTMLInputElement | null;
  if (!el) return null;
  const rect = el.getBoundingClientRect();
  return {
    value: el.value,
    focused: state.document.activeElement === el,
    fingerprint: getFingerprint(el),
    point: { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 },
  };
});

const button = extract((state) => {
  const el = state.document.getElementById("run-btn");
  if (!el) return null;
  const rect = el.getBoundingClientRect();
  return {
    fingerprint: getFingerprint(el),
    point: { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 },
  };
});

// Inline scripts that put a literal value into an X-API-Key header.
const hardcodedKeys = extract((state) =>
  Array.from(state.document.querySelectorAll("script:not([src])"))
    .map((s) => s.textContent ?? "")
    .flatMap((code) =>
      Array.from(code.matchAll(/['"]X-API-Key['"]\s*:\s*['"]([^'"]+)['"]/gi)),
    )
    .map((m) => m[0]),
);

// ------------------------------------------------------------------- helpers

function resultDigits(raw: string): string | null {
  return raw.match(/"result"\s*:\s*(-?\d+)/)?.[1] ?? null;
}

function fibPlusOne(n: number): string {
  // F(n+1) with exact integers: F(1)=1, F(2)=1, so rabbit(1)=1, rabbit(2)=2.
  let a = 1n;
  let b = 1n;
  for (let i = 1; i < n; i++) [a, b] = [b, a + b];
  return b.toString();
}

const isCanonical = (s: string) => /^[1-9][0-9]*$/.test(s);

// The answer that the output box currently shows as a result, if any.
const shownResult = () => {
  const out = output.current;
  const answer = probe.current?.lastAnswer;
  if (!out || out.kind !== "result" || !answer || answer.status !== 200) return null;
  return { text: out.text, answer };
};

// ---------------------------------------------------------------- properties

// [ui-shows-api-result-exactly] The UI displays the same digits as the API.
// Expected to fail from n = 80: the page shows a JS number, not the digits.
export const uiShowsApiResultExactly = always(() => {
  const shown = shownResult();
  return shown === null || shown.text === resultDigits(shown.answer.raw);
});

// [result-is-exact-fib-n-plus-1] What the user sees is the exact F(n+1).
// Expected to fail from n = 71 (API float drift), and from n = 80 also
// because of the UI's own formatting.
export const uiShowsExactFibonacci = always(() => {
  const shown = shownResult();
  if (shown === null || !isCanonical(shown.answer.n)) return true;
  return shown.text === fibPlusOne(Number(shown.answer.n));
});

// [ui-input-domain-matches-api] The UI sends the number the user typed, or
// refuses. Compared as numbers, so "01" sending 1 is fine.
// Expected to fail for "1.9" and "1e3", which parseInt turns into 1.
export const uiSendsWhatWasTyped = always(() => {
  const last = probe.current?.sent[0];
  return last === undefined || Number(last.n) === Number(last.typed);
});

// [api-key-not-published-to-clients] Unreachable: the page source contains
// a hard-coded API key. Expected to fail in the first state.
export const apiKeyNotInPage = always(() => hardcodedKeys.current.length === 0);

// [valid-range-returns-integer-result] Every n in 1..1473 sent by the UI gets
// 200 with an integer result.
export const inRangeGetsIntegerResult = always(() => {
  const a = probe.current?.lastAnswer;
  if (!a || !isCanonical(a.n) || Number(a.n) > MAX_N) return true;
  return a.status === 200 && resultDigits(a.raw) !== null;
});

// [out-of-range-rejected-with-422] Values above 1473 are rejected, and the UI
// shows an error, never a number.
export const outOfRangeShowsError = always(() => {
  const a = probe.current?.lastAnswer;
  if (!a || !isCanonical(a.n) || Number(a.n) <= MAX_N) return true;
  const ok = a.status === 422 && resultDigits(a.raw) === null;
  return ok && (running.current || output.current?.kind === "error");
});

// [no-client-input-causes-5xx] Nothing the user can type gets a server error.
export const noServerErrors = always(() => {
  const a = probe.current?.lastAnswer;
  return !a || a.status < 500;
});

// [service-recovers-after-burst] Liveness: a request started from the UI
// finishes (the button is enabled again) within 15 seconds.
export const requestEventuallyCompletes = always(
  now(() => running.current).implies(
    eventually(() => !running.current).within(15, "seconds"),
  ),
);

// ------------------------------------------------------------------- actions

// Clears the input field, so the next typed text is the whole value.
const clearInput = registerCustomAction("clearInput", async (document) => {
  const el = document.getElementById("n-input") as HTMLInputElement | null;
  if (!el) throw new Error("input not found");
  el.value = "";
  el.dispatchEvent(new Event("input", { bubbles: true }));
});

// What to type. Mostly valid n, to exercise result display across the range,
// plus the boundaries and the non-canonical forms from the scratchbook.
const VALID = "[1-9][0-9]{0,2}|1[0-3][0-9]{2}|14[0-6][0-9]|147[0-3]";
const EDGES = "0|1|2|70|71|79|80|101|102|1473|1474|2000|-3|1\\.9|1e3|12abc|0x1A|\\+5|01";

const useInput = actions(() => {
  const f = field.current;
  if (!f) return [];
  const click = { Click: { fingerprint: f.fingerprint, point: f.point } };
  if (!f.focused) return [click];
  return [
    { TypeText: { text: { Regexp: `(${VALID})` } } },
    { TypeText: { text: { Regexp: `(${EDGES})` } } },
    clearInput(),
    click,
  ];
});

const submit = actions(() => {
  const b = button.current;
  const f = field.current;
  const out = [];
  if (b) out.push({ Click: { fingerprint: b.fingerprint, point: b.point } });
  // Enter works even while a request is running (the button is disabled,
  // but the keydown handler doesn't check), so overlapping requests happen.
  if (f?.focused) out.push({ PressKey: { code: 13 } });
  return out;
});

export const explore = weighted([
  [20, useInput],
  [10, submit],
  [1, reload],
  [2, actions(() => ["Wait"])],
]);
