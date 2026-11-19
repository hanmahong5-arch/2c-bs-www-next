/** 列表项前的短横。笔画，不用破折号充当图标。 */
export function RuleMark({ className = "" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 12 12"
      width="12"
      height="12"
      aria-hidden="true"
      className={`mt-[0.55em] shrink-0 text-[var(--color-text-muted)] ${className}`}
    >
      <path d="M1 6h10" fill="none" stroke="currentColor" strokeWidth="1.2" />
    </svg>
  );
}

/** 示例点。实心圆，不用圆点字符。 */
export function SampleMark({ className = "" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 12 12"
      width="10"
      height="10"
      aria-hidden="true"
      className={`inline-block align-[-1px] text-[var(--lt-accent)] ${className}`}
    >
      <circle cx="6" cy="6" r="2.6" fill="currentColor" />
    </svg>
  );
}

/** 命中或落空。颜色只留在标记上。 */
export function OutcomeMark({ hit }: { hit: boolean }) {
  return (
    <svg
      viewBox="0 0 12 12"
      width="12"
      height="12"
      aria-hidden="true"
      className={`inline-block align-[-1px] ${hit ? "text-[var(--lt-ok)]" : "text-[var(--lt-err)]"}`}
    >
      <path
        d={hit ? "M2.2 6.2 4.8 8.8 9.8 3.2" : "M3.1 3.1 8.9 8.9M8.9 3.1 3.1 8.9"}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.4"
      />
    </svg>
  );
}

/** 外链箭头。笔画图标，不用字符充当图标。 */
export function ExternalArrow({ className = "" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 12 12"
      width="12"
      height="12"
      aria-hidden="true"
      className={`ml-0.5 inline-block align-[-1px] ${className}`}
    >
      <path
        d="M4.2 2.5H9.5V7.8M9.2 2.8L2.6 9.4"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.2"
        strokeLinecap="square"
      />
    </svg>
  );
}
