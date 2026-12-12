import { useMemo, useState } from 'react';
import { Home, Play, Power, Thermometer, Zap } from 'lucide-react';
import { DeviceCategory, Room, RoomId, SmartDevice, SmartScene } from '../types/digitap';
import { DeviceCard } from './DeviceCard';

interface HomeControlViewProps {
  homeName: string;
  rooms: Room[];
  devices: SmartDevice[];
  scenes: SmartScene[];
  selectedRoom: RoomId | 'all';
  onSelectRoom: (room: RoomId | 'all') => void;
  searchQuery: string;
  onClearSearch: () => void;
  selectedDeviceId: string | null;
  onSelectDevice: (id: string) => void;
  onTogglePower: (id: string) => void;
  onUpdateDevice: (id: string, patch: Partial<SmartDevice>, logTitle?: string) => void;
  onToggleGang: (deviceId: string, gangId: string) => void;
  onRunScene: (sceneId: string) => void;
  onMasterOffRoom: (roomId?: RoomId) => void;
}

const CATEGORY_FILTERS: { id: 'all' | DeviceCategory; label: string }[] = [
  { id: 'all', label: 'All Appliances' },
  { id: 'fan', label: 'BLDC Fans' },
  { id: 'ac', label: 'Inverter ACs' },
  { id: 'light', label: 'Lighting' },
  { id: 'plug', label: 'Smart Plugs' },
  { id: 'geyser', label: 'Water Heater' },
  { id: 'switchboard', label: 'Switchboards' },
];

export function HomeControlView({
  homeName,
  rooms,
  devices,
  scenes,
  selectedRoom,
  onSelectRoom,
  searchQuery,
  onClearSearch,
  selectedDeviceId,
  onSelectDevice,
  onTogglePower,
  onUpdateDevice,
  onToggleGang,
  onRunScene,
  onMasterOffRoom,
}: HomeControlViewProps) {
  const [categoryFilter, setCategoryFilter] = useState<'all' | DeviceCategory>('all');
  const [heroImgFailed, setHeroImgFailed] = useState(false);

  const activeRoomObj = selectedRoom === 'all' ? undefined : rooms.find((r) => r.id === selectedRoom);

  const scopedDevices = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return devices.filter((dev) => {
      if (selectedRoom !== 'all' && dev.roomId !== selectedRoom) return false;
      if (categoryFilter !== 'all' && dev.category !== categoryFilter) return false;
      if (q) {
        const roomName = rooms.find((r) => r.id === dev.roomId)?.name.toLowerCase() ?? '';
        const match =
          dev.name.toLowerCase().includes(q) ||
          dev.model.toLowerCase().includes(q) ||
          roomName.includes(q);
        if (!match) return false;
      }
      return true;
    });
  }, [devices, selectedRoom, categoryFilter, searchQuery, rooms]);

  const roomDevicesAll = useMemo(
    () => (selectedRoom === 'all' ? devices : devices.filter((d) => d.roomId === selectedRoom)),
    [devices, selectedRoom]
  );

  const activeCount = roomDevicesAll.filter((d) => d.isOn).length;
  const totalWatts = roomDevicesAll.reduce((sum, d) => sum + (d.isOn ? d.watts : 0), 0);
  const avgTemp = activeRoomObj
    ? activeRoomObj.ambientTempC
    : Number((rooms.reduce((s, r) => s + r.ambientTempC, 0) / Math.max(1, rooms.length)).toFixed(1));

  return (
    <div className="space-y-8">
      {/* Architectural Overview Hero Banner */}
      <section className="relative overflow-hidden rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-900 min-h-[210px] flex items-end">
        {!heroImgFailed ? (
          <img
            src="/src/assets/images/smart_home_living_1797080237381.jpg"
            alt="Havells DigiTap smart residence interior"
            referrerPolicy="no-referrer"
            onError={() => setHeroImgFailed(true)}
            className="absolute inset-0 h-full w-full object-cover"
          />
        ) : (
          <div className="absolute inset-0 bg-gradient-to-br from-slate-800 via-slate-900 to-slate-950 flex items-center justify-end pr-12 opacity-40">
            <Home className="h-32 w-32 text-slate-600" />
          </div>
        )}

        <div
          className="absolute inset-0 bg-gradient-to-t from-slate-950/90 via-slate-950/55 to-slate-950/25"
          aria-hidden="true"
        />

        <div className="relative z-10 w-full p-6 sm:p-8 flex flex-col lg:flex-row lg:items-end justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <p className="text-xs font-medium text-slate-300">
              {activeRoomObj ? `${activeRoomObj.floor} · ${homeName}` : homeName}
            </p>
            <h1 className="font-display text-2xl sm:text-3xl font-semibold tracking-tight text-white text-balance">
              {activeRoomObj ? activeRoomObj.name : 'Unified Home Control'}
            </h1>
            <div className="flex flex-wrap items-center gap-x-5 gap-y-1.5 text-sm text-slate-200 pt-1">
              <span className="inline-flex items-center gap-1.5 tabular-nums">
                <Power className="h-4 w-4 text-red-400" />
                {activeCount} of {roomDevicesAll.length} appliances active
              </span>
              <span className="inline-flex items-center gap-1.5 font-mono tabular-nums">
                <Zap className="h-4 w-4 text-amber-400" />
                {totalWatts} W live draw
              </span>
              <span className="inline-flex items-center gap-1.5 font-mono tabular-nums">
                <Thermometer className="h-4 w-4 text-sky-400" />
                {avgTemp}°C ambient
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            {scenes.slice(0, 3).map((scene) => (
              <button
                key={scene.id}
                type="button"
                onClick={() => onRunScene(scene.id)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white/15 hover:bg-white/25 backdrop-blur-sm border border-white/20 text-xs font-medium text-white transition-colors whitespace-nowrap"
              >
                <Play className="h-3.5 w-3.5" />
                <span>{scene.name}</span>
              </button>
            ))}

            {activeCount > 0 && (
              <button
                type="button"
                onClick={() => onMasterOffRoom(selectedRoom === 'all' ? undefined : selectedRoom)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-xs font-medium text-white transition-colors whitespace-nowrap"
              >
                <Power className="h-3.5 w-3.5" />
                <span>{activeRoomObj ? `Off: ${activeRoomObj.name}` : 'All Off'}</span>
              </button>
            )}
          </div>
        </div>
      </section>

      {/* Filter Bar: Rooms + Appliance Categories */}
      <section aria-label="Device Filters" className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-1 p-1 rounded-lg bg-slate-200/70 dark:bg-slate-800/80 overflow-x-auto">
          <button
            type="button"
            onClick={() => onSelectRoom('all')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
              selectedRoom === 'all'
                ? 'bg-white dark:bg-[#131A26] text-slate-900 dark:text-white shadow-xs'
                : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            All Rooms
          </button>
          {rooms.map((room) => (
            <button
              key={room.id}
              type="button"
              onClick={() => onSelectRoom(room.id)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                selectedRoom === room.id
                  ? 'bg-white dark:bg-[#131A26] text-slate-900 dark:text-white shadow-xs'
                  : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              {room.name}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 md:pb-0">
          {CATEGORY_FILTERS.map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => setCategoryFilter(cat.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors whitespace-nowrap shrink-0 ${
                categoryFilter === cat.id
                  ? 'border-red-600 bg-red-600 text-white'
                  : 'border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] text-slate-600 dark:text-slate-300 hover:border-slate-300 dark:hover:border-slate-700'
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>
      </section>

      {/* Connected Appliances Grid */}
      {scopedDevices.length > 0 ? (
        <section
          aria-label="Connected Appliances"
          className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5"
        >
          {scopedDevices.map((device) => (
            <DeviceCard
              key={device.id}
              device={device}
              room={rooms.find((r) => r.id === device.roomId)}
              selected={selectedDeviceId === device.id}
              onSelect={() => onSelectDevice(device.id)}
              onTogglePower={() => onTogglePower(device.id)}
              onUpdateDevice={(patch, logTitle) => onUpdateDevice(device.id, patch, logTitle)}
              onToggleGang={(gangId) => onToggleGang(device.id, gangId)}
            />
          ))}
        </section>
      ) : (
        <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-12 text-center space-y-3">
          <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
            No matching appliances
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
            No Havells smart devices match your current room, category, or search filter.
          </p>
          <button
            type="button"
            onClick={() => {
              onSelectRoom('all');
              setCategoryFilter('all');
              onClearSearch();
            }}
            className="mt-2 inline-flex items-center px-4 py-2 rounded-lg bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-sm font-medium"
          >
            Reset Filters
          </button>
        </section>
      )}
    </div>
  );
}
