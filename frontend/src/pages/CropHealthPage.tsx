import React from 'react';
import { CropHealthAnalytics } from '../components/analytics/CropHealthAnalytics';
import { FarmRecord } from '../types/farm';

interface CropHealthPageProps {
  farms: FarmRecord[];
  dateRange?: string;
}

export const CropHealthPage: React.FC<CropHealthPageProps> = ({
  farms,
  dateRange = '30d',
}) => {
  return <CropHealthAnalytics farms={farms} dateRange={dateRange} />;
};
