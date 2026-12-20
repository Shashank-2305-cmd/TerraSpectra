import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Cpu, Info, Sparkles } from 'lucide-react';
import { DEMO_MODEL_PERFORMANCE } from '../../data/mockAnalytics';

export const ModelPerformance: React.FC = () => {
  const perf = DEMO_MODEL_PERFORMANCE;
  const maxCell = Math.max(...perf.confusionMatrix.matrix.flat());

  return (
    <div className="space-y-6">
      {/* Clear Demo Banner */}
      <div className="terra-card flex flex-wrap items-center justify-between gap-3 border-amber-200 bg-amber-50 p-4">
        <div className="flex items-center gap-3">
          <Info className="h-5 w-5 shrink-0 text-amber-700" />
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-amber-800">
              Sample Evaluation Metrics (Demo Data)
            </div>
            <p className="text-xs text-slate-700">{perf.notes}</p>
          </div>
        </div>
        <span className="terra-pill border-amber-200 bg-amber-50 text-amber-800">
          {perf.primaryModelName}
        </span>
      </div>

      {/* Top Metric Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {[
          { label: 'Accuracy (Demo)', value: `${perf.accuracy}%`, color: 'text-emerald-700' },
          { label: 'Precision (Demo)', value: `${perf.precision}%`, color: 'text-cyan-700' },
          { label: 'Recall (Demo)', value: `${perf.recall}%`, color: 'text-emerald-700' },
          { label: 'F1 Score (Demo)', value: `${perf.f1Score}%`, color: 'text-cyan-700' },
          {
            label: 'Prediction Confidence',
            value: `${perf.predictionConfidence}%`,
            color: 'text-amber-800',
          },
        ].map((item) => (
          <div key={item.label} className="terra-card p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-600">{item.label}</span>
              <Sparkles className="h-3.5 w-3.5 text-slate-500" />
            </div>
            <div className={`mt-2 font-mono text-2xl font-bold ${item.color}`}>
              {item.value}
            </div>
            <div className="mt-1 text-[11px] text-slate-500">
              ROC-AUC: {perf.rocAuc}
            </div>
          </div>
        ))}
      </div>

      {/* Model Comparison Chart & Confusion Matrix */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="terra-card p-5 lg:col-span-7">
          <div className="mb-3 flex items-center gap-2">
            <Cpu className="h-4 w-4 text-emerald-700" />
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Architecture Benchmark Comparison (Demo)
              </h3>
              <p className="text-xs text-slate-600">
                {perf.datasetReference}
              </p>
            </div>
          </div>

          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={perf.comparisons}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="shortName"
                  tick={{ fill: '#475569', fontSize: 11 }}
                />
                <YAxis
                  domain={[70, 100]}
                  tick={{ fill: '#64748b', fontSize: 11 }}
                  unit="%"
                />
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
                  dataKey="accuracy"
                  name="Accuracy (%)"
                  fill="#10b981"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="precision"
                  name="Precision (%)"
                  fill="#06b6d4"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="recall"
                  name="Recall (%)"
                  fill="#38bdf8"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="f1Score"
                  name="F1 Score (%)"
                  fill="#f59e0b"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Confusion Matrix */}
        <div className="terra-card p-5 lg:col-span-5">
          <div className="mb-4">
            <h3 className="text-sm font-bold text-slate-900">
              Confusion Matrix — Hybrid 3D-CNN + ViT (Demo)
            </h3>
            <p className="text-xs text-slate-600">
              Rows: Actual Label • Columns: Predicted Label
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full border-separate border-spacing-1.5 text-center text-xs">
              <thead>
                <tr>
                  <th className="p-1 text-left text-[10px] text-slate-500">
                    Actual \ Pred
                  </th>
                  {perf.confusionMatrix.labels.map((lbl) => (
                    <th
                      key={lbl}
                      className="p-1 text-[10px] font-semibold text-slate-700"
                    >
                      {lbl}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {perf.confusionMatrix.matrix.map((row, rIdx) => (
                  <tr key={perf.confusionMatrix.labels[rIdx]}>
                    <td className="pr-2 text-left text-[11px] font-semibold text-slate-700">
                      {perf.confusionMatrix.labels[rIdx]}
                    </td>
                    {row.map((cell, cIdx) => {
                      const isDiag = rIdx === cIdx;
                      const intensity = Math.max(0.15, cell / maxCell);
                      const bg = isDiag
                        ? `rgba(16, 185, 129, ${0.22 + intensity * 0.65})`
                        : cell > 0
                          ? `rgba(245, 158, 11, ${0.12 + intensity * 0.5})`
                          : 'rgba(241, 245, 249, 0.95)';

                      return (
                        <td
                          key={cIdx}
                          style={{ backgroundColor: bg }}
                          className={`rounded-lg border px-2 py-3 font-mono font-bold ${
                            isDiag
                              ? 'border-emerald-500/50 text-slate-900'
                              : 'border-slate-200 text-slate-800'
                          }`}
                        >
                          {cell}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
