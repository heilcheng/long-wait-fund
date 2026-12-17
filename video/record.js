// Records the demo walkthrough with Playwright. Each scene waits as long as its narration clip
// (durations come from video/out/durations.json, written by make_video.sh).
const path = require("path"); const fs = require("fs");
const { chromium } = require(process.env.PW || "playwright");
const URL = process.env.APP_URL || "http://localhost:8765/";
const OUT = path.join(__dirname, "out");
const D = JSON.parse(fs.readFileSync(path.join(OUT, "durations.json")));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1, recordVideo: { dir: OUT, size: { width: 1280, height: 720 } } });
  const page = await ctx.newPage();
  const t0 = Date.now(); const marks = {};
  const scene = async (name, fn) => { marks[name] = (Date.now() - t0) / 1000; const end = Date.now() + D[name] * 1000 + 400; await fn(); const left = end - Date.now(); if (left > 0) await sleep(left); };
  const slowType = async (sel, text) => { await page.fill(sel, ""); await page.type(sel, text, { delay: 60 }); };

  await page.goto(URL); await page.evaluate(() => localStorage.clear()); await page.goto(URL); await sleep(800);
  await scene("s1", async () => { await sleep(D.s1 * 500); await page.mouse.wheel(0, 300); await sleep(1500); await page.mouse.wheel(0, -300); });
  await scene("s2", async () => {
    await page.click('nav button[data-view="list"]'); await sleep(1500);
    await page.selectOption('[name="Color1"]', "2"); await sleep(1200);
    await slowType('[name="Age"]', "24"); await sleep(1500);
  });
  await scene("s3", async () => {
    await page.evaluate(() => document.querySelector("#preview h3:nth-of-type(2)").scrollIntoView({ behavior: "smooth", block: "center" })); await sleep(D.s3 * 600);
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" }));
  });
  await scene("s4", async () => {
    await slowType('[name="Age"]', "2"); await sleep(2500);
    await slowType('[name="Age"]', "24"); await sleep(1500);
    await slowType('[name="name"]', "Bujang"); await page.click('#petForm button[type="submit"]'); await sleep(1500);
  });
  await scene("s5", async () => {
    await page.selectOption("#sort", "need"); await sleep(1200);
    await page.click(".give"); await sleep(D.s5 * 400);
    await page.click("#payBtn"); await sleep(3300);
  });
  await scene("s6", async () => {
    const give = async (amt, wait) => { if (!(await page.locator("#checkout").evaluate((d) => d.open))) { await page.click(".give"); await sleep(700); } await page.fill("#payCustom", amt); await page.click("#payBtn"); await sleep(wait); };
    await give("5", 2200);     // refused: under RM 10
    await give("20", 3300);    // 2nd gift this minute
    await give("20", 3300);    // 3rd
    await give("20", 2600);    // 4th: blocked by the rate limit
    await page.keyboard.press("Escape");
  });
  await scene("s7", async () => { await page.click('nav button[data-view="sponsor"]'); await sleep(D.s7 * 700); });
  await scene("s8", async () => { await page.click('nav button[data-view="how"]'); });
  await sleep(1000);
  fs.writeFileSync(path.join(OUT, "marks.json"), JSON.stringify(marks));
  const vid = await page.video().path(); await ctx.close(); await browser.close();
  fs.renameSync(vid, path.join(OUT, "screen.webm")); console.log("recorded", marks);
})();
