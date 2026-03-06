"""
Orchestrator - Coordinates all agents in the content generation workflow
"""
from typing import Dict, Any, List, TypedDict
from datetime import datetime
import uuid
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session

from agents.search_agent import search_agent
from agents.ranking_agent import ranking_agent
from agents.scraper_agent import scraper_agent
from agents.writer_agent import writer_agent
from agents.affiliate_agent import affiliate_agent
from agents.humanizer_agent import humanizer_agent
from agents.seo_agent import seo_agent
from agents.image_agent import image_agent
from agents.reviewer_agent import reviewer_agent
from agents.publisher_agent import publisher_agent
from models import ArticleCategory
from database import SessionLocal


def safe_article_category(category_str: str) -> ArticleCategory:
    """Safely convert string to ArticleCategory with fallback"""
    try:
        # Normalize the category string
        normalized = category_str.upper().strip()

        # Map common variations
        category_map = {
            "AI": ArticleCategory.AI,
            "ARTIFICIAL INTELLIGENCE": ArticleCategory.AI,
            "MOBILE": ArticleCategory.MOBILE,
            "SOFTWARE": ArticleCategory.SOFTWARE,
            "CLOUD": ArticleCategory.CLOUD,
            "SECURITY": ArticleCategory.SECURITY,
            "CYBERSECURITY": ArticleCategory.SECURITY,
            "HARDWARE": ArticleCategory.HARDWARE,
            "STARTUPS": ArticleCategory.STARTUPS,
        }

        # Try direct lookup
        if normalized in category_map:
            return category_map[normalized]

        # Try ArticleCategory enum
        return ArticleCategory(category_str)

    except (ValueError, KeyError) as e:
        print(f"⚠️ Unknown category '{category_str}', defaulting to AI")
        return ArticleCategory.AI


# Workflow State
class WorkflowState(TypedDict):
    """State shared across all workflow nodes"""

    job_id: str
    stage: str
    progress: int
    topics: List[Dict[str, Any]]
    ranked_topics: List[Dict[str, Any]]
    scraped_content: Dict[str, Any]
    current_topic: Dict[str, Any]
    article: Dict[str, Any]
    featured_image: Dict[str, Any]
    review_results: Dict[str, Any]
    published_article: Dict[str, Any]
    errors: List[str]
    metadata: Dict[str, Any]


class ContentOrchestrator:
    """
    Orchestrates the complete content generation workflow

    Enhanced Workflow (10 Agents):
    1. Search Agent → Find trending topics
    2. Ranking Agent → Prioritize by revenue potential
    3. Scraper Agent → Deep content aggregation
    4. Writer Agent → Create article
    5. Affiliate Agent → Add product links
    6. Humanizer Agent → Match writing style
    7. SEO Agent → Optimize for search
    8. Image Agent → Generate featured image
    9. Reviewer Agent → Quality check
    10. Publisher Agent → Publish to website
    """

    def __init__(self):
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        """
        Build the LangGraph workflow

        Returns:
            Compiled workflow graph
        """
        workflow = StateGraph(WorkflowState)

        # Add nodes (agents) - Enhanced 10-agent pipeline
        workflow.add_node("search", self.search_topics)
        workflow.add_node("rank", self.rank_topics)
        workflow.add_node("scrape", self.scrape_content)
        workflow.add_node("write", self.write_article)
        workflow.add_node("affiliate", self.add_affiliates)
        workflow.add_node("humanize", self.humanize_content)
        workflow.add_node("seo", self.optimize_seo)
        workflow.add_node("image", self.generate_image)
        workflow.add_node("review", self.review_quality)
        workflow.add_node("publish", self.publish_article)

        # Define edges (workflow order)
        workflow.set_entry_point("search")
        workflow.add_edge("search", "rank")
        workflow.add_edge("rank", "scrape")
        workflow.add_edge("scrape", "write")
        workflow.add_edge("write", "affiliate")
        workflow.add_edge("affiliate", "humanize")
        workflow.add_edge("humanize", "seo")
        workflow.add_edge("seo", "image")
        workflow.add_edge("image", "review")

        # Conditional edge from review
        workflow.add_conditional_edges(
            "review",
            self.should_publish,
            {"publish": "publish", "end": END},
        )

        workflow.add_edge("publish", END)

        return workflow.compile()

    async def search_topics(self, state: WorkflowState) -> WorkflowState:
        """Search for trending topics"""
        print(f"[{state['job_id']}] Stage: Searching for topics...")
        state["stage"] = "search"
        state["progress"] = 10

        try:
            categories = state.get("metadata", {}).get("categories")
            limit = state.get("metadata", {}).get("topic_limit", 5)

            topics = await search_agent.discover_topics(categories, limit)

            state["topics"] = topics
            state["progress"] = 20

            print(f"[{state['job_id']}] Found {len(topics)} trending topics")

        except Exception as e:
            error = f"Search error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")

        return state

    async def rank_topics(self, state: WorkflowState) -> WorkflowState:
        """Rank topics by revenue potential"""
        print(f"[{state['job_id']}] Stage: Ranking topics...")
        state["stage"] = "rank"
        state["progress"] = 25

        try:
            topics = state.get("topics", [])
            target_count = state.get("metadata", {}).get("topic_limit", 5)

            # Rank topics
            ranked_topics = await ranking_agent.rank_topics(topics, target_count)

            # Apply revenue boost
            ranked_topics = await ranking_agent.prioritize_for_revenue(ranked_topics)

            state["ranked_topics"] = ranked_topics
            state["progress"] = 30

            if ranked_topics:
                print(f"[{state['job_id']}] Ranked {len(ranked_topics)} topics")
                print(f"Top topic: {ranked_topics[0].get('title')} (score: {ranked_topics[0].get('ranking_score', 0):.1f})")

        except Exception as e:
            error = f"Ranking error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")
            # Fall back to unranked topics
            state["ranked_topics"] = state.get("topics", [])

        return state

    async def scrape_content(self, state: WorkflowState) -> WorkflowState:
        """Scrape deep content from multiple sources"""
        print(f"[{state['job_id']}] Stage: Scraping content...")
        state["stage"] = "scrape"
        state["progress"] = 35

        try:
            # Get current topic or first ranked topic
            if state.get("current_topic"):
                topic_data = state["current_topic"]
            elif state.get("ranked_topics"):
                topic_data = state["ranked_topics"][0]
                state["current_topic"] = topic_data
            elif state.get("topics"):
                topic_data = state["topics"][0]
                state["current_topic"] = topic_data
            else:
                raise ValueError("No topic available for scraping")

            # Scrape content from multiple sources
            scraped_content = await scraper_agent.scrape_topic_content(
                topic_data, source_limit=10
            )

            state["scraped_content"] = scraped_content
            state["progress"] = 40

            source_count = len(scraped_content.get("sources", []))
            word_count = scraped_content.get("total_words", 0)
            print(f"[{state['job_id']}] Scraped {source_count} sources ({word_count} words)")

        except Exception as e:
            error = f"Scraper error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")
            # Continue without scraped content
            state["scraped_content"] = {}

        return state

    async def write_article(self, state: WorkflowState) -> WorkflowState:
        """Write article from topic"""
        print(f"[{state['job_id']}] Stage: Writing article...")
        state["stage"] = "write"
        state["progress"] = 45

        try:
            # Get first topic or use provided topic
            if state.get("current_topic"):
                topic_data = state["current_topic"]
            elif state.get("topics"):
                topic_data = state["topics"][0]
                state["current_topic"] = topic_data
            else:
                raise ValueError("No topic available for writing")

            topic = topic_data.get("title", "")
            category = safe_article_category(topic_data.get("category", "AI"))

            # Get research data (combine with scraped content)
            research_data = await search_agent.get_topic_details(topic)

            # Enrich research with scraped content if available
            scraped_content = state.get("scraped_content", {})
            if scraped_content:
                research_data["scraped_sources"] = scraped_content.get("sources", [])
                research_data["key_points"] = scraped_content.get("key_points", [])
                research_data["quotes"] = scraped_content.get("quotes", [])
                research_data["statistics"] = scraped_content.get("statistics", [])

            # Write article
            article = await writer_agent.write_article(topic, category, research_data)

            state["article"] = article
            state["progress"] = 50

            print(
                f"[{state['job_id']}] Article written: {article.get('word_count', 0)} words"
            )

        except Exception as e:
            error = f"Writer error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")

        return state

    async def add_affiliates(self, state: WorkflowState) -> WorkflowState:
        """Add affiliate links"""
        print(f"[{state['job_id']}] Stage: Adding affiliate links...")
        state["stage"] = "affiliate"
        state["progress"] = 55

        try:
            article = state.get("article", {})

            # Add affiliate links
            updated_article = await affiliate_agent.add_affiliate_links(article)

            state["article"] = updated_article
            state["progress"] = 60

            product_count = len(updated_article.get("products", []))
            print(f"[{state['job_id']}] Added {product_count} product links")

        except Exception as e:
            error = f"Affiliate error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")

        return state

    async def humanize_content(self, state: WorkflowState) -> WorkflowState:
        """Humanize content to match writing style"""
        print(f"[{state['job_id']}] Stage: Humanizing content...")
        state["stage"] = "humanize"
        state["progress"] = 65

        try:
            article = state.get("article", {})

            # Humanize article
            humanized_article = await humanizer_agent.humanize(article)

            state["article"] = humanized_article
            state["progress"] = 72

            print(f"[{state['job_id']}] Content humanized successfully")

        except Exception as e:
            error = f"Humanizer error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")

        return state

    async def optimize_seo(self, state: WorkflowState) -> WorkflowState:
        """Optimize article for SEO"""
        print(f"[{state['job_id']}] Stage: Optimizing SEO...")
        state["stage"] = "seo"
        state["progress"] = 75

        try:
            article = state.get("article", {})

            # Optimize SEO
            optimized_article = await seo_agent.optimize(article)

            state["article"] = optimized_article
            state["progress"] = 80

            seo_score = optimized_article.get("seo_score", 0)
            print(f"[{state['job_id']}] SEO optimized (score: {seo_score})")

        except Exception as e:
            error = f"SEO error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")

        return state

    async def generate_image(self, state: WorkflowState) -> WorkflowState:
        """Generate featured image for article"""
        print(f"[{state['job_id']}] Stage: Generating image...")
        state["stage"] = "image"
        state["progress"] = 80

        try:
            article = state.get("article", {})

            # Generate featured image
            featured_image = await image_agent.generate_featured_image(article)

            state["featured_image"] = featured_image
            state["progress"] = 85

            # Add image to article
            if featured_image:
                article["featured_image"] = featured_image
                state["article"] = article

            is_placeholder = featured_image.get("is_placeholder", False)
            generator = featured_image.get("generator", "unknown")
            print(f"[{state['job_id']}] Image generated ({generator}, placeholder: {is_placeholder})")

        except Exception as e:
            error = f"Image error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")
            # Continue without image
            state["featured_image"] = {}

        return state

    async def review_quality(self, state: WorkflowState) -> WorkflowState:
        """Review article quality"""
        print(f"[{state['job_id']}] Stage: Reviewing quality...")
        state["stage"] = "review"
        state["progress"] = 90

        try:
            article = state.get("article", {})

            # Review article
            # TODO: Pass existing articles for duplicate check
            review_results = await reviewer_agent.review(article, existing_articles=[])

            state["review_results"] = review_results
            state["progress"] = 93

            approved = review_results.get("approved", False)
            quality_score = review_results.get("quality_score", 0)

            print(
                f"[{state['job_id']}] Review complete (approved: {approved}, quality: {quality_score})"
            )

        except Exception as e:
            error = f"Reviewer error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")

        return state

    def should_publish(self, state: WorkflowState) -> str:
        """
        Decide whether to publish based on review

        Returns:
            "publish" or "end"
        """
        review_results = state.get("review_results", {})
        approved = review_results.get("approved", False)

        if approved:
            return "publish"
        else:
            print(
                f"[{state['job_id']}] Article not approved, skipping publication"
            )
            return "end"

    async def publish_article(self, state: WorkflowState) -> WorkflowState:
        """Publish article to website"""
        print(f"[{state['job_id']}] Stage: Publishing...")
        state["stage"] = "publish"
        state["progress"] = 95

        try:
            article = state.get("article", {})

            # Add agent metadata
            article["agent_metadata"] = {
                "job_id": state["job_id"],
                "topic": state.get("current_topic", {}),
                "review_score": state.get("review_results", {}).get("quality_score"),
                "generated_at": datetime.now().isoformat(),
            }

            # Publish
            published = await publisher_agent.publish(article)

            state["published_article"] = published
            state["progress"] = 100

            print(
                f"[{state['job_id']}] Published successfully: {published.get('url')}"
            )

        except Exception as e:
            error = f"Publisher error: {str(e)}"
            state["errors"].append(error)
            print(f"[{state['job_id']}] {error}")

        return state

    async def run_daily_workflow(
        self, categories: List[ArticleCategory] = None, article_count: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Run the complete daily workflow

        Args:
            categories: Categories to generate content for
            article_count: Number of articles to generate

        Returns:
            List of published articles
        """
        job_id = str(uuid.uuid4())
        print(f"\n{'='*60}")
        print(f"Starting Daily Workflow: {job_id}")
        print(f"Target: {article_count} articles")
        print(f"{'='*60}\n")

        # First, get all topics
        search_state: WorkflowState = {
            "job_id": job_id,
            "stage": "search",
            "progress": 0,
            "topics": [],
            "ranked_topics": [],
            "scraped_content": {},
            "current_topic": {},
            "article": {},
            "featured_image": {},
            "review_results": {},
            "published_article": {},
            "errors": [],
            "metadata": {
                "categories": categories,
                "topic_limit": article_count,
            },
        }

        # Search for topics
        search_result = await self.search_topics(search_state)
        all_topics = search_result.get("topics", [])

        if not all_topics:
            print("⚠️ No topics found, aborting workflow")
            return []

        # Rank topics
        print(f"Found {len(all_topics)} topics, ranking...\n")
        rank_result = await self.rank_topics(search_result)
        ranked_topics = rank_result.get("ranked_topics", all_topics)

        if not ranked_topics:
            print("⚠️ No ranked topics available, using original topics")
            ranked_topics = all_topics

        print(f"Processing top {min(article_count, len(ranked_topics))} ranked topics...\n")

        published_articles = []

        # Process each topic up to article_count
        for i, topic in enumerate(ranked_topics[:article_count]):
            print(f"\n--- Processing Article {i+1}/{min(article_count, len(all_topics))} ---")

            article_state: WorkflowState = {
                "job_id": f"{job_id}-{i+1}",
                "stage": "scrape",
                "progress": 30,
                "topics": [topic],  # Only current topic
                "ranked_topics": [topic],  # Already ranked
                "scraped_content": {},
                "current_topic": topic,
                "article": {},
                "featured_image": {},
                "review_results": {},
                "published_article": {},
                "errors": [],
                "metadata": {
                    "categories": categories,
                    "topic_limit": article_count,
                    "article_number": i + 1,
                },
            }

            try:
                # Run workflow for this article (skip search and rank, start from scrape)
                # Since we can't change entry point dynamically, manually run the pipeline
                state = await self.scrape_content(article_state)
                state = await self.write_article(state)
                state = await self.add_affiliates(state)
                state = await self.humanize_content(state)
                state = await self.optimize_seo(state)
                state = await self.generate_image(state)
                state = await self.review_quality(state)

                # Check if approved for publication
                if self.should_publish(state) == "publish":
                    final_state = await self.publish_article(state)
                else:
                    final_state = state

                # Check results
                if final_state.get("published_article"):
                    print(f"✅ Article {i+1} published: {final_state['published_article'].get('url')}")
                    published_articles.append(final_state["published_article"])
                else:
                    print(f"⚠️ Article {i+1} not published")
                    if final_state.get("errors"):
                        print(f"Errors: {final_state['errors']}")

            except Exception as e:
                print(f"❌ Article {i+1} failed: {str(e)}")
                continue

        print(f"\n{'='*60}")
        print(f"Daily Workflow Complete: {len(published_articles)}/{article_count} articles published")
        print(f"{'='*60}\n")

        return published_articles

    async def run_single_article(
        self, topic: str, category: ArticleCategory
    ) -> Dict[str, Any]:
        """
        Generate and publish a single article

        Args:
            topic: Topic to write about
            category: Article category

        Returns:
            Published article data
        """
        job_id = str(uuid.uuid4())
        print(f"\n{'='*60}")
        print(f"Generating Article: {topic}")
        print(f"Job ID: {job_id}")
        print(f"{'='*60}\n")

        initial_state: WorkflowState = {
            "job_id": job_id,
            "stage": "init",
            "progress": 0,
            "topics": [],
            "ranked_topics": [],
            "scraped_content": {},
            "current_topic": {"title": topic, "category": category.value},
            "article": {},
            "featured_image": {},
            "review_results": {},
            "published_article": {},
            "errors": [],
            "metadata": {},
        }

        try:
            # Skip search and rank, go directly to write (no scraping for single articles)
            state = await self.write_article(initial_state)
            state = await self.add_affiliates(state)
            state = await self.humanize_content(state)
            state = await self.optimize_seo(state)
            state = await self.generate_image(state)
            state = await self.review_quality(state)

            # Publish if approved
            if state.get("review_results", {}).get("approved"):
                state = await self.publish_article(state)
                print(f"\n✅ Article published successfully")
                return state.get("published_article", {})
            else:
                print(f"\n⚠️ Article not approved for publication")
                return {}

        except Exception as e:
            print(f"\n❌ Failed to generate article: {str(e)}")
            return {}


# Singleton instance
orchestrator = ContentOrchestrator()
