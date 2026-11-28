"""SongAnalysisReport schema 1.0.0 (SPEC.md "Data flow and contracts") as Pydantic models.

The JSON report is the contract; these models validate it at the API boundary and in tests.
Pydantic comes with the api extra and is imported only where reports are validated.
"""

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Metadata(_Model):
    song_id: str = Field(pattern=r"^[0-9a-f]{16}$")
    title: str
    duration_s: float
    sample_rate: int
    analysis_profile: str = Field(pattern=r"^(classical_modal|contemporary)$")
    stems_dir: str | None


class Tonic(_Model):
    hz: float | None
    confidence: float
    source: str = Field(pattern=r"^(estimated|override|none)$")


class TonicCandidate(_Model):
    hz: float
    confidence: float
    rotation: str


class RagaScore(_Model):
    name: str
    tradition: str
    score: float
    pcd_cosine: float
    markov_similarity: float
    tdms_similarity: float
    ml_probability: float


class ScaleCandidates(_Model):
    melakartas: list[int]
    thaats: list[str]
    ragas: list[RagaScore]


class TonalAnalysis(_Model):
    tonic: Tonic
    tonic_candidates: list[TonicCandidate] = Field(max_length=3)
    bitmask: int = Field(ge=0, lt=4096)
    active_semitones: list[int]
    entropy_bits: float = Field(ge=0.0)
    pcd_12: list[float] = Field(min_length=12, max_length=12)
    shruti_22_weights: list[float] = Field(min_length=22, max_length=22)
    swara_moments: dict[int, dict[str, float]]  # semitone -> moments (JSON keys are strings)
    markov_12x12: list[list[float]] = Field(min_length=12, max_length=12)
    gamaka_profile: dict[str, float]
    scale_candidates: ScaleCandidates
    tdms_path: str


class RhythmAnalysis(_Model):
    bpm: float
    drift_cv: float
    meter: int
    local_tempo: dict[str, list[float]]
    beats: list[float]
    downbeats: list[float]
    onset_density: dict[str, float]


class InstrumentEntry(_Model):
    name: str
    source: str
    mean_confidence: float
    coverage: float
    active_intervals: list[list[float]]


class SectionEntry(_Model):
    label: str
    start: float
    end: float
    bpm: float
    dominant_swaras: list[int]
    entropy_bits: float
    instruments: list[str]


class SongAnalysisReport(_Model):
    model_config = ConfigDict(extra="ignore")  # `artifacts` is local-only and optional
    schema_version: str = Field(pattern=r"^1\.0\.0$")
    metadata: Metadata
    tonal_analysis: TonalAnalysis
    rhythm_analysis: RhythmAnalysis
    instruments: list[InstrumentEntry]
    sections: list[SectionEntry]
    provenance: dict[str, str | None]
