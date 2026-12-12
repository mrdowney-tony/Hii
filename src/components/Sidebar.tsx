import React from 'react';
import {
  Activity,
  Home,
  Layers,
  Power,
  Sliders,
  Users,
  X,
} from 'lucide-react';
import { Room, RoomId, SmartDevice, WorkspaceTab } from '../types/digitap';

interface SidebarProps {
  activeTab: WorkspaceTab;
  onSelectTab: (tab: WorkspaceTab) => void;
  selectedRoom: RoomId | 'all';
  onSelectRoom: (room: RoomId | 'all') => void;
  rooms: Room[];
  devices: SmartDevice[];
  homeName: string;
  onMasterOff: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const NAV_ITEMS: { id: WorkspaceTab; label: string; icon: React.FC<{ className?: string }> }[] = [
  { id: 'home', label: 'Home Control', icon: Home },
  { id: 'scenes', label: 'Scenes & Moods', icon: Layers },
  { id: 'automations', label: 'Automation Rules', icon: Sliders },
  { id: 'energy', label: 'Energy & Usage', icon: Activity },
  { id: 'family', label: 'Family & Voice', icon: Users },
];

export function Sidebar({
  activeTab,
  onSelectTab,
  selectedRoom,
  onSelectRoom,
  rooms,
  devices,
  homeName,
  onMasterOff,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const activeCount = devices.filter((d) => d.isOn).length;
  const totalWatts = devices.reduce((sum, d) => sum + (d.isOn ? d.watts : 0), 0);

  const sidebarBody = (
    <div className="flex h-full flex-col justify-between bg-white dark:bg-[#111722] border-r border-slate-200 dark:border-slate-800/90 px-4 py-5 select-none">
      <div className="space-y-6">
        {/* Brand Wordmark */}
        <div className="flex items-center justify-between px-2">
          <button
            type="button"
            onClick={() => {
              onSelectTab('home');
              onSelectRoom('all');
              onCloseMobile();
            }}
            className="flex items-center gap-2.5 text-left focus-visible:outline-2 focus-visible:outline-red-600 rounded-md"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-red-600 text-white font-display font-bold text-sm tracking-tight">
              D
            </span>
            <span className="font-display text-lg font-bold tracking-tight text-slate-900 dark:text-white whitespace-nowrap">
              DigiTap
            </span>
          </button>

          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="lg:hidden p-1.5 rounded-md text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Household Summary Line */}
        <div className="px-2 pb-4 border-b border-slate-100 dark:border-slate-800/80">
          <p className="text-xs font-medium text-slate-900 dark:text-slate-100 truncate">
            {homeName}
          </p>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 tabular-nums">
            {activeCount} of {devices.length} active · {totalWatts} W live
          </p>
        </div>

        {/* Primary Workspace Navigation */}
        <nav aria-label="Primary Workspace" className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onSelectTab(item.id);
                  onCloseMobile();
                }}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
                  isActive
                    ? 'bg-red-600 text-white'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Room Quick-Filter */}
        <div className="pt-2 border-t border-slate-100 dark:border-slate-800/80">
          <p className="px-3 mb-2 text-xs font-medium text-slate-400 dark:text-slate-500">
            Rooms
          </p>
          <div className="space-y-0.5">
            <button
              type="button"
              onClick={() => {
                onSelectTab('home');
                onSelectRoom('all');
                onCloseMobile();
              }}
              className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
                activeTab === 'home' && selectedRoom === 'all'
                  ? 'bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-white font-medium'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/40'
              }`}
            >
              <span className="truncate">All Rooms</span>
              <span className="text-xs font-mono tabular-nums text-slate-500 dark:text-slate-400">
                {activeCount}/{devices.length}
              </span>
            </button>

            {rooms.map((room) => {
              const roomDevices = devices.filter((d) => d.roomId === room.id);
              const roomActive = roomDevices.filter((d) => d.isOn).length;
              const isSelected = activeTab === 'home' && selectedRoom === room.id;

              return (
                <button
                  key={room.id}
                  type="button"
                  onClick={() => {
                    onSelectTab('home');
                    onSelectRoom(room.id);
                    onCloseMobile();
                  }}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
                    isSelected
                      ? 'bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-white font-medium'
                      : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/40'
                  }`}
                >
                  <span className="truncate">{room.name}</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 dark:text-slate-400">
                    {roomActive}/{roomDevices.length}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Master Off Action */}
      <div className="pt-4 border-t border-slate-100 dark:border-slate-800/80">
        <button
          type="button"
          onClick={onMasterOff}
          disabled={activeCount === 0}
          className="w-full flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-red-50 hover:border-red-200 hover:text-red-700 dark:hover:bg-red-950/40 dark:hover:border-red-900/60 dark:hover:text-red-400 disabled:opacity-45 disabled:pointer-events-none transition-colors whitespace-nowrap"
        >
          <Power className="h-4 w-4 shrink-0" />
          <span>Turn All Devices Off</span>
        </button>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block w-64 shrink-0 h-screen sticky top-0">
        {sidebarBody}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-950/50"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative w-72 max-w-[85vw] h-full z-10">
            {sidebarBody}
          </div>
        </div>
      )}
    </>
  );
}
