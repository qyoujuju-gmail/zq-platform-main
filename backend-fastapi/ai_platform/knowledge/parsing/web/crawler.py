"""Web 站点爬取"""
import ipaddress
import logging
import socket
from dataclasses import dataclass
from typing import List, Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


@dataclass
class CrawlLink:
    url: str
    title: str = ''


class WebCrawler:
    def __init__(self, timeout: float = 30.0, max_pages: int = 50):
        self.timeout = timeout
        self.max_pages = max_pages

    @staticmethod
    def _is_blocked_url(url: str) -> bool:
        parsed = urlparse(url.strip())
        if parsed.scheme not in ('http', 'https'):
            return True
        host = (parsed.hostname or '').lower()
        if not host or host in ('localhost', '127.0.0.1', '0.0.0.0'):
            return True
        try:
            for info in socket.getaddrinfo(host, None):
                ip = ipaddress.ip_address(info[4][0])
                if (
                    ip.is_private
                    or ip.is_loopback
                    or ip.is_link_local
                    or ip.is_reserved
                    or ip.is_multicast
                ):
                    return True
        except socket.gaierror:
            return True
        return False

    async def fetch_page(self, url: str) -> tuple[str, str]:
        if self._is_blocked_url(url):
            raise ValueError('不允许访问该 URL')
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            final_url = str(resp.url)
            if self._is_blocked_url(final_url):
                raise ValueError('重定向目标 URL 不允许访问')
            return resp.text, final_url

    def extract_links(self, base_url: str, html: str, same_domain: bool = True) -> List[CrawlLink]:
        soup = BeautifulSoup(html, 'html.parser')
        base_domain = urlparse(base_url).netloc
        links: List[CrawlLink] = []
        seen = set()
        for a in soup.find_all('a', href=True):
            href = a['href'].strip()
            if not href or href.startswith('#') or href.startswith('javascript:'):
                continue
            full = urljoin(base_url, href)
            if self._is_blocked_url(full):
                continue
            if same_domain and urlparse(full).netloc != base_domain:
                continue
            if full in seen:
                continue
            seen.add(full)
            links.append(CrawlLink(url=full, title=(a.get_text() or '').strip() or full))
        return links[: self.max_pages]


def get_web_crawler() -> WebCrawler:
    try:
        from app.config import settings
        return WebCrawler(
            timeout=float(getattr(settings, 'WEB_CRAWLER_TIMEOUT', 30)),
            max_pages=int(getattr(settings, 'WEB_CRAWLER_MAX_PAGES', 50)),
        )
    except Exception:
        return WebCrawler()
