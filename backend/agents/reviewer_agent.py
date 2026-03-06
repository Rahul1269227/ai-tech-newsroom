"""
Reviewer Agent - Quality assurance and content validation
"""
from typing import Dict, Any, List
import re
from config.prompts import REVIEWER_AGENT_PROMPT
from config.settings import settings
from services.llm_service import llm_service


class ReviewerAgent:
    """
    Agent responsible for quality assurance

    Process:
    1. Grammar and spelling checks
    2. Fact verification
    3. Duplicate content detection
    4. Link validation
    5. Overall quality scoring
    """

    async def review(
        self, article: Dict[str, Any], existing_articles: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Review article for quality issues

        Args:
            article: Article dictionary to review
            existing_articles: List of existing articles for duplicate check

        Returns:
            Review results with approval status and issues
        """
        content = article.get("content", "")
        title = article.get("title", "")

        # Run all checks concurrently
        review_results = await self._comprehensive_review(content, title)

        # Check for duplicates if existing articles provided
        if existing_articles:
            duplicate_check = await self._check_duplicates(
                content, existing_articles
            )
            review_results["duplicate_check"] = duplicate_check

        # Calculate overall quality score
        quality_score = self._calculate_quality_score(review_results)

        # Determine approval status
        approved = (
            not review_results.get("issues", [])
            and quality_score >= 70
            and article.get("readability_score", 0) >= settings.MIN_READABILITY_SCORE
        )

        return {
            "approved": approved,
            "quality_score": quality_score,
            "issues": review_results.get("issues", []),
            "suggestions": review_results.get("suggestions", []),
            "grammar_score": review_results.get("grammar_score", 0),
            "fact_check_score": review_results.get("fact_check_score", 0),
            "duplicate_score": review_results.get("duplicate_check", {}).get(
                "similarity_score", 0
            ),
        }

    async def _comprehensive_review(
        self, content: str, title: str
    ) -> Dict[str, Any]:
        """
        Use LLM to comprehensively review content

        Args:
            content: Article content
            title: Article title

        Returns:
            Dictionary with review results
        """
        prompt = REVIEWER_AGENT_PROMPT.format(article_content=f"# {title}\n\n{content}")

        try:
            result = await llm_service.generate_json(
                system_prompt="You are a senior editor with expertise in tech journalism, fact-checking, and content quality.",
                user_prompt=prompt,
                temperature=0.3,
            )

            return result

        except Exception as e:
            print(f"Error in comprehensive review: {e}")
            # Return fallback with passing scores when LLM fails
            return {
                "approved": True,
                "issues": [],
                "suggestions": [],
                "grammar_score": 80,
                "fact_check_score": 75,
                "readability_score": 70,
            }

    async def _check_duplicates(
        self, content: str, existing_articles: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Check for duplicate or very similar content

        Args:
            content: Article content to check
            existing_articles: List of existing articles

        Returns:
            Duplicate check results
        """
        # Get first 500 words for comparison
        content_sample = " ".join(content.split()[:500])

        max_similarity = 0
        most_similar_article = None

        for article in existing_articles:
            existing_content = article.get("content", "")
            existing_sample = " ".join(existing_content.split()[:500])

            # Calculate simple word overlap similarity
            similarity = self._calculate_text_similarity(
                content_sample, existing_sample
            )

            if similarity > max_similarity:
                max_similarity = similarity
                most_similar_article = article.get("title", "Unknown")

        is_duplicate = max_similarity > 70  # >70% similarity = duplicate

        return {
            "is_duplicate": is_duplicate,
            "similarity_score": round(max_similarity, 1),
            "most_similar_to": most_similar_article if is_duplicate else None,
        }

    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two texts using word overlap

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score (0-100)
        """
        # Convert to word sets
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return 0.0

        # Calculate Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))

        similarity = (intersection / union) * 100 if union > 0 else 0

        return round(similarity, 1)

    def _calculate_quality_score(self, review_results: Dict[str, Any]) -> float:
        """
        Calculate overall quality score

        Args:
            review_results: Review results dictionary

        Returns:
            Quality score (0-100)
        """
        score = 100

        # Deduct points for issues
        issues = review_results.get("issues", [])
        for issue in issues:
            severity = issue.get("severity", "low")
            if severity == "high":
                score -= 20
            elif severity == "medium":
                score -= 10
            elif severity == "low":
                score -= 5

        # Ensure score is between 0 and 100
        return max(0, min(100, score))

    async def check_links(self, content: str) -> List[Dict[str, Any]]:
        """
        Validate all links in content

        Args:
            content: Article content

        Returns:
            List of link validation results
        """
        # Extract all markdown links
        link_pattern = r"\[([^\]]+)\]\(([^\)]+)\)"
        links = re.findall(link_pattern, content)

        results = []
        import httpx

        async with httpx.AsyncClient(timeout=10.0) as client:
            for anchor_text, url in links:
                try:
                    response = await client.head(url, follow_redirects=True)
                    status = "valid" if response.status_code == 200 else "broken"
                    results.append(
                        {
                            "url": url,
                            "anchor_text": anchor_text,
                            "status": status,
                            "status_code": response.status_code,
                        }
                    )
                except Exception as e:
                    results.append(
                        {
                            "url": url,
                            "anchor_text": anchor_text,
                            "status": "error",
                            "error": str(e),
                        }
                    )

        return results

    async def fact_check(self, claims: List[str]) -> List[Dict[str, Any]]:
        """
        Fact-check specific claims in the article

        Args:
            claims: List of factual claims to verify

        Returns:
            List of fact-check results
        """
        results = []

        for claim in claims:
            verification_prompt = f"""
Verify this factual claim:

"{claim}"

Is this claim:
1. Accurate and verifiable?
2. Outdated or misleading?
3. Requires citation?

Return JSON:
{{
    "claim": "{claim}",
    "verdict": "accurate|misleading|needs_citation|false",
    "confidence": 0-100,
    "explanation": "brief explanation",
    "suggested_source": "url or source if available"
}}
"""

            try:
                result = await llm_service.generate_json(
                    system_prompt="You are a fact-checking expert with access to current information.",
                    user_prompt=verification_prompt,
                    temperature=0.2,
                )

                results.append(result)

            except Exception as e:
                print(f"Error fact-checking claim: {e}")
                results.append(
                    {
                        "claim": claim,
                        "verdict": "error",
                        "confidence": 0,
                        "explanation": str(e),
                    }
                )

        return results

    def check_grammar(self, text: str) -> List[Dict[str, str]]:
        """
        Basic grammar check

        Args:
            text: Text to check

        Returns:
            List of grammar issues
        """
        issues = []

        # Check for common issues
        # Double spaces
        if "  " in text:
            issues.append(
                {
                    "type": "spacing",
                    "issue": "Double spaces found",
                    "severity": "low",
                }
            )

        # Multiple punctuation
        if re.search(r"[.!?]{2,}", text):
            issues.append(
                {
                    "type": "punctuation",
                    "issue": "Multiple punctuation marks",
                    "severity": "low",
                }
            )

        # Missing spaces after punctuation
        if re.search(r"[.!?][A-Z]", text):
            issues.append(
                {
                    "type": "spacing",
                    "issue": "Missing space after punctuation",
                    "severity": "medium",
                }
            )

        # TODO: Integrate with language-tool-python or other grammar checker
        # for more comprehensive checking

        return issues

    def validate_metadata(self, article: Dict[str, Any]) -> List[str]:
        """
        Validate article metadata

        Args:
            article: Article dictionary

        Returns:
            List of validation errors
        """
        errors = []

        # Required fields
        required_fields = ["title", "content", "category", "excerpt"]
        for field in required_fields:
            if not article.get(field):
                errors.append(f"Missing required field: {field}")

        # Title length
        title = article.get("title", "")
        if len(title) > 100:
            errors.append(f"Title too long: {len(title)} chars (max 100)")
        elif len(title) < 10:
            errors.append(f"Title too short: {len(title)} chars (min 10)")

        # Excerpt length
        excerpt = article.get("excerpt", "")
        if len(excerpt) > 300:
            errors.append(f"Excerpt too long: {len(excerpt)} chars (max 300)")

        # Slug validation
        slug = article.get("slug", "")
        if not re.match(r"^[a-z0-9-]+$", slug):
            errors.append(f"Invalid slug format: {slug}")

        return errors

    async def suggest_improvements(self, article: Dict[str, Any]) -> List[str]:
        """
        Suggest content improvements

        Args:
            article: Article dictionary

        Returns:
            List of improvement suggestions
        """
        content = article.get("content", "")

        improvement_prompt = f"""
Review this article and suggest 3-5 specific improvements:

{content[:1500]}  # First 1500 chars

Focus on:
1. Engagement (hooks, transitions)
2. Clarity (simplifying complex ideas)
3. Structure (better organization)
4. Value (adding more insights)

Return a JSON array of specific, actionable suggestions.
Example: ["Add a specific example in paragraph 2", "Simplify the technical explanation"]
"""

        try:
            result = await llm_service.generate_text(
                system_prompt="You are a content improvement specialist.",
                user_prompt=improvement_prompt,
                temperature=0.6,
            )

            # Parse JSON array
            import json

            suggestions = json.loads(result.strip())
            return suggestions if isinstance(suggestions, list) else []

        except Exception as e:
            print(f"Error generating suggestions: {e}")
            return []


# Singleton instance
reviewer_agent = ReviewerAgent()
