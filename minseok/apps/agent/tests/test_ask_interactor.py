import json

from agent.app.ask import REFUSAL, AskInteractor
from agent.app.ports import FinalAnswer, LlmUnavailable, ToolCall, ToolLlmPort
from agent.app.tool_runner import ToolRunner
from agent.tests.test_tool_runner import REF, Cat, Search  # 같은 스텁 재사용
from hub.app.dtos import SkillMatch

import pytest


class Scripted(ToolLlmPort):
    def __init__(self, turns):
        self.turns, self.seen = list(turns), []

    async def next_turn(self, history, tools):
        self.seen.append(list(history))
        self.tools_seen = getattr(self, "tools_seen", []) + [tools]
        t = self.turns.pop(0)
        if isinstance(t, Exception):
            raise t
        return t


def make(llm):
    cat = Cat()
    return AskInteractor(llm, ToolRunner(cat, Search()), cat, banned=[])


async def test_tool_then_answer_with_sources():
    llm = Scripted([ToolCall("get_project", {"slug": "callguard"}), FinalAnswer("팀은 4명이고 Recall@5는 0.971입니다.")])
    r = await make(llm).ask("CallGuard 팀 규모는?")
    assert r.answer == "팀은 4명이고 Recall@5는 0.971입니다." and REF in r.sources
    assert [t.name for t in r.tool_calls] == ["get_project"] and not r.refused


async def test_unknown_tool_and_bad_slug_are_reported_back():
    llm = Scripted([ToolCall("nope", {}), ToolCall("get_project", {"slug": "x"}), ToolCall("get_project", {"slug": "callguard"}),
                    FinalAnswer("4명입니다.")])
    r = await make(llm).ask("팀 규모")
    assert [t.ok for t in r.tool_calls] == [False, False, True]
    assert "없는 도구" in llm.seen[1][-1].content  # 오류가 다음 턴에 전달된다


async def test_stops_after_three_tool_calls_with_refusal():
    llm = Scripted([ToolCall("find_by_skill", {"skill": "x"})] * 5)  # 도구 없이 답하라고 해도 또 도구를 요청
    r = await make(llm).ask("?")
    assert len(r.tool_calls) == 3 and r.refused and r.answer == REFUSAL  # 4번째 도구 요청에서 멈춘다


async def test_at_tool_limit_answers_from_gathered_evidence_without_tools():
    call = ToolCall("get_project", {"slug": "callguard"})
    llm = Scripted([call, call, call, ToolCall("search_portfolio", {"query": "x"}), FinalAnswer("팀은 4명입니다.")])
    r = await make(llm).ask("CallGuard 팀 규모는?")
    assert r.answer == "팀은 4명입니다." and not r.refused and len(r.tool_calls) == 3
    assert llm.tools_seen[-1] == ()  # 마지막 턴은 도구 없이 — 모은 근거로만 답한다


async def test_llm_sees_project_slug_enum():
    llm = Scripted([FinalAnswer("x")])
    await make(llm).ask("?")
    spec = next(t for t in llm.tools_seen[0] if t.name == "get_project")
    assert spec.parameters["properties"]["slug"]["enum"] == ["callguard"]


async def test_answer_without_any_evidence_is_refused():
    r = await make(Scripted([FinalAnswer("제 생각에는 그렇습니다.")])).ask("날씨 어때?")
    assert r.refused and r.answer == REFUSAL


async def test_guard_applies_to_final_answer():
    llm = Scripted([ToolCall("get_project", {"slug": "callguard"}), FinalAnswer("정확도는 99%입니다. 팀은 4명입니다.")])
    r = await make(llm).ask("?")
    assert "99" not in r.answer and "4명" in r.answer


async def test_llm_unavailable_propagates():
    with pytest.raises(LlmUnavailable):
        await make(Scripted([LlmUnavailable("429")])).ask("?")


async def test_tool_call_signature_is_carried_into_history():
    llm = Scripted([ToolCall("get_project", {"slug": "callguard"}, signature=b"sig"), FinalAnswer("4명입니다.")])
    await make(llm).ask("?")
    assert llm.seen[1][-2].signature == b"sig"  # 모델이 준 서명을 다음 턴에 그대로 돌려준다


async def test_sources_are_unique_by_url_and_capped():
    from agent.app.ask import MAX_SOURCES
    from hub.app.dtos import SectionRef

    class ManyRefs(Cat):
        def find_by_skill(self, skill):
            from hub.app.dtos import SkillMatch
            refs = tuple(SectionRef("callguard", n % 3 + 1, f"t{n}", f"https://callguard.jangminseok.com#{n % 3 + 1:02d}") for n in range(9))
            return [SkillMatch("callguard", "CallGuard", refs)]

        def all_section_urls(self):
            return {f"https://callguard.jangminseok.com#{n:02d}" for n in (1, 2, 3)}

    cat = ManyRefs()
    llm = Scripted([ToolCall("find_by_skill", {"skill": "x"}), FinalAnswer("CallGuard입니다.")])
    r = await AskInteractor(llm, ToolRunner(cat, Search()), cat, banned=[]).ask("?")
    urls = [s.url for s in r.sources]
    assert len(urls) == len(set(urls)) and len(urls) <= MAX_SOURCES


async def test_refusal_at_tool_limit_also_caps_sources():
    from agent.app.ask import MAX_SOURCES
    from hub.app.dtos import SkillMatch, SectionRef

    class ManyRefs(Cat):
        def find_by_skill(self, skill):
            refs = tuple(SectionRef("callguard", n, f"t{n}", f"https://callguard.jangminseok.com#{n:02d}") for n in range(1, 10))
            return [SkillMatch("callguard", "CallGuard", refs)]

    cat = ManyRefs()
    llm = Scripted([ToolCall("find_by_skill", {"skill": "x"})] * 5)
    r = await AskInteractor(llm, ToolRunner(cat, Search()), cat, banned=[]).ask("?")
    assert r.refused and len(r.sources) <= MAX_SOURCES


async def test_answer_with_every_sentence_removed_is_refused():
    from agent.domain.guard import NO_NUMBER_NOTE

    llm = Scripted([ToolCall("get_project", {"slug": "callguard"}), FinalAnswer("정확도는 99%입니다.")])
    r = await make(llm).ask("?")
    assert r.answer == NO_NUMBER_NOTE and r.refused


def test_system_prompt_keeps_status_markers_like_not_deployed():
    # 10/8 점검 세트: 원고의 "(배포 전)"을 빼고 암호화를 끝난 일처럼 답했다 — 상태 표시를 지키라는 규칙이 있어야 한다
    from agent.app.ask import SYSTEM

    assert "배포 전" in SYSTEM and "측정 전" in SYSTEM


def test_system_prompt_says_not_in_operation_when_describing_features():
    # 12/24 운영 챗봇: "휴가 기능은 어떻게 되나요?"에 운영 전이라는 말 없이 직원들이 이미 쓰는 것처럼 답했다
    from agent.app.ask import SYSTEM

    assert "운영 전" in SYSTEM


def test_system_prompt_limits_length_when_answer_covers_many_projects():
    # 12/24 운영 챗봇: k3s 질문에 도구가 준 문장을 모두 옮겨 열 문장이 넘게 답했다
    from agent.app.ask import SYSTEM

    assert "프로젝트가 여러 개면" in SYSTEM


async def test_answer_without_words_is_asked_again_once():
    # 12/24 모델이 "5"와 주소만 돌려준 일 — 방문자에게 그대로 보이면 안 된다
    llm = Scripted([ToolCall("get_project", {"slug": "callguard"}), FinalAnswer("4 https://callguard.jangminseok.com#05"),
                    FinalAnswer("팀은 4명입니다.")])
    r = await make(llm).ask("CallGuard 팀 규모는?")
    assert r.answer == "팀은 4명입니다." and not r.refused
    assert llm.tools_seen[-1] == ()


async def test_answer_without_words_twice_is_unavailable():
    llm = Scripted([ToolCall("get_project", {"slug": "callguard"}), FinalAnswer("4"), FinalAnswer("")])
    with pytest.raises(LlmUnavailable):
        await make(llm).ask("CallGuard 팀 규모는?")


class TwoProjects(Cat):
    def find_by_skill(self, skill):
        return [SkillMatch("redoceanmap", "RedOceanMap", (REF,)), SkillMatch("callguard", "CallGuard", (REF,))]


def ask_two(llm, question):
    cat = TwoProjects()
    return AskInteractor(llm, ToolRunner(cat, Search()), cat, banned=[]).ask(question)


async def test_answer_missing_a_found_project_is_asked_again_once():
    # 12/28 평가: k3s를 쓴 프로젝트 2개를 찾고도 하나만 검색해 답하면 나머지 이름을 빠뜨렸다
    llm = Scripted([ToolCall("find_by_skill", {"skill": "k3s"}), FinalAnswer("RedOceanMap에서 썼습니다."),
                    FinalAnswer("RedOceanMap과 CallGuard에서 썼습니다.")])
    r = await ask_two(llm, "k3s를 써 본 프로젝트는?")
    assert r.answer == "RedOceanMap과 CallGuard에서 썼습니다."
    assert "CallGuard" in llm.seen[-1][-1].content and llm.tools_seen[-1] == ()  # 빠진 이름을 알려 주고, 도구 없이 다시 쓴다


async def test_question_about_one_project_may_leave_out_other_projects():
    llm = Scripted([ToolCall("find_by_skill", {"skill": "k3s"}), FinalAnswer("RedOceanMap에서 썼습니다.")])
    r = await ask_two(llm, "RedOceanMap에서 k3s를 왜 썼나요?")
    assert r.answer == "RedOceanMap에서 썼습니다."


async def test_first_answer_is_kept_when_asking_again_fails():
    # 다시 묻다가 LLM 장애가 나도 이미 받은 답은 보여 준다
    llm = Scripted([ToolCall("find_by_skill", {"skill": "k3s"}), FinalAnswer("RedOceanMap에서 썼습니다."), LlmUnavailable("503")])
    r = await ask_two(llm, "k3s를 써 본 프로젝트는?")
    assert r.answer == "RedOceanMap에서 썼습니다."


def test_system_prompt_checks_project_numbers_before_saying_not_found():
    # 12/28 평가: 검색 5개에 "19개 → 29개"가 안 들어오자 테이블 수를 확인하지 못했다고 답했다
    from agent.app.ask import SYSTEM

    assert "get_project로 그 프로젝트의 수치를 확인" in SYSTEM


def test_system_prompt_answers_weakness_from_project_regrets():
    from agent.app.ask import SYSTEM

    assert "get_project의 regrets" in SYSTEM
    # 12/28 발자국: "다음에는 자동 테스트로도 확인하겠습니다"를 "확인하지 못한 점"으로 바꿔 말했다
    assert "다음에 할 일로 적으십시오" in SYSTEM
