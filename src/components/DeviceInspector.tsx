import { Minus, Plus, Power, Trash2, Wifi, X } from 'lucide-react';
import { AcFanSpeed, AcMode, Room, SmartDevice } from '../types/digitap';

interface DeviceInspectorProps {
  device: SmartDevice | null;
  rooms: Room[];
  onClose: () => void;
  onTogglePower: () => void;
  onUpdateDevice: (patch: Partial<SmartDevice>, logTitle?: string) => void;
  onToggleGang: (gangId: string) => void;
  onRemoveDevice: () => void;
}

const AC_MODES: AcMode[] = ['Cool', 'Eco', 'Dry', 'Fan', 'Auto'];
const AC_FAN_SPEEDS: AcFanSpeed[] = ['Auto', 'Low', 'Med', 'High'];
const LIGHT_COLORS = ['#FFF6E8', '#FFBA75', '#FF7A59', '#6EE7B7', '#60A5FA', '#C084FC'];
const TIMERS = [0, 1, 2, 4, 8];

export function DeviceInspector({
  device,
  rooms,
  onClose,
  onTogglePower,
  onUpdateDevice,
  onToggleGang,
  onRemoveDevice,
}: DeviceInspectorProps) {
  if (!device) return null;

  return (
    <aside
      aria-label="Device Hardware Inspector"
      className="fixed inset-y-0 right-0 z-40 w-full max-w-md bg-white dark:bg-[#131A26] border-l border-slate-200 dark:border-slate-800 shadow-xl flex flex-col"
    >
      {/* Header */}
      <div className="px-6 py-5 border-b border-slate-200 dark:border-slate-800 flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
            {device.model} · Firmware {device.firmware}
          </p>
          <h2 className="mt-1 font-display text-xl font-semibold text-slate-900 dark:text-white truncate">
            {device.name}
          </h2>
        </div>

        <button
          type="button"
          onClick={onClose}
          aria-label="Close device controls"
          className="p-2 rounded-lg text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* Scrollable Control Surface */}
      <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6">
        {/* Power & Live Telemetry */}
        <div className="flex items-center justify-between gap-4 pb-6 border-b border-slate-100 dark:border-slate-800/80">
          <div>
            <p className="text-xs text-slate-500 dark:text-slate-400">Operating State</p>
            <p className="mt-1 text-base font-semibold text-slate-900 dark:text-white tabular-nums">
              {device.isOn ? `Active · ${device.watts} W` : 'Standby · 0 W'}
            </p>
          </div>
          <button
            type="button"
            onClick={onTogglePower}
            className={`px-4 py-2.5 rounded-lg text-sm font-medium inline-flex items-center gap-2 transition-colors whitespace-nowrap ${
              device.isOn
                ? 'bg-red-600 text-white hover:bg-red-700'
                : 'bg-slate-900 text-white dark:bg-white dark:text-slate-900 hover:opacity-90'
            }`}
          >
            <Power className="h-4 w-4" />
            <span>{device.isOn ? 'Power Off' : 'Power On'}</span>
          </button>
        </div>

        {/* FAN CONTROLS */}
        {device.category === 'fan' && (
          <div className="space-y-5">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium text-slate-900 dark:text-white">
                  BLDC Speed Step
                </span>
                <span className="font-mono text-sm tabular-nums text-slate-500 dark:text-slate-400">
                  Step {device.fanSpeed ?? 3} of 6
                </span>
              </div>
              <div className="grid grid-cols-6 gap-2">
                {[1, 2, 3, 4, 5, 6].map((step) => (
                  <button
                    key={step}
                    type="button"
                    onClick={() =>
                      onUpdateDevice(
                        { isOn: true, fanSpeed: step },
                        `${device.name} speed set to ${step}`
                      )
                    }
                    className={`h-10 rounded-lg font-mono text-sm font-semibold tabular-nums transition-colors ${
                      (device.fanSpeed ?? 3) === step && device.isOn
                        ? 'bg-red-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-700'
                    }`}
                  >
                    {step}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => onUpdateDevice({ breezeMode: !device.breezeMode })}
                className={`p-3 rounded-lg border text-left transition-colors ${
                  device.breezeMode
                    ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 text-red-700 dark:text-red-300'
                    : 'border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
                }`}
              >
                <p className="text-sm font-medium">Breeze Mode</p>
                <p className="text-xs opacity-75 mt-0.5">
                  {device.breezeMode ? 'Natural oscillation' : 'Constant speed'}
                </p>
              </button>

              <button
                type="button"
                onClick={() => onUpdateDevice({ reverseMode: !device.reverseMode })}
                className={`p-3 rounded-lg border text-left transition-colors ${
                  device.reverseMode
                    ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 text-red-700 dark:text-red-300'
                    : 'border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
                }`}
              >
                <p className="text-sm font-medium">Reverse Circulation</p>
                <p className="text-xs opacity-75 mt-0.5">
                  {device.reverseMode ? 'Winter updraft' : 'Summer downdraft'}
                </p>
              </button>
            </div>
          </div>
        )}

        {/* AC CONTROLS */}
        {device.category === 'ac' && (
          <div className="space-y-5">
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <div>
                <p className="text-xs text-slate-500 dark:text-slate-400">Target Temperature</p>
                <p className="mt-1 font-mono text-3xl font-semibold tabular-nums text-slate-900 dark:text-white">
                  {device.targetTempC ?? 24}°C
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    const next = Math.max(16, (device.targetTempC ?? 24) - 1);
                    onUpdateDevice({ isOn: true, targetTempC: next }, `${device.name} set to ${next}°C`);
                  }}
                  aria-label="Decrease AC temperature"
                  className="h-10 w-10 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 flex items-center justify-center hover:bg-slate-100 dark:hover:bg-slate-700"
                >
                  <Minus className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => {
                    const next = Math.min(30, (device.targetTempC ?? 24) + 1);
                    onUpdateDevice({ isOn: true, targetTempC: next }, `${device.name} set to ${next}°C`);
                  }}
                  aria-label="Increase AC temperature"
                  className="h-10 w-10 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 flex items-center justify-center hover:bg-slate-100 dark:hover:bg-slate-700"
                >
                  <Plus className="h-4 w-4" />
                </button>
              </div>
            </div>

            <div>
              <p className="text-sm font-medium text-slate-900 dark:text-white mb-2">Climate Mode</p>
              <div className="grid grid-cols-5 gap-1.5">
                {AC_MODES.map((mode) => (
                  <button
                    key={mode}
                    type="button"
                    onClick={() => onUpdateDevice({ isOn: true, acMode: mode }, `${device.name} switched to ${mode}`)}
                    className={`py-2 rounded-lg text-xs font-medium transition-colors ${
                      device.acMode === mode
                        ? 'bg-red-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
                    }`}
                  >
                    {mode}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <p className="text-sm font-medium text-slate-900 dark:text-white mb-2">Indoor Blower</p>
              <div className="grid grid-cols-4 gap-1.5">
                {AC_FAN_SPEEDS.map((spd) => (
                  <button
                    key={spd}
                    type="button"
                    onClick={() => onUpdateDevice({ acFanSpeed: spd })}
                    className={`py-2 rounded-lg text-xs font-medium transition-colors ${
                      device.acFanSpeed === spd
                        ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
                    }`}
                  >
                    {spd}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => onUpdateDevice({ swing: !device.swing })}
                className={`p-3 rounded-lg border text-left transition-colors ${
                  device.swing
                    ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 text-red-700 dark:text-red-300'
                    : 'border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
                }`}
              >
                <p className="text-sm font-medium">Louver Swing</p>
                <p className="text-xs opacity-75 mt-0.5">{device.swing ? 'Active' : 'Fixed angle'}</p>
              </button>

              <button
                type="button"
                onClick={() => onUpdateDevice({ sleepCurve: !device.sleepCurve })}
                className={`p-3 rounded-lg border text-left transition-colors ${
                  device.sleepCurve
                    ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 text-red-700 dark:text-red-300'
                    : 'border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
                }`}
              >
                <p className="text-sm font-medium">Sleep Curve</p>
                <p className="text-xs opacity-75 mt-0.5">{device.sleepCurve ? '+1°C / 2h ramp' : 'Disabled'}</p>
              </button>
            </div>
          </div>
        )}

        {/* LIGHT CONTROLS */}
        {device.category === 'light' && (
          <div className="space-y-5">
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="font-medium text-slate-900 dark:text-white">Brightness</span>
                <span className="font-mono tabular-nums text-slate-600 dark:text-slate-300">
                  {device.brightness ?? 75}%
                </span>
              </div>
              <input
                type="range"
                min={1}
                max={100}
                value={device.brightness ?? 75}
                onChange={(e) => onUpdateDevice({ isOn: true, brightness: Number(e.target.value) })}
                className="digitap-range w-full bg-slate-200 dark:bg-slate-700"
              />
            </div>

            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="font-medium text-slate-900 dark:text-white">Color Temperature</span>
                <span className="font-mono tabular-nums text-slate-600 dark:text-slate-300">
                  {device.colorTempK ?? 3200}K
                </span>
              </div>
              <input
                type="range"
                min={2700}
                max={6500}
                step={100}
                value={device.colorTempK ?? 3200}
                onChange={(e) => onUpdateDevice({ isOn: true, colorTempK: Number(e.target.value) })}
                className="digitap-range w-full bg-gradient-to-r from-amber-300 via-orange-100 to-sky-200"
              />
            </div>

            <div>
              <p className="text-sm font-medium text-slate-900 dark:text-white mb-2">Ambient Tint</p>
              <div className="flex items-center gap-2.5">
                {LIGHT_COLORS.map((hex) => (
                  <button
                    key={hex}
                    type="button"
                    onClick={() => onUpdateDevice({ isOn: true, colorHex: hex })}
                    aria-label={`Select color ${hex}`}
                    style={{ backgroundColor: hex }}
                    className={`h-8 w-8 rounded-full border-2 transition-transform ${
                      device.colorHex === hex
                        ? 'border-red-600 scale-110'
                        : 'border-slate-300 dark:border-slate-600'
                    }`}
                  />
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => onUpdateDevice({ circadianSync: !device.circadianSync })}
                className={`p-3 rounded-lg border text-left transition-colors ${
                  device.circadianSync
                    ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 text-red-700 dark:text-red-300'
                    : 'border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
                }`}
              >
                <p className="text-sm font-medium">Circadian Rhythm</p>
                <p className="text-xs opacity-75 mt-0.5">
                  {device.circadianSync ? 'Follows daylight curve' : 'Manual spectrum'}
                </p>
              </button>

              <button
                type="button"
                onClick={() => onUpdateDevice({ musicSync: !device.musicSync })}
                className={`p-3 rounded-lg border text-left transition-colors ${
                  device.musicSync
                    ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 text-red-700 dark:text-red-300'
                    : 'border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
                }`}
              >
                <p className="text-sm font-medium">Music Sync</p>
                <p className="text-xs opacity-75 mt-0.5">
                  {device.musicSync ? 'Beat responsive' : 'Off'}
                </p>
              </button>
            </div>
          </div>
        )}

        {/* PLUG & GEYSER CONTROLS */}
        {(device.category === 'plug' || device.category === 'geyser') && (
          <div className="space-y-5">
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800">
                <p className="text-xs text-slate-500 dark:text-slate-400">Voltage</p>
                <p className="mt-1 font-mono text-base font-semibold tabular-nums text-slate-900 dark:text-white">
                  {device.voltageV?.toFixed(1) ?? '230.0'} V
                </p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800">
                <p className="text-xs text-slate-500 dark:text-slate-400">Current</p>
                <p className="mt-1 font-mono text-base font-semibold tabular-nums text-slate-900 dark:text-white">
                  {device.currentA?.toFixed(2) ?? '0.00'} A
                </p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800">
                <p className="text-xs text-slate-500 dark:text-slate-400">Today</p>
                <p className="mt-1 font-mono text-base font-semibold tabular-nums text-slate-900 dark:text-white">
                  {device.todayKwh.toFixed(2)} kWh
                </p>
              </div>
            </div>

            {device.category === 'geyser' && (
              <div>
                <div className="flex justify-between text-sm mb-2">
                  <span className="font-medium text-slate-900 dark:text-white">
                    Target Water Temperature
                  </span>
                  <span className="font-mono tabular-nums text-slate-600 dark:text-slate-300">
                    {device.waterTargetC ?? 55}°C (Current {device.waterCurrentC ?? 42}°C)
                  </span>
                </div>
                <input
                  type="range"
                  min={35}
                  max={75}
                  value={device.waterTargetC ?? 55}
                  onChange={(e) => onUpdateDevice({ waterTargetC: Number(e.target.value) })}
                  className="digitap-range w-full bg-slate-200 dark:bg-slate-700"
                />
              </div>
            )}

            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="font-medium text-slate-900 dark:text-white">Overload Cutoff</span>
                <span className="font-mono tabular-nums text-slate-600 dark:text-slate-300">
                  {device.overloadCutoffW ?? 3000} W
                </span>
              </div>
              <input
                type="range"
                min={1000}
                max={3600}
                step={100}
                value={device.overloadCutoffW ?? 3000}
                onChange={(e) => onUpdateDevice({ overloadCutoffW: Number(e.target.value) })}
                className="digitap-range w-full bg-slate-200 dark:bg-slate-700"
              />
            </div>
          </div>
        )}

        {/* SWITCHBOARD CONTROLS */}
        {device.category === 'switchboard' && device.gangs && (
          <div className="space-y-3">
            <p className="text-sm font-medium text-slate-900 dark:text-white">Individual Switches</p>
            {device.gangs.map((gang) => (
              <div
                key={gang.id}
                className="flex items-center justify-between p-3 rounded-lg border border-slate-200 dark:border-slate-800"
              >
                <div>
                  <p className="text-sm font-medium text-slate-900 dark:text-white">{gang.label}</p>
                  <p className="text-xs font-mono tabular-nums text-slate-500 dark:text-slate-400">
                    {gang.isOn ? `On · ${gang.watts} W` : 'Off'}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => onToggleGang(gang.id)}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                    gang.isOn
                      ? 'bg-red-600 text-white'
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
                  }`}
                >
                  {gang.isOn ? 'Turn Off' : 'Turn On'}
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Auto-Off Countdown Timer (Fans, Lights, Plugs, Geysers) */}
        {device.category !== 'switchboard' && (
          <div className="pt-4 border-t border-slate-100 dark:border-slate-800/80">
            <p className="text-sm font-medium text-slate-900 dark:text-white mb-2">
              Auto-Off Timer
            </p>
            <div className="grid grid-cols-5 gap-1.5">
              {TIMERS.map((hr) => (
                <button
                  key={hr}
                  type="button"
                  onClick={() =>
                    onUpdateDevice(
                      { timerHours: hr },
                      hr === 0 ? `${device.name} timer cleared` : `${device.name} timer set to ${hr}h`
                    )
                  }
                  className={`py-2 rounded-lg text-xs font-mono tabular-nums font-medium transition-colors ${
                    (device.timerHours ?? 0) === hr
                      ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
                  }`}
                >
                  {hr === 0 ? 'Off' : `${hr}h`}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Room Assignment & Diagnostics */}
        <div className="pt-4 border-t border-slate-100 dark:border-slate-800/80 space-y-4">
          <div>
            <label
              htmlFor="inspector-room-select"
              className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
            >
              Assigned Room
            </label>
            <select
              id="inspector-room-select"
              value={device.roomId}
              onChange={(e) => onUpdateDevice({ roomId: e.target.value as Room['id'] })}
              className="w-full h-10 px-3 rounded-lg bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-sm text-slate-900 dark:text-white"
            >
              {rooms.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <Wifi className="h-3.5 w-3.5" />
              <span>{device.connectivity} Signal</span>
            </span>
            <span className="font-mono tabular-nums">{device.signalDbm} dBm · Online</span>
          </div>
        </div>
      </div>

      {/* Footer Remove Action */}
      <div className="px-6 py-4 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
        <button
          type="button"
          onClick={() => {
            onRemoveDevice();
            onClose();
          }}
          className="inline-flex items-center gap-2 text-sm font-medium text-red-600 dark:text-red-400 hover:underline"
        >
          <Trash2 className="h-4 w-4" />
          <span>Remove Device</span>
        </button>

        <button
          type="button"
          onClick={onClose}
          className="px-4 py-2 rounded-lg bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-sm font-medium"
        >
          Done
        </button>
      </div>
    </aside>
  );
}
