import { Bell, Menu, Moon, Plus, Search, Sun } from 'lucide-react';
import { Room, RoomId, WorkspaceTab } from '../types/digitap';

interface TopBarProps {
  activeTab: WorkspaceTab;
  selectedRoom: RoomId | 'all';
  rooms: Room[];
  searchQuery: string;
  onSearchChange: (q: string) => void;
  darkMode: boolean;
  onToggleTheme: () => void;
  unreadAlertsCount: number;
  onOpenAlerts: () => void;
  onOpenAddDevice: () => void;
  onOpenMobileMenu: () => void;
}

const TAB_TITLES: Record<WorkspaceTab, string> = {
  home: 'Home Control',
  scenes: 'Scenes & Moods',
  automations: 'Automation Rules',
  energy: 'Energy & Usage',
  family: 'Family & Voice',
};

export function TopBar({
  activeTab,
  selectedRoom,
  rooms,
  searchQuery,
  onSearchChange,
  darkMode,
  onToggleTheme,
  unreadAlertsCount,
  onOpenAlerts,
  onOpenAddDevice,
  onOpenMobileMenu,
}: TopBarProps) {
  const roomName =
    selectedRoom === 'all'
      ? 'All Rooms'
      : rooms.find((r) => r.id === selectedRoom)?.name ?? 'All Rooms';

  return (
    <header className="sticky top-0 z-30 h-16 bg-white/95 dark:bg-[#111722]/95 backdrop-blur-sm border-b border-slate-200 dark:border-slate-800/90 px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-6">
      {/* Left Zone: Breadcrumb Trail */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="lg:hidden p-2 -ml-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <Menu className="h-5 w-5" />
        </button>

        <nav aria-label="Breadcrumb" className="flex items-center gap-2 text-sm min-w-0">
          <span className="font-medium text-slate-400 dark:text-slate-500 whitespace-nowrap shrink-0">
            DigiTap
          </span>
          <span aria-hidden="true" className="text-slate-300 dark:text-slate-700">
            /
          </span>
          <span className="font-semibold text-slate-900 dark:text-white whitespace-nowrap shrink-0">
            {TAB_TITLES[activeTab]}
          </span>
          {activeTab === 'home' && (
            <>
              <span aria-hidden="true" className="text-slate-300 dark:text-slate-700 hidden sm:inline">
                /
              </span>
              <span className="text-slate-600 dark:text-slate-300 truncate hidden sm:inline">
                {roomName}
              </span>
            </>
          )}
        </nav>
      </div>

      {/* Right Zone: Search + Functional Controls + Primary Action */}
      <div className="flex items-center gap-2.5 shrink-0">
        <div className="relative hidden md:block w-56 lg:w-64">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Filter devices or rules..."
            aria-label="Filter devices or rules"
            className="w-full h-9 pl-9 pr-3 rounded-lg bg-slate-100/80 dark:bg-slate-800/70 border border-transparent focus:border-slate-300 dark:focus:border-slate-600 focus:bg-white dark:focus:bg-slate-900 text-sm text-slate-900 dark:text-slate-100 placeholder:text-slate-400 focus:outline-none transition-colors"
          />
        </div>

        <button
          type="button"
          onClick={onToggleTheme}
          aria-label={darkMode ? 'Switch to light theme' : 'Switch to dark theme'}
          className="h-9 w-9 flex items-center justify-center rounded-lg border border-slate-200 dark:border-slate-700/80 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors shrink-0"
        >
          {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={onOpenAlerts}
          aria-label="Open activity notifications"
          className="relative h-9 px-3 flex items-center gap-2 rounded-lg border border-slate-200 dark:border-slate-700/80 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors whitespace-nowrap shrink-0"
        >
          <Bell className="h-4 w-4" />
          <span className="hidden sm:inline">Activity</span>
          {unreadAlertsCount > 0 && (
            <span className="font-mono text-xs tabular-nums text-red-600 dark:text-red-400 font-semibold">
              {unreadAlertsCount}
            </span>
          )}
        </button>

        <button
          type="button"
          onClick={onOpenAddDevice}
          className="h-9 px-4 flex items-center gap-2 rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-medium transition-colors whitespace-nowrap shrink-0"
        >
          <Plus className="h-4 w-4 shrink-0" />
          <span>Add Device</span>
        </button>
      </div>
    </header>
  );
}
