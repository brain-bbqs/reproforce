// Open the "Event Related Signal" view of Neurosift on one NWB file of EMBER Dandiset 000463 and save a picture.
//
// The view aligns a series of the file to the rows of a TimeIntervals table. This script opens it in a headless
// browser on a Neurosift served at --neurosift, for the asset, table and series given, waits for it to draw, and
// writes a screenshot. It reports whether the view stopped with an error, as it does when the window holds more
// samples than its plotting code takes (see ../../dandiset-000463/README.md).
//
// A Neurosift can be served locally from its source (https://github.com/flatironinstitute/neurosift, `npx vite`).
// It loads its HDF5 reader from another site; where that site cannot be reached, serve the reader from
// https://github.com/magland/remote-h5-worker (dist/RemoteH5Worker.js) and point
// src/remote-h5-file/lib/helpers.ts at it. Needs Node.js with Playwright.
//
//     node gao-shepherd-2026/code/dandiset-000463/neurosift_view.js ASSET_ID /intervals/optogenetic_stimulation \
//         /acquisition/AnalogInput "ta_win=-0.5,1" view.png
//
// The fourth argument is the view's own settings, as it keeps them after # in its address: ta_win is the window
// in seconds around each row, ta_align the time column to align to.
const { chromium } = require('playwright');

const NEUROSIFT = process.env.NEUROSIFT || 'http://127.0.0.1:5173';
const ARCHIVE = 'https://api-dandi.emberarchive.org/api';
const [assetId, intervals, series, settings, out, wait] = process.argv.slice(2);

(async () => {
  const nwb = `${ARCHIVE}/assets/${assetId}/download/`;
  const tab = `view:EventRelatedSignal|${intervals}^${series}`;
  const address =
    `${NEUROSIFT}/nwb?url=${encodeURIComponent(nwb)}&dandisetId=000463&dandisetVersion=draft` +
    `&tab=${encodeURIComponent(tab)}${settings ? '#' + settings : ''}`;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1500, height: 950 }, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', (error) => errors.push(String(error).slice(0, 200)));
  await page.goto(address, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(Number(wait || 60000));
  await page.screenshot({ path: out });
  const text = (await page.evaluate(() => document.body.innerText)).replace(/\s+/g, ' ');
  console.log('view stopped with an error:', /Something went wrong/.test(text), JSON.stringify(errors.slice(0, 2)));
  console.log('view says:', text.slice(text.indexOf(intervals), text.indexOf(intervals) + 400));
  await browser.close();
})().catch((error) => {
  console.error('failed:', error.message);
  process.exit(1);
});
