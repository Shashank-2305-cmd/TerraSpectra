import React from 'react';
import {
  Activity,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Cpu,
  History,
  LayoutDashboard,
  Map as MapIcon,
  Radar,
  Settings,
  UploadCloud,
  X,
} from 'lucide-react';
import { NavPage } from '../../types/farm';

interface SidebarProps {
  activePage: NavPage;
  onNavigate: (page: NavPage) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  alertCount: number;
}

interface NavItem {
  id: NavPage;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onNavigate,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
  alertCount,
}) => {
  const navItems: NavItem[] = [
    { id: 'dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
    { id: 'gis', label: 'GIS Monitoring', icon: MapIcon, badge: 'DEMO' },
    {
      id: 'prediction',
      label: 'Disease Prediction',
      icon: Radar,
      badge: alertCount > 0 ? String(alertCount) : undefined,
    },
    { id: 'analytics', label: 'Crop Health Analytics', icon: BarChart3 },
    { id: 'upload', label: 'Hyperspectral Upload', icon: UploadCloud },
    { id: 'historical', label: 'Historical Analysis', icon: History },
    { id: 'model', label: 'Model Performance', icon: Cpu },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  const handleSelect = (page: NavPage) => {
    onNavigate(page);
    onCloseMobile();
  };

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/65 backdrop-blur-sm lg:hidden"
          onClick={onCloseMobile}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex flex-col border-r border-slate-200 bg-white backdrop-blur-xl transition-all duration-300 ease-in-out lg:static lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        } ${collapsed ? 'lg:w-20' : 'lg:w-64'} w-64`}
      >
        {/* Brand Header */}
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-4">
          <button
            type="button"
            onClick={() => handleSelect('dashboard')}
            className="flex items-center gap-3 overflow-hidden text-left focus:outline-none"
          >
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-400 via-emerald-500 to-cyan-500 shadow-glow">
              <svg
                viewBox="0 0 24 24"
                className="h-6 w-6 text-[#041019]"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.1"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M12 21V9" />
                <path d="M12 9c4.5-6 9-4 9 1-4 4-9 1-9-1Z" />
                <path d="M12 13c-4.5-5-9-3-9 2 4 3 9 0 9-2Z" />
                <circle cx="12" cy="5" r="1.5" fill="currentColor" />
              </svg>
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="truncate text-base font-bold tracking-tight text-slate-900">
                    TerraSpectra
                  </span>
                </div>
                <p className="truncate text-[11px] font-medium text-emerald-700">
                  Hyperspectral Ag-Intel
                </p>
              </div>
            )}
          </button>

          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 space-y-1.5 overflow-y-auto px-3 py-4">
          {!collapsed && (
            <div className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              Platform Modules
            </div>
          )}

          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleSelect(item.id)}
                title={collapsed ? item.label : undefined}
                className={`group flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                  isActive
                    ? 'bg-gradient-to-r from-emerald-500/20 via-emerald-500/10 to-cyan-500/10 text-emerald-700 ring-1 ring-emerald-500/40 shadow-glow'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                <div className="flex items-center gap-3 overflow-hidden">
                  <Icon
                    className={`h-5 w-5 shrink-0 transition-colors ${
                      isActive
                        ? 'text-emerald-700'
                        : 'text-slate-500 group-hover:text-cyan-700'
                    }`}
                  />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </div>

                {!collapsed && item.badge && (
                  <span
                    className={`ml-2 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      item.badge === 'LIVE'
                        ? 'bg-emerald-500/20 text-emerald-700 border border-emerald-500/30'
                        : 'bg-amber-500/20 text-amber-800 border border-amber-500/30'
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Bottom Status + Collapse Toggle */}
        <div className="border-t border-slate-200 p-3 space-y-2">
          {!collapsed && (
            <div className="rounded-xl border border-emerald-500/20 bg-emerald-50 p-3">
              <div className="flex items-center gap-2 text-xs font-semibold text-emerald-700">
                <Activity className="h-3.5 w-3.5 animate-pulse text-emerald-700" />
                <span>ML Inference Pending</span>
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
                The prediction API is connected, but validated model inference is not yet available.
              </p>
            </div>
          )}

          <button
            type="button"
            onClick={onToggleCollapse}
            className="hidden w-full items-center justify-center gap-2 rounded-xl border border-slate-200 bg-slate-50 py-2 text-xs font-medium text-slate-600 transition hover:border-emerald-500/40 hover:text-slate-900 lg:flex"
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <>
                <ChevronLeft className="h-4 w-4" />
                <span>Collapse Sidebar</span>
              </>
            )}
          </button>
        </div>
      </aside>
    </>
  );
};
