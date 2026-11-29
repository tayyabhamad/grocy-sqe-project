// Print the generated report HTML to PDF with Playwright's Chromium.
// Usage (from repo root): node docs/sqe/tools/print_pdf.mjs build/report/report.html build/report/report.pdf
import { createRequire } from 'node:module';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const require = createRequire(path.resolve('tests/team/package.json'));
const { chromium } = require('@playwright/test');

const [, , input, output] = process.argv;
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(pathToFileURL(path.resolve(input)).href, { waitUntil: 'networkidle' });
await page.waitForTimeout(1500); // let mermaid render
await page.pdf({
  path: output,
  format: 'A4',
  printBackground: true,
  displayHeaderFooter: true,
  headerTemplate: '<div></div>',
  footerTemplate:
    '<div style="font-size:7pt;width:100%;text-align:center;color:#666">SE3002 SQE Final Project · Grocy · Section B · page <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
  margin: { top: '14mm', bottom: '16mm', left: '12mm', right: '12mm' },
});
await browser.close();
console.log(output);
