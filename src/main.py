from __future__ import annotations

import asyncio
from typing import Any

from apify import Actor

from .billing import PPEBillingManager
from .extractor import enrich_domain


def _extract_urls(raw_list: list[Any]) -> list[str]:
    urls: list[str] = []
    for item in raw_list or []:
        if isinstance(item, str) and item.strip():
            urls.append(item.strip())
        elif isinstance(item, dict):
            u = (item.get("url") or "").strip()
            if u:
                urls.append(u)
    return list(dict.fromkeys(urls))


async def main() -> None:
    async with Actor:
        billing = PPEBillingManager("ponderable_zeitgeist/b2b-lead-ai-markdown-extractor")
        actor_input = await Actor.get_input() or {}
        raw_urls = _extract_urls(actor_input.get("startUrls") or [{"url": "https://apify.com"}])
        if not raw_urls:
            await Actor.fail(status_message="No valid startUrls provided in input.")
            return

        crawl_contact = bool(actor_input.get("crawlContactPages", True))
        max_pages = max(1, min(15, int(actor_input.get("maxPagesPerDomain", 3))))
        include_md = bool(actor_input.get("includeCleanMarkdown", True))
        max_md_chars = max(500, min(100000, int(actor_input.get("maxMarkdownChars", 15000))))

        proxy_url: str | None = None
        proxy_cfg_in = actor_input.get("proxyConfiguration")
        if isinstance(proxy_cfg_in, dict) and (proxy_cfg_in.get("useApifyProxy") or proxy_cfg_in.get("proxyUrls")):
            proxy_cfg = await Actor.create_proxy_configuration(actor_proxy_input=proxy_cfg_in)
            if proxy_cfg:
                proxy_url = await proxy_cfg.new_url()

        Actor.log.info(
            f"Enriching {len(raw_urls)} target domain(s) (maxPagesPerDomain={max_pages}, billing={billing.billing_mode})..."
        )
        sem = asyncio.Semaphore(5)
        lock = asyncio.Lock()
        enriched_domains = 0

        async def _worker(u: str) -> None:
            nonlocal enriched_domains
            async with sem:
                if billing.budget_limit_reached:
                    return
                record = await enrich_domain(
                    u,
                    crawl_contact_pages=crawl_contact,
                    max_pages_per_domain=max_pages,
                    include_clean_markdown=include_md,
                    max_markdown_chars=max_md_chars,
                    proxy_url=proxy_url,
                )
                async with lock:
                    if billing.budget_limit_reached:
                        return
                    dom_key = str(record.get("domain") or u)
                    can_continue = await billing.charge_event(
                        "domain-enriched",
                        count=1,
                        idempotency_key=f"dom:{dom_key}",
                    )
                    await Actor.push_data(record)
                    enriched_domains += 1
                    has_verified_contact = bool(record.get("emails") or record.get("phones"))
                    if can_continue and has_verified_contact:
                        await billing.charge_event(
                            "verified-contact-lead",
                            count=1,
                            idempotency_key=f"lead:{dom_key}",
                        )
                Actor.log.info(
                    f"Done: {record.get('domain')} | status={record.get('statusCode')} | "
                    f"emails={len(record.get('emails', []))} | techs={len(record.get('techStack', []))} | "
                    f"tokens={record.get('estimatedTokens', 0)}"
                )

        await asyncio.gather(*[_worker(u) for u in raw_urls])
        bill_summary = await billing.flush_telemetry()
        await Actor.set_status_message(
            f"Completed enrichment for {enriched_domains} domain(s) [{bill_summary['billingMode']}]."
        )
