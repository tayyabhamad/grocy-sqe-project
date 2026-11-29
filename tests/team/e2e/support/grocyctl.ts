import { execFileSync } from 'child_process';
import { GROCYCTL, INSTANCE, PYTHON, REPO_ROOT } from './env';

function run(args: string[]): string {
  return execFileSync(PYTHON, ['-I', GROCYCTL, ...args], { cwd: REPO_ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
}

function sleep(ms: number) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

/** Restore the golden (freshly seeded) database of the e2e instance. Retries because on Windows
 *  the SQLite file can be locked for a moment by the PHP process finishing a request. */
export function resetInstance(): void {
  let lastError: unknown;
  for (let attempt = 1; attempt <= 6; attempt++) {
    try {
      run(['reset', INSTANCE]);
      return;
    } catch (e) {
      lastError = e;
      sleep(500 * attempt);
    }
  }
  throw new Error(`grocyctl reset ${INSTANCE} failed: ${String(lastError)}`);
}

export type SeedInfo = {
  base_url: string;
  users: Record<string, { id: number; username: string }>;
  locations: Record<string, number>;
  quantity_units: Record<string, number>;
  products: Record<string, { id: number; name: string }>;
};

let cachedInfo: SeedInfo | undefined;
export function seedInfo(): SeedInfo {
  if (!cachedInfo) cachedInfo = JSON.parse(run(['info', INSTANCE])) as SeedInfo;
  return cachedInfo;
}
