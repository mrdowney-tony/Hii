import {
  AirVent,
  Droplets,
  Fan,
  LayoutGrid,
  Lightbulb,
  Minus,
  PlugZap,
  Plus,
  Power,
  SlidersHorizontal,
} from 'lucide-react';
import { Room, SmartDevice } from '../types/digitap';

interface DeviceCardProps {
  device: SmartDevice;
  room?: Room;
  selected: boolean;
  onSelect: () => void;
  onTogglePower: () => void;
  onUpdateDevice: (patch: Partial<SmartDevice>, logTitle?: string) => void;
  onToggleGang: (gangId: string) => void;
}

function getCategoryIcon(category: SmartDevice['category']) {
  switch (category) {
    case 'fan':
      return Fan;
    case 'ac':
      return AirVent;
    case 'light':
      return Lightbulb;
    case 'plug':
      return PlugZap;
    case 'geyser':
      return Droplets;
    case 'switchboard':
      return LayoutGrid;
  }
}

export function DeviceCard({
  device,
  room,
  selected,
  onSelect,
  onTogglePower,
  onUpdateDevice,
  onToggleGang,
}: DeviceCardProps) {
  const Icon = getCategoryIcon(device.category);

  return (
    <article
      className={`group rounded-xl bg-white dark:bg-[#131A26] border transition-colors p-5 flex flex-col justify-between gap-4 ${
        selected
          ? 'border-red-600 dark:border-red-500 ring-1 ring-red-600/20'
          : 'border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
      }`}
    >
      {/* Top Row: Identity + Power Button */}
      <div className="flex items-start justify-between gap-3">
        <button
          type="button"
          onClick={onSelect}
          className="flex items-start gap-3.5 text-left min-w-0 flex-1 focus-visible:outline-2 focus-visible:outline-red-600 rounded-md"
        >
          <span
            className={`h-10 w-10 rounded-lg flex items-center justify-center shrink-0 transition-colors ${
              device.isOn
                ? 'bg-red-600/10 text-red-600 dark:bg-red-500/15 dark:text-red-400'
                : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400'
            }`}
          >
            <Icon className="h-5 w-5" />
          </span>

          <div className="min-w-0">
            <h3 className="text-base font-semibold text-slate-900 dark:text-white truncate">
              {device.name}
            </h3>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400 truncate">
              {room?.name ?? 'Home'} · {device.connectivity} ·{' '}
              <span className="font-mono tabular-nums">
                {device.isOn ? `${device.watts} W` : 'Standby'}
              </span>
            </p>
          </div>
        </button>

        <button
          type="button"
          onClick={onTogglePower}
          aria-pressed={device.isOn}
          aria-label={`Turn ${device.name} ${device.isOn ? 'off' : 'on'}`}
          className={`h-9 w-9 rounded-lg flex items-center justify-center shrink-0 transition-colors ${
            device.isOn
              ? 'bg-red-600 text-white hover:bg-red-700'
              : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700'
          }`}
        >
          <Power className="h-4 w-4" />
        </button>
      </div>

      {/* Category-Specific Direct Hardware Control */}
      <div className="pt-3 border-t border-slate-100 dark:border-slate-800/80">
        {device.category === 'fan' && (
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
              Speed {device.fanSpeed ?? 3}/6
            </span>
            <div className="flex items-center gap-1">
              {[1, 2, 3, 4, 5, 6].map((step) => {
                const active = device.isOn && (device.fanSpeed ?? 3) >= step;
                return (
                  <button
                    key={step}
                    type="button"
                    onClick={() =>
                      onUpdateDevice(
                        { isOn: true, fanSpeed: step },
                        `${device.name} speed set to ${step}`
                      )
                    }
                    aria-label={`Set fan speed ${step}`}
                    className={`h-7 w-7 rounded-md text-xs font-mono tabular-nums font-medium transition-colors ${
                      active
                        ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700'
                    }`}
                  >
                    {step}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {device.category === 'ac' && (
          <div className="flex items-center justify-between gap-3">
            <div className="text-xs text-slate-500 dark:text-slate-400">
              <span>{device.acMode ?? 'Cool'}</span>
              <span aria-hidden="true"> · </span>
              <span>Fan {device.acFanSpeed ?? 'Auto'}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => {
                  const next = Math.max(16, (device.targetTempC ?? 24) - 1);
                  onUpdateDevice({ isOn: true, targetTempC: next }, `${device.name} set to ${next}°C`);
                }}
                aria-label="Decrease target temperature"
                className="h-8 w-8 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-700 flex items-center justify-center"
              >
                <Minus className="h-3.5 w-3.5" />
              </button>
              <span className="w-12 text-center font-mono text-sm font-semibold tabular-nums text-slate-900 dark:text-white">
                {device.targetTempC ?? 24}°C
              </span>
              <button
                type="button"
                onClick={() => {
                  const next = Math.min(30, (device.targetTempC ?? 24) + 1);
                  onUpdateDevice({ isOn: true, targetTempC: next }, `${device.name} set to ${next}°C`);
                }}
                aria-label="Increase target temperature"
                className="h-8 w-8 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-700 flex items-center justify-center"
              >
                <Plus className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}

        {device.category === 'light' && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-500 dark:text-slate-400">
                Brightness · {device.colorTempK ?? 3200}K
                {device.circadianSync ? ' · Circadian' : ''}
              </span>
              <span className="font-mono tabular-nums font-medium text-slate-900 dark:text-slate-100">
                {device.isOn ? `${device.brightness ?? 75}%` : '0%'}
              </span>
            </div>
            <input
              type="range"
              min={5}
              max={100}
              value={device.brightness ?? 75}
              onChange={(e) =>
                onUpdateDevice({ isOn: true, brightness: Number(e.target.value) })
              }
              aria-label={`${device.name} brightness`}
              className="digitap-range w-full bg-slate-200 dark:bg-slate-700"
            />
          </div>
        )}

        {(device.category === 'plug' || device.category === 'geyser') && (
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-500 dark:text-slate-400">
              {device.category === 'geyser'
                ? `Water ${device.waterCurrentC ?? 40}°C → ${device.waterTargetC ?? 55}°C`
                : `Line ${device.voltageV?.toFixed(0) ?? 230} V · ${device.currentA?.toFixed(2) ?? '0.00'} A`}
            </span>
            <span className="font-mono tabular-nums font-medium text-slate-900 dark:text-slate-100">
              {device.todayKwh.toFixed(2)} kWh today
            </span>
          </div>
        )}

        {device.category === 'switchboard' && device.gangs && (
          <div className="grid grid-cols-2 gap-1.5">
            {device.gangs.map((gang) => (
              <button
                key={gang.id}
                type="button"
                onClick={() => onToggleGang(gang.id)}
                className={`px-2.5 py-1.5 rounded-md text-xs font-medium text-left truncate transition-colors ${
                  gang.isOn
                    ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700'
                }`}
              >
                {gang.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Footer Strip: Model & Configure Button */}
      <div className="flex items-center justify-between pt-1 text-xs text-slate-500 dark:text-slate-400">
        <span className="truncate">{device.model}</span>
        <button
          type="button"
          onClick={onSelect}
          className="inline-flex items-center gap-1.5 font-medium text-slate-700 dark:text-slate-200 hover:text-red-600 dark:hover:text-red-400 whitespace-nowrap shrink-0"
        >
          <SlidersHorizontal className="h-3.5 w-3.5" />
          <span>Controls</span>
        </button>
      </div>
    </article>
  );
}
