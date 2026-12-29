from catalog.app.use_cases import CatalogInteractor
from catalog.domain.models import CatalogData

DATA = CatalogData.from_dict(
    {
        "projects": [
            {"slug": "callguard", "order": 1, "title": "CallGuard", "tagline": "t",
             "period": {"start": "2026-08-20", "end": None}, "team": {"size": 4, "role": "백엔드"},
             "stack": ["Python 3.13", "Elasticsearch 9 + nori"], "languages": ["Python"],
             "metrics": [{"label": "Recall@5", "value": "0.971"}],
             "sections": [{"number": 2, "title": "설계 원칙", "label": "l", "text": "server와 ai 분리"},
                        {"number": 5, "title": "검색 구성", "label": "l", "text": "Elasticsearch BM25와 dense 비교"}]},
            {"slug": "redoceanmap", "order": 2, "title": "RedOceanMap", "tagline": "t",
             "period": {"start": "2026-05-22", "end": None}, "team": {"size": 1, "role": "1인"},
             "stack": ["PostgreSQL + pgvector"], "languages": ["Python"], "metrics": [],
             "sections": [{"number": 2, "title": "설계 원칙", "label": "l", "text": "import-linter"}]},
        ]
    },
    site="https://jangminseok.com",
)


def test_get_project_returns_facts_with_section_urls():
    facts = CatalogInteractor(DATA).get_project("callguard")
    assert facts is not None and facts.team_size == 4
    assert facts.sections[1].url == "https://callguard.jangminseok.com#05"
    assert ("Recall@5", "0.971") in facts.metrics


def test_get_project_unknown_slug_is_none():
    assert CatalogInteractor(DATA).get_project("nope") is None


def test_find_by_skill_matches_stack_case_insensitive_and_points_to_architecture():
    data = CatalogData.from_dict(
        {"projects": [{"slug": "callguard", "order": 1, "title": "CallGuard", "tagline": "t",
                       "period": {"start": "2026-08-20", "end": None}, "team": {"size": 4, "role": "r"},
                       "stack": ["Elasticsearch 9 + nori"], "languages": ["Python"], "metrics": [],
                       "sections": [{"number": 3, "title": "아키텍처", "label": "l", "text": "검색과 음성: Elasticsearch 9 + nori"}]}]},
        site="https://jangminseok.com",
    )
    matches = CatalogInteractor(data).find_by_skill("elasticsearch")
    assert [m.slug for m in matches] == ["callguard"]
    assert [e.section_number for e in matches[0].evidence] == [3]


def test_find_by_skill_stack_only_match_has_intro_section():
    matches = CatalogInteractor(DATA).find_by_skill("pgvector")
    assert matches[0].slug == "redoceanmap" and matches[0].evidence[0].section_number == 1


def test_all_section_urls_includes_intro():
    urls = CatalogInteractor(DATA).all_section_urls()
    assert "https://redoceanmap.jangminseok.com#01" in urls


def test_find_by_skill_ignores_tech_only_mentioned_in_text():
    # "Neo4j를 구성만 하고 쓰지 않았습니다"처럼 본문에만 나온 기술은 쓴 기술이 아니다 — 스택으로만 판단
    data = CatalogData.from_dict(
        {"projects": [{"slug": "localhostdaegu", "order": 3, "title": "localhost:daegu", "tagline": "t",
                       "period": {"start": "2026-09-15", "end": None}, "team": {"size": 3, "role": "r"},
                       "stack": ["FastAPI"], "languages": ["Python"], "metrics": [],
                       "sections": [{"number": 6, "title": "회고", "label": "l",
                                   "text": "아쉬운 점: Neo4j와 Redis를 구성만 하고 쓰지 않았습니다"}]}]},
        site="https://jangminseok.com",
    )
    assert CatalogInteractor(data).find_by_skill("Neo4j") == []


def test_all_section_urls_has_only_real_sections():
    urls = CatalogInteractor(DATA).all_section_urls()
    assert urls == {
        "https://callguard.jangminseok.com#01", "https://callguard.jangminseok.com#02", "https://callguard.jangminseok.com#05",
        "https://redoceanmap.jangminseok.com#01", "https://redoceanmap.jangminseok.com#02",
    }  # 없는 섹션 번호(옛 회고 슬라이드 자리)는 만들지 않는다


def test_section_refs_carry_project_title_so_chips_are_not_ambiguous():
    facts = CatalogInteractor(DATA).get_project("callguard")
    assert facts is not None and facts.sections[0].title == "CallGuard 설계 원칙"


def test_metric_note_goes_with_value():
    data = CatalogData.from_dict({"projects": [{
        "slug": "remakeday", "order": 1, "title": "REMAKE DAY", "tagline": "t",
        "period": {"start": "2026-08-01", "end": None}, "team": {"size": 4, "role": "r"}, "stack": [],
        "metrics": [{"label": "한 판 비용", "value": "0.461달러", "note": "전체 환산 약 0.9~1.2달러"}],
        "sections": []}]}, site="https://jangminseok.com")
    facts = CatalogInteractor(data).get_project("remakeday")
    assert facts is not None and ("한 판 비용", "0.461달러 (전체 환산 약 0.9~1.2달러)") in facts.metrics


def test_profile_links_are_known_urls_so_guard_keeps_them():
    data = CatalogData.from_dict(
        {"projects": [], "profile": {"sections": [{"number": 5, "anchor": "contact", "title": "t", "text": "x"}],
                                     "links": ["https://github.com/jangminseok-dev"]}},
        site="https://jangminseok.com",
    )
    assert CatalogInteractor(data).all_section_urls() == {"https://jangminseok.com#contact", "https://github.com/jangminseok-dev"}


def test_find_by_skill_returns_where_each_project_used_it():
    # 이름만 돌려주면 이어지는 검색이 한 프로젝트로 채워졌을 때 나머지 프로젝트가 답에서 빠진다(2026-12-24 k3s 문항)
    data = CatalogData.from_dict(
        {"projects": [{"slug": "callguard", "order": 1, "title": "CallGuard", "tagline": "t",
                       "period": {"start": "2026-08-20", "end": None}, "team": {"size": 4, "role": "r"},
                       "stack": ["k3s + AWS"], "languages": [], "metrics": [],
                       "sections": [{"number": 2, "title": "주요 기능", "label": "l", "text": "실시간 자막"},
                                    {"number": 3, "title": "아키텍처", "label": "l", "text": "데이터: PostgreSQL\n배포: K3s, AWS"},
                                    {"number": 4, "title": "맡은 일", "label": "l",
                                     "text": "백엔드를 맡았습니다.\nEKS 대신 k3s를 골랐습니다. 구축은 팀원이 맡았습니다."},
                                    {"number": 5, "title": "어려웠던 점", "label": "l", "text": "k3s 설정을 고쳤습니다."}]}]},
        site="https://jangminseok.com",
    )
    # 맡은 일을 먼저, 프로젝트마다 두 줄까지
    assert CatalogInteractor(data).find_by_skill("k3s")[0].uses == (
        "EKS 대신 k3s를 골랐습니다. 구축은 팀원이 맡았습니다.", "배포: K3s, AWS")


def test_find_by_skill_without_mention_has_no_uses():
    assert CatalogInteractor(DATA).find_by_skill("pgvector")[0].uses == ()


def test_get_project_returns_regrets():
    # 12/28 평가: "약점과 다시 만든다면 바꿀 점"을 검색하면 회고가 8위로 밀려 SSE로 바꾸겠다는 답이 빠졌다
    data = CatalogData.from_dict({"projects": [{
        "slug": "jbconnect", "order": 1, "title": "JB Silver Connect", "tagline": "t",
        "period": {"start": "2026-07-01", "end": None}, "team": {"size": 5, "role": "r"}, "stack": [], "metrics": [],
        "regrets": ["다시 만든다면 SSE로 바꾸겠습니다."], "sections": []}]}, site="https://jangminseok.com")
    facts = CatalogInteractor(data).get_project("jbconnect")
    assert facts is not None and facts.regrets == ("다시 만든다면 SSE로 바꾸겠습니다.",)


def _period(start, end):
    data = CatalogData.from_dict({"projects": [{
        "slug": "callguard", "order": 1, "title": "CallGuard", "tagline": "t", "period": {"start": start, "end": end},
        "team": {"size": 4, "role": "r"}, "stack": [], "metrics": [], "sections": []}]}, site="https://jangminseok.com")
    return CatalogInteractor(data).get_project("callguard").period


def test_period_is_written_in_korean_date():
    # 12/29 평가: "2026-08-20"을 받은 모델이 한글 날짜로 바꿔 쓰다 "20년에 시작했습니다"라고 답했다
    assert _period("2026-08-20", "2026-10-27") == "2026년 8월 20일 ~ 2026년 10월 27일"
    assert _period("2026-08-20", None) == "2026년 8월 20일 ~ 진행 중"
