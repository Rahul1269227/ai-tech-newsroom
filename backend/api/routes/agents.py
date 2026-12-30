"""
Agent control endpoints
"""
import asyncio
import threading
import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from agents import orchestrator, search_agent, writer_agent
from models import ArticleCategory

router = APIRouter()

# Only one daily workflow at a time (per server process)
_workflow_lock = threading.Lock()


# Request/Response models
class AgentTriggerRequest(BaseModel):
    category: Optional[str] = None
    topic: Optional[str] = None


class AgentResponse(BaseModel):
    status: str
    message: str
    job_id: Optional[str] = None


class WorkflowStatus(BaseModel):
    job_id: str
    status: str  # pending, running, completed, failed
    stage: str  # search, write, affiliate, humanize, review, publish
    progress: int  # 0-100
    started_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[dict] = None
    error: Optional[str] = None


@router.post("/search", response_model=AgentResponse)
async def trigger_search_agent(
    request: AgentTriggerRequest, background_tasks: BackgroundTasks
):
    """
    Trigger the search agent to find trending topics

    - **category**: Optional category to focus on (AI, Mobile, etc.)
    """
    # TODO: Implement actual agent triggering
    # For now, return placeholder
    return {
        "status": "started",
        "message": "Search agent triggered successfully",
        "job_id": "placeholder-job-id",
    }


@router.post("/write", response_model=AgentResponse)
async def trigger_writer_agent(
    request: AgentTriggerRequest, background_tasks: BackgroundTasks
):
    """
    Trigger the writer agent to create an article

    - **topic**: Topic to write about
    - **category**: Article category
    """
    if not request.topic:
        raise HTTPException(status_code=400, detail="Topic is required")

    # TODO: Implement actual agent triggering
    return {
        "status": "started",
        "message": f"Writer agent triggered for topic: {request.topic}",
        "job_id": "placeholder-job-id",
    }


@router.post("/workflow/daily", response_model=AgentResponse)
async def trigger_daily_workflow():
    """
    Trigger the complete daily content generation workflow

    This runs all agents in sequence:
    1. Search Agent - Find trending topics
    2. Writer Agent - Create articles
    3. Affiliate Agent - Add product links
    4. Humanizer Agent - Match writing style
    5. SEO Optimizer - Optimize for search
    6. Reviewer Agent - Quality check
    7. Publisher Agent - Publish approved articles
    """
    if not _workflow_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="A daily workflow is already running")

    job_id = str(uuid.uuid4())

    def run_workflow_sync():
        try:
            asyncio.run(orchestrator.run_daily_workflow(
                categories=None,  # All categories
                article_count=5,  # Generate 5 articles
            ))
        finally:
            _workflow_lock.release()

    # A thread, so the lock is always released even if the client disconnects
    try:
        threading.Thread(target=run_workflow_sync, daemon=True).start()
    except RuntimeError:
        _workflow_lock.release()
        raise

    return {
        "status": "started",
        "message": "Daily workflow triggered successfully",
        "job_id": job_id,
    }


@router.get("/workflow/{job_id}", response_model=WorkflowStatus)
async def get_workflow_status(job_id: str):
    """
    Get the status of a running workflow

    - **job_id**: The workflow job ID
    """
    # TODO: Implement actual status checking
    return {
        "job_id": job_id,
        "status": "running",
        "stage": "write",
        "progress": 45,
        "started_at": datetime.now(),
    }


@router.get("/stats")
async def get_agent_stats():
    """
    Get statistics about agent operations

    Returns metrics like:
    - Total articles generated
    - Success rate
    - Average processing time
    - Agent performance metrics
    """
    # TODO: Implement actual stats collection
    return {
        "total_articles": 0,
        "published_articles": 0,
        "pending_review": 0,
        "success_rate": 0.0,
        "avg_processing_time": 0.0,
    }
