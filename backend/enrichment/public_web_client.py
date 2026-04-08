# RESEARCH: Checked ddgs (active DuckDuckGo search client), Wikipedia-API, direct HTML scraping.
# DECISION: Using ddgs for a no-key public web fallback because it is maintained, simple to integrate,
# and returns titles/snippets/URLs without requiring external credentials.
# ALT: Wikipedia-API can enrich a known page, but it is not a general web-search replacement.
from __future__ import annotations

import asyncio
import re
from urllib.parse import urlparse

from ddgs import DDGS
from loguru import logger

from enrichment.models import EnrichmentHit, EnrichmentRequest, EnrichmentResult

INDIA_SEARCH_REGION = "in-en"
INDIA_MARKET = "India"
INDIA_SIGNAL_TERMS = (
    "india",
    "indian",
    "maharashtra",
    "karnataka",
    "delhi",
    "mumbai",
    "bengaluru",
    "bangalore",
    "hyderabad",
    "pune",
    "chennai",
    "kolkata",
    "gujarat",
    "rajasthan",
    "kerala",
    "telangana",
    "uttar pradesh",
    "haryana",
    "gurugram",
    "noida",
    "jejuri",
)
INDIA_DOMAIN_HINTS = (
    ".in",
    "in.linkedin.com",
    "justdial.com",
    "indiamart.com",
    "naukri.com",
    "zaubacorp.com",
    "thecompanycheck.com",
    "tring.co.in",
    "nettv4u.com",
)


def _normalize_text(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", " ", text.lower())
    return " ".join(cleaned.split()).strip()


def _normalized_tokens(name: str) -> list[str]:
    return [token for token in _normalize_text(name).split() if len(token) > 2]


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


class PublicWebEnrichmentClient:
    """No-key public web search fallback for person enrichment."""

    def __init__(
        self,
        timeout_seconds: int = 20,
        max_results: int = 6,
        default_region: str = INDIA_SEARCH_REGION,
        default_market: str = INDIA_MARKET,
    ):
        self._timeout_seconds = timeout_seconds
        self._max_results = max_results
        self._default_region = default_region
        self._default_market = default_market

    def build_person_queries(
        self,
        name: str,
        company: str | None = None,
        market: str | None = None,
    ) -> list[str]:
        exact_name = f'"{name}"'
        queries: list[str] = []
        if company:
            queries.append(f'{exact_name} "{company}"')
        queries.append(exact_name)

        market_name = (market or self._default_market).strip()
        if market_name:
            queries.append(f'{exact_name} "{market_name}"')

        if market_name.lower() == INDIA_MARKET.lower():
            queries.append(f'{exact_name} site:linkedin.com/in')
            queries.append(f'{exact_name} profile india')

        deduped: list[str] = []
        seen: set[str] = set()
        for query in queries:
            if query not in seen:
                seen.add(query)
                deduped.append(query)
        return deduped

    def _search_sync(self, query: str, region: str) -> list[EnrichmentHit]:
        with DDGS(timeout=self._timeout_seconds) as client:
            results = list(
                client.text(
                    query,
                    region=region,
                    safesearch="moderate",
                    max_results=self._max_results,
                )
            )

        hits: list[EnrichmentHit] = []
        for rank, item in enumerate(results):
            title = (item.get("title") or "").strip()
            url = (item.get("href") or "").strip()
            snippet = (item.get("body") or "").strip() or None
            if not title or not url:
                continue
            score = max(0.15, 1.0 - rank * 0.12)
            hits.append(
                EnrichmentHit(
                    title=title,
                    url=url,
                    snippet=snippet,
                    score=min(score, 1.0),
                    source="public_web",
                )
            )
        return hits

    @staticmethod
    def _market_signal(hit: EnrichmentHit, market: str | None) -> bool:
        normalized_market = _normalize_text(market or "")
        haystack = _normalize_text(f"{hit.title} {hit.snippet or ''} {hit.url}")
        host = _host(hit.url)
        if normalized_market and normalized_market in haystack:
            return True
        if normalized_market == _normalize_text(INDIA_MARKET):
            return any(term in haystack for term in INDIA_SIGNAL_TERMS) or any(
                hint in host for hint in INDIA_DOMAIN_HINTS
            )
        return False

    @classmethod
    def _match_quality(
        cls,
        name: str,
        hit: EnrichmentHit,
        market: str | None,
    ) -> tuple[int, bool, bool]:
        tokens = _normalized_tokens(name)
        if not tokens:
            return 0, False, cls._market_signal(hit, market)

        haystack = _normalize_text(f"{hit.title} {hit.snippet or ''} {hit.url}")
        phrase = _normalize_text(name)
        phrase_match = bool(phrase and phrase in haystack)
        first_token_present = tokens[0] in haystack
        matched_tokens = sum(token in haystack for token in tokens)
        adjacent_pairs = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]
        if not adjacent_pairs:
            adjacent_pairs = [tokens[0]]
        pair_match = any(pair in haystack for pair in adjacent_pairs)
        market_signal = cls._market_signal(hit, market)

        return matched_tokens, phrase_match or (first_token_present and pair_match), market_signal

    @classmethod
    def _score_hit(
        cls,
        name: str,
        hit: EnrichmentHit,
        market: str | None,
    ) -> float:
        tokens = _normalized_tokens(name)
        matched_tokens, primary_name_present, market_signal = cls._match_quality(name, hit, market)
        token_count = max(len(tokens), 1)
        score = hit.score
        score += min(0.42, (matched_tokens / token_count) * 0.42)
        if primary_name_present:
            score += 0.18
        else:
            score -= 0.24
        if market_signal:
            score += 0.16
        return max(0.0, min(score, 1.0))

    @classmethod
    def _filter_hits(
        cls,
        name: str,
        hits: list[EnrichmentHit],
        market: str | None,
    ) -> list[EnrichmentHit]:
        tokens = _normalized_tokens(name)
        if not tokens:
            return hits[:]

        strict: list[EnrichmentHit] = []
        soft: list[EnrichmentHit] = []
        market_ranked: list[EnrichmentHit] = []
        for hit in hits:
            matched_tokens, primary_name_present, market_signal = cls._match_quality(name, hit, market)
            if primary_name_present:
                strict.append(hit)
            elif tokens[0] in _normalize_text(f"{hit.title} {hit.snippet or ''} {hit.url}") and matched_tokens >= min(2, len(tokens)):
                soft.append(hit)
            elif market_signal:
                market_ranked.append(hit)

        if strict:
            return strict
        if soft:
            return soft
        if market_ranked:
            return market_ranked[: min(3, len(market_ranked))]
        return hits[: min(3, len(hits))]

    async def enrich_person(self, request: EnrichmentRequest) -> EnrichmentResult:
        region = (request.region or self._default_region).strip() or self._default_region
        market = (request.market or self._default_market).strip() or self._default_market
        queries = self.build_person_queries(request.name, request.company, market)
        logger.info(
            "PublicWebEnrichmentClient.enrich_person queries={} region={} market={}",
            queries,
            region,
            market,
        )

        try:
            unique_hits: dict[str, EnrichmentHit] = {}
            for query in queries:
                batch = await asyncio.to_thread(self._search_sync, query, region)
                for hit in batch:
                    existing = unique_hits.get(hit.url)
                    if existing is None or hit.score > existing.score:
                        unique_hits[hit.url] = hit

                if len(unique_hits) >= self._max_results * 2:
                    break

            query = " || ".join(queries)
            hits = list(unique_hits.values())
            hits.sort(key=lambda hit: self._score_hit(request.name, hit, market), reverse=True)
            hits = self._filter_hits(request.name, hits, market)
            hits = hits[: self._max_results]
            if not hits:
                return EnrichmentResult(
                    query=query,
                    success=False,
                    error="Public web search returned no results",
                )

            logger.info("Public web search returned {} hits for query={}", len(hits), query)
            return EnrichmentResult(query=query, hits=hits)
        except Exception as exc:
            query = " || ".join(queries)
            logger.warning("Public web search failed for query={}: {}", query, exc)
            return EnrichmentResult(
                query=query,
                success=False,
                error=f"Public web search error: {exc}",
            )
