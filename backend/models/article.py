"""
Article database models
"""
from sqlalchemy import Column, String, Text, Float, Boolean, DateTime, Enum, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
import uuid
import enum
from database.connection import Base


class ArticleStatus(str, enum.Enum):
    """Article status enum"""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class ArticleCategory(str, enum.Enum):
    """Article category enum"""

    AI = "AI"
    MOBILE = "Mobile"
    SOFTWARE = "Software"
    CLOUD = "Cloud"
    SECURITY = "Security"
    HARDWARE = "Hardware"
    STARTUPS = "Startups"


class Article(Base):
    """Article model"""

    __tablename__ = "articles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    content = Column(Text, nullable=False)
    excerpt = Column(Text)

    category = Column(Enum(ArticleCategory), nullable=False, index=True)
    status = Column(
        Enum(ArticleStatus), default=ArticleStatus.DRAFT, nullable=False, index=True
    )

    # Media
    featured_image = Column(String(500))
    images = Column(JSONB)  # List of image URLs

    # SEO
    meta_title = Column(String(60))
    meta_description = Column(String(160))
    keywords = Column(JSONB)  # List of keywords

    # Metrics
    readability_score = Column(Float)
    seo_score = Column(Float)
    word_count = Column(Integer)

    # Products & Affiliates (stored as JSON for flexibility)
    products = Column(JSONB)  # List of product objects

    # Agent metadata
    agent_metadata = Column(JSONB)  # Track which agents processed this

    # Publishing
    published_at = Column(DateTime(timezone=True))
    scheduled_for = Column(DateTime(timezone=True))

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self):
        return f"<Article {self.title}>"


class Topic(Base):
    """Trending topic model"""

    __tablename__ = "topics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    keyword = Column(String(255), nullable=False)
    category = Column(Enum(ArticleCategory), nullable=False)

    # Trending data
    trend_score = Column(Float, nullable=False)
    source = Column(
        String(50), nullable=False
    )  # google_trends, reddit, twitter, techcrunch
    source_data = Column(JSONB)  # Raw data from source

    # Status
    used_in_article = Column(Boolean, default=False)
    article_id = Column(UUID(as_uuid=True))  # Link to article if created

    # Timestamps
    discovered_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<Topic {self.keyword} ({self.trend_score})>"


class AffiliateLink(Base):
    """Affiliate link tracking"""

    __tablename__ = "affiliate_links"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    article_id = Column(UUID(as_uuid=True), nullable=False, index=True)

    # Product info
    product_name = Column(String(255), nullable=False)
    product_url = Column(Text)
    product_image = Column(String(500))

    # Affiliate links
    amazon_link = Column(Text)
    flipkart_link = Column(Text)
    affiliate_link = Column(Text)  # Primary link used

    # Platform
    platform = Column(String(20))  # amazon, flipkart, custom

    # Metrics
    clicks = Column(Integer, default=0)
    conversions = Column(Integer, default=0)

    # Pricing (stored as strings to handle currency)
    price_range = Column(String(100))

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self):
        return f"<AffiliateLink {self.product_name}>"


class WritingSample(Base):
    """Writing samples for humanizer training"""

    __tablename__ = "writing_samples"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content = Column(Text, nullable=False)

    # Metadata about the sample (renamed from 'metadata' to avoid SQLAlchemy reserved name)
    sample_metadata = Column(JSONB)  # word_count, category, etc.

    # Vector embedding (for similarity search)
    # Note: Requires pgvector extension
    # embedding = Column(Vector(1536))  # OpenAI embedding dimension

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<WritingSample {self.id}>"
