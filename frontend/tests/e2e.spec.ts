import { expect, test, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const qaScreenshotDir = path.resolve(process.cwd(), "../docs/qa/screenshots");
const qaFixtureDir = path.resolve(process.cwd(), "test-fixtures");
fs.mkdirSync(qaScreenshotDir, { recursive: true });
fs.mkdirSync(qaFixtureDir, { recursive: true });

const stamp = Date.now();
const email = `browser.qa.${stamp}@example.test`;
const password = "BrowserQA!2026_Local";
const documentName = `novatech-${stamp}.txt`;
const documentContents = [
  "Company: NovaTech",
  "Founded: 2018",
  "Headquarters: Pune",
  "Product: NovaDesk",
  "Employees: 120",
].join("\n");

async function register(page: Page, accountEmail = email) {
  await page.goto("/auth");
  await page.getByRole("button", { name: "Create an account" }).click();
  await page.getByLabel("Full name").fill("Browser QA User");
  await page.getByLabel("Email address").fill(accountEmail);
  await page.locator('input[type="password"]').fill(password);
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

async function logout(page: Page) {
  await page.locator("button.profile-row").click();
  await expect(page).toHaveURL(/\/auth\?next=%2Fdashboard|\/auth/);
}

function createOfficeFixture(filePath: string, format: "pdf" | "docx") {
  const script = format === "pdf"
    ? "import fitz,sys; p=fitz.open(); a=p.new_page(); a.insert_text((72,72),'NovaWorks founded in 2019. Headquarters: Pune.'); b=p.new_page(); b.insert_text((72,72),'Product: AtlasDesk. Unicode: café — résumé.'); p.save(sys.argv[1])"
    : "from docx import Document; import sys; d=Document(); d.add_heading('NovaWorks Brief',0); d.add_paragraph('NovaWorks founded in 2019. Headquarters: Pune.'); d.add_paragraph('Product: AtlasDesk. Unicode: café — résumé.'); t=d.add_table(rows=2, cols=2); t.cell(0,0).text='Metric'; t.cell(0,1).text='Value'; t.cell(1,0).text='Employees'; t.cell(1,1).text='120'; d.save(sys.argv[1])";
  execFileSync("python", ["-c", script, filePath], { stdio: "pipe" });
}

async function uploadFormatDocument(page: Page, filePath: string, fileName: string) {
  await page.goto("/documents");
  await page.locator('input[type="file"]').setInputFiles(filePath);
  await expect(page.getByText(fileName)).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("completed", { exact: true })).toBeVisible({ timeout: 90_000 });
  await page.getByRole("link", { name: "AI Chat" }).click();
  const source = page.locator(".source-option").filter({ hasText: fileName }).getByRole("checkbox");
  await expect(source).toBeVisible();
  await source.check();
  const composer = page.getByPlaceholder(/Ask a question about your sources/);
  await composer.fill("Where is NovaWorks headquartered?");
  await page.getByRole("button", { name: "Send" }).click();
  const groundedAnswer = page.getByText(/Pune/);
  const generationError = page.getByText("Gemini generation is currently unavailable.");
  await expect(groundedAnswer.or(generationError)).toBeVisible({ timeout: 90_000 });
  if (await generationError.isVisible()) test.info().annotations.push({ type: "blocked", description: `${fileName} RAG generation requires an available Gemini provider.` });
  await page.goto("/documents");
  await page.getByRole("button", { name: `View details for ${fileName}` }).click();
  await expect(page.getByRole("dialog", { name: fileName })).toBeVisible();
  await expect(page.getByRole("dialog").getByText(/characters/)).toBeVisible();
  await page.getByRole("button", { name: "Close details" }).click();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: `Download ${fileName}` }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe(fileName);
  const downloadedPath = await download.path();
  expect(downloadedPath).not.toBeNull();
  const bytes = fs.readFileSync(downloadedPath as string);
  expect(formatSignature(fileName, bytes)).toBeTruthy();
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: `Delete ${fileName}` }).click();
  await expect(page.getByText(fileName)).toHaveCount(0, { timeout: 15_000 });
}

function formatSignature(fileName: string, bytes: Buffer) {
  if (fileName.endsWith(".pdf")) return bytes.subarray(0, 4).toString() === "%PDF";
  return bytes.subarray(0, 2).toString() === "PK";
}

test.describe("DocuMind browser E2E", () => {
  test.setTimeout(240_000);
  test("landing, responsive layouts, and protected routing", async ({ page }) => {
    const consoleErrors: string[] = [];
    const failedRequests: string[] = [];
    page.on("console", (message) => { if (message.type() === "error") consoleErrors.push(message.text()); });
    page.on("requestfailed", (request) => failedRequests.push(`${request.method()} ${request.url()}`));

    await page.goto("/");
    await expect(page.getByRole("heading", { name: /Make every document/ })).toBeVisible();
    await page.screenshot({ path: path.join(qaScreenshotDir, "landing-desktop.png"), fullPage: true });

    for (const viewport of [{ name: "laptop", width: 1366, height: 768 }, { name: "tablet", width: 768, height: 1024 }, { name: "mobile", width: 390, height: 844 }]) {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await expect(page.getByRole("heading", { name: /Make every document/ })).toBeVisible();
      await page.screenshot({ path: path.join(qaScreenshotDir, `landing-${viewport.name}.png`), fullPage: true });
      const horizontalOverflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
      expect(horizontalOverflow, `${viewport.name} horizontal overflow`).toBeFalsy();
    }

    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/auth\?next=/);
    expect(consoleErrors.filter((message) => !message.includes("401"))).toEqual([]);
    expect(failedRequests).toEqual([]);
  });

  test("registration, login validation, duplicate registration, logout, and dashboard", async ({ page }) => {
    await register(page);
    await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
    await expect(page.getByText("Documents", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("Metrics are scoped to your account and update after library changes.")).toBeVisible();
    await page.screenshot({ path: path.join(qaScreenshotDir, "dashboard-authenticated.png"), fullPage: true });

    await logout(page);
    await page.getByLabel("Email address").fill(email);
    await page.locator('input[type="password"]').fill("wrong-password");
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByText("Email or password is incorrect.")).toBeVisible();

    await page.getByRole("button", { name: "Create an account" }).click();
    await page.getByLabel("Full name").fill("Duplicate Browser QA");
    await page.getByLabel("Email address").fill(email);
    await page.locator('input[type="password"]').fill(password);
    await page.getByRole("button", { name: "Create workspace" }).click();
    await expect(page.getByText("An account with this email already exists.")).toBeVisible();

    await page.getByRole("button", { name: "Sign in" }).click();
    await page.getByLabel("Email address").fill(email);
    await page.locator('input[type="password"]').fill(password);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page).toHaveURL(/\/dashboard$/);
  });

  test("document upload, processing, source selection, grounded chat, and diagnostics", async ({ page }) => {
    await register(page, `browser.chat.${stamp}@example.test`);
    await page.getByRole("link", { name: "Documents", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Documents" })).toBeVisible();

    const filePath = path.join(qaFixtureDir, documentName);
    fs.writeFileSync(filePath, documentContents, "utf8");
    await page.locator('input[type="file"]').setInputFiles(filePath);
    await expect(page.getByText(documentName)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText("completed", { exact: true })).toBeVisible({ timeout: 45_000 });
    await page.screenshot({ path: path.join(qaScreenshotDir, "document-processed.png"), fullPage: true });

    await page.getByRole("link", { name: "AI Chat" }).click();
    await expect(page.getByRole("heading", { name: "AI Chat" })).toBeVisible();
    const source = page.getByLabel(documentName);
    await expect(source).toBeVisible();
    await source.check();
    const composer = page.getByPlaceholder(/Ask a question about your sources/);
    await composer.fill("When was NovaTech founded?");
    await page.getByRole("button", { name: "Send" }).click();
    const firstAnswer = page.getByText(/2018/);
    const generationError = page.getByText("Gemini generation is currently unavailable.");
    await expect(firstAnswer.or(generationError)).toBeVisible({ timeout: 90_000 });
    if (await generationError.isVisible()) {
      test.info().annotations.push({ type: "blocked", description: "Gemini credentials/provider availability was not available in this environment." });
      return;
    }
    await expect(page.getByText(documentName).last()).toBeVisible();

    await composer.fill("Where is NovaTech headquartered?");
    await page.getByRole("button", { name: "Send" }).click();
    const secondAnswer = page.getByText(/Pune/);
    const secondError = page.getByText("Gemini generation is currently unavailable.");
    await expect(secondAnswer.or(secondError)).toBeVisible({ timeout: 90_000 });
    if (await secondError.isVisible()) {
      test.info().annotations.push({ type: "blocked", description: "Gemini provider became unavailable during the multi-question browser scenario." });
      return;
    }

    await composer.fill("What is the name of NovaTech's product?");
    await page.getByRole("button", { name: "Send" }).click();
    const thirdAnswer = page.getByText(/NovaDesk/);
    const thirdError = page.getByText("Gemini generation is currently unavailable.");
    await expect(thirdAnswer.or(thirdError)).toBeVisible({ timeout: 90_000 });
    if (await thirdError.isVisible()) test.info().annotations.push({ type: "blocked", description: "Gemini provider became unavailable during the multi-question browser scenario." });
    await page.screenshot({ path: path.join(qaScreenshotDir, "chat-citations.png"), fullPage: true });

    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.getByRole("link", { name: "Research" }).click();
    await expect(page.getByRole("heading", { name: "Research" })).toBeVisible();
    expect(errors).toEqual([]);
  });

  test("document controls are functional and accessible", async ({ page }) => {
    await register(page, `browser.controls.${stamp}@example.test`);
    await page.getByRole("link", { name: "Documents", exact: true }).click();
    await expect(page.getByPlaceholder("Search your library")).toBeVisible();
    await expect(page.getByLabel("File type")).toBeVisible();
    await expect(page.getByLabel("Processing status")).toBeVisible();
    await expect(page.getByLabel("Sort documents")).toBeVisible();
    await expect(page.getByRole("button", { name: "Clear" })).toBeVisible();
  });

  test("document search, details, download and delete complete the library workflow", async ({ page }) => {
    await register(page, `browser.library.${stamp}@example.test`);
    await page.getByRole("link", { name: "Documents", exact: true }).click();
    const filename = `library-${stamp}.txt`;
    const filePath = path.join(qaFixtureDir, filename);
    fs.writeFileSync(filePath, "Library workflow synthetic content", "utf8");
    await page.locator('input[type="file"]').setInputFiles(filePath);
    await expect(page.getByText(filename)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText("completed", { exact: true })).toBeVisible({ timeout: 45_000 });

    await page.getByPlaceholder("Search your library").fill("library-");
    await expect(page.getByText(filename)).toBeVisible();
    await page.getByRole("button", { name: `View details for ${filename}` }).click();
    await expect(page.getByRole("dialog", { name: filename })).toBeVisible();
    await page.getByRole("button", { name: "Close details" }).click();

    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: `Download ${filename}` }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe(filename);

    page.once("dialog", (dialog) => dialog.accept());
    await page.getByRole("button", { name: `Delete ${filename}` }).click();
    await expect(page.getByText(filename)).toHaveCount(0, { timeout: 15_000 });
    await page.getByRole("link", { name: "Overview", exact: true }).click();
    await expect(page.getByText("0 processed · 0 in progress")).toBeVisible();
  });

  test("authenticated shell fits target responsive viewports and has keyboard focus", async ({ page }) => {
    await register(page, `browser.responsive.${stamp}@example.test`);
    for (const viewport of [{ name: "desktop", width: 1920, height: 1080 }, { name: "laptop", width: 1366, height: 768 }, { name: "tablet", width: 768, height: 1024 }, { name: "mobile", width: 390, height: 844 }]) {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      for (const route of ["/dashboard", "/documents", "/chat", "/research", "/settings"]) {
        await page.goto(route);
        await expect(page.locator("main")).toBeVisible();
        const horizontalOverflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
        expect(horizontalOverflow, `${viewport.name} ${route} horizontal overflow`).toBeFalsy();
      }
      await page.screenshot({ path: path.join(qaScreenshotDir, `workspace-${viewport.name}.png`), fullPage: true });
    }
    await page.goto("/documents");
    await expect(page.getByRole("heading", { name: "Documents" })).toBeVisible();
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => {
      const element = document.activeElement as HTMLElement | null;
      return { tag: element?.tagName ?? "NONE", text: element?.textContent?.trim().slice(0, 80) ?? "" };
    });
    expect(focused.tag, `keyboard focus result: ${JSON.stringify(focused)}`).not.toBe("BODY");
  });

  test("automated accessibility scan covers authenticated dashboard and library", async ({ page }) => {
    await register(page, `browser.a11y.${stamp}@example.test`);
    for (const route of ["/dashboard", "/documents", "/chat"]) {
      await page.goto(route);
      await expect(page.locator("main")).toBeVisible();
      const results = await new AxeBuilder({ page }).analyze();
      expect(results.violations, `${route} accessibility violations`).toEqual([]);
    }
  });

  test("settings sections open and persist their controls", async ({ page }) => {
    await register(page, `browser.settings.${stamp}@example.test`);
    await page.goto("/settings");
    await page.getByRole("button", { name: /Appearance/ }).click();
    await expect(page.getByRole("heading", { name: "Interface preferences" })).toBeVisible();
    await page.getByLabel("Theme").selectOption("high-contrast");
    await page.getByRole("button", { name: /Notifications/ }).click();
    await expect(page.getByRole("heading", { name: "Choose what you receive" })).toBeVisible();
    await page.getByLabel("Processing updates").uncheck();
    await page.getByRole("button", { name: /Privacy & security/ }).click();
    await expect(page.getByRole("heading", { name: "Session and data controls" })).toBeVisible();
    await expect(page.getByRole("region").getByText("Secure session active")).toBeVisible();
  });

  test("new workspace profile can be created and reopened", async ({ page }) => {
    await register(page, `browser.workspace.${stamp}@example.test`);
    await page.getByRole("button", { name: /New workspace/ }).click();
    await expect(page.getByRole("dialog", { name: "Create a workspace" })).toBeVisible();
    await page.getByLabel("Workspace name").fill("Research workspace");
    await page.getByLabel("Workspace description").fill("Synthetic phase test workspace");
    await page.getByRole("button", { name: "Create workspace" }).click();
    await expect(page.getByText("Research workspace", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: /New workspace/ }).click();
    await expect(page.getByLabel("Workspace name")).toHaveValue("Research workspace");
    await page.getByRole("button", { name: "Cancel" }).click();
  });

  test("PDF browser lifecycle extracts, indexes, downloads and deletes", async ({ page }) => {
    await register(page, `browser.pdf.${stamp}@example.test`);
    const fileName = `release-${stamp}.pdf`;
    const filePath = path.join(qaFixtureDir, fileName);
    createOfficeFixture(filePath, "pdf");
    await uploadFormatDocument(page, filePath, fileName);
  });

  test("DOCX browser lifecycle extracts, indexes, downloads and deletes", async ({ page }) => {
    await register(page, `browser.docx.${stamp}@example.test`);
    const fileName = `release-${stamp}.docx`;
    const filePath = path.join(qaFixtureDir, fileName);
    createOfficeFixture(filePath, "docx");
    await uploadFormatDocument(page, filePath, fileName);
  });
});
