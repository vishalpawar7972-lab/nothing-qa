/**
 * Nothing QA - Cloudflare Workers AI -> Anthropic Messages API Proxy
 *
 * Bridges @anthropic-ai/claude-code (used by mobile-agent-testers) to
 * Cloudflare Workers AI free-tier vision models (e.g. @cf/meta/llama-3.2-11b-vision-instruct).
 *
 * Free tier: 10,000 Neurons/day on Cloudflare Workers Free plan.
 */

const DEFAULT_MODEL = "@cf/meta/llama-3.2-11b-vision-instruct";

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

function authorize(request, env) {
  if (!env.PROXY_API_KEY) return true;
  const xApiKey = request.headers.get("x-api-key");
  const auth = request.headers.get("authorization") || "";
  const bearer = auth.startsWith("Bearer ") ? auth.slice(7).trim() : "";
  return xApiKey === env.PROXY_API_KEY || bearer === env.PROXY_API_KEY;
}

function toOpenAiContent(content) {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) return String(content ?? "");

  const parts = [];
  for (const block of content) {
    if (!block || typeof block !== "object") continue;
    if (block.type === "text") {
      parts.push({ type: "text", text: block.text || "" });
    } else if (block.type === "image" && block.source?.type === "base64") {
      const mime = block.source.media_type || "image/png";
      parts.push({
        type: "image_url",
        image_url: { url: `data:${mime};base64,${block.source.data}` },
      });
    } else if (block.type === "tool_result") {
      const text = typeof block.content === "string"
        ? block.content
        : JSON.stringify(block.content ?? "");
      parts.push({ type: "text", text: `[Tool Result ${block.tool_use_id}]: ${text}` });
    } else if (block.type === "tool_use") {
      parts.push({
        type: "text",
        text: `[Tool Call ${block.name}]: ${JSON.stringify(block.input ?? {})}`,
      });
    }
  }
  return parts.length === 1 && parts[0].type === "text" ? parts[0].text : parts;
}

function toOpenAiMessages(system, messages) {
  const out = [];
  if (system) {
    const sysText = typeof system === "string"
      ? system
      : Array.isArray(system)
        ? system.map((s) => (typeof s === "string" ? s : s.text || "")).join("\n")
        : String(system);
    if (sysText) out.push({ role: "system", content: sysText });
  }
  for (const msg of messages || []) {
    out.push({
      role: msg.role === "assistant" ? "assistant" : "user",
      content: toOpenAiContent(msg.content),
    });
  }
  return out;
}

function toOpenAiTools(tools) {
  if (!Array.isArray(tools) || tools.length === 0) return undefined;
  return tools.map((t) => ({
    type: "function",
    function: {
      name: t.name,
      description: t.description || "",
      parameters: t.input_schema || { type: "object", properties: {} },
    },
  }));
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/") {
      return jsonResponse({ status: "ok", service: "nothing-qa-workers-ai-proxy" });
    }

    if (request.method !== "POST" || !url.pathname.endsWith("/messages")) {
      return jsonResponse({ error: { type: "not_found", message: "Use POST /v1/messages" } }, 404);
    }

    if (!authorize(request, env)) {
      return jsonResponse({ error: { type: "authentication_error", message: "Invalid API key" } }, 401);
    }

    let body;
    try {
      body = await request.json();
    } catch {
      return jsonResponse({ error: { type: "invalid_request_error", message: "Invalid JSON" } }, 400);
    }

    const model = body.model && body.model.startsWith("@cf/") ? body.model : DEFAULT_MODEL;
    const aiInput = {
      messages: toOpenAiMessages(body.system, body.messages),
      max_tokens: body.max_tokens || 1024,
    };
    const tools = toOpenAiTools(body.tools);
    if (tools) aiInput.tools = tools;

    try {
      const result = await env.AI.run(model, aiInput);
      const choice = result?.choices?.[0]?.message;
      const text = choice?.content ?? result?.response ?? "";
      const toolCalls = choice?.tool_calls ?? result?.tool_calls ?? [];

      const content = [];
      if (text) content.push({ type: "text", text });
      for (const tc of toolCalls) {
        const fn = tc.function || tc;
        let parsedInput = {};
        try {
          parsedInput = typeof fn.arguments === "string" ? JSON.parse(fn.arguments) : (fn.arguments || {});
        } catch {
          parsedInput = { raw: fn.arguments };
        }
        content.push({
          type: "tool_use",
          id: tc.id || `toolu_${crypto.randomUUID().slice(0, 12)}`,
          name: fn.name,
          input: parsedInput,
        });
      }
      if (content.length === 0) {
        content.push({ type: "text", text: "" });
      }

      return jsonResponse({
        id: `msg_${crypto.randomUUID().slice(0, 16)}`,
        type: "message",
        role: "assistant",
        model,
        content,
        stop_reason: toolCalls.length > 0 ? "tool_use" : "end_turn",
        stop_sequence: null,
        usage: {
          input_tokens: result?.usage?.prompt_tokens ?? 0,
          output_tokens: result?.usage?.completion_tokens ?? 0,
        },
      });
    } catch (err) {
      return jsonResponse(
        { error: { type: "api_error", message: err?.message || "Workers AI error" } },
        502
      );
    }
  },
};
