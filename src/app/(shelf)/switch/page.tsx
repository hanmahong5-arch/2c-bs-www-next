import { Suspense } from "react";
import type { Metadata } from "next";
import { Eyebrow, Lead, ProductHeader, Section } from "@/components/site";
import { ReferralNotice } from "./referral";
import { SwitchDownloadSection, SwitchDownloadSkeleton } from "./switch-download";

// /switch：桌面客户端 Switch 的介绍与下载页，也是推广链接 /switch?ref=<code> 的落地页。
// 文案只取自 2c-gui-switch 的 README 与产品说明；没有的能力、价格不写。
// 下载区读 releases.lurus.cn 的发布清单（与 /download 的 Lutu 共用 src/lib/release-manifest）。

export const metadata: Metadata = {
  title: "Switch — 桌面 AI CLI 管家",
  description:
    "桌面应用：在一处配置 Claude Code、Codex、Gemini CLI 等 AI 编程 CLI，本地网关统一转发与记账，管理 MCP 服务器，配置快照随时还原。Windows 版可下载。",
};

function SectionTitle({ id, eyebrow, children }: { id: string; eyebrow: string; children: React.ReactNode }) {
  return (
    <>
      <Eyebrow>{eyebrow}</Eyebrow>
      <h2
        id={id}
        className="mt-3 font-display text-[1.625rem] font-semibold leading-[1.25] tracking-[-0.02em] text-[var(--lt-ink)] md:text-[1.875rem]"
      >
        {children}
      </h2>
    </>
  );
}

function Item({ children }: { children: React.ReactNode }) {
  return (
    <li className="flex gap-3">
      <svg
        viewBox="0 0 12 12"
        width="12"
        height="12"
        aria-hidden="true"
        className="mt-[0.55em] shrink-0 text-[var(--color-text-muted)]"
      >
        <path d="M1 6h10" fill="none" stroke="currentColor" strokeWidth="1.2" />
      </svg>
      <span>{children}</span>
    </li>
  );
}

const DESK_ROWS: readonly { name: string; place: string; note: string }[] = [
  { name: "Claude Code", place: "配置", note: "表单与文本，带校验" },
  { name: "Codex", place: "配置", note: "和上面同一处" },
  { name: "Gemini CLI", place: "配置", note: "预设放在同一张表" },
  { name: "本机网关", place: "转发", note: "出错时换备用线路" },
  { name: "快照", place: "还原", note: "改坏了回到上一份" },
];

/** 桌面上那几行。标题栏写明示例，不写成正在跑的账单。 */
function SwitchDesk() {
  return (
    <div className="border border-[var(--color-text-muted)] bg-[var(--lt-paper)]">
      <div className="flex items-center justify-between border-b border-[var(--lt-rule)] px-4 py-2 font-mono text-[11px] tracking-[0.14em] text-[var(--color-text-muted)]">
        <span>Switch</span>
        <span>示例</span>
      </div>
      <ul>
        {DESK_ROWS.map((row) => (
          <li
            key={row.name}
            className="grid grid-cols-1 gap-1 border-b border-[var(--lt-rule)] px-4 py-3 last:border-b-0 sm:grid-cols-[8.5rem_4.5rem_1fr] sm:items-baseline sm:gap-3"
          >
            <span className="font-medium text-[var(--lt-ink)]">{row.name}</span>
            <span className="font-mono text-[12px] text-[var(--color-text-muted)]">{row.place}</span>
            <span className="text-[15px] leading-[1.6] text-[var(--color-text-secondary)]">{row.note}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function SwitchPage() {
  return (
    <>
      <ProductHeader
        name="Switch"
        mark="z-flat"
        eyebrow="桌面客户端"
        maturity="早期试点"
        tagline="桌面上的 AI CLI 管家：主流 AI 编程 CLI 的配置、代理、MCP、快照与账单，在一处管。"
        access={{
          actions: [
            { label: "前往下载", href: "#download", primary: true },
            {
              label: "登录 Lurus 账号",
              href: "https://identity.lurus.cn",
              external: true,
            },
          ],
          nextStep:
            "安装，然后在 Switch 里登录 Lurus 账号。若有推广码，在「开始」页填写，注册 7 天内、只能填一次；已安装可用推广链接里的「在 Switch 中打开」。",
        }}
      />
      <div className="page-wrap pb-2">
        <ReferralNotice />
      </div>

      <Section id="desk" width="wide" labelledBy="desk-title">
        <SectionTitle id="desk-title" eyebrow="桌面">
          配置、网关和快照在同一张桌上。
        </SectionTitle>
        <Lead className="mt-6">
          下面是那几行的样子。这里不写用量，安装包在下载一节。
        </Lead>
        <div className="mt-10">
          <SwitchDesk />
        </div>
      </Section>

      <Section id="what" labelledBy="what-title">
        <SectionTitle id="what-title" eyebrow="能做什么">
          同时在用几个 AI CLI 时，少折腾一些。
        </SectionTitle>
        <Lead className="mt-6">
          Key、代理、MCP 和账单分散在每个工具各自的配置里。Switch 把它们收到一个桌面应用里管理。
        </Lead>
        <ul className="mt-8 space-y-4 text-base leading-[1.8] text-[var(--color-text-secondary)]">
          <Item>
            一处配置 Claude Code、Codex、Gemini CLI 等工具：表单与文本两种视图编辑，带校验和预设。
          </Item>
          <Item>
            本地网关：各 CLI 指向本机，由网关转发到上游，出错时按顺序切换备用线路；按请求记录 token
            用量，看清每个模型花了多少，也可以设一道硬性的花费上限。
          </Item>
          <Item>管理 MCP 服务器；每个工具的配置都能做快照，改坏了随时还原。</Item>
          <Item>盯着每个 CLI 的运行状态，任务完成、卡住或触到预算时推送到飞书、Telegram 或 Slack。</Item>
          <Item>
            本地优先：Windows 上密钥用系统 DPAPI 加密保存；配置原子写入，崩溃不会写坏文件；退出
            Switch 时不留下仍在消耗 token 的 CLI 进程。
          </Item>
        </ul>
      </Section>

      {/* 只有下载区依赖外部 releases.lurus.cn；Suspense 圈住，清单慢或挂时页面其余部分照常先出。 */}
      <Suspense fallback={<SwitchDownloadSkeleton />}>
        <SwitchDownloadSection />
      </Suspense>
    </>
  );
}
