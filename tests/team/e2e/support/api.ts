/**
 * Thin Grocy REST client. Used ONLY to arrange preconditions and to read back postconditions;
 * the behaviour under test is always driven through the browser UI.
 */
import { BASE_URL, USERS } from './env';

export type ApiResult<T = any> = { status: number; body: T };

export type Booking = {
  id: number;
  product_id: number;
  amount: number;
  best_before_date: string;
  transaction_type: string;
  spoiled: number;
  undone: number;
  undone_timestamp: string | null;
  location_id: number;
  stock_id: string;
  price: number | null;
  transaction_id: string;
  correlation_id: string | null;
  user_id: number;
};

export type StockEntry = {
  id: number;
  product_id: number;
  amount: number;
  best_before_date: string;
  stock_id: string;
  price: number | null;
  location_id: number;
  open: number;
};

export class GrocyApi {
  constructor(private readonly apiKey: string = USERS.manager.api_key, private readonly baseUrl: string = BASE_URL) {}

  /** Same client, other user (e.g. the clerk). */
  as(role: keyof typeof USERS): GrocyApi {
    return new GrocyApi(USERS[role].api_key, this.baseUrl);
  }

  async call<T = any>(method: string, path: string, body?: unknown): Promise<ApiResult<T>> {
    const res = await fetch(`${this.baseUrl}/api/${path}`, {
      method,
      headers: { 'GROCY-API-KEY': this.apiKey, 'Content-Type': 'application/json', Accept: 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await res.text();
    let parsed: any = null;
    if (text) {
      try {
        parsed = JSON.parse(text);
      } catch {
        parsed = text;
      }
    }
    return { status: res.status, body: parsed as T };
  }

  async ok<T = any>(method: string, path: string, body?: unknown): Promise<T> {
    const r = await this.call<T>(method, path, body);
    if (r.status >= 300) throw new Error(`${method} ${path} -> ${r.status} ${JSON.stringify(r.body).slice(0, 300)}`);
    return r.body;
  }

  // ---- read-back (postconditions) ----
  product(productId: number) {
    return this.ok<any>('GET', `stock/products/${productId}`);
  }
  async stockAmount(productId: number): Promise<number> {
    return Number((await this.product(productId)).stock_amount);
  }
  entries(productId: number) {
    return this.ok<StockEntry[]>('GET', `stock/products/${productId}/entries`);
  }
  async bookings(productId: number): Promise<Booking[]> {
    const q = encodeURIComponent(`product_id=${productId}`);
    const rows = await this.ok<Booking[]>('GET', `objects/stock_log?query%5B%5D=${q}`);
    return rows.sort((a, b) => a.id - b.id);
  }
  booking(bookingId: number) {
    return this.ok<Booking>('GET', `stock/bookings/${bookingId}`);
  }
  async lastBookingId(): Promise<number> {
    const rows = await this.ok<Booking[]>('GET', 'objects/stock_log');
    return rows.reduce((m, r) => Math.max(m, r.id), 0);
  }
  /** Today's date as seen by the Grocy server (PHP time zone). */
  async serverToday(): Promise<string> {
    const t = await this.ok<{ time_local: string }>('GET', 'system/time');
    return t.time_local.slice(0, 10);
  }

  // ---- arrange (preconditions) ----
  purchase(productId: number, body: Record<string, unknown>) {
    return this.ok<Booking[]>('POST', `stock/products/${productId}/add`, { transaction_type: 'purchase', ...body });
  }
  consume(productId: number, body: Record<string, unknown>) {
    return this.ok<Booking[]>('POST', `stock/products/${productId}/consume`, { transaction_type: 'consume', ...body });
  }
  transfer(productId: number, body: Record<string, unknown>) {
    return this.ok<Booking[]>('POST', `stock/products/${productId}/transfer`, body);
  }
}

/** Add n days to a YYYY-MM-DD date (UTC arithmetic, no DST issues). */
export function addDays(isoDate: string, days: number): string {
  const d = new Date(`${isoDate}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}
