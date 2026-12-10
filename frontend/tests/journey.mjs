// Run against a disposable, freshly seeded local instance.
import { chromium } from "playwright";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || undefined,
});
const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
const errors = [];
page.on("pageerror", (err) => errors.push(String(err)));
const click = (name) => page.getByRole("button", { name, exact: true }).click();
const text = (s) => page.getByText(s, { exact: true }).first().waitFor();
const output = process.env.SCREENSHOT_DIR;
async function screenshot(name) {
  if (output) {
    await mkdir(output, { recursive: true });
    await page.screenshot({ path: output + "/" + name + ".png" });
  }
}
try {
  await page.goto(process.env.BASE_URL || "http://127.0.0.1:8000");
  await page.getByLabel("Username").fill("admin");
  await page.getByLabel("Password").fill(process.env.DEMO_ADMIN_PASSWORD);
  await click("Sign in");
  await text("Total identities");
  await page.locator(".recharts-bar-rectangle").first().waitFor();
  await page.waitForFunction(
    () => document.querySelectorAll(".metric").length === 8,
  );
  await page.mouse.move(0, 0);
  await screenshot("overview");
  await click("Identity Inventory");
  await click("Add identity");
  const name = "e2e-review-" + Date.now();
  await page.getByLabel("source id", { exact: true }).fill(name);
  await page.getByLabel("name", { exact: true }).fill(name);
  await page.getByLabel("privilege", { exact: true }).fill("2");
  await page
    .getByLabel("expires", { exact: true })
    .fill("2099-01-01T00:00:00Z");
  await click("Save identity");
  await page.getByText(/Review priority.*42.5/).waitFor();
  await screenshot("assessment");
  await click("Security Findings");
  await click("Missing owner").catch(async () =>
    page
      .getByRole("button", { name: "Missing owner", exact: true })
      .first()
      .click(),
  );
  await page.getByLabel("Workflow status").selectOption("Under Review");
  await page.getByLabel("Assigned reviewer").fill("analyst");
  await page
    .getByLabel("Investigation note or exception rationale")
    .fill("Confirm ownership with the source team");
  await click("Record review");
  await page
    .getByText(/Confirm ownership with the source team/)
    .last()
    .waitFor();
  await click("Runtime Access");
  await page.getByLabel("Agent identifier").fill(name + "-agent");
  await page.getByLabel("Sponsor").fill("Demonstration team");
  await click("Enroll agent");
  await click("Request token");
  await click("Read local resource");
  await text("Local demonstration resource");
  await click("Revoke agent");
  await text("Agent revoked.");
  await click("Read local resource");
  await page
    .getByRole("status")
    .filter({ hasText: "current runtime token" })
    .waitFor();
  await click("Audit Logs");
  await text("agent.revoked");
  await click("Reports");
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download CSV" }).click();
  assert.equal((await download).suggestedFilename(), "governance.csv");
  await click("Settings");
  await page.getByLabel("Policy parameters").waitFor();
  assert.deepEqual(errors, []);
  console.log(
    "PASS login, live dashboard, create identity, risk explanation, review and assignment, signed access, revoke and deny, audit, CSV, settings",
  );
} finally {
  await browser.close();
}
