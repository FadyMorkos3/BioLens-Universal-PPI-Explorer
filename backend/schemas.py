from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class AnalysisRequest(BaseModel):
    condition: str = ""
    genes: list[str] = Field(min_length=1, max_length=5000)
    organism: str = "Homo sapiens"
    taxon_id: int = 9606
    confidence: float = Field(default=0.7, ge=0, le=1)
    network_type: str = "functional"
    expand_partners: bool = False
    partners_per_gene: int = Field(default=10, ge=1, le=50)
    enrichment_provider: str = "gprofiler"
    enrichment_sources: list[str] = Field(default_factory=lambda: ["GO:BP"])
    disease_id: str | None = None
    mapping_choices: dict[str, str] = Field(default_factory=dict)

    @field_validator("genes")
    @classmethod
    def normalize_genes(cls, values: list[str]) -> list[str]:
        clean = [value.strip() for value in values if value.strip()]
        if not clean:
            raise ValueError("Provide at least one non-empty gene identifier")
        return clean

    @field_validator("network_type")
    @classmethod
    def valid_network(cls, value: str) -> str:
        if value not in {"functional", "physical"}:
            raise ValueError("network_type must be functional or physical")
        return value

    @field_validator("enrichment_provider")
    @classmethod
    def valid_enrichment_provider(cls, value: str) -> str:
        if value not in {"gprofiler", "enrichr"}:
            raise ValueError("enrichment_provider must be gprofiler or enrichr")
        return value


class DiseaseSearchRequest(BaseModel):
    condition: str = Field(min_length=2, max_length=200)


class MapRequest(BaseModel):
    genes: list[str] = Field(min_length=1, max_length=5000)
    taxon_id: int = 9606


class CompareRequest(BaseModel):
    genes: list[str] = Field(min_length=2, max_length=20)


class GeneSetIntersectionRequest(BaseModel):
    left_name: str = Field(default="Gene set A", max_length=120)
    right_name: str = Field(default="Gene set B", max_length=120)
    left_genes: list[str] = Field(max_length=10000)
    right_genes: list[str] = Field(max_length=10000)


class ResearchDataImportRequest(BaseModel):
    kind: Literal["expression", "drug_targets", "admet", "docking", "molecular_dynamics"]
    name: str = Field(min_length=1, max_length=160)
    source: str = Field(default="User import", max_length=200)
    rows: list[dict[str, Any]] = Field(min_length=1, max_length=50000)
    metadata: dict[str, Any] = Field(default_factory=dict)
    fdr_threshold: float = Field(default=0.05, gt=0, le=1)
    log2fc_threshold: float = Field(default=1.0, ge=0)


class DrugInteractionRequest(BaseModel):
    genes: list[str] = Field(min_length=1, max_length=25)

    @field_validator("genes")
    @classmethod
    def clean_genes(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.strip() for value in values if value.strip()))


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=256)
    display_name: str = Field(min_length=2, max_length=80)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class UpdateAnalysisRequest(BaseModel):
    condition: str = Field(default="", max_length=200)
