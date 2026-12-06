/**
 * HR 关键表单链 E2E（2026-12-06 全量走查补测）
 *
 * 覆盖：薪带 CRUD（新建→搜索→删除）、考核周期创建+删除、发薪批次
 * 弹窗开/取消、渠道/报表/审批中心渲染冒烟。
 * 数据自洁：薪带/周期带 e2e_ / e2e- 前缀并在用例内删除。
 */
import { expect, test, userLoginViaAPI } from "./fixtures";

test.describe.serial("HR 关键表单链", () => {
  test.use({ viewport: { width: 1600, height: 900 } });

  test.beforeEach(async ({ page, request }) => {
    await userLoginViaAPI(page, request, "admin", "admin123");
  });

  test("薪带 CRUD：新建 → 搜索可见 → 删除", async ({ page }) => {
    const level = `e2e_${Date.now().toString(36)}`;
    await page.goto("/hr/salary-bands");
    const createBtn = page.getByTestId("open-create-band");
    await expect(createBtn).toBeVisible({ timeout: 20000 });

    await createBtn.click();
    const dialog = page.getByTestId("band-form-dialog");
    await expect(dialog).toBeVisible({ timeout: 10000 });
    // 空提交校验（职级必填）
    await dialog.getByTestId("band-submit").click();
    await expect(page.getByText(/请输入|职级/).first()).toBeVisible();

    await dialog.getByTestId("band-job-level-input").locator("input").fill(level);
    await dialog.getByTestId("band-min-input").locator("input").fill("5000");
    await dialog.getByTestId("band-mid-input").locator("input").fill("8000");
    await dialog.getByTestId("band-max-input").locator("input").fill("12000");
    await dialog.getByTestId("band-submit").click();
    await expect(dialog).not.toBeVisible({ timeout: 15000 });

    // 搜索可见
    await page.getByTestId("band-job-level-filter").locator("input").fill(level);
    await page.getByTestId("band-search").click();
    await expect(page.getByText(level).first()).toBeVisible({ timeout: 15000 });

    // 删除（行下拉 → 删除 → 确认）
    const row = page.getByRole("row", { name: new RegExp(level) }).first();
    await row.locator("button").last().click();
    await page.getByRole("menuitem", { name: "删除" }).click();
    await page.getByRole("button", { name: /确认|确定/ }).first().click();
    await expect(page.getByText(level).first()).toHaveCount(0, { timeout: 15000 });
  });

  test("考核周期：创建 → 列表可见 → 删除", async ({ page }) => {
    const name = `e2e-cycle-${Date.now().toString(36)}`;
    await page.goto("/hr/perf-cycles");
    const createBtn = page.getByTestId("cycle-create");
    await expect(createBtn).toBeVisible({ timeout: 20000 });

    await createBtn.click();
    const modal = page.getByTestId("perf-cycle-form-modal");
    await expect(modal).toBeVisible({ timeout: 10000 });
    // 空提交校验
    await modal.getByTestId("cycle-form-submit").click();
    await expect(page.getByText(/请输入|名称/).first()).toBeVisible();

    await modal.getByTestId("cycle-name-input").locator("input").fill(name);
    // 起止日期用 DateField 掩码输入（占位形如 yyyy-mm-dd）
    await modal.getByTestId("cycle-start-input").pressSequentially(`2026-12-01`);
    await modal.getByTestId("cycle-end-input").pressSequentially(`2027-01-31`);
    await modal.getByTestId("cycle-form-submit").click();
    await expect(modal).not.toBeVisible({ timeout: 15000 });

    // 列表可见
    await expect(page.getByText(name).first()).toBeVisible({ timeout: 15000 });

    // 删除清理
    const row = page.getByRole("row", { name: new RegExp(name) }).first();
    await row.getByTestId(new RegExp("cycle-delete-")).click();
    const confirm = page.getByRole("dialog", { name: "提示" });
    await expect(confirm).toBeVisible({ timeout: 5000 });
    await confirm.getByRole("button", { name: /确认|确定/ }).click();
    await expect(page.getByText(name).first()).toHaveCount(0, { timeout: 15000 });
  });

  test("发薪批次：创建弹窗可开可关", async ({ page }) => {
    await page.goto("/hr/payroll-runs");
    const createBtn = page.getByRole("button", { name: "创建批次" });
    await expect(createBtn).toBeVisible({ timeout: 20000 });

    await createBtn.click();
    const dialog = page.getByRole("dialog").first();
    await expect(dialog).toBeVisible();
    // 取消不落库
    await dialog.getByRole("button", { name: /取消/ }).first().click();
    await expect(dialog).not.toBeVisible({ timeout: 5000 });
  });

  test("渠道/报表/审批中心渲染冒烟", async ({ page }) => {
    // 渠道管理只读投影
    await page.goto("/hr/channels");
    await expect(page.getByText("渠道管理")).toBeVisible({ timeout: 20000 });
    await expect(page.getByText("内推（站内直投）")).toBeVisible({ timeout: 15000 });

    // 报表分析
    await page.goto("/hr/reports");
    await expect(page.getByText("报表分析")).toBeVisible({ timeout: 20000 });

    // 审批管理
    await page.goto("/hr/approvals");
    await expect(page.getByText("审批管理")).toBeVisible({ timeout: 20000 });
    await expect(page.getByRole("button", { name: "刷新" }).first()).toBeVisible({ timeout: 10000 });
  });
});
