import React from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { HistoricalSnapshot } from '../../types/analytics';

interface HistoricalTrendChartProps {
  snapshots: HistoricalSnapshot[];
  activeStepIndex?: number;
  title?: string;
  subtitle?: string;
}

export const HistoricalTrendChart: React.FC<HistoricalTrendChartProps> = ({
  snapshots,
  activeStepIndex,
  title = 'Crop Health & Disease Progression Trend',
  subtitle = '8-week seasonal spectral health index vs disease risk score (Demo)',
}) => {
  const activeDate =
    activeStepIndex !== undefined ? snapshots[activeStepIndex]?.label : undefined;

  return (
    <div className="terra-card flex flex-col p-4">
      <div className="mb-3">
        <h3 className="text-sm font-bold text-slate-900">{title}</h3>
        <p className="text-xs text-slate-600">{subtitle}</p>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={snapshots}
            margin={{ top: 10, right: 18, left: 0, bottom: 8 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis
              dataKey="label"
              tick={{ fill: '#64748b', fontSize: 10 }}
              interval={0}
              angle={-12}
              textAnchor="end"
              height={46}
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
            {activeDate && (
              <ReferenceLine
                x={activeDate}
                stroke="#06b6d4"
                strokeDasharray="4 4"
                strokeWidth={2}
              />
            )}
            <Line
              type="monotone"
              dataKey="averageHealthIndex"
              name="Avg Crop Health Index"
              stroke="#10b981"
              strokeWidth={2.5}
              dot={{ r: 3.5, fill: '#10b981' }}
              activeDot={{ r: 6 }}
            />
            <Line
              type="monotone"
              dataKey="diseaseRiskScore"
              name="Mean Disease Risk (%)"
              stroke="#f59e0b"
              strokeWidth={2.5}
              dot={{ r: 3.5, fill: '#f59e0b' }}
              activeDot={{ r: 6 }}
            />
            <Line
              type="monotone"
              dataKey="diseasedPercentage"
              name="Affected Area (%)"
              stroke="#ef4444"
              strokeWidth={2}
              strokeDasharray="4 3"
              dot={{ r: 3, fill: '#ef4444' }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
