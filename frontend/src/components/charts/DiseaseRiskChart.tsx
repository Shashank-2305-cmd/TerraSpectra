import React from 'react';
import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import { RiskDistributionItem } from '../../types/analytics';

interface DiseaseRiskChartProps {
  data: RiskDistributionItem[];
  title?: string;
  subtitle?: string;
}

export const DiseaseRiskChart: React.FC<DiseaseRiskChartProps> = ({
  data,
  title = 'Disease-Risk Distribution',
  subtitle = 'Zone acreage across Low, Moderate, High & Critical tiers (Demo)',
}) => {
  return (
    <div className="terra-card flex flex-col p-4">
      <div className="mb-3">
        <h3 className="text-sm font-bold text-slate-900">{title}</h3>
        <p className="text-xs text-slate-600">{subtitle}</p>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="acreage"
              nameKey="label"
              cx="50%"
              cy="48%"
              innerRadius={52}
              outerRadius={82}
              stroke="#ffffff"
              strokeWidth={2}
              paddingAngle={3}
            >
              {data.map((entry) => (
                <Cell key={entry.level} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                backgroundColor: '#07111e',
                borderColor: '#1d344e',
                borderRadius: '0.75rem',
                fontSize: '12px',
                color: '#f1f5f9',
              }}
              formatter={(value: number, name: string) => [
                `${value} acres`,
                name,
              ]}
            />
            <Legend
              verticalAlign="bottom"
              height={32}
              wrapperStyle={{ fontSize: '11px', color: '#475569' }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
