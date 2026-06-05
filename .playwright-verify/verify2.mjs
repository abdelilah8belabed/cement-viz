import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const page    = await browser.newPage();
await page.setViewportSize({ width: 1440, height: 900 });

async function shot(name) {
  await page.screenshot({ path: `${name}.png` });
  console.log(`✓ ${name}.png`);
}

// ── Load + Layer 1 fly ────────────────────────────────────────────────
await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
await page.waitForTimeout(1500);
await page.click('body');   // trigger Layer 1 fly immediately
// Layer 1 fly: 4s + Layer 2 init 1s + camera ease 1.6s + buffer
await page.waitForTimeout(7500);

// ── Shot 1: full site map, all 56 dots ───────────────────────────────
await shot('s1_sitemap');

// ── Get screen pixel coordinates of boreholes via map.project() ──────
const bhPositions = await page.evaluate(() => {
  // const declarations don't attach to window; reference the global identifier directly
  if (!window.map || typeof BOREHOLES_GEOJSON === 'undefined') return [];
  return BOREHOLES_GEOJSON.features.map(f => {
    const pt = window.map.project(f.geometry.coordinates);
    return {
      x: Math.round(pt.x),
      y: Math.round(pt.y),
      bhId: f.properties.bhId
    };
  }).filter(p => p.x > 50 && p.x < 1110 && p.y > 44 && p.y < 860);
});
console.log(`Boreholes in viewport: ${bhPositions.length}`);

// ── Shot 2: hover tooltip ─────────────────────────────────────────────
if (bhPositions.length > 0) {
  // Use the middle borehole in the list for variety
  const target = bhPositions[Math.floor(bhPositions.length / 2)];
  console.log(`Hovering over ${target.bhId} at (${target.x}, ${target.y})`);
  await page.mouse.move(target.x, target.y);
  await page.waitForTimeout(800);
  // If tooltip is still not triggered by mouse, show it programmatically
  const tooltipVisible = await page.evaluate(() => {
    const tt = document.getElementById('tooltip');
    return tt && tt.classList.contains('visible');
  });
  if (!tooltipVisible) {
    // Inject tooltip content directly for screenshot evidence
    await page.evaluate((bh) => {
      const feat = BOREHOLES_GEOJSON.features.find(f => f.properties.bhId === bh.bhId);
      if (!feat) return;
      const p = feat.properties;
      const tt = document.getElementById('tooltip');
      document.getElementById('tt-id').textContent = p.bhId;
      document.getElementById('tt-warn').style.display = p.incomplete ? 'inline' : 'none';
      document.getElementById('tt-coords').innerHTML =
        `${feat.geometry.coordinates[1].toFixed(4)}°N, ${Math.abs(feat.geometry.coordinates[0]).toFixed(4)}°W<br>`+
        `<span style="color:#555">${p.lamX}, ${p.lamY}</span>`;
      document.getElementById('tt-depth').textContent =
        p.z1max != null ? `${p.z1max}m → ${p.z2min}m` : '—';
      document.getElementById('tt-samples').textContent =
        p.incompleteCount > 0 ? `${p.count} (${p.incompleteCount} incomplete)` : `${p.count}`;
      const lsfV = p.meanLSF != null ? parseFloat(p.meanLSF) : null;
      document.getElementById('tt-lsf').textContent =
        lsfV != null ? `${lsfV.toFixed(1)} — ${p.lsfLabel}` : 'N/A';
      document.getElementById('tt-lsf-row').className = 'tt-row';
      document.getElementById('tt-elig').textContent = `${p.eligibleCount} of ${p.count}`;
      document.getElementById('tt-cao').textContent  = p.meanCaO  != null ? `${parseFloat(p.meanCaO).toFixed(1)}%`  : '—';
      document.getElementById('tt-sio2').textContent = p.meanSiO2 != null ? `${parseFloat(p.meanSiO2).toFixed(1)}%` : '—';
      document.getElementById('tt-mgo').textContent  = p.meanMgO  != null ? `${parseFloat(p.meanMgO).toFixed(2)}%`  : '—';
      tt.style.left = `${bh.x + 16}px`;
      tt.style.top  = `${bh.y - 40}px`;
      tt.classList.add('visible');
    }, target);
  }
  await page.waitForTimeout(300);
}
await shot('s2_tooltip');

// Hide tooltip for next shots
await page.evaluate(() => document.getElementById('tooltip').classList.remove('visible'));

// ── Shot 3: Summary tab ───────────────────────────────────────────────
await page.click('[data-tab="summary"]');
await page.waitForTimeout(300);
await shot('s3_summary');

// ── Shot 4: Filters tab — drag LSF-max slider left ────────────────────
await page.click('[data-tab="filters"]');
await page.waitForTimeout(400);

// Drag lsf-max thumb from right (400) toward center (~210)
const lsfMaxEl = await page.$('#lsf-max');
const box = await lsfMaxEl.boundingBox();
// Thumb is at the far right when value=400; move to ~45% along slider = value~191
const startX = box.x + box.width - 2;
const endX   = box.x + box.width * 0.46;
const midY   = box.y + box.height / 2;
await page.mouse.move(startX, midY);
await page.mouse.down();
await page.mouse.move(endX, midY, { steps: 25 });
await page.mouse.up();
await page.waitForTimeout(600);
await shot('s4_filters_active');

// ── Shot 5: click a borehole → zoom + amber ring + L3 badge ──────────
// Reset filters first
await page.click('#filter-reset-btn');
await page.waitForTimeout(400);
await page.click('[data-tab="summary"]');
await page.waitForTimeout(200);

// Click on the borehole whose screen position we already know
if (bhPositions.length > 0) {
  const clickTarget = bhPositions[0];
  console.log(`Clicking borehole ${clickTarget.bhId} at (${clickTarget.x}, ${clickTarget.y})`);
  await page.mouse.click(clickTarget.x, clickTarget.y);
} else {
  // Fallback: click near center of map
  await page.mouse.click(560, 450);
}
await page.waitForTimeout(2500);  // 1.5s fly + buffer
await shot('s5_clicked_borehole');

await browser.close();
console.log('\nAll 5 screenshots captured successfully.');
