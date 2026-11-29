/**
 * Shared test fixtures for the use-case suite.
 *  - freshDb (auto): restores the golden seeded database BEFORE EVERY TEST (grocyctl reset),
 *    so every flow starts from the documented seed data (docs/sqe/00-test-basis.md section 5).
 *  - api: REST client (manager key) for preconditions and postcondition read-back.
 *  - seed: ids from `grocyctl info`, checked against the documented ids.
 */
import { test as base, expect } from '@playwright/test';
import { GrocyApi } from './api';
import { L, P } from './env';
import { resetInstance, seedInfo, type SeedInfo } from './grocyctl';

type Fixtures = { freshDb: void; api: GrocyApi; seed: SeedInfo };

export const test = base.extend<Fixtures>({
  freshDb: [
    async ({}, use) => {
      resetInstance();
      await use();
    },
    { auto: true },
  ],
  seed: async ({}, use) => {
    const info = seedInfo();
    for (const [k, id] of Object.entries(P)) {
      if (info.products[k]?.id !== id) throw new Error(`seed mismatch: product ${k} expected id ${id}, got ${info.products[k]?.id}`);
    }
    if (info.locations.Warehouse !== L.warehouse || info.locations.Freezer !== L.freezer) throw new Error('seed mismatch: locations');
    await use(info);
  },
  api: async ({ seed }, use) => {
    void seed;
    await use(new GrocyApi());
  },
});

export { expect };
