/**
 * Resets the security instance to the golden seeded database before the suite and clears old
 * raw access-matrix records. Set SEC_SKIP_RESET=1 when the instance is managed elsewhere (e.g. CI
 * already ran `grocyctl.py up sec 18084`). PYTHON_BIN / SEC_INSTANCE override the defaults.
 */
import { execFileSync } from 'child_process';
import * as fs from 'fs';
import * as path from 'path';
import { REPO_ROOT, RAW_DIR, CONTROLS_RAW_DIR, ensureDirs } from './support/common';

export default async function globalSetup(): Promise<void> {
  ensureDirs();
  // The ZAP traffic run (ZAP_PROXY set) does not produce access-matrix records, so it keeps them.
  if (!process.env.SEC_KEEP_RAW && !process.env.ZAP_PROXY) {
    for (const dir of [RAW_DIR, CONTROLS_RAW_DIR]) {
      if (!fs.existsSync(dir)) continue;
      for (const f of fs.readdirSync(dir)) if (f.endsWith('.json')) fs.unlinkSync(path.join(dir, f));
    }
  }
  if (process.env.SEC_SKIP_RESET === '1') return;
  const instance = process.env.SEC_INSTANCE || 'sec';
  if (!fs.existsSync(path.join(REPO_ROOT, 'instances', instance, 'golden.db'))) return;
  const python = process.env.PYTHON_BIN || (process.platform === 'win32' ? 'python' : 'python3');
  execFileSync(python, ['-I', path.join(REPO_ROOT, 'tests', 'team', 'scripts', 'grocyctl.py'), 'reset', instance], { cwd: REPO_ROOT, stdio: 'inherit' });
}
