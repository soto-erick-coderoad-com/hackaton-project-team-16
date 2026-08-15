"""Greenhouse job description provider implementation."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.application.interfaces import JobDescriptionProvider
from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Pattern to match Greenhouse board URLs
GREENHOUSE_URL_PATTERNS = [
    r"boards\.greenhouse\.io/[\w-]+/jobs/\d+",
    r"job-boards\.greenhouse\.io/[\w-]+/jobs/\d+",
    r"[\w-]+\.greenhouse\.io/[\w-]+/jobs/\d+",
]


class GreenhouseJobDescriptionProvider(JobDescriptionProvider):
    """Fetches and parses job descriptions from Greenhouse job boards."""

    def __init__(self, settings: Settings):
        self._base_url = settings.greenhouse_base_url
        self._timeout = 30.0

    def supports(self, url: str) -> bool:
        """Check if URL is a valid Greenhouse job posting."""
        if not url:
            return False
        for pattern in GREENHOUSE_URL_PATTERNS:
            if re.search(pattern, url):
                return True
        return False

    async def fetch(self, url: str) -> dict[str, Any]:
        """Fetch and parse a Greenhouse job description.

        Raises ValueError with user-friendly messages on failure.
        """
        # Validate URL
        self._validate_url(url)

        # Fetch page content
        html_content = await self._fetch_page(url)

        # Parse the job description
        return self._parse_job_page(html_content, url)

    def _validate_url(self, url: str) -> None:
        """Validate the Greenhouse URL format."""
        if not url:
            raise ValueError("Job description URL is required.")

        parsed = urlparse(url)
        if not parsed.scheme:
            raise ValueError("Invalid URL: missing scheme (http/https).")

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Invalid URL: only http and https are supported.")

        if not self.supports(url):
            raise ValueError(
                "Unsupported URL format. Please provide a valid Greenhouse job posting URL "
                "(e.g., https://boards.greenhouse.io/company/jobs/123456)."
            )

    async def _fetch_page(self, url: str) -> str:
        """Fetch the HTML page from the URL."""
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; InterviewAI/1.0)",
                    "Accept": "text/html,application/xhtml+xml",
                },
            ) as client:
                response = await client.get(url)

                if response.status_code == 404:
                    raise ValueError(
                        "Job posting not found. The position may have been filled or removed."
                    )
                elif response.status_code == 403:
                    raise ValueError(
                        "Access denied. This may be a private job posting."
                    )
                elif response.status_code >= 400:
                    raise ValueError(
                        f"Could not retrieve job posting (HTTP {response.status_code}). "
                        "Please verify the URL is correct and the posting is public."
                    )

                return response.text

        except httpx.ConnectError:
            raise ValueError(
                "Could not connect to Greenhouse. Please check your internet connection."
            )
        except httpx.TimeoutException:
            raise ValueError(
                "Request timed out while fetching the job posting. Please try again."
            )
        except httpx.HTTPError as e:
            logger.error("greenhouse_fetch_error", url=url, error=str(e))
            raise ValueError(
                "An error occurred while fetching the job posting. Please try again."
            )

    def _parse_job_page(self, html: str, url: str) -> dict[str, Any]:
        """Parse Greenhouse HTML job page into structured data."""
        soup = BeautifulSoup(html, "lxml")

        # Extract title
        title = self._extract_title(soup)
        if not title:
            raise ValueError(
                "Could not extract job title. The page may not be a valid job posting."
            )

        # Extract location
        location = self._extract_location(soup)

        # Extract the main job content
        content_sections = self._extract_content_sections(soup)
        raw_text = self._get_full_text(soup)

        if not raw_text or len(raw_text.strip()) < 50:
            raise ValueError(
                "Could not extract job description content. The posting may be empty or in an unsupported format."
            )

        # Structure the parsed data
        responsibilities = content_sections.get("responsibilities", [])
        requirements = content_sections.get("requirements", [])
        preferred = content_sections.get("preferred", [])
        experience = content_sections.get("experience", "")

        # Extract skills from requirements
        required_skills = self._extract_skills_from_list(requirements)
        preferred_skills = self._extract_skills_from_list(preferred)

        # Determine seniority from title
        seniority = self._infer_seniority(title)

        return {
            "title": title,
            "raw_text": raw_text,
            "location": location,
            "responsibilities": responsibilities,
            "required_skills": required_skills,
            "preferred_skills": preferred_skills,
            "requirements_text": requirements,
            "preferred_text": preferred,
            "experience_requirements": experience,
            "seniority": seniority,
            "source_url": url,
            "source": "greenhouse",
        }

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract the job title."""
        # Greenhouse typically uses .app-title or h1
        title_el = soup.find("h1", class_="app-title")
        if title_el:
            return title_el.get_text(strip=True)

        # Fallback: first h1
        h1 = soup.find("h1")
        if h1:
            return h1.get_text(strip=True)

        # Fallback: title tag
        title_tag = soup.find("title")
        if title_tag:
            text = title_tag.get_text(strip=True)
            # Remove common suffixes
            for suffix in [" - Greenhouse", " | Greenhouse", " at "]:
                if suffix in text:
                    text = text.split(suffix)[0]
            return text

        return ""

    def _extract_location(self, soup: BeautifulSoup) -> str:
        """Extract job location."""
        loc_el = soup.find("div", class_="location")
        if loc_el:
            return loc_el.get_text(strip=True)

        loc_el = soup.find(class_="location-name")
        if loc_el:
            return loc_el.get_text(strip=True)

        return ""

    def _extract_content_sections(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract structured sections from the job description."""
        sections: dict[str, Any] = {
            "responsibilities": [],
            "requirements": [],
            "preferred": [],
            "experience": "",
        }

        # Find the content container
        content = soup.find("div", id="content") or soup.find("div", class_="content")
        if not content:
            content = soup.find("section", class_="job-description") or soup

        # Look for sections by heading text
        headings = content.find_all(["h2", "h3", "h4", "strong", "b"])

        for heading in headings:
            heading_text = heading.get_text(strip=True).lower()

            # Determine section type
            section_key = None
            if any(kw in heading_text for kw in ["responsibilit", "what you'll do", "what you will do", "role", "duties"]):
                section_key = "responsibilities"
            elif any(kw in heading_text for kw in ["require", "must have", "qualif", "what you need", "minimum"]):
                section_key = "requirements"
            elif any(kw in heading_text for kw in ["prefer", "nice to have", "bonus", "plus", "desired"]):
                section_key = "preferred"

            if section_key:
                # Get the list items following this heading
                items = self._get_items_after_element(heading)
                if items:
                    sections[section_key] = items

        return sections

    def _get_items_after_element(self, element) -> list[str]:
        """Get list items or paragraphs after an element."""
        items = []
        sibling = element.find_next_sibling()

        while sibling:
            # Stop at next heading
            if sibling.name in ("h2", "h3", "h4"):
                break

            if sibling.name == "ul":
                for li in sibling.find_all("li"):
                    text = li.get_text(strip=True)
                    if text:
                        items.append(text)
                break
            elif sibling.name == "p":
                text = sibling.get_text(strip=True)
                if text:
                    items.append(text)

            sibling = sibling.find_next_sibling()

        # Also check if the heading is wrapped with a list following it
        if not items:
            parent = element.parent
            if parent:
                ul = parent.find_next_sibling("ul")
                if ul:
                    for li in ul.find_all("li"):
                        text = li.get_text(strip=True)
                        if text:
                            items.append(text)

        return items

    def _get_full_text(self, soup: BeautifulSoup) -> str:
        """Get the full text content of the job description."""
        # Remove script and style tags
        for tag in soup.find_all(["script", "style", "nav", "header", "footer"]):
            tag.decompose()

        # Find main content area
        content = (
            soup.find("div", id="content")
            or soup.find("div", class_="content")
            or soup.find("section", class_="job-description")
            or soup.find("main")
            or soup.body
        )

        if content:
            return content.get_text(separator="\n", strip=True)
        return soup.get_text(separator="\n", strip=True)

    def _extract_skills_from_list(self, items: list[str]) -> list[str]:
        """Extract technical skills from requirement text items."""
        # Common tech skill patterns
        skills = []
        seen = set()

        for item in items:
            # Simple extraction — the LLM will do deeper analysis later
            skills.append(item)

        return skills

    def _infer_seniority(self, title: str) -> str:
        """Infer seniority level from job title."""
        title_lower = title.lower()

        if any(kw in title_lower for kw in ["principal", "staff", "distinguished"]):
            return "principal"
        elif any(kw in title_lower for kw in ["senior", "sr.", "sr "]):
            return "senior"
        elif any(kw in title_lower for kw in ["lead", "team lead"]):
            return "lead"
        elif any(kw in title_lower for kw in ["mid", "intermediate"]):
            return "mid"
        elif any(kw in title_lower for kw in ["junior", "jr.", "jr ", "entry", "associate"]):
            return "junior"
        elif any(kw in title_lower for kw in ["intern"]):
            return "intern"

        return "mid-senior"  # Default assumption
