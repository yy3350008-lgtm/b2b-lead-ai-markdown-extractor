from __future__ import annotations

import asyncio
import json
import re
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup, Tag

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,15}\b")
OBFUSCATED_EMAIL_RE = re.compile(
    r"\b([A-Za-z0-9._%+\-]+)\s*(?:\[at\]|\(at\)|\s+at\s+)\s*([A-Za-z0-9.\-]+)\s*(?:\[dot\]|\(dot\)|\.)\s*([A-Za-z]{2,12})\b",
    re.IGNORECASE,
)
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.\-]?)?(?:\(\d{2,4}\)|\d{2,4})[\s.\-]\d{3,4}[\s.\-]\d{3,4}")

JUNK_EMAIL_SUBSTRINGS = (
    "example.com", "domain.com", "yourdomain", "email.com", "sentry.io",
    "wixpress.com", "cloudflare", "webpack", "placeholder", "noreply@",
    "no-reply@", "donotreply@", "@2x", "@3x",
)
JUNK_EMAIL_EXTS = (
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif",
    ".css", ".js", ".mjs", ".ts", ".woff", ".woff2", ".ttf", ".ico", ".map",
)

SOCIAL_PATTERNS: dict[str, re.Pattern[str]] = {
    "linkedin": re.compile(r"^https?://(?:[\w-]+\.)?linkedin\.com/(?:company|in|school)/[A-Za-z0-9_%\-]+", re.I),
    "x_twitter": re.compile(r"^https?://(?:www\.)?(?:x|twitter)\.com/(?!intent/|share|home|search|hashtag)([A-Za-z0-9_]{1,30})/?$", re.I),
    "github": re.compile(r"^https?://(?:www\.)?github\.com/(?!features|pricing|about|login|join|topics|orgs$)([A-Za-z0-9._\-]+(?:/[A-Za-z0-9._\-]+)?)/?$", re.I),
    "youtube": re.compile(r"^https?://(?:www\.)?youtube\.com/(?:@[A-Za-z0-9_.\-]+|channel/[A-Za-z0-9_\-]+|c/[A-Za-z0-9_\-]+|user/[A-Za-z0-9_\-]+)", re.I),
    "instagram": re.compile(r"^https?://(?:www\.)?instagram\.com/(?!p/|reel/|explore/)([A-Za-z0-9_.]{1,35})/?$", re.I),
    "facebook": re.compile(r"^https?://(?:www\.)?facebook\.com/(?!sharer|share\.php|dialog/)([A-Za-z0-9.\-]{2,60})/?$", re.I),
    "tiktok": re.compile(r"^https?://(?:www\.)?tiktok\.com/@[A-Za-z0-9_.\-]+", re.I),
    "discord": re.compile(r"^https?://(?:www\.)?(?:discord\.gg|discord\.com/invite)/[A-Za-z0-9\-]+", re.I),
    "telegram": re.compile(r"^https?://(?:t\.me|telegram\.me)/(?!share/)[A-Za-z0-9_]+", re.I),
}

TECH_SIGNATURES: list[tuple[str, re.Pattern[str]]] = [
    ("Next.js", re.compile(r"/_next/static/|__NEXT_DATA__", re.I)),
    ("Nuxt", re.compile(r"/_nuxt/|__NUXT__", re.I)),
    ("React", re.compile(r"data-reactroot|react-dom|__NEXT_DATA__|gatsby", re.I)),
    ("Vue.js", re.compile(r"data-v-[0-9a-f]{6,}|vue\.runtime|/_nuxt/", re.I)),
    ("Angular", re.compile(r"ng-version=|angular\.min\.js", re.I)),
    ("Svelte", re.compile(r"svelte-[a-z0-9]{5,}|__sveltekit", re.I)),
    ("Astro", re.compile(r"astro-island|/_astro/", re.I)),
    ("WordPress", re.compile(r"/wp-content/|/wp-includes/|wp-json", re.I)),
    ("Shopify", re.compile(r"cdn\.shopify\.com|Shopify\.theme", re.I)),
    ("Webflow", re.compile(r"data-wf-site|webflow\.com", re.I)),
    ("Framer", re.compile(r"framerusercontent\.com|data-framer-", re.I)),
    ("Wix", re.compile(r"wixstatic\.com|wix-code", re.I)),
    ("Squarespace", re.compile(r"squarespace\.com|static1\.squarespace", re.I)),
    ("Tailwind CSS", re.compile(r"tailwindcss|--tw-ring-offset", re.I)),
    ("Bootstrap", re.compile(r"bootstrap(?:\.min)?\.css|navbar-toggler", re.I)),
    ("Stripe", re.compile(r"js\.stripe\.com|checkout\.stripe\.com", re.I)),
    ("Paddle", re.compile(r"cdn\.paddle\.com|Paddle\.Setup", re.I)),
    ("PayPal", re.compile(r"paypalobjects\.com|paypal\.com/sdk/js", re.I)),
    ("HubSpot", re.compile(r"js\.hs-scripts\.com|hs-analytics|hbspt\.forms", re.I)),
    ("Intercom", re.compile(r"widget\.intercom\.io|intercomSettings", re.I)),
    ("Zendesk", re.compile(r"zdassets\.com|zE\(", re.I)),
    ("Crisp", re.compile(r"client\.crisp\.chat|CRISP_WEBSITE_ID", re.I)),
    ("Drift", re.compile(r"js\.driftt\.com", re.I)),
    ("Salesforce", re.compile(r"force\.com|pardot\.com", re.I)),
    ("Segment", re.compile(r"cdn\.segment\.com/analytics\.js", re.I)),
    ("PostHog", re.compile(r"posthog\.com|phc_[A-Za-z0-9]+", re.I)),
    ("Mixpanel", re.compile(r"cdn\.mxpnl\.com|mixpanel\.init", re.I)),
    ("Amplitude", re.compile(r"cdn\.amplitude\.com", re.I)),
    ("Hotjar", re.compile(r"static\.hotjar\.com", re.I)),
    ("Google Tag Manager", re.compile(r"googletagmanager\.com/gtm\.js", re.I)),
    ("Google Analytics", re.compile(r"googletagmanager\.com/gtag/js|google-analytics\.com", re.I)),
    ("Meta Pixel", re.compile(r"connect\.facebook\.net/.*/fbevents\.js", re.I)),
    ("LinkedIn Insight", re.compile(r"snap\.licdn\.com/li\.lms-analytics", re.I)),
    ("Sentry", re.compile(r"browser\.sentry-cdn\.com|Sentry\.init", re.I)),
]

HIGH_SIGNAL_SUBPAGE_RE = re.compile(
    r"/(?:contact|contact-us|about|about-us|team|company|pricing|press|imprint|impressum|legal)(?:/|$|\?)",
    re.I,
)


def normalize_url(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if not s.startswith(("http://", "https://")):
        s = "https://" + s
    return s


def clean_email(e: str) -> str | None:
    em = e.strip().strip(".,;:()[]<>\"'").lower()
    if len(em) < 6 or len(em) > 90 or "@" not in em:
        return None
    if any(sub in em for sub in JUNK_EMAIL_SUBSTRINGS):
        return None
    if em.endswith(JUNK_EMAIL_EXTS):
        return None
    local, _, dom = em.partition("@")
    if not local or "." not in dom or dom.startswith(".") or dom.endswith("."):
        return None
    return em


def extract_contacts_from_html(html: str, soup: BeautifulSoup) -> tuple[list[str], list[str]]:
    emails: set[str] = set()
    phones: set[str] = set()

    for a in soup.find_all("a", href=True):
        href = str(a["href"]).strip()
        if href.lower().startswith("mailto:"):
            addr = href[7:].split("?")[0]
            ce = clean_email(addr)
            if ce:
                emails.add(ce)
        elif href.lower().startswith("tel:"):
            ph = re.sub(r"[^\d+()\-\s]", "", href[4:].split("?")[0]).strip()
            if sum(c.isdigit() for c in ph) >= 7:
                phones.add(ph)

    vis_text = soup.get_text(" ", strip=True)
    for m in EMAIL_RE.findall(vis_text):
        ce = clean_email(m)
        if ce:
            emails.add(ce)
    for m in OBFUSCATED_EMAIL_RE.findall(vis_text):
        ce = clean_email(f"{m[0]}@{m[1]}.{m[2]}")
        if ce:
            emails.add(ce)
    for pm in PHONE_RE.findall(vis_text):
        digits = sum(c.isdigit() for c in pm)
        if 8 <= digits <= 15 and not re.match(r"^20\d{2}[\-/]", pm.strip()):
            phones.add(pm.strip())

    return sorted(emails)[:25], sorted(phones)[:15]


def extract_socials(soup: BeautifulSoup, base_url: str) -> dict[str, list[str]]:
    found: dict[str, set[str]] = {}
    for a in soup.find_all("a", href=True):
        full = urljoin(base_url, str(a["href"]).strip()).split("#")[0].split("?")[0].rstrip("/")
        for platform, pat in SOCIAL_PATTERNS.items():
            if pat.search(full):
                found.setdefault(platform, set()).add(full)
    return {k: sorted(v)[:5] for k, v in sorted(found.items())}


def detect_tech_stack(html: str, headers: httpx.Headers) -> list[str]:
    techs: set[str] = set()
    server = (headers.get("server") or "").lower()
    powered = (headers.get("x-powered-by") or "").lower()
    if "cloudflare" in server or headers.get("cf-ray"):
        techs.add("Cloudflare")
    if "vercel" in server or headers.get("x-vercel-id"):
        techs.add("Vercel")
    if "netlify" in server or headers.get("x-nf-request-id"):
        techs.add("Netlify")
    if "cloudfront" in server or headers.get("x-amz-cf-id"):
        techs.add("AWS CloudFront")
    if "fastly" in server or headers.get("x-fastly-request-id"):
        techs.add("Fastly")
    if "nextjs" in powered or "next.js" in powered:
        techs.add("Next.js")
    if "express" in powered:
        techs.add("Express.js")
    if "php" in powered:
        techs.add("PHP")

    for name, pat in TECH_SIGNATURES:
        if pat.search(html):
            techs.add(name)
    return sorted(techs)


def extract_json_ld(soup: BeautifulSoup) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for sc in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
        raw = (sc.string or sc.get_text() or "").strip()
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                items.append(parsed)
            elif isinstance(parsed, list):
                items.extend([x for x in parsed if isinstance(x, dict)])
        except Exception:
            continue
    return items[:6]


def html_to_clean_markdown(soup: BeautifulSoup, base_url: str, max_chars: int = 15000) -> str:
    work = BeautifulSoup(str(soup), "lxml")
    for tag in work(["script", "style", "noscript", "svg", "iframe", "form", "nav", "footer", "aside"]):
        tag.decompose()

    root: Tag = work.find("main") or work.find("article") or work.body or work
    lines: list[str] = []
    seen_lines: set[str] = set()

    for el in root.find_all(["h1", "h2", "h3", "h4", "p", "li", "pre", "blockquote"]):
        name = el.name or ""
        txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
        if not txt or len(txt) < 3:
            continue
        # Inline first primary link if paragraph/item is concise
        a_tag = el.find("a", href=True)
        if a_tag and name in ("li", "p") and len(txt) < 180:
            a_txt = a_tag.get_text(" ", strip=True)
            a_href = urljoin(base_url, str(a_tag["href"]).strip())
            if a_txt and a_href.startswith(("http://", "https://")):
                txt = txt.replace(a_txt, f"[{a_txt}]({a_href})", 1)

        if name == "h1":
            formatted = f"# {txt}"
        elif name == "h2":
            formatted = f"## {txt}"
        elif name == "h3":
            formatted = f"### {txt}"
        elif name == "h4":
            formatted = f"#### {txt}"
        elif name == "li":
            formatted = f"- {txt}"
        elif name == "blockquote":
            formatted = f"> {txt}"
        elif name == "pre":
            formatted = f"```\n{el.get_text().strip()[:1200]}\n```"
        else:
            formatted = txt

        if formatted not in seen_lines:
            seen_lines.add(formatted)
            lines.append(formatted)
        if sum(len(x) + 1 for x in lines) >= max_chars:
            break

    out = "\n\n".join(lines)
    return out[:max_chars]


async def enrich_domain(
    raw_url: str,
    *,
    crawl_contact_pages: bool = True,
    max_pages_per_domain: int = 3,
    include_clean_markdown: bool = True,
    max_markdown_chars: int = 15000,
    proxy_url: str | None = None,
) -> dict[str, Any]:
    start_url = normalize_url(raw_url)
    parsed_start = urlparse(start_url)
    domain = parsed_start.netloc.lower().removeprefix("www.")

    async with httpx.AsyncClient(
        headers=DEFAULT_HEADERS,
        follow_redirects=True,
        timeout=20.0,
        proxy=proxy_url,
        verify=True,
    ) as client:
        try:
            resp = await client.get(start_url)
        except Exception as exc:
            return {
                "domain": domain,
                "url": start_url,
                "statusCode": 0,
                "error": str(exc),
                "emails": [],
                "phones": [],
                "socialLinks": {},
                "techStack": [],
                "pagesScanned": 0,
            }

        final_url = str(resp.url)
        final_host = urlparse(final_url).netloc.lower().removeprefix("www.")
        html = resp.text or ""
        soup = BeautifulSoup(html, "lxml")

        title = (soup.title.get_text(" ", strip=True) if soup.title else "").strip()
        meta_desc_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)}) or soup.find(
            "meta", attrs={"property": "og:description"}
        )
        meta_desc = str(meta_desc_tag.get("content", "")).strip() if meta_desc_tag else ""

        all_emails, all_phones = extract_contacts_from_html(html, soup)
        email_set = set(all_emails)
        phone_set = set(all_phones)
        socials = extract_socials(soup, final_url)
        tech_set = set(detect_tech_stack(html, resp.headers))
        json_ld = extract_json_ld(soup)

        scanned_urls = [final_url]
        md_sections = []
        if include_clean_markdown:
            md_sections.append(html_to_clean_markdown(soup, final_url, max_chars=max_markdown_chars))

        # Check native /llms.txt in parallel with top high-signal internal subpages
        origin = f"{urlparse(final_url).scheme}://{urlparse(final_url).netloc}"
        subpage_candidates: list[str] = []
        if crawl_contact_pages and max_pages_per_domain > 1:
            seen_sub = {final_url.rstrip("/")}
            for a in soup.find_all("a", href=True):
                u = urljoin(final_url, str(a["href"]).strip()).split("#")[0].rstrip("/")
                up = urlparse(u)
                if up.scheme in ("http", "https") and up.netloc.lower().removeprefix("www.") == final_host:
                    if u not in seen_sub and HIGH_SIGNAL_SUBPAGE_RE.search(up.path):
                        seen_sub.add(u)
                        subpage_candidates.append(u)
                        if len(subpage_candidates) >= max_pages_per_domain - 1:
                            break

        tasks = [client.get(f"{origin}/llms.txt")]
        for su in subpage_candidates:
            tasks.append(client.get(su))
        extra_resps = await asyncio.gather(*tasks, return_exceptions=True)

        native_llms_txt = ""
        llms_resp = extra_resps[0]
        if isinstance(llms_resp, httpx.Response) and llms_resp.status_code == 200:
            ctype = (llms_resp.headers.get("content-type") or "").lower()
            body_l = (llms_resp.text or "").strip()
            if ("text/plain" in ctype or "text/markdown" in ctype or body_l.startswith("#")) and "<html" not in body_l[:200].lower():
                native_llms_txt = body_l[:4000]

        for su, r_sub in zip(subpage_candidates, extra_resps[1:]):
            if isinstance(r_sub, httpx.Response) and r_sub.status_code == 200 and "html" in (r_sub.headers.get("content-type") or "html").lower():
                scanned_urls.append(str(r_sub.url))
                sub_html = r_sub.text or ""
                sub_soup = BeautifulSoup(sub_html, "lxml")
                em_s, ph_s = extract_contacts_from_html(sub_html, sub_soup)
                email_set.update(em_s)
                phone_set.update(ph_s)
                for k, v in extract_socials(sub_soup, str(r_sub.url)).items():
                    socials[k] = sorted(set(socials.get(k, []) + v))[:5]
                tech_set.update(detect_tech_stack(sub_html, r_sub.headers))
                if include_clean_markdown and sum(len(x) for x in md_sections) < max_markdown_chars:
                    rem = max_markdown_chars - sum(len(x) for x in md_sections)
                    sub_md = html_to_clean_markdown(sub_soup, str(r_sub.url), max_chars=min(4500, rem))
                    if sub_md:
                        md_sections.append(f"## Subpage: {r_sub.url}\n\n{sub_md}")

        combined_md = ("\n\n".join(x for x in md_sections if x))[:max_markdown_chars] if include_clean_markdown else ""
        est_tokens = max(1, round(len(combined_md) / 4)) if combined_md else 0

        if native_llms_txt:
            llms_digest = native_llms_txt[:1500]
        else:
            headings = [ln for ln in combined_md.splitlines() if ln.startswith("#")][:8]
            llms_digest = (
                f"# {title or final_host}\n"
                f"> {meta_desc or 'B2B entity & web profile'}\n\n"
                f"- Canonical URL: {final_url}\n"
                f"- Tech Stack: {', '.join(sorted(tech_set)) or 'Standard Web'}\n"
                f"- Contacts: {', '.join(sorted(email_set)[:5]) or 'See contact page'}\n"
                + ("\n## Key Sections\n" + "\n".join(headings) if headings else "")
            )[:1500]

        return {
            "domain": final_host or domain,
            "url": final_url,
            "statusCode": resp.status_code,
            "title": title,
            "metaDescription": meta_desc,
            "emails": sorted(email_set)[:25],
            "phones": sorted(phone_set)[:15],
            "socialLinks": socials,
            "techStack": sorted(tech_set),
            "jsonLd": json_ld,
            "hasNativeLlmsTxt": bool(native_llms_txt),
            "pagesScanned": len(scanned_urls),
            "scannedUrls": scanned_urls,
            "estimatedTokens": est_tokens,
            "llmsTxtDigest": llms_digest,
            "cleanMarkdown": combined_md,
        }
