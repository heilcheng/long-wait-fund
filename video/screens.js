// Product screenshots for the writeup gallery.
const path = require("path");
const { chromium } = require(process.env.PW || "playwright");
const URL = process.env.APP_URL || "http://localhost:8765/"; const OUT = path.resolve(__dirname, "../figures");
(async () => {
  const b = await chromium.launch(); const p = await (await b.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 })).newPage();
  await p.goto(URL); await p.evaluate(() => localStorage.clear()); await p.goto(URL); await p.waitForSelector(".card");
  await p.click(".give"); await p.click("#payBtn"); await p.waitForTimeout(3200);
  await p.screenshot({ path: path.join(OUT, "screenshot_board.png") });
  await p.click('nav button[data-view="list"]'); await p.fill('[name="Age"]', "24"); await p.waitForTimeout(300);
  await p.screenshot({ path: path.join(OUT, "screenshot_list.png") });
  await p.click('nav button[data-view="sponsor"]'); await p.waitForTimeout(300);
  await p.screenshot({ path: path.join(OUT, "screenshot_sponsor.png") });
  await p.setViewportSize({ width: 375, height: 812 }); await p.click('nav button[data-view="board"]'); await p.waitForTimeout(300);
  await p.screenshot({ path: path.join(OUT, "screenshot_mobile.png") });
  await b.close(); console.log("screens done");
})();
