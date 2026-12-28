# agent/domain/guard.py
from __future__ import annotations

import re
from dataclasses import dataclass

NO_NUMBER_NOTE = "확인된 수치가 없습니다."
BLOCKED_ANSWER = "답변에 공개할 수 없는 내용이 있어 표시하지 않습니다."

_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
# 모든 링크를 검사한다 — 문장 끝 마침표·쉼표와 뒤에 붙은 한글 조사("#05에서")는 링크에 넣지 않는다
_URL = re.compile(r"https?://[^\s<>()\[\]가-힣]*[^\s<>()\[\]가-힣.,!?]")
_SENT = re.compile(r"(?<=[.!?。])\s+|\n+")
_WORD = re.compile(r"[가-힣A-Za-z]{2}")


@dataclass(frozen=True)
class GuardResult:
    text: str
    removed_sentences: int
    removed_links: int
    blocked: bool


def _numbers(s: str) -> set[str]:
    # 앞자리 0은 떼어 비교한다 — 근거의 "2026-08-20"과 답변의 "8월 20일"이 같은 수치
    return {re.sub(r"^0+(?=\d)", "", n.replace(",", "")) for n in _NUM.findall(s)}


def has_words(text: str) -> bool:
    """주소를 빼고도 낱말이 남는가. 숫자나 기호뿐이면 답이 아니다."""
    return bool(_WORD.search(_URL.sub("", text)))


def guard_answer(answer: str, evidence_text: str, known_urls: set[str], banned: list[str]) -> GuardResult:
    if any(term and term in answer for term in banned):
        return GuardResult(BLOCKED_ANSWER, 0, 0, True)

    removed_links = 0
    homes = {u.split("#")[0] for u in known_urls}  # 프로젝트 첫 화면 주소(섹션 번호 없음)
    quoted = set(_URL.findall(evidence_text))  # 도구 결과에 그대로 적힌 주소(MCP 서버 주소 등)

    def keep_link(m: re.Match) -> str:
        nonlocal removed_links
        if m.group(0) in known_urls or m.group(0) in homes or m.group(0) in quoted:
            return m.group(0)
        removed_links += 1
        return ""

    text = _URL.sub(keep_link, answer)
    allowed = _numbers(evidence_text) | _numbers(" ".join(known_urls))
    kept, removed = [], 0
    for sent in (s for s in _SENT.split(text) if s.strip()):
        body = _URL.sub("", sent)  # 링크 속 섹션 번호는 수치로 보지 않는다
        if _numbers(body) - allowed:
            removed += 1
        else:
            kept.append(sent.strip())
    out = " ".join(kept).strip() or NO_NUMBER_NOTE
    return GuardResult(out, removed, removed_links, False)


def missing_names(text: str, names: list[str]) -> list[str]:
    """답에 나오지 않은 이름. 주소에 든 이름은 세지 않는다."""
    body = _URL.sub("", text)
    return [n for n in names if n not in body]
