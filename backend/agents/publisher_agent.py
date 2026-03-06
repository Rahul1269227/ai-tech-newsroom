"""
Publisher Agent - Publishes approved articles to the website
"""
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
import uuid
import json

from database import SessionLocal
from models import Article, ArticleStatus, ArticleCategory, AffiliateLink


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


class PublisherAgent:
    """
    Agent responsible for publishing articles

    Process:
    1. Save article to database
    2. Generate unique slug
    3. Schedule or publish immediately
    4. Update status
    5. Save affiliate links
    """

    async def publish(
        self,
        article: Dict[str, Any],
        schedule_time: Optional[datetime] = None,
        db: Session = None,
    ) -> Dict[str, Any]:
        """
        Publish article to the website

        Args:
            article: Article dictionary
            schedule_time: Optional future publish time
            db: Database session (optional)

        Returns:
            Published article data with ID and URL
        """
        # Use provided session or create new one
        if db is None:
            db = SessionLocal()
            close_db = True
        else:
            close_db = False

        try:
            # Save article
            article_record = await self._save_article(article, schedule_time, db)

            # Save affiliate links if any
            if article.get("products"):
                await self._save_affiliate_links(
                    article_record.id, article["products"], db
                )

            # Commit transaction
            db.commit()

            # Prepare response
            result = {
                "id": str(article_record.id),
                "title": article_record.title,
                "slug": article_record.slug,
                "status": article_record.status.value,
                "url": f"/articles/{article_record.slug}",
                "published_at": (
                    article_record.published_at.isoformat()
                    if article_record.published_at
                    else None
                ),
                "scheduled_for": (
                    article_record.scheduled_for.isoformat()
                    if article_record.scheduled_for
                    else None
                ),
            }

            return result

        except Exception as e:
            db.rollback()
            print(f"Error publishing article: {e}")
            raise

        finally:
            if close_db:
                db.close()

    async def _save_article(
        self, article: Dict[str, Any], schedule_time: Optional[datetime], db: Session
    ) -> Article:
        """
        Save article to database

        Args:
            article: Article data
            schedule_time: Schedule time if any
            db: Database session

        Returns:
            Article record
        """
        # Ensure unique slug
        slug = article.get("slug", "")
        unique_slug = await self._ensure_unique_slug(slug, db)

        # Determine status
        if schedule_time and schedule_time > datetime.now():
            status = ArticleStatus.APPROVED
            published_at = None
            scheduled_for = schedule_time
        else:
            status = ArticleStatus.PUBLISHED
            published_at = datetime.now()
            scheduled_for = None

        # Handle JSONB fields - SQLAlchemy will handle the JSON conversion
        # Just pass Python objects (lists/dicts) directly
        def prepare_jsonb(value):
            """Helper to prepare JSONB fields"""
            if value is None:
                return None
            if isinstance(value, (dict, list)):
                # SQLAlchemy will handle serialization
                return value
            if isinstance(value, str):
                # If it's already a JSON string, parse it back to Python object
                try:
                    return json.loads(value)
                except:
                    return value
            return value

        # Handle featured_image - can be string URL or dict
        featured_image_value = article.get("featured_image")
        if isinstance(featured_image_value, dict):
            # If it's a dict, store just the URL
            featured_image_value = featured_image_value.get("url", "")

        # Create article record
        article_record = Article(
            title=article.get("title", ""),
            slug=unique_slug,
            content=article.get("content", ""),
            excerpt=article.get("excerpt", ""),
            category=safe_article_category(article.get("category", "AI")),
            status=status,
            featured_image=featured_image_value,
            images=prepare_jsonb(article.get("images")),
            meta_title=article.get("meta_title"),
            meta_description=article.get("meta_description"),
            keywords=prepare_jsonb(article.get("keywords", [])),
            readability_score=article.get("readability_score"),
            seo_score=article.get("seo_score"),
            word_count=article.get("word_count"),
            products=prepare_jsonb(article.get("products")),
            agent_metadata=prepare_jsonb(article.get("agent_metadata", {})),
            published_at=published_at,
            scheduled_for=scheduled_for,
        )

        db.add(article_record)
        db.flush()  # Get the ID

        return article_record

    async def _ensure_unique_slug(self, slug: str, db: Session) -> str:
        """
        Ensure slug is unique by appending number if needed

        Args:
            slug: Proposed slug
            db: Database session

        Returns:
            Unique slug
        """
        original_slug = slug
        counter = 1

        while True:
            # Check if slug exists
            existing = db.query(Article).filter(Article.slug == slug).first()

            if not existing:
                return slug

            # Append counter and try again
            slug = f"{original_slug}-{counter}"
            counter += 1

            # Safety: max 100 attempts
            if counter > 100:
                slug = f"{original_slug}-{uuid.uuid4().hex[:8]}"
                return slug

    async def _save_affiliate_links(
        self, article_id: uuid.UUID, products: list, db: Session
    ) -> None:
        """
        Save affiliate links to database

        Args:
            article_id: Article ID
            products: List of product dictionaries
            db: Database session
        """
        for product in products:
            if not isinstance(product, dict):
                continue

            affiliate_link = AffiliateLink(
                article_id=article_id,
                product_name=product.get("name", ""),
                product_url=product.get("product_url"),
                amazon_link=product.get("amazon_link"),
                flipkart_link=product.get("flipkart_link"),
                affiliate_link=product.get("affiliate_link"),
                platform=self._detect_platform(product),
                price_range=product.get("price_range"),
            )

            db.add(affiliate_link)

    def _detect_platform(self, product: dict) -> str:
        """Detect primary platform from product links"""
        if product.get("amazon_link"):
            return "amazon"
        elif product.get("flipkart_link"):
            return "flipkart"
        else:
            return "custom"

    async def schedule_publish(
        self, article_id: uuid.UUID, publish_time: datetime, db: Session = None
    ) -> bool:
        """
        Schedule article for future publishing

        Args:
            article_id: Article ID
            publish_time: When to publish
            db: Database session

        Returns:
            Success status
        """
        if db is None:
            db = SessionLocal()
            close_db = True
        else:
            close_db = False

        try:
            article = db.query(Article).filter(Article.id == article_id).first()

            if not article:
                return False

            article.scheduled_for = publish_time
            article.status = ArticleStatus.APPROVED

            db.commit()
            return True

        except Exception as e:
            db.rollback()
            print(f"Error scheduling article: {e}")
            return False

        finally:
            if close_db:
                db.close()

    async def publish_scheduled_articles(self, db: Session = None) -> List[str]:
        """
        Publish all articles scheduled for now or earlier

        Args:
            db: Database session

        Returns:
            List of published article IDs
        """
        if db is None:
            db = SessionLocal()
            close_db = True
        else:
            close_db = False

        published_ids = []

        try:
            # Find articles scheduled for publication
            now = datetime.now()

            scheduled_articles = (
                db.query(Article)
                .filter(
                    Article.status == ArticleStatus.APPROVED,
                    Article.scheduled_for <= now,
                )
                .all()
            )

            for article in scheduled_articles:
                article.status = ArticleStatus.PUBLISHED
                article.published_at = now
                article.scheduled_for = None
                published_ids.append(str(article.id))

            db.commit()

            print(f"Published {len(published_ids)} scheduled articles")
            return published_ids

        except Exception as e:
            db.rollback()
            print(f"Error publishing scheduled articles: {e}")
            return []

        finally:
            if close_db:
                db.close()

    async def unpublish(self, article_id: uuid.UUID, db: Session = None) -> bool:
        """
        Unpublish an article (archive it)

        Args:
            article_id: Article ID
            db: Database session

        Returns:
            Success status
        """
        if db is None:
            db = SessionLocal()
            close_db = True
        else:
            close_db = False

        try:
            article = db.query(Article).filter(Article.id == article_id).first()

            if not article:
                return False

            article.status = ArticleStatus.ARCHIVED
            db.commit()
            return True

        except Exception as e:
            db.rollback()
            print(f"Error unpublishing article: {e}")
            return False

        finally:
            if close_db:
                db.close()

    async def update_article(
        self, article_id: uuid.UUID, updates: Dict[str, Any], db: Session = None
    ) -> bool:
        """
        Update an existing article

        Args:
            article_id: Article ID
            updates: Dictionary of fields to update
            db: Database session

        Returns:
            Success status
        """
        if db is None:
            db = SessionLocal()
            close_db = True
        else:
            close_db = False

        try:
            article = db.query(Article).filter(Article.id == article_id).first()

            if not article:
                return False

            # Update allowed fields
            allowed_fields = [
                "title",
                "content",
                "excerpt",
                "category",
                "featured_image",
                "meta_title",
                "meta_description",
                "keywords",
            ]

            for field in allowed_fields:
                if field in updates:
                    setattr(article, field, updates[field])

            db.commit()
            return True

        except Exception as e:
            db.rollback()
            print(f"Error updating article: {e}")
            return False

        finally:
            if close_db:
                db.close()

    async def get_publishing_stats(self, db: Session = None) -> Dict[str, Any]:
        """
        Get publishing statistics

        Args:
            db: Database session

        Returns:
            Dictionary with stats
        """
        if db is None:
            db = SessionLocal()
            close_db = True
        else:
            close_db = False

        try:
            total_articles = db.query(Article).count()
            published_articles = (
                db.query(Article)
                .filter(Article.status == ArticleStatus.PUBLISHED)
                .count()
            )
            draft_articles = (
                db.query(Article).filter(Article.status == ArticleStatus.DRAFT).count()
            )
            scheduled_articles = (
                db.query(Article)
                .filter(Article.status == ArticleStatus.APPROVED)
                .count()
            )

            # Articles published today
            today = datetime.now().date()
            published_today = (
                db.query(Article)
                .filter(
                    Article.status == ArticleStatus.PUBLISHED,
                    text("DATE(published_at) = :today"),
                )
                .params(today=today)
                .count()
            )

            return {
                "total_articles": total_articles,
                "published": published_articles,
                "drafts": draft_articles,
                "scheduled": scheduled_articles,
                "published_today": published_today,
            }

        finally:
            if close_db:
                db.close()


# Singleton instance
publisher_agent = PublisherAgent()
