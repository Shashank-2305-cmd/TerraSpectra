import React from 'react';
import { HistoricalTimeline } from '../components/analytics/HistoricalTimeline';
import { FarmRecord } from '../types/farm';

interface HistoricalAnalysisPageProps {
  farms: FarmRecord[];
  selectedFarmId: string;
  onSelectFarm: (farmId: string) => void;
}

export const HistoricalAnalysisPage: React.FC<HistoricalAnalysisPageProps> = ({
  farms,
  selectedFarmId,
  onSelectFarm,
}) => {
  return (
    <HistoricalTimeline
      farms={farms}
      selectedFarmId={selectedFarmId}
      onSelectFarm={onSelectFarm}
    />
  );
};
