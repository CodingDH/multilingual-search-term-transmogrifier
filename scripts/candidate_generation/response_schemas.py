"""Shared Pydantic contracts for candidate and definition model responses."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr


class CandidateResponse(BaseModel):
    """Validate one candidate term and the model's accompanying rationale."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    candidate_term: str = Field(min_length=1)
    candidate_rationale: str = Field(min_length=1)
    _parse_status: str = PrivateAttr(default="strict_parse_success")

    @property
    def parse_status(self) -> str:
        """Report whether shared parsing was strict or required visible salvage."""
        return self._parse_status

    @property
    def translated_term(self) -> str:
        """Expose the historical attribute used by existing service writers."""
        return self.candidate_term

    @property
    def translation_rationale(self) -> str:
        """Expose the historical rationale attribute during schema migration."""
        return self.candidate_rationale


class DefinitionResponse(BaseModel):
    """Validate one disciplinary definition and its accompanying rationale."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    definition: str = Field(min_length=1)
    definition_rationale: str = Field(min_length=1)
