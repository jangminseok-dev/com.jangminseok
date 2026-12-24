export type ProjectKind = "회사" | "팀" | "개인";
type Kindred = { team: { size: number }; company?: boolean };
type Groupable = Kindred & { slug: string; order: number };

export function projectKind(p: Kindred): ProjectKind {
  if (p.company) return "회사";
  return p.team.size > 1 ? "팀" : "개인";
}

const KINDS: readonly ProjectKind[] = ["회사", "팀", "개인"];

// 메인 프로젝트 목록 — 회사, 팀, 개인 순, 각 그룹 안에서는 order 순(이력서와 같은 순서, 같으면 slug 순). 빈 그룹은 뺀다
export function groupProjects<T extends Groupable>(projects: T[]): { kind: ProjectKind; title: string; items: T[] }[] {
  const byOrder = (a: T, b: T) => a.order - b.order || a.slug.localeCompare(b.slug);
  return KINDS.map((kind) => ({
    kind,
    title: `${kind} 프로젝트`,
    items: projects.filter((p) => projectKind(p) === kind).sort(byOrder),
  })).filter((g) => g.items.length > 0);
}
