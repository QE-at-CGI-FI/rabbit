// Timing and two-simultaneous-users checks for GET /rabbit/{n}. Not a load test.
//
// Phase 1, "solo" (in setup, so it runs alone and first): one user asks for each
// n a few times. This gives a latency baseline per n.
// Phase 2, "two_users": two users ask at the same time. Each answer must match,
// byte for byte, what the API returned when it was asked alone, and latency is
// reported next to the solo baseline.
//
// The answers are compared with the solo answers, not with a Fibonacci oracle.
// Results for n >= 71 are knowingly imprecise (float Binet formula), and that
// defect is covered elsewhere. Here the question is whether concurrency changes
// an answer. The raw body is compared because JSON.parse would round the
// 308-digit result for n = 1473 to a float.
//
//   k6 run k6/rabbit.js                                   # http://localhost:8000, key "aaa"
//   k6 run -e BASE_URL=https://... -e API_KEY=... k6/rabbit.js
//
// The latency thresholds are placeholders: nothing in the API states a latency budget.

import http from 'k6/http';
import { check, fail, sleep } from 'k6';
import { Counter } from 'k6/metrics';

const BASE_URL = (__ENV.BASE_URL || 'http://localhost:8000').replace(/\/$/, '');
const API_KEY = __ENV.API_KEY || 'aaa';
const SOLO_ROUNDS = Number(__ENV.SOLO_ROUNDS || 5);
const TWO_USER_DURATION = __ENV.TWO_USER_DURATION || '20s';
const SOLO_BUDGET_MS = Number(__ENV.SOLO_BUDGET_MS || 1000);
const TWO_USER_BUDGET_MS = Number(__ENV.TWO_USER_BUDGET_MS || 2000);

// Smallest, last exact (70), first imprecise (71), a mid value, and the maximum.
const N_VALUES = [1, 8, 70, 71, 500, 1473];

const mismatches = new Counter('answer_differs_from_solo');

const thresholds = {
  checks: ['rate==1'],
  answer_differs_from_solo: ['count==0'],
  'http_req_failed{phase:solo}': ['rate==0'],
  'http_req_failed{phase:two_users}': ['rate==0'],
  'http_req_duration{phase:solo}': [`p(95)<${SOLO_BUDGET_MS}`],
  'http_req_duration{phase:two_users}': [`p(95)<${TWO_USER_BUDGET_MS}`],
};
// Per-n timings, so the end-of-test summary lists solo and two-user latency side by side.
for (const n of N_VALUES) {
  thresholds[`http_req_duration{phase:solo,n:${n}}`] = [`max<${SOLO_BUDGET_MS * 3}`];
  thresholds[`http_req_duration{phase:two_users,n:${n}}`] = [`max<${TWO_USER_BUDGET_MS * 3}`];
}

export const options = {
  setupTimeout: '180s',
  scenarios: {
    two_users: {
      executor: 'constant-vus',
      exec: 'twoUsers',
      vus: 2,
      duration: TWO_USER_DURATION,
    },
  },
  thresholds,
  summaryTrendStats: ['min', 'med', 'p(95)', 'max'],
};

function ask(n, phase) {
  return http.get(`${BASE_URL}/rabbit/${n}`, {
    headers: { 'X-API-Key': API_KEY },
    tags: { n: String(n), name: `${BASE_URL}/rabbit/{n}`, phase },
  });
}

// Runs once, by one user, before the two-user scenario starts.
export function setup() {
  // Warm-up round: absorbs any cold start and records the reference answers.
  const reference = {};
  for (const n of N_VALUES) {
    const res = ask(n, 'warmup');
    if (res.status !== 200) {
      fail(`GET /rabbit/${n} returned ${res.status} during warm-up: ${res.body}`);
    }
    reference[n] = res.body;
  }
  // Solo baseline.
  for (let round = 0; round < SOLO_ROUNDS; round++) {
    for (const n of N_VALUES) {
      verify(ask(n, 'solo'), n, reference);
    }
  }
  return reference;
}

function verify(res, n, reference) {
  const same = res.body === reference[n];
  if (!same) {
    mismatches.add(1, { n: String(n) });
  }
  check(res, {
    'status is 200': (r) => r.status === 200,
    'input echoes n': (r) => r.status === 200 && r.json('input') === n,
    'answer equals the solo answer': () => same,
  });
}

export function twoUsers(reference) {
  const n = N_VALUES[Math.floor(Math.random() * N_VALUES.length)];
  verify(ask(n, 'two_users'), n, reference);
  // A short pause keeps this two people using the app, not two clients hammering it.
  // The pauses are shorter than a request, so the two users' requests still overlap.
  sleep(Math.random() * 0.3);
}
