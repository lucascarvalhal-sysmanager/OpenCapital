type OpenCapitalLogoProps = {
  className?: string;
  textClassName?: string;
  markClassName?: string;
  showText?: boolean;
};

const MARK_OPACITY: Array<{ x: number; y: number; opacity: number }> = [
  { x: 3, y: 0, opacity: 0.3 },
  { x: 4, y: 0, opacity: 0.4 },
  { x: 5, y: 0, opacity: 0.3 },
  { x: 2, y: 1, opacity: 0.3 },
  { x: 3, y: 1, opacity: 0.7 },
  { x: 4, y: 1, opacity: 0.8 },
  { x: 5, y: 1, opacity: 0.7 },
  { x: 6, y: 1, opacity: 0.3 },
  { x: 1, y: 2, opacity: 0.3 },
  { x: 2, y: 2, opacity: 0.7 },
  { x: 3, y: 2, opacity: 0.9 },
  { x: 5, y: 2, opacity: 0.9 },
  { x: 6, y: 2, opacity: 0.7 },
  { x: 7, y: 2, opacity: 0.3 },
  { x: 0, y: 3, opacity: 0.3 },
  { x: 1, y: 3, opacity: 0.7 },
  { x: 2, y: 3, opacity: 0.9 },
  { x: 6, y: 3, opacity: 0.9 },
  { x: 7, y: 3, opacity: 0.7 },
  { x: 8, y: 3, opacity: 0.3 },
  { x: 0, y: 4, opacity: 0.4 },
  { x: 1, y: 4, opacity: 0.8 },
  { x: 7, y: 4, opacity: 0.8 },
  { x: 8, y: 4, opacity: 0.4 },
  { x: 0, y: 5, opacity: 0.3 },
  { x: 1, y: 5, opacity: 0.7 },
  { x: 2, y: 5, opacity: 0.9 },
  { x: 6, y: 5, opacity: 0.9 },
  { x: 7, y: 5, opacity: 0.7 },
  { x: 8, y: 5, opacity: 0.3 },
  { x: 1, y: 6, opacity: 0.3 },
  { x: 2, y: 6, opacity: 0.7 },
  { x: 3, y: 6, opacity: 0.9 },
  { x: 5, y: 6, opacity: 0.9 },
  { x: 6, y: 6, opacity: 0.7 },
  { x: 7, y: 6, opacity: 0.3 },
  { x: 2, y: 7, opacity: 0.3 },
  { x: 3, y: 7, opacity: 0.7 },
  { x: 4, y: 7, opacity: 0.8 },
  { x: 5, y: 7, opacity: 0.7 },
  { x: 6, y: 7, opacity: 0.3 },
  { x: 3, y: 8, opacity: 0.3 },
  { x: 4, y: 8, opacity: 0.4 },
  { x: 5, y: 8, opacity: 0.3 },
];

function OpenCapitalMark({ className }: { className?: string }) {
  const cell = 1.6;
  const gap = 0.7;
  const radius = 0.24;
  const size = 9 * cell + 8 * gap;

  return (
    <svg
      aria-hidden="true"
      className={className}
      viewBox={`0 0 ${size} ${size}`}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      {MARK_OPACITY.map((pixel, index) => (
        <rect
          key={`${pixel.x}-${pixel.y}-${index}`}
          x={pixel.x * (cell + gap)}
          y={pixel.y * (cell + gap)}
          width={cell}
          height={cell}
          rx={radius}
          fill="currentColor"
          opacity={pixel.opacity}
        />
      ))}
    </svg>
  );
}

export function OpenCapitalLogo({
  className,
  textClassName,
  markClassName,
  showText = true,
}: OpenCapitalLogoProps) {
  return (
    <span className={className ?? "inline-flex items-center gap-2"}>
      {showText ? (
        <span className={textClassName ?? "text-[18px] font-semibold tracking-tight text-[var(--color-foreground)]"}>
          OpenCapital
        </span>
      ) : null}
      <OpenCapitalMark className={markClassName ?? "size-5 text-[var(--color-primary)]"} />
    </span>
  );
}
