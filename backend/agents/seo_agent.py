"""
SEO Optimizer Agent - Optimizes articles for search engines
"""
from typing import Dict, Any, List
import re
import textstat

from config.prompts import SEO_OPTIMIZER_PROMPT
from config.settings import settings
from services.llm_service import llm_service


class SEOAgent:
    """
    Agent responsible for SEO optimization

    Process:
    1. Generate optimized meta tags
    2. Improve heading structure
    3. Calculate readability and keyword density
    4. Suggest internal links
    5. Ensure SEO best practices
    """

    async def optimize(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """
        Optimize article for SEO

        Args:
            article: Article dictionary with content

        Returns:
            Updated article with SEO optimizations
        """
        content = article.get("content", "")
        title = article.get("title", "")
        keywords = article.get("keywords", [])

        # Extract primary keyword
        primary_keyword = keywords[0] if keywords else self._extract_primary_keyword(title)

        # Use LLM for optimization
        optimized_data = await self._optimize_with_llm(content, title, primary_keyword)

        # Calculate scores
        readability_score = self._calculate_readability(optimized_data.get("optimized_content", content))
        keyword_density = self._calculate_keyword_density(optimized_data.get("optimized_content", content), primary_keyword)
        seo_score = self._calculate_seo_score(
            readability_score, keyword_density, optimized_data
        )

        # Update article
        article.update({
            "content": optimized_data.get("optimized_content", content),
            "meta_title": optimized_data.get("meta_title", title[:60]),
            "meta_description": optimized_data.get("meta_description", article.get("excerpt", "")[:160]),
            "readability_score": readability_score,
            "seo_score": seo_score,
            "keywords": keywords + [primary_keyword] if primary_keyword not in keywords else keywords,
        })

        return article

    async def _optimize_with_llm(
        self, content: str, title: str, primary_keyword: str
    ) -> Dict[str, Any]:
        """
        Use LLM to optimize content for SEO

        Args:
            content: Article content
            title: Article title
            primary_keyword: Primary keyword

        Returns:
            Dictionary with optimized elements
        """
        prompt = SEO_OPTIMIZER_PROMPT.format(
            article_content=content, primary_keyword=primary_keyword
        )

        try:
            result = await llm_service.generate_json(
                system_prompt="You are an SEO optimization expert with deep knowledge of Google's ranking factors.",
                user_prompt=prompt,
                temperature=0.5,
            )

            return result

        except Exception as e:
            print(f"Error optimizing with LLM: {e}")
            # Return fallback optimization
            return {
                "meta_title": title[:60],
                "meta_description": content[:160],
                "optimized_content": content,
                "internal_link_suggestions": [],
                "readability_score": 60,
                "keyword_density": 1.5,
                "seo_score": 60,
            }

    def _calculate_readability(self, content: str) -> float:
        """
        Calculate Flesch Reading Ease score

        Args:
            content: Article content

        Returns:
            Readability score (0-100, higher is better)
        """
        # Remove markdown syntax for accurate calculation
        clean_text = self._clean_markdown(content)

        if not clean_text or len(clean_text.split()) < 10:
            return 0.0

        try:
            # Flesch Reading Ease score
            score = textstat.flesch_reading_ease(clean_text)
            # Ensure score is between 0 and 100
            return max(0, min(100, score))

        except Exception as e:
            print(f"Error calculating readability: {e}")
            return 60.0  # Default acceptable score

    def _calculate_keyword_density(self, content: str, keyword: str) -> float:
        """
        Calculate keyword density percentage

        Args:
            content: Article content
            keyword: Primary keyword

        Returns:
            Keyword density (0-100)
        """
        if not keyword:
            return 0.0

        clean_text = self._clean_markdown(content).lower()
        keyword_lower = keyword.lower()

        # Count keyword occurrences
        keyword_count = clean_text.count(keyword_lower)

        # Total words
        total_words = len(clean_text.split())

        if total_words == 0:
            return 0.0

        # Calculate density percentage
        density = (keyword_count / total_words) * 100

        return round(density, 2)

    def _calculate_seo_score(
        self,
        readability_score: float,
        keyword_density: float,
        optimization_data: Dict[str, Any],
    ) -> float:
        """
        Calculate overall SEO score (0-100)

        Args:
            readability_score: Readability score
            keyword_density: Keyword density percentage
            optimization_data: Other optimization data

        Returns:
            Overall SEO score
        """
        score = 0

        # Readability (40% weight)
        if readability_score >= 60:
            score += 40
        elif readability_score >= 50:
            score += 30
        elif readability_score >= 40:
            score += 20
        else:
            score += 10

        # Keyword density (30% weight) - ideal is 1-3%
        if 1.0 <= keyword_density <= 3.0:
            score += 30
        elif 0.5 <= keyword_density < 1.0 or 3.0 < keyword_density <= 4.0:
            score += 20
        else:
            score += 10

        # Meta tags (30% weight)
        has_meta_title = bool(optimization_data.get("meta_title"))
        has_meta_desc = bool(optimization_data.get("meta_description"))

        if has_meta_title and has_meta_desc:
            score += 30
        elif has_meta_title or has_meta_desc:
            score += 15

        return round(score, 1)

    def _clean_markdown(self, text: str) -> str:
        """
        Remove markdown syntax from text

        Args:
            text: Markdown text

        Returns:
            Clean text
        """
        # Remove headers
        text = re.sub(r"#{1,6}\s", "", text)

        # Remove bold/italic
        text = re.sub(r"\*\*|\*|__|_", "", text)

        # Remove links
        text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)

        # Remove code blocks
        text = re.sub(r"`{1,3}[^`]*`{1,3}", "", text)

        # Remove lists
        text = re.sub(r"^\s*[-*+]\s", "", text, flags=re.MULTILINE)
        text = re.sub(r"^\s*\d+\.\s", "", text, flags=re.MULTILINE)

        return text.strip()

    def _extract_primary_keyword(self, title: str) -> str:
        """
        Extract primary keyword from title

        Args:
            title: Article title

        Returns:
            Primary keyword
        """
        # Remove common words
        stop_words = {
            "the", "a", "an", "in", "on", "at", "to", "for", "of", "with",
            "by", "from", "is", "are", "was", "were", "be", "been", "being",
            "have", "has", "had", "do", "does", "did", "will", "would", "should",
            "could", "may", "might", "can", "how", "what", "why", "when", "where"
        }

        words = title.lower().split()
        keywords = [w for w in words if w not in stop_words and len(w) > 3]

        return keywords[0] if keywords else title.split()[0]

    async def generate_schema_markup(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate JSON-LD schema markup for article

        Args:
            article: Article dictionary

        Returns:
            Schema.org Article markup
        """
        from datetime import datetime

        schema = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": article.get("title", ""),
            "description": article.get("meta_description", ""),
            "author": {
                "@type": "Organization",
                "name": "AI Tech Newsroom"
            },
            "publisher": {
                "@type": "Organization",
                "name": "AI Tech Newsroom",
                "logo": {
                    "@type": "ImageObject",
                    "url": "https://yoursite.com/logo.png"
                }
            },
            "datePublished": article.get("created_at", datetime.now()).isoformat() if article.get("created_at") else datetime.now().isoformat(),
            "dateModified": article.get("updated_at", datetime.now()).isoformat() if article.get("updated_at") else datetime.now().isoformat(),
        }

        if article.get("featured_image"):
            schema["image"] = article["featured_image"]

        if article.get("keywords"):
            schema["keywords"] = ", ".join(article["keywords"])

        return schema

    def suggest_internal_links(self, content: str, existing_articles: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """
        Suggest internal links based on content

        Args:
            content: Article content
            existing_articles: List of existing articles

        Returns:
            List of suggested internal links
        """
        suggestions = []

        for article in existing_articles:
            # Check if article title or keywords appear in content
            title = article.get("title", "").lower()
            keywords = article.get("keywords", [])

            content_lower = content.lower()

            # Check for exact title match
            if title in content_lower:
                suggestions.append({
                    "anchor_text": article.get("title"),
                    "url": f"/articles/{article.get('slug')}"
                })

            # Check for keyword matches
            for keyword in keywords:
                if keyword.lower() in content_lower and len(suggestions) < 5:
                    suggestions.append({
                        "anchor_text": keyword,
                        "url": f"/articles/{article.get('slug')}"
                    })

        return suggestions[:5]  # Limit to 5 suggestions

    def validate_seo(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate article SEO and return issues

        Args:
            article: Article dictionary

        Returns:
            Dictionary with validation results
        """
        issues = []
        warnings = []

        # Check meta title
        meta_title = article.get("meta_title", "")
        if not meta_title:
            issues.append("Missing meta title")
        elif len(meta_title) > 60:
            warnings.append(f"Meta title too long ({len(meta_title)} chars, max 60)")
        elif len(meta_title) < 30:
            warnings.append(f"Meta title too short ({len(meta_title)} chars, min 30)")

        # Check meta description
        meta_desc = article.get("meta_description", "")
        if not meta_desc:
            issues.append("Missing meta description")
        elif len(meta_desc) > 160:
            warnings.append(f"Meta description too long ({len(meta_desc)} chars, max 160)")
        elif len(meta_desc) < 120:
            warnings.append(f"Meta description too short ({len(meta_desc)} chars, min 120)")

        # Check readability
        readability = article.get("readability_score", 0)
        if readability < settings.MIN_READABILITY_SCORE:
            issues.append(f"Readability too low ({readability}, min {settings.MIN_READABILITY_SCORE})")

        # Check keywords
        if not article.get("keywords"):
            warnings.append("No keywords defined")

        # Check content length
        word_count = article.get("word_count", 0)
        if word_count < settings.MIN_ARTICLE_WORDS:
            issues.append(f"Article too short ({word_count} words, min {settings.MIN_ARTICLE_WORDS})")

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "seo_score": article.get("seo_score", 0),
        }


# Singleton instance
seo_agent = SEOAgent()
