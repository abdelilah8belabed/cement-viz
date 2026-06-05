import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();
await page.setViewportSize({ width: 1440, height: 900 });

// Screenshot 1: initial Morocco view
await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
await page.waitForTimeout(2000); // let tiles and fonts load
await page.screenshot({ path: 'shot1_morocco.png', fullPage: false });
console.log('Shot 1 taken: Morocco view');

// Screenshot 2: trigger zoom by clicking, then wait for fly to complete
await page.click('body');
await page.waitForTimeout(5500); // 400ms drift + 4000ms fly + 1100ms buffer
await page.screenshot({ path: 'shot2_deposit.png', fullPage: false });
console.log('Shot 2 taken: deposit zoomed view');

await browser.close();
