import type { ReactNode } from "react";

export type EvidenceStatus = "ok" | "warn" | "stale" | "unknown";

export interface EvidenceLineProps {
  /** 组件名，如 "platform-core" */
  name: string;
  /** 版本；null/省略时显示 "—"，传 "?" 表示版本未知 */
  version?: string | null;
  status: EvidenceStatus;
  /** 状态文案，默认按 status：正常 / 注意 / 陈旧 / 未知 */
  label?: string;
  /** 证据来源说明，如 "版本来自服务自报 · 健康来自自省实证" */
  source: ReactNode;
  /** 时效，如 "12 秒前"；可省略 */
  age?: string;
  className?: string;
}

const STATUS_TEXT: Record<EvidenceStatus, string> = {
  ok: "正常",
  warn: "注意",
  stale: "陈旧",
  unknown: "未知",
};

function StatusDot({ status }: { status: EvidenceStatus }) {
  const color =
    status === "ok"
      ? "text-[var(--lt-ok)]"
      : status === "unknown"
        ? "text-[var(--color-text-muted)]"
        : "text-[var(--lt-warn)]";
  return (
    <svg
      viewBox="0 0 12 12"
      width="10"
      height="10"
      aria-hidden="true"
      className={`inline-block ${color}`}
    >
      {status === "unknown" ? (
        <circle cx="6" cy="6" r="3.25" fill="none" stroke="currentColor" strokeWidth="1.2" />
      ) : status === "stale" ? (
        <>
          <circle cx="6" cy="6" r="3.25" fill="none" stroke="currentColor" strokeWidth="1.2" />
          <path d="M6 2.75a3.25 3.25 0 0 0 0 6.5Z" fill="currentColor" />
        </>
      ) : (
        <circle cx="6" cy="6" r="3.25" fill="currentColor" />
      )}
    </svg>
  );
}

/**
 * 一行等宽「证据行」：组件名 / 版本 / 状态点 / 证据来源 / 时效。
 * 宽屏一行排开；窄屏在字段之间折行（名称与版本不拆开）。
 */
export function EvidenceLine({
  name,
  version,
  status,
  label,
  source,
  age,
  className = "",
}: EvidenceLineProps) {
  return (
    <p
      className={`flex flex-wrap items-baseline gap-x-3 gap-y-0.5 font-mono text-[12.5px] leading-6 text-[var(--lt-ink)] ${className}`}
    >
      <span className="whitespace-nowrap">
        <span className="font-medium">{name}</span>
        <span className="ml-3 text-[var(--color-text-muted)]">{version ?? "—"}</span>
      </span>
      <span className="whitespace-nowrap">
        <StatusDot status={status} /> {label ?? STATUS_TEXT[status]}
      </span>
      <span className="text-[var(--color-text-secondary)]">
        <span aria-hidden="true" className="hidden text-[var(--color-text-muted)] sm:inline">
          ·{" "}
        </span>
        {source}
      </span>
      {age && (
        <span className="whitespace-nowrap text-[var(--color-text-muted)]">
          <span aria-hidden="true" className="hidden sm:inline">· </span>
          {age}
        </span>
      )}
    </p>
  );
}

export interface EvidenceListProps {
  children: ReactNode;
  /** 列表下方的一行小注，如 "示例" */
  caption?: ReactNode;
  className?: string;
}

/** 多条证据行的容器：上下细线、行间细线，像一张打印出来的记录。 */
export function EvidenceList({ children, caption, className = "" }: EvidenceListProps) {
  return (
    <figure className={className}>
      <div className="divide-y divide-[var(--lt-rule)] border-y border-[var(--lt-rule)] [&>*]:py-2.5">
        {children}
      </div>
      {caption && (
        <figcaption className="mt-2 font-mono text-[11px] text-[var(--color-text-muted)]">
          {caption}
        </figcaption>
      )}
    </figure>
  );
}
