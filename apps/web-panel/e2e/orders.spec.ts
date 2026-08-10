import { tmpdir } from "node:os";
import { join } from "node:path";

import { expect, request, test } from "@playwright/test";

const BACKEND = "http://127.0.0.1:8000";
// Faz 20.5 checkpoint bulgusu: onceki sabit Windows yolu (C:\Users\...) Linux/CI'da
// yoktu. Platformdan bagimsiz gecici dizin kullanilir; Playwright ust dizinleri
// screenshot yazarken otomatik olusturur.
const SCREENSHOT_DIR = join(tmpdir(), "faz15-e2e");

type Seed = {
  slug: string;
  email: string;
  password: string;
  urgentCustomer: string;
  normalCustomer: string;
};

// Testin ihtiyac duydugu veriyi backend API'si uzerinden hazirlar: firma,
// urun + stok, iki musteri ve iki siparis (biri acil). Her kosuda benzersiz
// bir firma (tenant izolasyonu) — testler birbirini kirletmez.
async function seed(): Promise<Seed> {
  const ctx = await request.newContext({ baseURL: BACKEND });
  const unique = `${Date.now().toString(36)}${Math.floor(Math.random() * 1000)}`;
  const email = `e2e-${unique}@example.com`;
  const password = "sifre1234";

  const reg = await ctx.post("/auth/register-company", {
    data: {
      company_name: `E2E ${unique}`,
      admin_email: email,
      admin_password: password,
      admin_full_name: "E2E Admin",
    },
  });
  expect(reg.ok(), await reg.text()).toBeTruthy();
  const { access_token } = await reg.json();
  const headers = { Authorization: `Bearer ${access_token}` };

  const company = await (await ctx.get("/companies/me", { headers })).json();
  const slug: string = company.slug;

  const product = await (
    await ctx.post("/products", {
      headers,
      data: { name: `19L Damacana ${unique}`, sales_price: "45.50" },
    })
  ).json();
  await ctx.post(`/products/${product.id}/stock-movements`, {
    headers,
    data: { movement_type: "in", quantity: 100 },
  });

  const urgentCustomer = `Acil Musteri ${unique}`;
  const normalCustomer = `Normal Musteri ${unique}`;

  const c1 = await (
    await ctx.post("/customers", {
      headers,
      data: { full_name: urgentCustomer, phone: "5321110000", address: "Acil Mah. 1" },
    })
  ).json();
  const c2 = await (
    await ctx.post("/customers", {
      headers,
      data: { full_name: normalCustomer, phone: "5322220000", address: "Normal Mah. 2" },
    })
  ).json();

  await ctx.post("/orders", {
    headers,
    data: {
      customer_id: c1.id,
      priority: "urgent",
      items: [{ product_id: product.id, quantity: 2 }],
    },
  });
  await ctx.post("/orders", {
    headers,
    data: {
      customer_id: c2.id,
      priority: "normal",
      items: [{ product_id: product.id, quantity: 1 }],
    },
  });

  await ctx.dispose();
  return { slug, email, password, urgentCustomer, normalCustomer };
}

test("login yanlis kimlikle reddedilir, dogru kimlikle /orders'a gecer", async ({ page }) => {
  const s = await seed();

  await page.goto("/login");
  await page.fill("#company_slug", s.slug);
  await page.fill("#email", s.email);
  await page.fill("#password", "yanlissifre9");
  await page.click('button[type="submit"]');
  await expect(page.getByRole("alert")).toBeVisible();

  // Dogru sifre ile tekrar
  await page.fill("#password", s.password);
  await page.click('button[type="submit"]');
  await page.waitForURL("**/orders");

  // Iki siparis de NEW kolonunda gorunur; biri acil olarak isaretli.
  await expect(page.getByTestId("order-card")).toHaveCount(2);
  await expect(
    page.locator('[data-testid="order-card"][data-priority="urgent"]'),
  ).toHaveCount(1);

  await page.screenshot({ path: join(SCREENSHOT_DIR, "faz15-orders-board.png"), fullPage: true });
});

test("filtre + durum degisimi (NEW -> PREPARING) allowed_next_statuses'tan", async ({ page }) => {
  const s = await seed();

  await page.goto("/login");
  await page.fill("#company_slug", s.slug);
  await page.fill("#email", s.email);
  await page.fill("#password", s.password);
  await page.click('button[type="submit"]');
  await page.waitForURL("**/orders");

  await expect(page.getByTestId("order-card")).toHaveCount(2);

  // Musteri adina gore filtre -> yalniz acil musterinin siparisi kalir.
  await page.getByTestId("filter-customer").fill(s.urgentCustomer);
  await expect(page.getByTestId("order-card")).toHaveCount(1);

  // Detaya gir, durumu degistir.
  await page.getByTestId("order-card").first().click();
  await page.waitForURL(/\/orders\/[0-9a-f-]+$/);

  // ADR-042 esnek akis: NEW -> preparing | out_for_delivery | cancelled.
  // "confirmed" kaldirildi; hazirlik opsiyonel, dogrudan "yolda" da secilebilir.
  await expect(page.getByTestId("status-btn-preparing")).toBeVisible();
  await expect(page.getByTestId("status-btn-out_for_delivery")).toBeVisible();
  await expect(page.getByTestId("status-btn-cancelled")).toBeVisible();
  await expect(page.getByTestId("status-btn-confirmed")).toHaveCount(0);

  await page.getByTestId("status-btn-preparing").click();

  // PREPARING (hazirlanacak) sonrasi: out_for_delivery | cancelled
  await expect(page.getByTestId("status-btn-out_for_delivery")).toBeVisible();
  await expect(page.getByTestId("status-btn-preparing")).toHaveCount(0);

  await page.screenshot({
    path: join(SCREENSHOT_DIR, "faz15-order-detail.png"),
    fullPage: true,
  });
});
