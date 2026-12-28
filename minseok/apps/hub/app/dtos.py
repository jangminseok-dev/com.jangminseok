"""스포크 공용 계약 — 도구 결과를 표현하는 불변 DTO."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SectionRef:
    """근거 섹션"""

    slug: str
    section_number: int
    title: str
    url: str


@dataclass(frozen=True)
class ProjectFacts:
    slug: str
    title: str
    tagline: str
    period: str
    team_size: int
    role: str
    stack: tuple[str, ...]
    languages: tuple[str, ...]
    metrics: tuple[tuple[str, str], ...]
    sections: tuple[SectionRef, ...]
    url: str
    regrets: tuple[str, ...] = ()  # 회고의 아쉬운 점과 다음에 할 것


@dataclass(frozen=True)
class SkillMatch:
    slug: str
    title: str
    evidence: tuple[SectionRef, ...]
    uses: tuple[str, ...] = ()  # 그 기술을 어떻게 썼는지 적힌 원고 문장


@dataclass(frozen=True)
class Chunk:
    """검색 결과"""

    slug: str
    section_number: int
    title: str
    text: str
    url: str
    score: float
