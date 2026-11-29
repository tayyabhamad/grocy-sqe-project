/**
 * Environment for the use-case (E2E) suite. Everything can be overridden by env vars so the
 * same suite runs locally on Windows and on Linux in GitHub Actions.
 *
 *   GROCY_E2E_BASE_URL   base URL of the Grocy instance   (default http://127.0.0.1:18082)
 *   GROCY_E2E_INSTANCE   grocyctl instance name           (default e2e)
 *   GROCY_E2E_PYTHON     python executable for grocyctl   (default python on Windows, python3 elsewhere)
 *   GROCY_E2E_TZ         browser time zone; must equal PHP's time zone (default UTC, Grocy's default)
 */
import * as fs from 'fs';
import * as path from 'path';

export const REPO_ROOT = path.resolve(__dirname, '..', '..', '..', '..');
export const BASE_URL = (process.env.GROCY_E2E_BASE_URL ?? 'http://127.0.0.1:18082').replace(/\/$/, '');
export const INSTANCE = process.env.GROCY_E2E_INSTANCE ?? 'e2e';
export const PYTHON = process.env.GROCY_E2E_PYTHON ?? (process.platform === 'win32' ? 'python' : 'python3');
export const GROCYCTL = path.join(REPO_ROOT, 'tests', 'team', 'scripts', 'grocyctl.py');
export const SEED_FILE = path.join(REPO_ROOT, 'tests', 'team', 'scripts', 'seed_data.json');
export const EVIDENCE_DIR = path.join(REPO_ROOT, 'docs', 'sqe', 'evidence', 'e2e');

type SeedUser = { username: string; password: string; api_key: string; permissions?: string[] };
const seed = JSON.parse(fs.readFileSync(SEED_FILE, 'utf8')) as { users: Record<string, SeedUser> };

/** Synthetic test accounts from seed_data.json (see docs/sqe/00-test-basis.md section 4). */
export const USERS = {
  manager: seed.users.manager,
  clerk: seed.users.clerk,
  admin: seed.users.admin,
};
export type Role = 'manager' | 'clerk';

/** Seeded ids (deterministic, see docs/sqe/00-test-basis.md section 5). Verified at run time by the seed fixture. */
export const P = { keyboard: 1, mouse: 2, milk: 3, icecream: 4, flour: 5, discontinued: 6 } as const;
export const L = { fridge: 2, warehouse: 3, pantry: 4, freezer: 5 } as const;
