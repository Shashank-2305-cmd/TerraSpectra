import React from 'react';
import { Area, AreaChart, ResponsiveContainer } from 'recharts';
import { ArrowDownRight, ArrowUpRight } from 'lucide-react';
import { useAnimatedNumber } from '../../hooks/useAnimatedNumber';
import { formatNumber } from '../../utils/formatters';

export type KPIAccent = 'green' | 'cyan' | 'amber' | 'red';

interface KPICardProps {
  title: string;
  value: number;
  decimals?: number;
  unit?: string;
  percentageIndicator?: string;
  trendDirection?: 'up' | 'down' | 'neutral';
  trendLabel: string;
  sparklineData: number[];
  accent: KPIAccent;
  icon: React.ReactNode;
}

const ACCENT_MAP: Record<
  KPIAccent,
  {
    stroke: string;
    fill: string;
    iconBg: string;
    badge: string;
    borderHover: string;
  }
> = {
  green: {
    stroke: '#10b981',
    fill: 'rgba(16, 185, 129, 0.22)',
    iconBg: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    badge: 'text-emerald-800 bg-emerald-50 border-emerald-200',
    borderHover: 'hover:border-emerald-500/45',
  },
  cyan: {
    stroke: '#06b6d4',
    fill: 'rgba(6, 182, 212, 0.22)',
    iconBg: 'bg-cyan-50 text-cyan-700 border-cyan-200',
    badge: 'text-cyan-800 bg-cyan-50 border-cyan-200',
    borderHover: 'hover:border-cyan-500/45',
  },
  amber: {
    stroke: '#f59e0b',
    fill: 'rgba(245, 158, 11, 0.22)',
    iconBg: 'bg-amber-50 text-amber-700 border-amber-200',
    badge: 'text-amber-800 bg-amber-50 border-amber-200',
    borderHover: 'hover:border-amber-500/45',
  },
  red: {
    stroke: '#ef4444',
    fill: 'rgba(239, 68, 68, 0.22)',
    iconBg: 'bg-rose-50 text-rose-700 border-rose-200',
    badge: 'text-rose-800 bg-rose-50 border-rose-200',
    borderHover: 'hover:border-rose-500/45',
  },
};

export const KPICard: React.FC<KPICardProps> = ({
  title,
  value,
  decimals = 0,
  unit = '',
  percentageIndicator,
  trendDirection = 'neutral',
  trendLabel,
  sparklineData,
  accent,
  icon,
}) => {
  const animated = useAnimatedNumber(value, 600);
  const style = ACCENT_MAP[accent];
  const chartData = sparklineData.map((v, idx) => ({ idx, v }));
  const gradientId = `kpi-grad-${title.replace(/[^a-zA-Z0-9]/g, '').toLowerCase()}`;

  return (
    <div
      className={`terra-card group relative overflow-hidden p-4 transition-all duration-300 hover:-translate-y-0.5 ${style.borderHover}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate text-xs font-medium text-slate-600">{title}</p>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="font-mono text-2xl font-bold tracking-tight text-slate-900">
              {formatNumber(animated, decimals)}
            </span>
            {unit && (
              <span className="text-xs font-medium text-slate-600">{unit}</span>
            )}
          </div>
        </div>

        <div
          className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border ${style.iconBg}`}
        >
          {icon}
        </div>
      </div>

      {/* Sparkline + Indicator */}
      <div className="mt-3 flex items-end justify-between gap-3">
        <div className="min-w-0 space-y-1">
          {percentageIndicator && (
            <span
              className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${style.badge}`}
            >
              {trendDirection === 'up' && <ArrowUpRight className="h-3 w-3" />}
              {trendDirection === 'down' && (
                <ArrowDownRight className="h-3 w-3" />
              )}
              {percentageIndicator}
            </span>
          )}
          <p className="truncate text-[11px] text-slate-500">{trendLabel}</p>
        </div>

        <div className="h-10 w-24 shrink-0">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={style.stroke} stopOpacity={0.45} />
                  <stop offset="95%" stopColor={style.stroke} stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <Area
                type="monotone"
                dataKey="v"
                stroke={style.stroke}
                strokeWidth={2}
                fill={`url(#${gradientId})`}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
