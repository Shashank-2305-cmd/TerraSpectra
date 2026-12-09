import React, { useState } from 'react';
import { FarmRecord, NavPage } from '../../types/farm';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';

interface DashboardLayoutProps {
  activePage: NavPage;
  onNavigate: (page: NavPage) => void;
  searchQuery: string;
  onSearchChange: (value: string) => void;
  selectedRegion: string;
  onRegionChange: (region: string) => void;
  regions: string[];
  selectedFarmId: string;
  onFarmSelect: (farmId: string) => void;
  farms: FarmRecord[];
  dateRange: string;
  onDateRangeChange: (range: string) => void;
  autoRefresh: boolean;
  onToggleAutoRefresh: () => void;
  demoMode: boolean;
  backendReachable: boolean;
  children: React.ReactNode;
}

export const DashboardLayout: React.FC<DashboardLayoutProps> = ({
  activePage,
  onNavigate,
  searchQuery,
  onSearchChange,
  selectedRegion,
  onRegionChange,
  regions,
  selectedFarmId,
  onFarmSelect,
  farms,
  dateRange,
  onDateRangeChange,
  autoRefresh,
  onToggleAutoRefresh,
  demoMode,
  backendReachable,
  children,
}) => {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const alertCount = farms.filter(
    (f) => f.riskLevel === 'critical' || f.riskLevel === 'high'
  ).length;

  return (
    <div className="flex min-h-screen bg-[#060d17] text-slate-100">
      <Sidebar
        activePage={activePage}
        onNavigate={onNavigate}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        alertCount={alertCount}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar
          activePage={activePage}
          searchQuery={searchQuery}
          onSearchChange={onSearchChange}
          selectedRegion={selectedRegion}
          onRegionChange={onRegionChange}
          regions={regions}
          selectedFarmId={selectedFarmId}
          onFarmSelect={onFarmSelect}
          farms={farms}
          dateRange={dateRange}
          onDateRangeChange={onDateRangeChange}
          autoRefresh={autoRefresh}
          onToggleAutoRefresh={onToggleAutoRefresh}
          demoMode={demoMode}
          backendReachable={backendReachable}
          onOpenMobileMenu={() => setMobileOpen(true)}
          onNavigate={onNavigate}
        />

        <main className="flex-1 overflow-x-hidden p-4 lg:p-6">
          <div className="mx-auto max-w-[1600px] space-y-6">{children}</div>
        </main>
      </div>
    </div>
  );
};
