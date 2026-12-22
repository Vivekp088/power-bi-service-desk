const pw = require("playwright"),
  chromium = pw[process.env.TEST_BROWSER || "chromium"],
  assert = require("node:assert/strict"),
  fs = require("node:fs");
(async () => {
  const b = await chromium.launch({
    executablePath: process.env.LOCAL_CHROME || undefined,
    args: process.env.TEST_BROWSER === "webkit" ? [] : ["--no-sandbox"],
  });
  try {
    {
      const assert = require("node:assert/strict");
      const p = await b.newPage({ viewport: { width: 320, height: 740 } });
      const pageErrors = [];
      p.on("pageerror", (e) => pageErrors.push(e.message));
      p.setDefaultTimeout(10000);
      const download = async (selector) => {
        const [d] = await Promise.all([p.waitForEvent("download"), p.click(selector)]);
        assert(await d.path());
      };
      await p.goto(new URL("code.html", process.env.BI_URL || "http://127.0.0.1:8765/").href);
      for (const lang of ["sql", "python"]) {
        await p.click("#" + lang);
        for (const [index, expected] of [/Applications\s+164/, /545\s+10.7/, /55/].entries()) {
          await p.selectOption("#exercise", { index });
          await p.click("#run");
          await p.waitForSelector("#run:enabled");
          assert.match(await p.innerText(lang === "sql" ? "#result" : "#console"), expected);
        }
      }
      const run = async () => {
        await p.click("#run");
        await p.waitForSelector("#run:enabled");
      };
      await p.fill("#editor", "print(");
      await run();
      assert.match(await p.innerText("#status"), /Check your code/);
      assert.equal(await p.inputValue("#editor"), "print(");
      await p.fill("#editor", 'print("x" * 16001)');
      await run();
      assert.match(await p.innerText("#status"), /16,000/);
      await p.click("#sql");
      await p.selectOption("#exercise", {index: 0});
      await p.fill("#editor", "SELECT 1; SELECT 2");
      await run();
      assert.match(await p.innerText("#status"), /single SELECT/);
      await p.fill("#editor", "SELECT ticket_id FROM ticket_detail ORDER BY ticket_id");
      await run();
      assert.equal(await p.locator("#result tr").count(), 101);
      await p.fill("#editor", "SELECT 42 AS answer");
      assert.equal(await p.locator("#result tr").count(), 0);
      await p.locator("summary").first().click();
      await p.click("#save");
      await p.click("#python");
      assert(await p.isDisabled("#resume"));
      await p.reload();
      if (!(await p.isVisible("#resume"))) await p.locator("summary").first().click();
      await p.click("#resume");
      assert.equal(await p.inputValue("#editor"), "SELECT 42 AS answer");
      assert.equal(await p.locator("#result tr").count(), 0);
      await p.route("**/execute.js", r => r.fulfill({status:503,body:""}));
      await run();
      assert.match(await p.innerText("#status"), /Runtime unavailable/);
      assert.equal(await p.inputValue("#editor"), "SELECT 42 AS answer");
      await p.unroute("**/execute.js");
      await p.route("**/execute.js", async r => {
        await new Promise(resolve => setTimeout(resolve, 700));
        await r.continue().catch(() => {});
      });
      await p.click("#run");
      await p.click("#stop");
      assert.equal(await p.innerText("#status"), "Stopped.");
      await p.unroute("**/execute.js");
      await run();
      assert.match(await p.innerText("#result"), /42/);
      p.once("dialog", dialog => dialog.accept());
      await p.click("#reset");
      assert.match(await p.inputValue("#editor"), /COUNT/);
      p.once("dialog", dialog => dialog.accept());
      await p.click("#discard");
      assert(await p.isDisabled("#resume"));
      assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await p.goto(new URL("pipeline.html", process.env.BI_URL || "http://127.0.0.1:8765/").href);
      assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert.match(await p.innerText("#score"), /479 training \/ 66 held out in 2026-06\s+Baseline MAE 6\.65 h · Model MAE 5\.29/);
      assert.match(await p.innerText("#errors"), /Median 3\.00 h · P90 12\.00 h .*55 open excluded/);
      await p.selectOption("#feature", "both");
      assert.match(await p.innerText("#score"), /5\.36/);
      await p.selectOption("#feature", "queue");
      assert.match(await p.innerText("#score"), /6.77/);
      await p.click("#bad");
      assert.match(await p.innerText("#quality"), /Keeping 600/);
      assert.match(await p.innerText("#quality"), /line 3 .*Duplicate TicketID.*line 2/);
      const previous = await p.innerText("#score");
      const csv = "TicketID,OpenedMonth,Queue,Priority,Status,Hours,TargetHours,Reopened\n" +
        "1,2026-04,Devices,P1,Resolved,4,4,0\n";
      const upload = text => p.setInputFiles("#file", {
        name: "example.csv", mimeType: "text/csv", buffer: Buffer.from(text),
      });
      await upload(csv + "2,2026-05,Devices,P1,Resolved,2,12,0\n");
      await p.waitForFunction(() => document.querySelector("#quality").textContent.includes("TargetHours"));
      assert.equal(await p.innerText("#score"), previous);
      await upload(csv);
      await p.waitForFunction(() => document.querySelector("#quality").textContent.includes("1 unique"));
      assert.match(await p.innerText("#score"), /Need resolved/);
      assert.equal(await p.innerText("#errors"), "");
      await upload(csv + "2,2026-05,Identity,P1,Resolved,2,4,0\n");
      await p.waitForFunction(() => document.querySelector("#quality").textContent.includes("2 unique"));
      assert.match(await p.innerText("#source"), /Local CSV/);
      assert.match(await p.innerText("#score"), /1 training \/ 1 held out.*2026-05/);
      assert.match(await p.innerText("#errors"), /1 used the fallback/);
      assert.equal(await p.locator("#groups tr").count(), 2);
      await p.click("#restore");
      assert.match(await p.innerText("#source"), /600 synthetic/);
      assert.equal(await p.innerText("#score"), previous);
      await p.selectOption("#dimension", "month");
      assert.equal(await p.locator("#groups tr").count(), 6);
      await download("#csv");
      assert.deepEqual(pageErrors, []);
      await p.close();
    }
    const p = await b.newPage({ viewport: { width: 1280, height: 800 } }),
      errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(process.env.BI_URL || "http://127.0.0.1:8765/");
    await p.waitForFunction(() => document.querySelector("#tickets").textContent === "600");
    await p.click('[data-page="visuals"]');
    await p.locator("#distribution button").first().click();
    assert.equal(await p.inputValue("#queue"), "Applications");
    await p.click("#reset");
    await p.click('[data-page="executive"]');
    assert.equal(await p.innerText("#gap-total"), "70 more on time");
    await p.click("#see-misses");
    assert.match(await p.innerText("#detailcount"), /124/);
    await p.selectOption("#detail", "all");
    await p.click('[data-page="executive"]');

    {
      const pending = p.waitForEvent("download");
      await p.click("#brief-download");
      const brief = await pending;
      const content = require("node:fs").readFileSync(await brief.path(), "utf8");
      assert.ok(content.startsWith("Service brief"));
      assert.ok(content.includes("TICKETS\n600"));
    }
    assert.equal(await p.locator("#sla").textContent(), "77.2%");
    assert.equal(await p.locator("#open").textContent(), "55");
    await p.locator("#queue").selectOption("Devices");
    assert.equal(await p.locator("#tickets").textContent(), "143");
    assert.equal(await p.locator("#sla").textContent(), "58.7%");
    await p.locator('[data-page="sla"]').click();
    assert.match(await p.locator("#heatmap").textContent(), /Devices/);
    await p.locator("#factor").fill("2");
    assert.match(await p.locator("#whatif").textContent(), /2.00×/);
    assert.equal(await p.locator("#sla").textContent(), "58.7%");
    await p.locator('[data-page="tickets"]').click();
    await p.locator("#detail").selectOption("miss");
    assert.match(await p.locator("#detailcount").textContent(), /of 52/);
    await p.locator("#next").click();
    assert.match(await p.locator("#detailcount").textContent(), /26/);
    const [d] = await Promise.all([p.waitForEvent("download"), p.locator("#export").click()]);
    assert.equal(
      fs
        .readFileSync(await d.path(), "utf8")
        .trim()
        .split(/\r?\n/).length,
      144,
    );
    const importText =
      "TicketID,OpenedMonth,Queue,Priority,Status,Hours,TargetHours,Reopened\n1,2026-01,Devices,P1,Open,,4,0\n";
    const file = (s) => ({ name: "sample.csv", mimeType: "text/csv", buffer: Buffer.from(s) });
    await p.locator("#file").setInputFiles(file(importText));
    await p.waitForFunction(() => document.querySelector("#tickets").textContent === "1");
    assert.equal(await p.locator("#sla").textContent(), "N/A");
    await p.locator("#file").setInputFiles(file(importText + importText.split("\n")[1] + "\n"));
    await p.waitForFunction(() =>
      document.querySelector("#status").textContent.includes("rejected"),
    );
    assert.equal(await p.locator("#tickets").textContent(), "1");
    await p.locator("#restore").click();
    assert.equal(await p.locator("#tickets").textContent(), "600");
    await p.locator('[data-page="quality"]').click();
    assert.match(await p.locator("#qualitysummary").textContent(), /600 validated/);
    await p.locator('[data-page="executive"]').click();
    await p.screenshot({ path: "bi-desktop.png", fullPage: true });
    await p.setViewportSize({ width: 320, height: 720 });
    await p.screenshot({ path: "bi-mobile.png", fullPage: true });
    const layout = await p.evaluate(() => ({
      width: innerWidth,
      scroll: document.documentElement.scrollWidth,
      overflow: [...document.querySelectorAll("body *")]
        .filter((e) => !e.closest(".scroll") && e.getBoundingClientRect().right > innerWidth + 1)
        .slice(0, 12)
        .map((e) => [e.tagName, e.id, e.className, Math.round(e.getBoundingClientRect().right)]),
    }));
    assert(layout.scroll <= layout.width, JSON.stringify(layout));
    assert.deepEqual(errors, []);
    console.log(
      "PASS: KPI filters, detail paging, CSV export, import validation, empty denominator and mobile layout",
    );
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
