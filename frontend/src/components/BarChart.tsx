export interface Bar {
  label: string;
  value: number;
  /** Tailwind background class for the bar. */
  color?: string;
  hint?: string;
}

/** Horizontal bar chart drawn with plain CSS. Values are also printed, so no legend is needed. */
export function HorizontalBars({ bars, ariaLabel, valueSuffix = "" }: {
  bars: Bar[];
  ariaLabel: string;
  valueSuffix?: string;
}) {
  const max = Math.max(1, ...bars.map((b) => b.value));
  return (
    <ul aria-label={ariaLabel} className="space-y-3">
      {bars.map((bar) => (
        <li key={bar.label}>
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <span className="min-w-0 truncate text-slate-700" title={bar.hint ?? bar.label}>
              {bar.label}
            </span>
            <span className="shrink-0 font-medium tabular-nums text-slate-900">
              {bar.value}
              {valueSuffix}
            </span>
          </div>
          <div className="mt-1 h-2.5 w-full rounded-full bg-slate-100">
            <div
              className={`h-2.5 rounded-full ${bar.color ?? "bg-indigo-500"}`}
              style={{ width: `${(bar.value / max) * 100}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

/** Small vertical column chart (SVG) for time series such as reviews per week. */
export function ColumnChart({ points, ariaLabel }: {
  points: { label: string; value: number }[];
  ariaLabel: string;
}) {
  const width = 560;
  const height = 180;
  const padBottom = 28;
  const padTop = 18;
  const max = Math.max(1, ...points.map((p) => p.value));
  const slot = points.length > 0 ? width / points.length : width;
  const barWidth = Math.min(48, slot * 0.6);

  return (
    <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={ariaLabel} className="h-auto w-full">
      <line x1="0" y1={height - padBottom} x2={width} y2={height - padBottom} stroke="#cbd5e1" />
      {points.map((point, index) => {
        const barHeight = ((height - padBottom - padTop) * point.value) / max;
        const x = index * slot + (slot - barWidth) / 2;
        const y = height - padBottom - barHeight;
        return (
          <g key={point.label}>
            <rect x={x} y={y} width={barWidth} height={barHeight} rx="4" fill="#6366f1">
              <title>{`${point.label}: ${point.value}`}</title>
            </rect>
            <text x={x + barWidth / 2} y={y - 5} textAnchor="middle" fontSize="12" fill="#0f172a">
              {point.value}
            </text>
            <text x={x + barWidth / 2} y={height - 9} textAnchor="middle" fontSize="11" fill="#64748b">
              {point.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
