import { RiskLevel, ZoneStatus } from '../types/farm';

export function formatNumber(value: number, decimals = 0): string {
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

export function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  const val = bytes / Math.pow(1024, idx);
  return `${val.toFixed(idx === 0 ? 0 : 2)} ${units[idx]}`;
}

export function formatLiveTimestamp(date: Date): string {
  return date.toLocaleString('en-US', {
    month: 'short',
    day: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });
}

export function getRiskLabel(risk: RiskLevel): string {
  switch (risk) {
    case 'low':
      return 'Low Risk';
    case 'moderate':
      return 'Moderate Risk';
    case 'high':
      return 'High Risk';
    case 'critical':
      return 'Critical Risk';
  }
}

export function getRiskBadgeClasses(risk: RiskLevel): string {
  switch (risk) {
    case 'low':
      return 'bg-emerald-50 text-emerald-800 border-emerald-200';
    case 'moderate':
      return 'bg-amber-50 text-amber-800 border-amber-200';
    case 'high':
      return 'bg-orange-50 text-orange-800 border-orange-200';
    case 'critical':
      return 'bg-rose-50 text-rose-800 border-rose-200';
  }
}

export function getZoneStatusColor(status: ZoneStatus): [number, number, number, number] {
  switch (status) {
    case 'healthy':
      return [16, 185, 129, 145];
    case 'stressed':
      return [245, 158, 11, 165];
    case 'diseased':
      return [239, 68, 68, 185];
  }
}

export function getRiskColorRGBA(risk: RiskLevel): [number, number, number, number] {
  switch (risk) {
    case 'low':
      return [16, 185, 129, 210];
    case 'moderate':
      return [250, 204, 21, 220];
    case 'high':
      return [249, 115, 22, 230];
    case 'critical':
      return [239, 68, 68, 240];
  }
}
