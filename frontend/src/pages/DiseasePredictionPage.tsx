import React from 'react';
import { DiseasePredictionPanel } from '../components/analytics/DiseasePredictionPanel';
import { FarmRecord } from '../types/farm';

interface DiseasePredictionPageProps {
  farms: FarmRecord[];
  selectedFarmId: string;
  onSelectFarm: (farmId: string) => void;
}

export const DiseasePredictionPage: React.FC<DiseasePredictionPageProps> = ({
  farms,
  selectedFarmId,
  onSelectFarm,
}) => {
  return (
    <DiseasePredictionPanel
      farms={farms}
      selectedFarmId={selectedFarmId}
      onSelectFarm={onSelectFarm}
    />
  );
};
