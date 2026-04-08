"""Pydantic schemas for literature references."""

from datetime import datetime
from typing import List, Optional, Literal

from pydantic import BaseModel, Field


class LiteratureReferenceBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    authors: Optional[str] = Field(None, max_length=500)
    year: Optional[int] = Field(None, ge=1800, le=2200)
    venue: Optional[str] = Field(None, max_length=255)
    doi: Optional[str] = Field(None, max_length=255)
    url: Optional[str] = Field(None, max_length=500)
    abstract: Optional[str] = None
    tags: Optional[str] = None  # JSON string


class LiteratureReferenceCreate(LiteratureReferenceBase):
    pass


class LiteratureReferenceUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    authors: Optional[str] = Field(None, max_length=500)
    year: Optional[int] = Field(None, ge=1800, le=2200)
    venue: Optional[str] = Field(None, max_length=255)
    doi: Optional[str] = Field(None, max_length=255)
    url: Optional[str] = Field(None, max_length=500)
    abstract: Optional[str] = None
    tags: Optional[str] = None


class LiteratureReferenceResponse(LiteratureReferenceBase):
    id: int
    tool_id: int
    created_by: Optional[int] = None
    created_by_username: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class LiteratureReferenceListResponse(BaseModel):
    references: List[LiteratureReferenceResponse]
    total: int


class ArxivPaper(BaseModel):
    arxiv_id: str
    title: str
    authors: List[str] = Field(default_factory=list)
    summary: Optional[str] = None
    published: Optional[datetime] = None
    updated: Optional[datetime] = None
    primary_category: Optional[str] = None
    categories: List[str] = Field(default_factory=list)
    doi: Optional[str] = None
    pdf_url: Optional[str] = None
    abs_url: Optional[str] = None
    comment: Optional[str] = None
    journal_ref: Optional[str] = None


class ArxivSearchResponse(BaseModel):
    query: str
    start: int
    max_results: int
    total_results: int
    results: List[ArxivPaper]


class LiteratureResolveRequest(BaseModel):
    query: str = Field(..., min_length=1)


class LiteratureResolveResponse(BaseModel):
    mode: Literal["imported", "search"]
    input: str
    source: Optional[str] = None
    reference: Optional[LiteratureReferenceResponse] = None
    results: List[ArxivPaper] = Field(default_factory=list)
    total_results: int = 0


class LiteratureAISummaryRequest(BaseModel):
    locale: Literal["zh", "en"] = "zh"
    force: bool = False


class LiteratureAISummaryBatchRequest(BaseModel):
    locale: Literal["zh", "en"] = "zh"
    force: bool = False
    reference_ids: Optional[List[int]] = None


class LiteratureAISummaryResponse(BaseModel):
    reference_id: int
    locale: Literal["zh", "en"]
    summary: str
    key_points: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    takeaways: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    model_name: Optional[str] = None
    generated_at: datetime


class LiteratureAISummaryBatchItem(BaseModel):
    reference_id: int
    summary: LiteratureAISummaryResponse
    cached: bool = False


class LiteratureAISummaryBatchResponse(BaseModel):
    locale: Literal["zh", "en"]
    total: int
    processed: int
    cached: int
    items: List[LiteratureAISummaryBatchItem]
