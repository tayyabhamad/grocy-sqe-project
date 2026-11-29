// k6 OSS load script — Area 3b performance (Member 3).
// Operation: GET /api/stock/products/{id} (read by both the purchase and the consume screen).
//
//   k6 run -e VUS=1 -e P95_MS=500  -e MAX_FAIL=0.001 tests/team/performance/k6/stock-read.js
//   k6 run -e VUS=5 -e P95_MS=1500 -e MAX_FAIL=0.01  tests/team/performance/k6/stock-read.js
//
// Env: BASE_URL (default http://127.0.0.1:18085), API_KEY (default: seeded manager key),
//      PRODUCT_ID (1), VUS, RAMP_S (10), STEADY_S (60), P95_MS, MAX_FAIL, RUN_LABEL.
//
// One ramping-vus scenario: RAMP_S seconds 0 -> VUS (warm-up, tagged phase=ramp, NOT measured),
// then STEADY_S seconds at VUS (tagged phase=steady, measured). Thresholds and the custom summary
// use only phase=steady samples.
import http from 'k6/http';
import { check } from 'k6';
import exec from 'k6/execution';
import { Rate, Counter } from 'k6/metrics';

const BASE_URL = (__ENV.BASE_URL || 'http://127.0.0.1:18085').replace(/\/$/, '');
const API_KEY = __ENV.API_KEY || 'sqe-manager-key-00000000000000000000000000000000';
const PRODUCT_ID = __ENV.PRODUCT_ID || '1';
const VUS = parseInt(__ENV.VUS || '1', 10);
const RAMP_S = parseInt(__ENV.RAMP_S || '10', 10);
const STEADY_S = parseInt(__ENV.STEADY_S || '60', 10);
const P95_MS = parseFloat(__ENV.P95_MS || '500');
const MAX_FAIL = parseFloat(__ENV.MAX_FAIL || '0.001');
const RUN_LABEL = __ENV.RUN_LABEL || `vus${VUS}`;

const unexpectedFailures = new Rate('unexpected_failures');
const steadyRequests = new Counter('steady_requests');

export const options = {
  scenarios: {
    stock_read: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: `${RAMP_S}s`, target: VUS },   // ramp (excluded)
        { duration: `${STEADY_S}s`, target: VUS }, // steady state (measured)
      ],
      gracefulRampDown: '0s',
      gracefulStop: '10s',
    },
  },
  thresholds: {
    'http_req_duration{phase:steady}': [`p(95)<=${P95_MS}`],
    'unexpected_failures{phase:steady}': [`rate<=${MAX_FAIL}`],
    'steady_requests': ['count>0'],
    'http_reqs{phase:steady}': ['count>0'],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  tags: { run: RUN_LABEL },
};

export default function () {
  const elapsedMs = Date.now() - exec.scenario.startTime;
  const phase = elapsedMs >= RAMP_S * 1000 ? 'steady' : 'ramp';
  const res = http.get(`${BASE_URL}/api/stock/products/${PRODUCT_ID}`, {
    headers: { 'GROCY-API-KEY': API_KEY, Accept: 'application/json' },
    tags: { phase, name: 'GET /api/stock/products/{id}' },
    timeout: '30s',
  });
  let ok = res.status === 200;
  if (ok) {
    try {
      const j = res.json();
      ok = String(j.product.id) === String(PRODUCT_ID) && !Number.isNaN(Number(j.stock_amount));
    } catch (e) {
      ok = false;
    }
  }
  check(res, { 'status 200 and body has product + stock_amount': () => ok }, { phase });
  unexpectedFailures.add(!ok, { phase });
  if (phase === 'steady') {
    steadyRequests.add(1);
  }
}

// No handleSummary(): k6 prints its normal end-of-test summary and --summary-export writes the raw
// JSON; tests/team/performance/run_k6_runs.py derives p95 / RPS / failure % of the steady phase from it.
