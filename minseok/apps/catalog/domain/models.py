from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Section:
    number: int
    title: str
    text: str


@dataclass(frozen=True)
class Project:
    slug: str
    title: str
    tagline: str
    period: str
    team_size: int
    role: str
    stack: tuple[str, ...]
    languages: tuple[str, ...]
    metrics: tuple[tuple[str, str], ...]
    sections: tuple[Section, ...]
    regrets: tuple[str, ...] = ()  # 회고의 아쉬운 점과 다음에 할 것


def _korean_date(iso: str) -> str:
    """모델이 "2026-08-20"을 한글 날짜로 바꿔 쓰다 "20년에"처럼 글자를 빠뜨린 일이 있어 처음부터 한글로 준다."""
    d = date.fromisoformat(iso)
    return f"{d.year}년 {d.month}월 {d.day}일"


@dataclass(frozen=True)
class CatalogData:
    projects: tuple[Project, ...]
    site: str
    profile_urls: tuple[str, ...] = ()  # 메인 페이지 구역 주소와 프로필의 외부 링크(GitHub)

    @staticmethod
    def from_dict(d: dict, site: str) -> CatalogData:
        ps = []
        for p in d["projects"]:
            start, end = p["period"]["start"], p["period"]["end"]
            ps.append(
                Project(
                    slug=p["slug"], title=p["title"], tagline=p["tagline"],
                    period=f"{_korean_date(start)} ~ {_korean_date(end) if end else '진행 중'}", team_size=p["team"]["size"], role=p["team"]["role"],
                    stack=tuple(p["stack"]), languages=tuple(p.get("languages", [])),
                    # 조건·추정 범위(note)를 값에 붙인다 — 빠지면 챗봇이 일부 값을 전체처럼 말한다
                    metrics=tuple((m["label"], f"{m['value']} ({m['note']})" if m.get("note") else m["value"])
                                  for m in p["metrics"]),
                    sections=tuple(Section(s["number"], s["title"], s["text"]) for s in p["sections"]),
                    regrets=tuple(p.get("regrets", [])),
                )
            )
        profile = d.get("profile") or {}
        urls = [f"{site}#{s['anchor']}" for s in profile.get("sections", [])] + profile.get("links", [])
        return CatalogData(tuple(ps), site, tuple(urls))

    def section_url(self, slug: str, number: int) -> str:
        host = self.site.replace("https://", "")
        return f"https://{slug}.{host}#{number:02d}"
