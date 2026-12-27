import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { loadProjectPage, loadProjects } from "@/lib/content/load";
import { PROJECT_SLUGS } from "@/lib/slugs";

const CONTENT = path.resolve(import.meta.dirname, "..", "..", "..", "content");

describe("loadProjectPage (소개 페이지 v2)", () => {
  it("CallGuard 시범 원고가 스키마를 통과한다", () => {
    const page = loadProjectPage(CONTENT, "callguard", []);
    expect(page?.features.filter((f) => f.core).length).toBeGreaterThan(0);
    expect(page?.troubles.length).toBeGreaterThanOrEqual(2);
  });

  it("채용 담당자가 찾는 항목(역할 한 줄, 코드 근거, 협업, AI 도구, 배운 점)이 들어 있다", () => {
    const page = loadProjectPage(CONTENT, "callguard", []);
    expect(page?.overview.role).toBeTruthy();
    expect(page?.troubles.some((t) => t.evidence.length > 0)).toBe(true);
    expect(page?.role.collab.length).toBeGreaterThan(0);
    expect(page?.role.ai.length).toBeGreaterThan(0);
    expect(page?.retro.learned.length).toBeGreaterThan(0);
  });

  it("page.yaml이 없는 프로젝트는 null", () => {
    expect(loadProjectPage(CONTENT, "no-such-project", [])).toBeNull();
  });

  it("금지어가 있으면 실패한다", () => {
    expect(() => loadProjectPage(CONTENT, "callguard", ["다산콜센터"])).toThrowError(/공개 금지/);
  });
});

describe("기능 화면", () => {
  it("화면이 없는 기능은 글로만 두어도 되지만, 적은 화면 파일은 반드시 있어야 한다", async () => {
    const fs = await import("node:fs");
    const os = await import("node:os");
    const { stringify, parse } = await import("yaml");
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "page-"));
    fs.mkdirSync(path.join(tmp, "callguard", "media"), { recursive: true });
    const page = parse(fs.readFileSync(path.join(CONTENT, "callguard", "page.yaml"), "utf8"));
    for (const m of [page.architecture.image, page.architecture.mobileImage]) fs.writeFileSync(path.join(tmp, "callguard", m), "");
    for (const f of page.features.slice(1)) delete f.image; // 첫 기능만 화면을 남긴다
    fs.writeFileSync(path.join(tmp, "callguard", "page.yaml"), stringify(page));
    expect(() => loadProjectPage(tmp, "callguard", [])).toThrowError(/미디어 파일 없음/);
    fs.writeFileSync(path.join(tmp, "callguard", page.features[0].image), "");
    expect(loadProjectPage(tmp, "callguard", [])?.features[1].image).toBeUndefined();
  });
});

describe("모든 소개 페이지 원고", () => {
  it("page.yaml이 있는 프로젝트는 모두 스키마, 금지어, 미디어 검사를 통과한다", async () => {
    const fs = await import("node:fs");
    const { readBannedTerms } = await import("@/lib/content/banned");
    const slugs = fs.readdirSync(CONTENT).filter((d) => fs.existsSync(path.join(CONTENT, d, "page.yaml")));
    expect(slugs.length).toBeGreaterThan(0);
    for (const slug of slugs) expect(loadProjectPage(CONTENT, slug, readBannedTerms(CONTENT)), slug).not.toBeNull();
  });
});

describe("트러블슈팅 제목과 대표 숫자", () => {
  // 제목과 대표 숫자의 숫자는 그 사례 본문(문제, 원인, 해결, 더 자세히, 결과)에 있는 값이어야 한다 — 실측 기록이 있는 수치만 싣는 규칙
  const numbers = (s: string) => s.match(/\d[\d,.]*\d|\d/g) ?? [];
  it.each(PROJECT_SLUGS)("%s", (slug) => {
    const page = loadProjectPage(CONTENT, slug, []);
    for (const t of page?.troubles ?? []) {
      const body = [t.problem, t.cause, t.solution, t.detail, t.result].join(" ");
      const head = [t.title, t.figure?.value, t.figure?.label].join(" ");
      expect(numbers(head).filter((n) => !body.includes(n)), t.title).toEqual([]);
    }
  });
});

describe("휴대폰용 구조 그림", () => {
  // 가로로 긴 구조 그림은 휴대폰에서 글자가 3.5~9px로 줄어 읽을 수 없다 — 세로 그림을 따로 둔다
  it.each([...PROJECT_SLUGS])("%s의 글자는 11px 이상이다", (slug) => {
    const image = loadProjectPage(CONTENT, slug, [])?.architecture.mobileImage;
    expect(image).toBeDefined();
    const svg = fs.readFileSync(path.join(CONTENT, slug, image!), "utf8");
    const width = Number(svg.match(/viewBox="0 0 (\d+)/)?.[1]);
    const sizes = [...svg.matchAll(/font-size="(\d+)"/g)].map((m) => Number(m[1]));
    expect(Math.min(...sizes) * (348 / width)).toBeGreaterThanOrEqual(11);
  });
});

describe("기능 카드의 그림(SVG)", () => {
  // 휴대폰(390px)에서 카드 그림의 너비는 350px — 글자가 11px보다 작아지면 읽기 어렵다
  const images = PROJECT_SLUGS.flatMap((slug) =>
    (loadProjectPage(CONTENT, slug, [])?.features ?? []).flatMap((f) => (f.image?.endsWith(".svg") ? [`${slug}/${f.image}`] : [])),
  );
  it.each(images)("%s의 글자는 휴대폰에서도 11px 이상이다", (image) => {
    const svg = fs.readFileSync(path.join(CONTENT, image), "utf8");
    const width = Number(svg.match(/viewBox="0 0 (\d+)/)?.[1]);
    const sizes = [...svg.matchAll(/font-size="(\d+)"/g)].map((m) => Number(m[1]));
    expect(sizes.length).toBeGreaterThan(0);
    expect(Math.min(...sizes) * (350 / width)).toBeGreaterThanOrEqual(11);
  });
});

describe("서버를 내린 서비스", () => {
  it("화면만 열린다고 쓴 프로젝트는 버튼에도 그렇게 적는다", () => {
    const projects = loadProjects(CONTENT, { slugs: PROJECT_SLUGS, bannedTerms: [] });
    const said = projects.filter((p) => JSON.stringify(p.page).includes("화면만 열립니다"));
    expect(said.length).toBeGreaterThan(0);
    expect(projects.filter((p) => p.screenOnly).map((p) => p.slug)).toEqual(said.map((p) => p.slug));
  });
});

describe("회사 프로젝트", () => {
  // 챗봇은 칸마다 따로 찾아 읽는다 — 기능 칸만 읽어도 이미 쓰는 시스템으로 답하지 않게
  it("운영 전이면 주요 기능 칸에도 그렇게 적는다", () => {
    const before = loadProjects(CONTENT, { slugs: PROJECT_SLUGS, bannedTerms: [] }).filter((p) => p.company && !p.live);
    expect(before.length).toBeGreaterThan(0);
    for (const p of before) expect(p.page.featureNote).toContain("운영 전");
  });
});
