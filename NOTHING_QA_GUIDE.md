# Nothing QA — Windows 11 Setup & Android APK Testing Guide

**Nothing QA** is configured on top of [mobile-agent-testers](https://github.com/pierridotite/mobile-agent-testers) inside `h:\mobile tester`.

## 1. What Was Installed & Configured

- **Git for Windows (PortableGit 2.56.1)** + **Git Bash** + **OpenSSL 4.1.0** → installed in `%LOCALAPPDATA%\Programs\Git` and added to User `PATH`.
- **GitHub CLI (`gh` 2.107.0)** → installed in `%LOCALAPPDATA%\Programs\gh` and added to User `PATH`.
- **Python 3.12 + Pillow** → verified locally for `scripts/dashboard.py`, `scripts/summarize.py`, and report tooling.
- **Node.js + `@anthropic-ai/claude-code` + `wrangler`** → verified globally in npm.
- **Windows 11 CLI Helper (`nothing-qa.ps1`)** → handles Git Bash invocation (avoiding Windows' WSL `system32\bash.exe` stub), APK workflow dispatching, encrypted result decryption, and launching the local dashboard.
- **Cloudflare Workers AI Proxy (`cloudflare-worker-proxy/`)** → ready-to-deploy Anthropic `/v1/messages` adapter for Cloudflare's free-tier vision model (`@cf/meta/llama-3.2-11b-vision-instruct`).

> **Zero local Android emulator required:** All Android emulators, builds, and AI tester agents run in parallel on **GitHub Actions `ubuntu-latest` runners** (free for public repositories).

---

## 2. Free AI Model Alternatives (No Paid Subscriptions Needed)

`mobile-agent-testers` drives each Android emulator using `@anthropic-ai/claude-code`, which requires an **Anthropic-compatible Messages API** (`/v1/messages`) with **vision (screenshot input)** and **tool calling**.

| Option | Cost | `llm_base_url` | Notes |
|---|---|---|---|
| **OpenRouter `:free` Vision Models** | **$0** (rate-limited ~20 req/min, 200 req/day) | `https://openrouter.ai/api` | Native Anthropic API support; no proxy needed. Use `openrouter/free` or a `:free` vision model (e.g. Qwen/Gemma/Nemotron VL) as `-Model`. Store your free OpenRouter key in `gh secret set LLM_API_KEY`. |
| **Cloudflare Workers AI** | **$0** (10,000 Neurons/day free tier) | `https://<your-worker>.workers.dev` | Deploy `cloudflare-worker-proxy/` with `npx wrangler deploy`, set `PROXY_API_KEY` + `gh secret set LLM_API_KEY`, and pass `-Model "@cf/meta/llama-3.2-11b-vision-instruct"`. |
| **Robot Screen Mapper (`map=robot`)** | **$0** (no AI model called) | *(none)* | Crawls every screen, fills forms, and maps navigation paths for free. |
| **Claude Haiku / Sonnet** *(optional paid)* | ~$0.03/phone (Haiku) | *(none)* | Highest tool-calling & screenshot accuracy if you ever choose to use an Anthropic key or Claude subscription. |

> **Tip:** Start with **1 persona** (`-Personas anna`) when testing a free model, then inspect `runs/<run_id>/anna/report.md` and screenshots to verify the model read the screens and used tools cleanly.

---

## 3. One-Time GitHub Repository & Encryption Setup

Because GitHub Actions logs on public repos are public, `mobile-agent-testers` encrypts all screenshots, bug reports, and APKs using an RSA-4096 keypair (`results_public.pem` in the repo, private key kept locally in `~/.mobile-agent-testers/`).

1. **Create a public GitHub repository** (free unlimited Linux runner minutes) and push this workspace:
   ```powershell
   cd "h:\mobile tester"
   git init -b main
   gh auth login
   gh repo create nothing-qa --public --source=. --remote=origin --push
   ```
2. **Run the setup script** (creates your encryption keypair, sets `ARTIFACT_PASSPHRASE`, and configures your LLM secret):
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 setup
   ```
   - If using **OpenRouter** or **Cloudflare Workers AI** instead of an Anthropic/Claude key, you can skip the Claude prompt or set `LLM_API_KEY` directly:
     ```powershell
     gh secret set LLM_API_KEY
     ```

---

## 4. How to Test Your First Android APK

### Option A: Test the Built-in Demo App (Verify Everything End-to-End)
```powershell
powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 test-demo -Personas anna,malik
```
*(Or with a free OpenRouter model:)*
```powershell
powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 test-demo -Personas anna `
  -LlmBaseUrl "https://openrouter.ai/api" -Model "openrouter/free"
```

### Option B: Test Any Prebuilt Android APK via URL
```powershell
powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 test-apk `
  -ApkUrl "https://github.com/you/app/releases/download/v1.0/app-release.apk" `
  -AppId "com.yourcompany.yourapp" `
  -Personas "anna,malik" `
  -LlmBaseUrl "https://openrouter.ai/api" `
  -Model "openrouter/free"
```

### Option C: Test a Local APK Committed to `apks/`
1. Copy your `.apk` into `h:\mobile tester\apks\myapp.apk`, commit, and push.
2. Run:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 test-apk `
     -ApkPath "apks/myapp.apk" `
     -AppId "com.yourcompany.myapp" `
     -Personas "anna,malik"
   ```

### Option D: Test Another GitHub App Repository Automatically
```powershell
powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 test-apk `
  -SourceRepo "you/your-android-app" `
  -AppDir "." `
  -AppId "com.yourcompany.myapp" `
  -Personas "anna,malik"
```

---

## 5. Collect Bug Reports, Screenshots & Open the Dashboard

1. **Check run status** and get the `<run_id>`:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 status
   ```
2. **Download and decrypt** bug reports, screenshots, and traces:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 collect -RunId <run_id>
   ```
   This creates:
   - `runs/<run_id>/SUMMARY.md` — aggregated bug summary across all personas
   - `runs/<run_id>/<persona>/results/report.md` — detailed bug report per persona
   - `runs/<run_id>/<persona>/results/findings.json` — structured findings
   - `runs/<run_id>/<persona>/results/*.png` — numbered screenshots
3. **Open the interactive visual map & dashboard** (runs locally at `http://127.0.0.1:8765`):
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 dashboard -RunId <run_id>
   ```
   *(To preview the dashboard right now with sample LocalSend data, run `.\nothing-qa.ps1 dashboard` with no `-RunId`.)*
