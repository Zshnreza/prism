// Use Prism with the official OpenAI Node SDK.
//
//   npm install openai
//   node examples/node_openai.mjs
//
// Point `baseURL` at Prism; the rest is standard OpenAI SDK usage.

import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "http://localhost:8000/v1",
  apiKey: "sk-prism-REPLACE_ME", // a virtual key, or your PRISM_MASTER_KEY
});

const completion = await client.chat.completions.create({
  model: "claude-3-5-sonnet", // any provider, one API
  messages: [{ role: "user", content: "Explain an LLM gateway in one line." }],
});

console.log(completion.choices[0].message.content);
// Prism annotations ride along on the response object:
console.log({
  provider: completion.prism_provider,
  cached: completion.prism_cached,
  cost_usd: completion.prism_cost_usd,
});
