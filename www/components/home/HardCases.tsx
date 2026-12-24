import type { Project } from "@/lib/content/schema";
import { projectHref } from "@/lib/site";

// 메인 어려웠던 점 — 문장은 각 프로젝트 page.yaml(troubles)의 사실을 줄인 것. 숫자는 원고에 있는 값만 쓴다(facts.test.ts)
type HardCase = { slug: string; title: string; steps: [string, string, string] };

const STEP_LABELS = ["어려움", "한 일", "지금은"] as const;

export const HARD_CASES: HardCase[] = [
  {
    slug: "ax",
    title: "부서마다 다른 자료와 일정에 맞춰 개발해야 했습니다",
    steps: [
      "업무 자료가 여러 부서에 흩어져 있었습니다. 기준을 알려 줄 담당자분들은 맡은 업무가 먼저라, 답을 받는 시점도 부서마다 달랐습니다.",
      "받은 업무를 네 가지로 나눠 같은 기준으로 정리했습니다. 질문에는 선택지와 장단점을 함께 적었고, 답이 온 뒤 설정만 바꾸면 되게 미리 만들어 두었습니다.",
      "담당 부서의 확인이 필요한 일을 먼저 골라 일찍 묻고, 그동안 할 수 있는 개발을 이어 갑니다.",
    ],
  },
  {
    slug: "callguard",
    title: "규정을 글자 수로 자르면 여러 조항이 한데 섞였습니다",
    steps: [
      "AI가 찾아 읽을 규정을 500자 같은 고정 길이로 나눌 계획이었습니다. 조항 102개의 길이를 확인해 보니 중앙값이 101자라, 그대로 자르면 여러 조항이 한 조각에 섞였습니다. 맞는 조항을 찾았는지 채점할 수도 없었습니다.",
      "글자 수 대신 한 조항을 한 조각으로 나눴습니다.",
      "문서를 나누기 전에 실제 길이와 구조부터 확인하고, 정답을 채점할 수 있는 단위로 나눕니다.",
    ],
  },
  {
    slug: "redoceanmap",
    title: "지표는 정상인데 답은 모두 틀리던 장애가 있었습니다",
    steps: [
      "상권 코드를 돌려준 응답이 44건 중 0건으로 떨어졌는데 지표는 1.0으로 정상처럼 보였습니다.",
      "프롬프트가 길어져 앞부분의 답변 형식 지시가 잘린 것을 찾았습니다. 문맥 창을 늘리고, 한도에 가까워지면 경고가 남게 했습니다.",
      "프롬프트를 고치면 처리한 토큰 수를 함께 확인합니다. 지표가 정상이어도 실제 답을 열어 봅니다.",
    ],
  },
];

export default function HardCases({ projects, isProd }: { projects: Project[]; isProd: boolean }) {
  const bySlug = new Map(projects.map((p) => [p.slug, p]));
  return (
    <section id="troubleshooting" className="mx-auto max-w-7xl px-5 py-16">
      <h2 className="display text-3xl md:text-4xl">어려웠던 점</h2>
      <ol className="glass mt-8 divide-y divide-white/10 rounded-3xl px-6 md:px-8">
        {HARD_CASES.map((c) => {
          const p = bySlug.get(c.slug);
          if (!p) return null;
          return (
            <li key={c.slug} className="grid gap-x-10 gap-y-5 py-7 md:py-8 lg:grid-cols-[19rem_1fr]">
              <div>
                <p className="flex items-center gap-2 text-sm font-semibold text-white/80">
                  <span aria-hidden className="h-2.5 w-2.5 rounded-full" style={{ background: p.accent }} />
                  {p.title}
                </p>
                <h3 className="mt-2 text-xl font-semibold leading-snug">{c.title}</h3>
                <a href={`${projectHref(p.slug, isProd)}#05`} className="mt-3 inline-flex min-h-11 items-center text-base font-semibold text-brand-soft underline-offset-4 hover:underline">
                  {p.title} 페이지에서 자세히 보기
                </a>
              </div>
              <dl className="space-y-4">
                {c.steps.map((t, i) => (
                  <div key={STEP_LABELS[i]} className="grid gap-x-5 gap-y-1 sm:grid-cols-[4.5rem_1fr]">
                    <dt className="text-sm font-semibold leading-[1.85] text-brand-soft">{STEP_LABELS[i]}</dt>
                    <dd className="leading-relaxed text-white/85">{t}</dd>
                  </div>
                ))}
              </dl>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
