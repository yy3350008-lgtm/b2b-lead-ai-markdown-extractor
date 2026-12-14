# B2B Contact, Tech Stack & AI Markdown Extractor

Turn any list of company URLs or domains into **verified B2B sales intelligence** and **clean LLM / RAG-ready Markdown** in seconds — using lightweight async HTTP (`256 MB` RAM, zero headless browser bloat, near-zero compute cost).

## What It Extracts Per Domain
1. **Verified Business Contacts**: De-obfuscated emails (filters out `sentry@`, image filenames, and placeholder domains), phone numbers (`tel:` & contact blocks), and Schema.org physical addresses.
2. **Executive & Brand Social Graph**: Automatic discovery of LinkedIn, X/Twitter, GitHub, YouTube, Instagram, Facebook, TikTok, Discord, and Telegram profiles (excluding generic share links).
3. **36+ SaaS & Tech-Stack Signals**: Detects Next.js, React, Vue, WordPress, Shopify, Webflow, Framer, Stripe, Paddle, HubSpot, Intercom, Zendesk, Drift, Crisp, Salesforce, Segment, PostHog, Mixpanel, Amplitude, Google Tag Manager, Meta Pixel, Cloudflare, Vercel, Netlify, and more from headers, scripts, and DOM signatures.
4. **AI / MCP / RAG Clean Markdown & `llms.txt` Digest**:
   - Automatically checks native `/llms.txt` when available and synthesizes a structured `llmsTxtDigest`.
   - Converts noisy HTML into clean Markdown headings, lists, links, and tables with accurate token estimation (`estimatedTokens`).
5. **Smart High-Signal Subpage Discovery**: Optionally crawls `/contact`, `/about`, `/pricing`, and `/team` on the same domain (capped by `maxPagesPerDomain`) so emails hidden off the homepage are still captured.

## Typical Use Cases
- **B2B Lead Enrichment & Outbound Sales**: Enrich thousands of prospect domains with emails, LinkedIn URLs, and SaaS tech-stack triggers (e.g., *"uses Shopify + Klaviyo + Stripe"*).
- **AI Agents, MCP Servers & RAG Pipelines**: Feed clean, low-token company summaries and Markdown directly into Claude, GPT, Gemini, Cursor, or LangGraph workflows.
- **Competitor & Pricing Intelligence**: Pull structured `/pricing` and `/about` Markdown snapshots alongside JSON-LD `Organization` / `Product` metadata.

## Sample Output
```json
{
  "domain": "apify.com",
  "url": "https://apify.com",
  "statusCode": 200,
  "title": "Apify: Full-stack web scraping and data extraction platform",
  "metaDescription": "Cloud platform for web scraping, browser automation, AI agents, and data for LLMs.",
  "emails": ["hello@apify.com"],
  "phones": [],
  "socialLinks": {
    "github": ["https://github.com/apify"],
    "linkedin": ["https://www.linkedin.com/company/apifytech"],
    "x_twitter": ["https://x.com/apify"],
    "discord": ["https://discord.com/invite/jyEM2PRvMU"],
    "youtube": ["https://www.youtube.com/@apify"]
  },
  "techStack": ["Cloudflare", "Google Tag Manager", "Intercom", "Next.js", "React"],
  "hasNativeLlmsTxt": true,
  "estimatedTokens": 1840,
  "pagesScanned": 3,
  "scannedUrls": ["https://apify.com", "https://apify.com/about", "https://apify.com/pricing"],
  "llmsTxtDigest": "# Apify\n> Cloud platform for web scraping, browser automation, and AI data...",
  "cleanMarkdown": "# Full-stack web scraping and data extraction platform..."
}
```

## Transparent Pay-Per-Event (PPE) Pricing

| Event | Unit Price | Per 1,000 Units | When Charged |
| --- | --- | --- | --- |
| `domain-enriched` | `$0.004` | `$4.00` | Per domain crawled & converted to clean AI Markdown + 36+ SaaS signals |
| `verified-contact-lead` | `$0.002` | `$2.00` | Bonus event charged **only** when >=1 verified business email or phone is found |

Every run also writes `BILLING_TELEMETRY.json` to Key-Value Store and strictly honors your Apify `Maximum cost per run` cap.
