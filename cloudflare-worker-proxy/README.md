# Cloudflare Workers AI Proxy for Nothing QA

`mobile-agent-testers` uses `@anthropic-ai/claude-code`, which requires an **Anthropic Messages API** (`/v1/messages`) endpoint. Cloudflare Workers AI native `@cf/...` models do not natively expose `/v1/messages`, so this lightweight Worker translates Anthropic requests (including screenshots and tool calls) to Cloudflare Workers AI.

## Free Tier
- **10,000 Neurons/day** on the Cloudflare Workers Free plan (no credit card required).
- Default vision model: `@cf/meta/llama-3.2-11b-vision-instruct`.

## Deploy (using `wrangler`, already installed)

```powershell
cd "h:\mobile tester\cloudflare-worker-proxy"
npx wrangler login
npx wrangler secret put PROXY_API_KEY   # enter any random secret token
npx wrangler deploy
```

Copy the deployed `https://nothing-qa-workers-ai-proxy.<your-subdomain>.workers.dev` URL, then store the same `PROXY_API_KEY` as `LLM_API_KEY` in GitHub:

```powershell
gh secret set LLM_API_KEY
```

Run Nothing QA with it:

```powershell
.\nothing-qa.ps1 test-apk -ApkUrl "https://..." -AppId "com.example.app" `
  -LlmBaseUrl "https://nothing-qa-workers-ai-proxy.<your-subdomain>.workers.dev" `
  -Model "@cf/meta/llama-3.2-11b-vision-instruct"
```

> **Note:** Small 11B open-weight models have weaker multi-step tool-calling reliability than Claude Sonnet/Haiku or larger vision models (see `docs/cheaper-models.md`). If Llama 3.2 11B loops or misses tool calls, use OpenRouter's free vision models (`https://openrouter.ai/api`) or `haiku`.
