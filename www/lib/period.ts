// 프로젝트 기간 표시 — 메인 카드는 달 단위, 프로젝트 페이지는 날짜 그대로. 끝이 없으면 회사 프로젝트, 운영 중(live), 진행 중으로 나눈다
type Period = { start: string; end: string | null };
export type ProjectStatus = { live?: boolean; company?: boolean };

const month = (date: string) => date.slice(0, 7).replace("-", ".");

function ongoing({ live, company }: ProjectStatus): string {
  if (company) return "재직 중, 운영 전";
  return live ? "운영 중" : "진행 중";
}

export function cardPeriod(period: Period, status: ProjectStatus = {}): string {
  if (!period.end) return `${month(period.start)}부터 ${ongoing(status)}`;
  const [start, end] = [month(period.start), month(period.end)];
  return start === end ? start : `${start} ~ ${end}`;
}

export const pagePeriod = (period: Period, status: ProjectStatus = {}): string =>
  `${period.start} ~ ${period.end ?? ongoing(status)}`;
