import type { Metadata } from "next";
import Link from "next/link";
import { siteProfile } from "@/lib/site-profile";

export async function generateMetadata(): Promise<Metadata> {
  if (siteProfile().id === "company") {
    return {
      title: "合同",
      description: "受托运维以双方签署的合同为准。本站不另附一份工具站服务条款。",
    };
  }
  return {
    title: "服务条款",
    description: "Lurus 服务条款 — 使用 Lurus 服务的条件和协议。",
  };
}

export default function TermsPage() {
  const site = siteProfile();
  if (site.id === "company") {
    return (
      <div className="page-wrap pb-20 pt-24 md:pb-28 md:pt-32">
        <div className="max-w-[44rem]">
        <h1 className="mb-4 font-display text-3xl font-semibold tracking-[-0.02em] text-[var(--lt-ink)] md:text-4xl">
          合同
        </h1>
        <div className="space-y-6 text-[var(--color-text-secondary)] leading-relaxed">
          <p>
            {site.legalName}的受托运维，以双方签署的合同为准。范围、费用、验收和保密都写在那份合同里。
          </p>
          <p>
            本站不把工具站的服务条款当成那份合同。www.lurus.cn 上的条款只覆盖那边的账户与调用，不覆盖客户自有环境里的受托运维。
          </p>
          <p>
            要谈现在跑的系统，写信到{" "}
            <a href={`mailto:${site.contactEmail}`} className="text-[var(--lt-ink)] underline underline-offset-4">
              {site.contactEmail}
            </a>
            。
          </p>
        </div>
        <div className="mt-16 border-t border-[var(--color-border)] pt-8">
          <HomeLink muted />
        </div>
        </div>
      </div>
    );
  }
  return (
    <div className="page-wrap pb-20 pt-24 md:pb-28 md:pt-32">
      <div className="max-w-[44rem]">
      <h1 className="font-display text-[2.125rem] font-semibold leading-[1.2] tracking-[-0.025em] text-[var(--lt-ink)] md:text-[2.75rem] md:leading-[1.15]">
        服务条款
      </h1>
      <p className="mt-5 text-sm leading-[1.7] text-[var(--color-text-muted)]">
        最后更新：2026 年 4 月
      </p>

      <div className="mt-12 space-y-10 text-base leading-[1.8] text-[var(--color-text-secondary)]">
        <Section title="1. 服务说明">
          Lurus 提供企业 AI 基础设施服务，包括但不限于：LLM API
          网关、账户计费系统、AI 记忆引擎、通知服务。服务内容可能随产品迭代调整，
          重大变更将提前通知。
        </Section>

        <Section title="2. 账户责任">
          你对账户下的所有活动负责，包括 API Key
          的安全保管。发现未授权使用应立即通知我们。
          我们不对因 API Key 泄露导致的损失承担责任。
        </Section>

        <Section title="3. 计费与付款">
          按量付费部分以实际使用量计算；项目制或订阅约定以合同为准。
          逾期未付款可能导致服务降级或暂停。我们运营的 hub.lurus.cn
          公开单价见
          <Link href="/hub/pricing" className="mx-1 text-[var(--lt-ink)] underline decoration-[var(--color-text-muted)] underline-offset-4 hover:decoration-[var(--lt-ink)]">
            Hub 价格
          </Link>
          ；其余交付面议，写信到{" "}
          <a href="mailto:contact@lurus.cn" className="text-[var(--lt-ink)] underline decoration-[var(--color-text-muted)] underline-offset-4 hover:decoration-[var(--lt-ink)]">
            contact@lurus.cn
          </a>
          。
        </Section>

        <Section title="4. 使用限制">
          禁止使用 Lurus 服务进行：违法活动、发送垃圾信息、DDoS 攻击、
          绕过安全机制、或任何违反上游 AI 模型提供商使用条款的行为。
        </Section>

        <Section title="5. 服务可用性">
          我们尽力保持服务可用，但不保证零中断。计划内维护将提前通知。
          未另签 SLA 的使用，不提供可用性承诺数字。
        </Section>

        <Section title="6. 责任限制">
          在法律允许的最大范围内，Lurus 对间接损失、利润损失、数据丢失不承担赔偿责任。
          最大赔偿额不超过事故前 12 个月的已付费用。
        </Section>

        <Section title="7. 争议解决">
          本条款受中华人民共和国法律管辖。争议优先协商解决，协商不成由服务商所在地法院管辖。
        </Section>
      </div>

      <div className="mt-16 border-t border-[var(--lt-rule)] pt-8">
        <HomeLink />
      </div>
      </div>
    </div>
  );
}

function HomeLink({ muted = false }: { muted?: boolean }) {
  return (
    <Link
      href="/"
      className={
        muted
          ? "inline-flex min-h-11 items-center gap-1 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text-secondary)]"
          : "inline-flex min-h-11 items-center gap-1 text-sm text-[var(--lt-ink)] underline decoration-[var(--color-text-muted)] underline-offset-4 hover:decoration-[var(--lt-ink)]"
      }
    >
      <svg viewBox="0 0 12 12" className="h-3 w-3" aria-hidden="true">
        <path d="M10 6H2M5 2.5 1.5 6 5 9.5" fill="none" stroke="currentColor" strokeWidth="1.2" />
      </svg>
      返回首页
    </Link>
  );
}

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <h2 className="mb-3 font-display text-[1.25rem] font-semibold leading-[1.35] tracking-[-0.02em] text-[var(--lt-ink)]">
        {title}
      </h2>
      <p>{children}</p>
    </div>
  );
}
