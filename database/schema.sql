-- AI Tech Newsroom Database Schema
-- PostgreSQL 16+

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable pgvector extension (for vector embeddings)
-- CREATE EXTENSION IF NOT EXISTS vector;

-- Article Status Enum
CREATE TYPE article_status AS ENUM ('draft', 'in_review', 'approved', 'published', 'archived');

-- Article Category Enum
CREATE TYPE article_category AS ENUM ('AI', 'Mobile', 'Software', 'Cloud', 'Security', 'Hardware', 'Startups');

-- Articles Table
CREATE TABLE articles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(255) NOT NULL,
    slug VARCHAR(255) UNIQUE NOT NULL,
    content TEXT NOT NULL,
    excerpt TEXT,

    category article_category NOT NULL,
    status article_status NOT NULL DEFAULT 'draft',

    -- Media
    featured_image VARCHAR(500),
    images JSONB,

    -- SEO
    meta_title VARCHAR(60),
    meta_description VARCHAR(160),
    keywords JSONB,

    -- Metrics
    readability_score FLOAT,
    seo_score FLOAT,
    word_count INTEGER,

    -- Products & Affiliates
    products JSONB,

    -- Agent metadata
    agent_metadata JSONB,

    -- Publishing
    published_at TIMESTAMPTZ,
    scheduled_for TIMESTAMPTZ,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Create indexes for articles
CREATE INDEX idx_articles_status ON articles(status);
CREATE INDEX idx_articles_category ON articles(category);
CREATE INDEX idx_articles_published_at ON articles(published_at DESC);
CREATE INDEX idx_articles_slug ON articles(slug);

-- Topics Table (Trending Topics)
CREATE TABLE topics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    keyword VARCHAR(255) NOT NULL,
    category article_category NOT NULL,

    -- Trending data
    trend_score FLOAT NOT NULL,
    source VARCHAR(50) NOT NULL, -- google_trends, reddit, twitter, techcrunch
    source_data JSONB,

    -- Status
    used_in_article BOOLEAN DEFAULT FALSE,
    article_id UUID REFERENCES articles(id),

    -- Timestamp
    discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Create indexes for topics
CREATE INDEX idx_topics_category ON topics(category);
CREATE INDEX idx_topics_trend_score ON topics(trend_score DESC);
CREATE INDEX idx_topics_used ON topics(used_in_article);
CREATE INDEX idx_topics_discovered_at ON topics(discovered_at DESC);

-- Affiliate Links Table
CREATE TABLE affiliate_links (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    article_id UUID NOT NULL REFERENCES articles(id) ON DELETE CASCADE,

    -- Product info
    product_name VARCHAR(255) NOT NULL,
    product_url TEXT,
    product_image VARCHAR(500),

    -- Affiliate links
    amazon_link TEXT,
    flipkart_link TEXT,
    affiliate_link TEXT, -- Primary link used

    -- Platform
    platform VARCHAR(20), -- amazon, flipkart, custom

    -- Metrics
    clicks INTEGER DEFAULT 0,
    conversions INTEGER DEFAULT 0,

    -- Pricing
    price_range VARCHAR(100),

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Create indexes for affiliate_links
CREATE INDEX idx_affiliate_links_article_id ON affiliate_links(article_id);
CREATE INDEX idx_affiliate_links_platform ON affiliate_links(platform);

-- Writing Samples Table (for Humanizer training)
CREATE TABLE writing_samples (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    content TEXT NOT NULL,

    -- Metadata (renamed from 'metadata' to avoid SQLAlchemy reserved name)
    sample_metadata JSONB,

    -- Vector embedding (if pgvector is enabled)
    -- embedding vector(1536),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Agent Jobs Table (for tracking workflow progress)
CREATE TABLE agent_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_type VARCHAR(50) NOT NULL, -- daily_workflow, single_article, etc.
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending, running, completed, failed

    -- Progress tracking
    current_stage VARCHAR(50), -- search, write, affiliate, humanize, review, publish
    progress INTEGER DEFAULT 0, -- 0-100

    -- Results
    result JSONB,
    error TEXT,

    -- Related entities
    article_id UUID REFERENCES articles(id),
    topic_id UUID REFERENCES topics(id),

    -- Timestamps
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Create indexes for agent_jobs
CREATE INDEX idx_agent_jobs_status ON agent_jobs(status);
CREATE INDEX idx_agent_jobs_job_type ON agent_jobs(job_type);
CREATE INDEX idx_agent_jobs_created_at ON agent_jobs(created_at DESC);

-- Article Views Table (for analytics)
CREATE TABLE article_views (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    article_id UUID NOT NULL REFERENCES articles(id) ON DELETE CASCADE,

    -- View metadata
    ip_address INET,
    user_agent TEXT,
    referer TEXT,

    -- Timestamps
    viewed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Create index for article_views
CREATE INDEX idx_article_views_article_id ON article_views(article_id);
CREATE INDEX idx_article_views_viewed_at ON article_views(viewed_at DESC);

-- Function to automatically update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at
CREATE TRIGGER update_articles_updated_at BEFORE UPDATE ON articles
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_affiliate_links_updated_at BEFORE UPDATE ON affiliate_links
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert sample categories for testing
INSERT INTO articles (title, slug, content, excerpt, category, status)
VALUES
    ('Welcome to AI Tech Newsroom', 'welcome-to-ai-tech-newsroom',
     '# Welcome\n\nThis is your AI-powered tech newsroom!',
     'Welcome to the future of tech journalism', 'AI', 'published');
