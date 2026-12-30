"""
Article endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import uuid

from api.security import is_admin
from database import get_db
from models import Article, ArticleStatus, ArticleCategory
from pydantic import BaseModel


router = APIRouter()


# Pydantic schemas
class ArticleResponse(BaseModel):
    id: uuid.UUID
    title: str
    slug: str
    excerpt: Optional[str]
    category: ArticleCategory
    status: ArticleStatus
    featured_image: Optional[str]
    meta_title: Optional[str]
    meta_description: Optional[str]
    published_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class ArticleDetail(ArticleResponse):
    content: str
    keywords: Optional[List[str]]
    products: Optional[List[dict]]
    readability_score: Optional[float]
    seo_score: Optional[float]
    word_count: Optional[int]


@router.get("/", response_model=List[ArticleResponse])
async def list_articles(
    status: ArticleStatus = ArticleStatus.PUBLISHED,
    category: Optional[ArticleCategory] = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    admin: bool = Depends(is_admin),
):
    """
    List articles with optional filtering

    - **status**: Published by default; any other status needs the API key
    - **category**: Filter by category
    - **limit**: Maximum number of results (max 100)
    - **offset**: Pagination offset
    """
    if status != ArticleStatus.PUBLISHED and not admin:
        raise HTTPException(status_code=401, detail="API key required")

    query = db.query(Article).filter(Article.status == status)
    if category:
        query = query.filter(Article.category == category)

    articles = (
        query.order_by(Article.created_at.desc()).offset(offset).limit(limit).all()
    )

    return articles


@router.get("/{article_id}", response_model=ArticleDetail)
async def get_article(
    article_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: bool = Depends(is_admin),
):
    """
    Get article by ID
    """
    article = db.query(Article).filter(Article.id == article_id).first()

    # Unpublished articles look missing without the API key
    if not article or (article.status != ArticleStatus.PUBLISHED and not admin):
        raise HTTPException(status_code=404, detail="Article not found")

    return article


@router.get("/slug/{slug}", response_model=ArticleDetail)
async def get_article_by_slug(
    slug: str,
    db: Session = Depends(get_db),
    admin: bool = Depends(is_admin),
):
    """
    Get article by slug
    """
    article = db.query(Article).filter(Article.slug == slug).first()

    # Unpublished articles look missing without the API key
    if not article or (article.status != ArticleStatus.PUBLISHED and not admin):
        raise HTTPException(status_code=404, detail="Article not found")

    return article


@router.get("/category/{category}", response_model=List[ArticleResponse])
async def get_articles_by_category(
    category: ArticleCategory,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """
    Get published articles by category
    """
    articles = (
        db.query(Article)
        .filter(
            Article.category == category, Article.status == ArticleStatus.PUBLISHED
        )
        .order_by(Article.published_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return articles


@router.get("/trending/", response_model=List[ArticleResponse])
async def get_trending_articles(
    limit: int = Query(10, le=20), db: Session = Depends(get_db)
):
    """
    Get trending articles (most recent published)
    """
    articles = (
        db.query(Article)
        .filter(Article.status == ArticleStatus.PUBLISHED)
        .order_by(Article.published_at.desc())
        .limit(limit)
        .all()
    )

    return articles
