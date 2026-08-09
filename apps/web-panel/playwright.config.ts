import { defineConfig } from "@playwright/test";

// Faz 15 uctan uca testleri (bkz. docs/frontend-architecture.md). Playwright
// hem backend'i (FastAPI, venv uvicorn) hem frontend'i (next start) yonetir;
// reuseExistingServer ile zaten ayakta olan sunucular tekrar kullanilir.
//
// Faz 20.5 checkpoint bulgusu: backend komutu daha once yalniz Windows venv
// yolunu (`.venv\Scripts\python.exe`) iceriyordu; Linux/CI'da bu yol yok ve
// Playwright backend'i baslatamiyordu. Platforma gore dogru venv python'u secilir.
const VENV_PYTHON =
  process.platform === "win32"
    ? ".venv\\Scripts\\python.exe"
    : ".venv/bin/python";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:3000",
    trace: "on-first-retry",
  },
  webServer: [
    {
      // Backend — dev veritabanina karsi (her test kosusu benzersiz bir firma
      // seed'ler, tenant izolasyonu sayesinde birbirine karismaz).
      command: `${VENV_PYTHON} -m uvicorn src.main:app --host 127.0.0.1 --port 8000`,
      cwd: "../backend",
      url: "http://127.0.0.1:8000/openapi.json",
      reuseExistingServer: true,
      timeout: 120_000,
    },
    {
      command: "npm run start",
      url: "http://127.0.0.1:3000",
      reuseExistingServer: true,
      env: {
        BACKEND_URL: "http://127.0.0.1:8000",
        COOKIE_SECURE: "false",
      },
      timeout: 120_000,
    },
  ],
});
