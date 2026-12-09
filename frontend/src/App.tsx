import { useCallback, useEffect, useMemo, useState } from 'react';
import { DashboardLayout } from './components/layout/DashboardLayout';
import { DEMO_FARMS, DEMO_HEATMAP_POINTS, DEMO_TILE_MARKERS } from './data/mockFarms';
import { useAutoRefresh } from './hooks/useAutoRefresh';
import { CropHealthPage } from './pages/CropHealthPage';
import { DashboardPage } from './pages/DashboardPage';
import { DiseasePredictionPage } from './pages/DiseasePredictionPage';
import { GISMonitoringPage } from './pages/GISMonitoringPage';
import { HistoricalAnalysisPage } from './pages/HistoricalAnalysisPage';
import { ModelPerformancePage } from './pages/ModelPerformancePage';
import { SettingsPage } from './pages/SettingsPage';
import { UploadPage } from './pages/UploadPage';
import {
  BackendHealthStatus,
  checkBackendHealth,
  isDemoModeEnabled,
  setDemoModeEnabled,
} from './services/api';
import { fetchFarms } from './services/farmService';
import { FarmRecord, NavPage } from './types/farm';

export function App() {
  const [activePage, setActivePage] = useState<NavPage>('dashboard');
  const [farms, setFarms] = useState<FarmRecord[]>(DEMO_FARMS);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedRegion, setSelectedRegion] = useState('all');
  const [selectedFarmId, setSelectedFarmId] = useState('all');
  const [dateRange, setDateRange] = useState('30d');

  const [demoMode, setDemoMode] = useState<boolean>(() => isDemoModeEnabled());
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);
  const [refreshIntervalSec, setRefreshIntervalSec] = useState<number>(10);
  const [telemetryTick, setTelemetryTick] = useState<number>(0);
  const [lastUpdated, setLastUpdated] = useState<string>(() =>
    new Date().toLocaleTimeString([], { hour12: false })
  );

  const [backendHealth, setBackendHealth] = useState<BackendHealthStatus>({
    reachable: false,
    status: 'checking',
    checkedAt: new Date().toISOString(),
  });

  const refreshData = useCallback(async () => {
    const [farmsRes, healthRes] = await Promise.all([
      fetchFarms(),
      checkBackendHealth(),
    ]);
    setFarms(farmsRes.data);
    setBackendHealth(healthRes);
    setTelemetryTick((t) => t + 1);
    setLastUpdated(new Date().toLocaleTimeString([], { hour12: false }));
  }, []);

  useEffect(() => {
    void refreshData();
  }, [refreshData, demoMode]);

  useAutoRefresh(autoRefresh, refreshIntervalSec * 1000, () => {
    setTelemetryTick((t) => t + 1);
    setLastUpdated(new Date().toLocaleTimeString([], { hour12: false }));
  });

  const handleDemoModeChange = (enabled: boolean) => {
    setDemoModeEnabled(enabled);
    setDemoMode(enabled);
  };

  const liveFarms = useMemo(() => {
    if (telemetryTick === 0) return farms;
    const phase = telemetryTick % 4;
    const offsets = [0, 0.3, -0.2, 0.1];
    const delta = offsets[phase] ?? 0;

    return farms.map((farm, idx) => {
      const sign = idx % 2 === 0 ? 1 : -1;
      const nextProb = +Math.min(
        99,
        Math.max(1, farm.diseaseProbability + delta * sign)
      ).toFixed(1);
      const nextHealth = +Math.min(
        99,
        Math.max(10, farm.healthIndex - delta * sign * 0.6)
      ).toFixed(1);
      return {
        ...farm,
        diseaseProbability: nextProb,
        healthIndex: nextHealth,
      };
    });
  }, [farms, telemetryTick]);

  const regions = useMemo(
    () => Array.from(new Set(liveFarms.map((f) => f.region))),
    [liveFarms]
  );

  const filteredFarms = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return liveFarms.filter((farm) => {
      if (selectedRegion !== 'all' && farm.region !== selectedRegion) {
        return false;
      }
      if (
        selectedFarmId !== 'all' &&
        activePage !== 'gis' &&
        activePage !== 'prediction' &&
        farm.id !== selectedFarmId
      ) {
        return false;
      }
      if (!q) return true;
      return (
        farm.name.toLowerCase().includes(q) ||
        farm.cropType.toLowerCase().includes(q) ||
        farm.predictedDisease.toLowerCase().includes(q) ||
        farm.region.toLowerCase().includes(q)
      );
    });
  }, [liveFarms, selectedRegion, selectedFarmId, searchQuery, activePage]);

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
        return (
          <DashboardPage
            farms={filteredFarms}
            totalFarmCount={liveFarms.length}
            heatmapPoints={DEMO_HEATMAP_POINTS}
            tileMarkers={DEMO_TILE_MARKERS}
            selectedFarmId={selectedFarmId}
            onSelectFarm={setSelectedFarmId}
            onNavigate={setActivePage}
            demoMode={demoMode}
            autoRefresh={autoRefresh}
            onToggleAutoRefresh={() => setAutoRefresh((a) => !a)}
            lastUpdated={lastUpdated}
            onManualRefresh={() => void refreshData()}
            backendHealth={backendHealth}
            telemetryTick={telemetryTick}
            dateRange={dateRange}
          />
        );
      case 'gis':
        return (
          <GISMonitoringPage
            farms={filteredFarms}
            heatmapPoints={DEMO_HEATMAP_POINTS}
            tileMarkers={DEMO_TILE_MARKERS}
            selectedFarmId={selectedFarmId}
            onSelectFarm={setSelectedFarmId}
            onNavigate={setActivePage}
          />
        );
      case 'prediction':
        return (
          <DiseasePredictionPage
            farms={filteredFarms}
            selectedFarmId={selectedFarmId}
            onSelectFarm={setSelectedFarmId}
          />
        );
      case 'analytics':
        return <CropHealthPage farms={filteredFarms} dateRange={dateRange} />;
      case 'upload':
        return <UploadPage />;
      case 'historical':
        return (
          <HistoricalAnalysisPage
            farms={filteredFarms}
            selectedFarmId={selectedFarmId}
            onSelectFarm={setSelectedFarmId}
          />
        );
      case 'model':
        return <ModelPerformancePage />;
      case 'settings':
        return (
          <SettingsPage
            demoMode={demoMode}
            onChangeDemoMode={handleDemoModeChange}
            autoRefresh={autoRefresh}
            onChangeAutoRefresh={setAutoRefresh}
            refreshIntervalSec={refreshIntervalSec}
            onChangeRefreshIntervalSec={setRefreshIntervalSec}
            backendHealth={backendHealth}
            onTestBackend={async () => {
              const h = await checkBackendHealth();
              setBackendHealth(h);
            }}
          />
        );
    }
  };

  return (
    <DashboardLayout
      activePage={activePage}
      onNavigate={setActivePage}
      searchQuery={searchQuery}
      onSearchChange={setSearchQuery}
      selectedRegion={selectedRegion}
      onRegionChange={(region) => {
        setSelectedRegion(region);
        setSelectedFarmId('all');
      }}
      regions={regions}
      selectedFarmId={selectedFarmId}
      onFarmSelect={setSelectedFarmId}
      farms={farms}
      dateRange={dateRange}
      onDateRangeChange={setDateRange}
      autoRefresh={autoRefresh}
      onToggleAutoRefresh={() => setAutoRefresh((a) => !a)}
      demoMode={demoMode}
      backendReachable={backendHealth.reachable}
    >
      {renderPage()}
    </DashboardLayout>
  );
}

export default App;
