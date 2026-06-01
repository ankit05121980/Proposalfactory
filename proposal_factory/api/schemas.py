"""Pydantic request/response schemas for the API."""

from __future__ import annotations

from pydantic import BaseModel, Field

from ..models import ArtifactType, Domain


class InlineDocument(BaseModel):
    filename: str = "document.txt"
    text: str = ""


class GenerateRequest(BaseModel):
    client_name: str = "Acme Corporation"
    engagement_name: str = "Digital Transformation Programme"
    domain: Domain = Domain.GENERAL
    target_pages: int = 60
    include: list[ArtifactType] = Field(default_factory=list)
    documents: list[InlineDocument] = Field(default_factory=list)
    generate_presentation: bool = True
    run_review: bool = True


class CaseStudyRequest(BaseModel):
    domain: Domain = Domain.BANKING
    count: int = 1
    target_pages: int = 18


class KnowledgeRequest(BaseModel):
    count: int = 1
    target_pages: int = 14


class ComplianceRequest(BaseModel):
    framework: str = "SOC2"
    domain: Domain = Domain.GENERAL
    client_name: str = "the client"


class PresentationRequest(BaseModel):
    deck_type: str = "executive"
    domain: Domain = Domain.GENERAL
    client_name: str = "the client"
    engagement_name: str = "the engagement"
    slide_count: int = 28


class ExpandRequest(BaseModel):
    max_new: int = 50


class SearchResponseItem(BaseModel):
    id: str
    score: float
    title: str
    type: str
    domain: str
