"""Automated meme database builder from multiple sources.

This module scrapes and catalogs memes from:
- Know Your Meme (confirmed memes)
- Reddit r/MemeEconomy (trending memes)
- Existing hardcoded database

All operations are deterministic (no ML, no learning loops).
"""

import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class MemeDatabaseBuilder:
    """Automatically discover and catalog memes (deterministic, no ML)."""

    def __init__(self, cache_dir: Path):
        """Initialize with cache directory for storing database.

        Args:
            cache_dir: Directory to store extended_meme_database.json
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.database_path = self.cache_dir / "extended_meme_database.json"

        logger.info(f"Meme database builder initialized: {self.database_path}")

    def scrape_know_your_meme(
        self, max_memes: int = 200, timeout: int = 10
    ) -> list[dict[str, Any]]:
        """Scrape Know Your Meme for confirmed memes.

        Args:
            max_memes: Maximum number of memes to scrape
            timeout: HTTP request timeout in seconds

        Returns:
            List of meme dictionaries with metadata
        """
        logger.info(f"Scraping Know Your Meme (max {max_memes} memes)...")

        memes = []
        base_url = "https://knowyourmeme.com"

        try:
            # Scrape confirmed memes page
            url = f"{base_url}/memes/confirmed"
            response = requests.get(url, timeout=timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, "html.parser")

            # Find all meme entries
            entries = soup.find_all("td", class_="entry_title")
            logger.info(f"Found {len(entries)} meme entries on page")

            for entry in entries[:max_memes]:
                try:
                    meme_link = entry.find("a")
                    if not meme_link:
                        continue

                    meme_name = meme_link.text.strip()
                    meme_url = base_url + meme_link.get("href", "")

                    # Extract basic info without following link (faster)
                    # Get category if available
                    category_elem = entry.find_next_sibling("td", class_="category")
                    category = category_elem.text.strip() if category_elem else "general"

                    meme_info = {
                        "id": self._slugify(meme_name),
                        "name": meme_name,
                        "url": meme_url,
                        "category": category,
                        "source": "knowyourmeme",
                        "date_scraped": datetime.now().isoformat(),
                    }

                    memes.append(meme_info)

                except Exception as e:
                    logger.warning(f"Error parsing meme entry: {e}")
                    continue

            logger.info(f"Scraped {len(memes)} memes from Know Your Meme")

        except Exception as e:
            logger.error(f"Error scraping Know Your Meme: {e}")

        return memes

    def scrape_reddit_meme_economy(
        self, limit: int = 100, timeout: int = 10
    ) -> list[dict[str, Any]]:
        """Scrape r/MemeEconomy for trending memes.

        Uses Reddit JSON API (no auth needed for public posts).

        Args:
            limit: Maximum number of posts to fetch
            timeout: HTTP request timeout

        Returns:
            List of meme dictionaries
        """
        logger.info(f"Scraping r/MemeEconomy (limit {limit})...")

        memes = []

        try:
            url = f"https://www.reddit.com/r/MemeEconomy/hot.json?limit={limit}"
            headers = {"User-Agent": "MemeVideoBot/1.0"}

            response = requests.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()

            data = response.json()

            for post in data["data"]["children"]:
                post_data = post["data"]
                title = post_data["title"]
                score = post_data["score"]
                url_post = post_data.get("url", "")

                # Only include high-upvoted posts (trending)
                if score > 500:
                    meme_info = {
                        "id": self._slugify(title),
                        "name": title,
                        "url": url_post,
                        "source": "reddit",
                        "popularity_score": score,
                        "date_scraped": datetime.now().isoformat(),
                    }
                    memes.append(meme_info)

            logger.info(f"Scraped {len(memes)} trending memes from Reddit")

        except Exception as e:
            logger.error(f"Error scraping Reddit: {e}")

        return memes

    def load_hardcoded_database(self) -> list[dict[str, Any]]:
        """Load existing hardcoded meme database.

        Returns:
            List of meme dictionaries from hardcoded database
        """
        logger.info("Loading hardcoded meme database...")

        memes = []

        try:
            from vo2viz.ai.meme_database import MEME_DATABASE

            for name, info in MEME_DATABASE.items():
                meme_info = {
                    "id": self._slugify(name),
                    "name": name,
                    "keywords": info.get("keywords", [name.lower()]),
                    "description": info.get("description", ""),
                    "typical_duration": info.get("typical_duration", (5, 15)),
                    "key_moments": info.get("key_moments", {}),
                    "source": "hardcoded",
                    "date_scraped": datetime.now().isoformat(),
                }
                memes.append(meme_info)

            logger.info(f"Loaded {len(memes)} memes from hardcoded database")

        except Exception as e:
            logger.warning(f"Could not load hardcoded database: {e}")

        return memes

    def categorize_meme(
        self, meme_name: str, meme_description: str = ""
    ) -> dict[str, Any]:
        """Deterministically categorize meme by emotion/context.

        Categories:
        - reaction_*: shocked, confused, positive, negative
        - emotion_*: defeat, hype, cringe, chaos
        - context_*: money, technology, failure, success

        Args:
            meme_name: Name of the meme
            meme_description: Optional description

        Returns:
            Dictionary with categorization:
            - primary_category: Main category
            - all_categories: All matching categories
            - emotion: Detected emotion
        """
        name_lower = meme_name.lower()
        desc_lower = meme_description.lower()
        combined = f"{name_lower} {desc_lower}"

        categories = []

        # Emotion detection (keyword-based)
        emotion_keywords = {
            "reaction_shocked": ["surprised", "shocked", "unexpected", "wtf", "what", "omg"],
            "reaction_confused": ["confused", "what", "question", "thinking", "huh", "???"],
            "reaction_positive": ["happy", "celebrating", "success", "yes", "win", "nice"],
            "reaction_negative": ["sad", "crying", "disappointed", "no", "fail", "loss"],
            "emotion_defeat": ["falling", "collapse", "giving up", "done", "dead", "rip"],
            "emotion_hype": ["excited", "hyped", "lets go", "intense", "epic", "legendary"],
            "emotion_cringe": ["awkward", "embarrassing", "cringe", "yikes", "oof"],
            "emotion_chaos": ["chaos", "panic", "disaster", "fire", "crazy", "wild"],
            "context_money": ["money", "stonks", "rich", "poor", "broke", "cash"],
            "context_technology": ["computer", "tech", "coding", "bug", "internet"],
            "context_failure": ["fail", "failed", "broken", "error", "wrong"],
            "context_success": ["success", "perfect", "win", "winning", "achieved"],
        }

        for category, keywords in emotion_keywords.items():
            if any(kw in combined for kw in keywords):
                categories.append(category)

        # Determine primary emotion
        emotion = "neutral"
        if any("shocked" in c or "confused" in c for c in categories):
            emotion = "shocked"
        elif any("positive" in c or "success" in c or "hype" in c for c in categories):
            emotion = "positive"
        elif any("negative" in c or "defeat" in c or "cringe" in c for c in categories):
            emotion = "negative"
        elif any("chaos" in c for c in categories):
            emotion = "chaotic"

        return {
            "primary_category": categories[0] if categories else "general",
            "all_categories": categories,
            "emotion": emotion,
        }

    def generate_search_templates(self, meme_name: str) -> list[str]:
        """Generate search query templates for a meme.

        Args:
            meme_name: Name of the meme

        Returns:
            List of search query variations
        """
        templates = [
            f"{meme_name} meme",
            f"{meme_name} original",
            f"{meme_name} meme compilation",
        ]

        # Add common variations
        if "meme" not in meme_name.lower():
            templates.insert(0, meme_name)

        return templates[:3]  # Limit to 3 templates

    def build_extended_database(self) -> dict[str, Any]:
        """Combine all sources into comprehensive database.

        Returns:
            Database dictionary:
            - last_updated: Timestamp
            - version: Database version
            - meme_count: Total memes
            - memes: List of meme objects
            - categories: Category index
        """
        logger.info("Building extended meme database...")

        all_memes = []

        # Source 1: Hardcoded database (highest quality)
        hardcoded = self.load_hardcoded_database()
        all_memes.extend(hardcoded)

        # Source 2: Know Your Meme (confirmed memes)
        try:
            kym_memes = self.scrape_know_your_meme(max_memes=200)
            all_memes.extend(kym_memes)
        except Exception as e:
            logger.error(f"Failed to scrape Know Your Meme: {e}")

        # Source 3: Reddit (trending memes)
        try:
            reddit_memes = self.scrape_reddit_meme_economy(limit=100)
            all_memes.extend(reddit_memes)
        except Exception as e:
            logger.error(f"Failed to scrape Reddit: {e}")

        # Deduplicate by ID
        seen_ids = set()
        unique_memes = []

        for meme in all_memes:
            meme_id = meme.get("id", self._slugify(meme.get("name", "")))
            if meme_id and meme_id not in seen_ids:
                seen_ids.add(meme_id)
                unique_memes.append(meme)

        # Enhance all memes
        for meme in unique_memes:
            # Add categorization
            categorization = self.categorize_meme(
                meme.get("name", ""), meme.get("description", "")
            )
            meme.update(categorization)

            # Add search templates if not present
            if "search_templates" not in meme:
                meme["search_templates"] = self.generate_search_templates(
                    meme.get("name", "")
                )

            # Add keywords if not present
            if "keywords" not in meme:
                meme["keywords"] = [
                    word.lower()
                    for word in re.findall(r"\b\w+\b", meme.get("name", ""))
                    if len(word) > 2
                ]

            # Add default duration range
            if "typical_duration_range" not in meme:
                meme["typical_duration_range"] = [5, 15]

        # Build category index
        categories: dict[str, list[str]] = {}
        for meme in unique_memes:
            for cat in meme.get("all_categories", []):
                if cat not in categories:
                    categories[cat] = []
                categories[cat].append(meme.get("id", ""))

        database = {
            "last_updated": datetime.now().isoformat(),
            "version": "2.0",
            "meme_count": len(unique_memes),
            "memes": unique_memes,
            "categories": categories,
        }

        # Save to cache
        self._save_database(database)

        logger.info(
            f"Extended database built: {database['meme_count']} memes, "
            f"{len(categories)} categories"
        )

        return database

    def load_database(self) -> Optional[dict[str, Any]]:
        """Load existing database from cache.

        Returns:
            Database dictionary or None if not found
        """
        if not self.database_path.exists():
            logger.warning("Database file not found")
            return None

        try:
            with open(self.database_path) as f:
                database = json.load(f)

            logger.info(
                f"Loaded database: {database.get('meme_count', 0)} memes "
                f"(version {database.get('version', 'unknown')})"
            )

            return database

        except Exception as e:
            logger.error(f"Error loading database: {e}")
            return None

    def should_refresh_database(self, max_age_days: int = 7) -> bool:
        """Check if database should be refreshed.

        Args:
            max_age_days: Maximum age in days before refresh

        Returns:
            True if database should be rebuilt
        """
        if not self.database_path.exists():
            return True

        # Check file age
        mtime = datetime.fromtimestamp(self.database_path.stat().st_mtime)
        age_days = (datetime.now() - mtime).days

        if age_days >= max_age_days:
            logger.info(f"Database is {age_days} days old, should refresh")
            return True

        return False

    def _save_database(self, database: dict[str, Any]) -> None:
        """Save database to cache file.

        Args:
            database: Database dictionary to save
        """
        try:
            with open(self.database_path, "w") as f:
                json.dump(database, f, indent=2)

            logger.info(f"Database saved to {self.database_path}")

        except Exception as e:
            logger.error(f"Error saving database: {e}")

    def _slugify(self, text: str) -> str:
        """Convert text to URL-friendly slug.

        Args:
            text: Text to slugify

        Returns:
            Slugified text
        """
        # Convert to lowercase
        slug = text.lower()

        # Replace spaces and special chars with underscores
        slug = re.sub(r"[^a-z0-9]+", "_", slug)

        # Remove leading/trailing underscores
        slug = slug.strip("_")

        return slug


def main():
    """CLI entry point for building meme database."""
    import sys
    from pathlib import Path

    # Default cache directory
    cache_dir = Path.home() / ".cache" / "vo2viz"

    # Parse args
    if len(sys.argv) > 1:
        cache_dir = Path(sys.argv[1])

    print(f"Building meme database in {cache_dir}...")

    builder = MemeDatabaseBuilder(cache_dir)
    database = builder.build_extended_database()

    print(f"\n✅ Database built successfully!")
    print(f"   Memes: {database['meme_count']}")
    print(f"   Categories: {len(database['categories'])}")
    print(f"   Location: {builder.database_path}")


if __name__ == "__main__":
    main()
