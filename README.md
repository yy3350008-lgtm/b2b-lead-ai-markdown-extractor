# B2B Email, Phone, Tech Stack & Website Markdown Scraper

Enrich any list of company domains or URLs with **verified business emails, phone numbers, LinkedIn/X/GitHub social profiles, 36+ SaaS tech-stack signals, and clean LLM/RAG-ready Markdown** at **$4.00 per 1,000 domains** — powered by pure async HTTP (`256 MB` RAM, **zero browser overhead**).

> **Free Tier & Zero-Key Local CLI**: Apify's **$5.00/mo free Starter credit** covers **1,250 B2B domains/month** (the prefilled 1-Click test costs **~$0.01**). Need a single live domain right inside Claude Code or Cursor with zero API key? Run `uvx apify-b2b-rag-mcp-server` (`v0.5.1` on Official MCP Registry), then scale 10–10,000+ domains here on Apify Cloud.

> **Zero-Config 1-Click Test**: Click **Start** with default URLs to extract verified B2B contacts, SaaS tech-stack fingerprints, and `llms.txt` Markdown digests in seconds.

## Real Output Sample (Preview Table + JSON)

| Domain | Emails Found | LinkedIn / X | Detected Tech Stack | Native `llms.txt` | Est. Tokens | Pages Scanned |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `apify.com` | `hello@apify.com` | `linkedin.com/company/apifytech`, `x.com/apify` | `Next.js`, `React`, `Intercom`, `GTM`, `Cloudflare` | `true` | `1,840` | `3` (`/about`, `/pricing`) |

```json
{
  "domain": "apify.com",
  "url": "https://apify.com",
  "statusCode": 200,
  "title": "Apify: Full-stack web scraping and data extraction platform",
  "emails": ["hello@apify.com"],
  "phones": ["+1-415-555-0192"],
  "socialLinks": {
    "linkedin": ["https://www.linkedin.com/company/apifytech"],
    "x_twitter": ["https://x.com/apify"],
    "github": ["https://github.com/apify"],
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

## What It Extracts Per Domain

1. **De-Obfuscated Business Emails & Phones**: Automatically filters out false positives (`sentry@`, `example.com`, image extensions) and crawls high-signal subpages (`/contact`, `/about`, `/pricing`, `/team`).
2. **Executive & Company Social Graph**: LinkedIn company/founder URLs, X/Twitter, GitHub, YouTube, Discord, Telegram, Instagram, Facebook, and TikTok (excluding share widgets).
3. **36+ SaaS & Infrastructure Signals**: Shopify, Stripe, Paddle, HubSpot, Salesforce, Intercom, Zendesk, Crisp, Segment, PostHog, Mixpanel, Next.js, Webflow, Framer, WordPress, Vercel, Cloudflare, Meta Pixel, GTM, and more.
4. **LLM / RAG Clean Markdown & `llms.txt` Synthesis**: Checks native `/llms.txt` and converts noisy HTML into clean, low-token Markdown with exact token counts for Clay, n8n, Make, LangChain, and AI SDR personalization.

## Transparent Pay-Per-Event (PPE) Pricing

| Event | Unit Price | Per 1,000 Units | When Charged |
| :--- | :--- | :--- | :--- |
| `domain-enriched` | `$0.004` | `$4.00` | Per domain crawled & enriched with 36+ SaaS tech-stack signals + clean AI Markdown |
| `verified-contact-lead` | `$0.002` | `$2.00` | Charged **only** when >=1 verified business email or phone number is extracted |

## Quick Start: Python SDK & Apify MCP Server

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_API_TOKEN")
run = client.actor("ponderable_zeitgeist/b2b-lead-ai-markdown-extractor").call(run_input={
    "startUrls": [{"url": "https://apify.com"}, {"url": "https://stripe.com"}],
    "crawlContactPages": True,
    "maxPagesPerDomain": 3,
    "includeCleanMarkdown": True,
})
for item in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(item["domain"], item["emails"], item["techStack"])
```

Connect directly to **Claude Desktop, Cursor, Windsurf, Clay, or n8n** via Apify MCP (`https://mcp.apify.com/sse?actors=ponderable_zeitgeist/b2b-lead-ai-markdown-extractor`).

### 1-Command Claude Code CLI Setup
```bash
claude mcp add --transport sse apify-b2b-lead-ai-markdown-extractor "https://mcp.apify.com/sse?actors=ponderable_zeitgeist/b2b-lead-ai-markdown-extractor" --header "Authorization: Bearer YOUR_APIFY_API_TOKEN"
```
