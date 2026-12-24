import PreviewMedia from "@/components/home/PreviewMedia";
import { mediaUrl } from "@/lib/content/media";
import { cardPeriod } from "@/lib/period";
import type { Profile, Project } from "@/lib/content/schema";
import { groupProjects } from "@/lib/projectGroups";
import { projectHref } from "@/lib/site";

// 넓은 화면은 6칸 격자 — 한 줄에 3장(2칸씩)을 놓고, 남는 줄은 2장(3칸씩)으로 넓혀 빈칸 없이 채운다. 한 장뿐이면 한 줄을 모두 쓴다
function spanClass(i: number, n: number) {
  if (n === 1) return "sm:col-span-2 lg:col-span-6";
  const wide = n % 3 === 1 ? i >= n - 4 : n % 3 === 2 && i >= n - 2;
  // 2열 화면에서 홀수 장이면 마지막 한 장을 가로로 넓힌다
  const orphan = n % 2 === 1 && i === n - 1 ? "sm:max-lg:col-span-2" : "";
  return `${wide ? "lg:col-span-3" : "lg:col-span-2"} ${orphan}`;
}

function ProjectCard({ p, isProd, span }: { p: Project; isProd: boolean; span: string }) {
  const figure = p.page.overview.highlights[0];
  return (
    <li className={span}>
      <a
        href={projectHref(p.slug, isProd)}
        className={`glass group flex h-full flex-row overflow-hidden rounded-3xl ${p.company ? "sm:max-lg:flex-col" : "sm:flex-col"}`}
      >
        {/* 휴대폰에서는 미리보기를 왼쪽에 작게 두어 카드 높이를 줄인다 — 한 줄 소개와 기술 태그는 넓은 화면에서만. 회사 카드는 넓은 화면에서 가로로 놓아 그림이 카드 높이를 채우고, 휴대폰에서 역할 대신 소개를 보여 준다 */}
        <div className={`relative w-[36%] shrink-0 ${p.company ? "sm:max-lg:w-auto lg:w-1/2 lg:[&>img]:aspect-auto lg:[&>img]:h-full" : "sm:w-auto"}`}>
          <PreviewMedia
            poster={mediaUrl(p.slug, p.preview.poster)}
            video={p.preview.video ? mediaUrl(p.slug, p.preview.video) : null}
            alt={`${p.title} 미리보기`}
          />
          {/* 썸네일 위 핵심 기술 — 화면을 가리지 않게 오른쪽 위에 작게 */}
          <ul aria-label="핵심 기술" className="pointer-events-none absolute inset-x-3 top-3 flex flex-wrap justify-end gap-1.5 max-sm:hidden">
            {p.tags.map((t) => (
              <li key={t} className="rounded-full border border-white/15 bg-night/80 px-2.5 py-1 text-sm font-medium leading-none text-white/90">
                {t}
              </li>
            ))}
          </ul>
        </div>
        {/* 소개 길이가 달라도 같은 줄의 카드 높이가 맞도록 — 하단 정보는 바닥에 */}
        <div className="flex min-w-0 flex-1 flex-col p-4 sm:p-5 md:p-6">
          <p className="mb-1 text-sm font-semibold text-white/70">{p.field}</p>
          <div className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: p.accent }} />
            <h4 className="text-xl font-semibold group-hover:text-brand-soft">{p.title}</h4>
          </div>
          <p className={`mt-2 text-base leading-[1.7] text-white/85 ${p.company ? "max-sm:text-sm" : "line-clamp-2 max-sm:hidden"}`}>{p.tagline}</p>
          <p className="mt-3 flex flex-wrap items-baseline gap-x-2 text-sm font-semibold">
            {figure.label} <span className="num text-xl text-brand-soft">{figure.value}</span>
          </p>
          {/* 날짜 줄과 역할 줄을 나눈다 — 팀 프로젝트의 맡은 일이 '…'로 잘리지 않게 */}
          <div className="mt-auto flex flex-col items-start gap-2 pt-4 text-sm text-white/70">
            {p.live ? (
              <span className="inline-flex items-center gap-1.5 font-semibold text-emerald-300 light:text-emerald-700">
                <span aria-hidden className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                {cardPeriod(p.period, p)}
              </span>
            ) : (
              <span>{cardPeriod(p.period, p)}</span>
            )}
            <span className={`text-white/85 ${p.company ? "max-sm:hidden" : ""}`}>{p.page.overview.role}</span>
          </div>
        </div>
      </a>
    </li>
  );
}

type ProjectGridProps = { projects: Project[]; others: NonNullable<Profile["others"]>; isProd: boolean };

export default function ProjectGrid({ projects, others, isProd }: ProjectGridProps) {
  const groups = groupProjects(projects);
  const [first, ...rest] = groups.map((g) => `${g.kind} ${g.items.length}개`);
  return (
    <section id="projects" className="mx-auto max-w-7xl px-5 py-16">
      <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
        <h2 className="display text-3xl md:text-4xl">프로젝트</h2>
        <p className="text-base text-white/70">
          모두 {projects.length}개, {first}와 {rest.join(", ")}
        </p>
      </div>
      {groups.map((g) => (
        <div key={g.kind} id={g.kind === "회사" ? "company" : undefined} className="mt-8">
          <h3 className="text-xl font-semibold text-white/90">{g.title}</h3>
          <ul className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-6">
            {g.items.map((p, i) => (
              <ProjectCard key={p.slug} p={p} isProd={isProd} span={spanClass(i, g.items.length)} />
            ))}
          </ul>
        </div>
      ))}
      {others.length > 0 && (
        <div className="mt-10">
          <h3 className="text-xl font-semibold text-white/90">그 밖에 한 일</h3>
          {/* 카드가 아니라 줄 목록 — 소개 페이지가 없다는 것이 모양에서도 보이게 */}
          <dl className="mt-4 divide-y divide-white/10 border-y border-white/10">
            {others.map((o) => (
              <div key={o.name} className="grid gap-x-8 gap-y-1 py-4 md:grid-cols-[18rem_1fr]">
                <dt>
                  <span className="font-semibold">{o.name}</span>
                  <span className="mt-1 block text-sm text-white/70">{o.period}</span>
                </dt>
                <dd className="text-base leading-[1.7] text-white/85">{o.text}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}
    </section>
  );
}
