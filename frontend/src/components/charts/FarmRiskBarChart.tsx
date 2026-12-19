import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { FarmRecord, RiskLevel } from '../../types/farm';

interface FarmRiskBarChartProps {
  farms: FarmRecord[];
  mode?: 'probability-horizontal' | 'acreage-comparison' | 'severity-comparison';
  title?: string;
  subtitle?: string;
}

function riskFill(risk: RiskLevel): string {
  switch (risk) {
    case 'critical':
      return '#ef4444';
    case 'high':
      return '#f97316';
    case 'moderate':
      return '#facc15';
    case 'low':
      return '#10b981';
  }
}

export const FarmRiskBarChart: React.FC<FarmRiskBarChartProps> = ({
  farms,
  mode = 'probability-horizontal',
  title,
  subtitle,
}) => {
  const chartData = farms.map((f) => ({
    name: f.name.replace('Demo Plot ', 'Plot '),
    crop: f.cropType,
    probability: f.diseaseProbability,
    severity: f.severityScore,
    healthy: f.healthyAcreage,
    stressed: f.stressedAcreage,
    diseased: f.diseasedAcreage,
    riskLevel: f.riskLevel,
  }));

  const defaultTitle =
    mode === 'probability-horizontal'
      ? 'Disease Probability by Farm Plot'
      : mode === 'acreage-comparison'
        ? 'Analysed Acreage Breakdown by Farm'
        : 'Disease Severity vs Probability Comparison';

  const defaultSubtitle =
    mode === 'probability-horizontal'
      ? 'Predicted pathogen probability (%) across monitored plots (Demo)'
      : mode === 'acreage-comparison'
        ? 'Healthy, stressed, and affected acres per farm polygon (Demo)'
        : 'Farm-wise disease severity score compared against probability (Demo)';

  return (
    <div className="terra-card flex flex-col p-4">
      <div className="mb-3">
        <h3 className="text-sm font-bold text-slate-900">{title ?? defaultTitle}</h3>
        <p className="text-xs text-slate-600">{subtitle ?? defaultSubtitle}</p>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {mode === 'probability-horizontal' ? (
            <BarChart
              data={chartData}
              layout="vertical"
              margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                type="number"
                domain={[0, 100]}
                tick={{ fill: '#64748b', fontSize: 11 }}
                unit="%"
              />
              <YAxis
                dataKey="name"
                type="category"
                width={145}
                tick={{ fill: '#475569', fontSize: 11 }}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#07111e',
                  borderColor: '#1d344e',
                  borderRadius: '0.75rem',
                  fontSize: '12px',
                  color: '#f1f5f9',
                }}
                formatter={(val: number) => [`${val}%`, 'Disease Probability']}
              />
              <Bar dataKey="probability" radius={[0, 6, 6, 0]} barSize={18}>
                {chartData.map((entry, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={riskFill(entry.riskLevel)}
                  />
                ))}
              </Bar>
            </BarChart>
          ) : mode === 'acreage-comparison' ? (
            <BarChart
              data={chartData}
              margin={{ top: 8, right: 16, left: 0, bottom: 8 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="name"
                tick={{ fill: '#64748b', fontSize: 10 }}
                interval={0}
                angle={-12}
                textAnchor="end"
                height={48}
              />
              <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#07111e',
                  borderColor: '#1d344e',
                  borderRadius: '0.75rem',
                  fontSize: '12px',
                  color: '#f1f5f9',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              <Bar
                dataKey="healthy"
                name="Healthy (ac)"
                stackId="acre"
                fill="#10b981"
              />
              <Bar
                dataKey="stressed"
                name="Stressed (ac)"
                stackId="acre"
                fill="#f59e0b"
              />
              <Bar
                dataKey="diseased"
                name="Affected (ac)"
                stackId="acre"
                fill="#ef4444"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          ) : (
            <BarChart
              data={chartData}
              margin={{ top: 8, right: 16, left: 0, bottom: 8 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="name"
                tick={{ fill: '#64748b', fontSize: 10 }}
                interval={0}
                angle={-12}
                textAnchor="end"
                height={48}
              />
              <YAxis domain={[0, 100]} tick={{ fill: '#64748b', fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#07111e',
                  borderColor: '#1d344e',
                  borderRadius: '0.75rem',
                  fontSize: '12px',
                  color: '#f1f5f9',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              <Bar
                dataKey="severity"
                name="Severity Score (%)"
                fill="#f97316"
                radius={[4, 4, 0, 0]}
              />
              <Bar
                dataKey="probability"
                name="Disease Probability (%)"
                fill="#06b6d4"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
};
