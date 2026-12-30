"""
Application settings and configuration
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    APP_NAME: str = "AI Tech Newsroom"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Key for private actions (agents, unpublished articles). Off when unset.
    ADMIN_API_KEY: Optional[str] = None

    # Database
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40

    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_CACHE_TTL: int = 3600  # 1 hour

    # Weaviate Vector DB
    WEAVIATE_URL: str
    WEAVIATE_API_KEY: Optional[str] = None

    # Azure OpenAI Configuration
    OPENAI_API_VERSION: str = "2024-07-18"
    AZURE_OPENAI_API_ENDPOINT: str
    AZURE_OPENAI_API_KEY: str
    AZURE_OPENAI_ENDPOINT: str
    AZURE_OPENAI_CHAT_DEPLOYMENT: str = "gpt-5"
    AZURE_OPENAI_REQUEST_TIMEOUT: int = 1201

    # Anthropic (Optional - for specific use cases)
    ANTHROPIC_API_KEY: Optional[str] = None

    # External APIs
    NEWS_API_KEY: str
    REDDIT_CLIENT_ID: Optional[str] = None
    REDDIT_CLIENT_SECRET: Optional[str] = None
    REDDIT_USER_AGENT: str = "AI Tech Newsroom Bot 1.0"
    TWITTER_BEARER_TOKEN: Optional[str] = None

    # Affiliate Programs
    AMAZON_ASSOCIATE_TAG: Optional[str] = None
    AMAZON_ACCESS_KEY: Optional[str] = None
    AMAZON_SECRET_KEY: Optional[str] = None
    FLIPKART_AFFILIATE_ID: Optional[str] = None
    FLIPKART_AFFILIATE_TOKEN: Optional[str] = None

    # Agent Settings
    MAX_ARTICLES_PER_DAY: int = 10
    MIN_ARTICLE_WORDS: int = 800
    MAX_ARTICLE_WORDS: int = 1500

    # Humanizer Settings
    STYLE_SAMPLES_PATH: str = "/app/training/style_samples"
    HUMANIZER_MODEL_PATH: Optional[str] = None

    # SEO Settings
    MIN_READABILITY_SCORE: float = 60.0
    TARGET_KEYWORD_DENSITY: float = 2.0

    # Monitoring
    SENTRY_DSN: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
