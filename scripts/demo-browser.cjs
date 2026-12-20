/* Browser acceptance for synthetic demo credentials only. CI logs never print form values. */
const { readFileSync } = require('node:fs');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:25173';
const users = JSON.parse(readFileSync(process.argv[2], 'utf8')).users;
const description = 'Banking defense UI demo';

async function main() {
  const bob = await fetch(base + '/api/accounts/login', {
    method: 'POST',
    headers: { 'content-type': 'application/json', origin: base },
    body: JSON.stringify(users.bob),
  });
  assert.equal(bob.status, 200, 'Synthetic recipient login failed');
  const recipient = (await bob.json()).account.accountNumber;
  assert.match(recipient, /^\d{5,}$/u, 'Synthetic recipient is not available');
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
    page.setDefaultTimeout(20000);
    await page.goto(base + '/login');
    await page.locator('input[type=text]').fill(users.alice.username);
    await page.locator('input[type=password]').fill(users.alice.password);
    await page.locator('button[type=submit]').click();
    await page.waitForURL('**/dashboard');
    await page.getByRole('menuitem', { name: /^transfer$/i }).click();
    await page.getByPlaceholder('Recipient Account Number').fill(recipient);
    await page.getByPlaceholder('0', { exact: true }).fill('100000');
    await page.getByPlaceholder("What's this for?").fill(description);
    await page.getByRole('button', { name: /Send Money/i }).click();
    await page.getByText('Transfer successful!', { exact: true }).waitFor({ timeout: 75000 });
    await page.getByRole('menuitem', { name: /^history$/i }).click();
    await page.getByText(description, { exact: true }).waitFor({ timeout: 30000 });
    console.log('PASS: Chromium login, Dashboard, Transfer form, success and History entry.');
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  // Do not expose Playwright's detailed action log: it may contain fixture passwords.
  console.error('Browser demo did not complete:', error.name);
  process.exitCode = 1;
});
