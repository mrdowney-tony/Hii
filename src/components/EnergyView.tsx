import { useMemo, useState } from 'react';
import { Download } from 'lucide-react';
import { HourlyEnergyPoint, Room, SmartDevice } from '../types/digitap';

interface EnergyViewProps {
  devices: SmartDevice[];
  rooms: Room[];
  hourlyEnergy: HourlyEnergyPoint[];
  tariffInrPerKwh: number;
}

export function EnergyView({
  devices,
  rooms,
  hourlyEnergy,
  tariffInrPerKwh,
}: EnergyViewProps) {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const liveWatts = devices.reduce((sum, d) => sum + (d.isOn ? d.watts : 0), 0);
  const todayKwh = devices.reduce((sum, d) => sum + d.todayKwh, 0);
  const estimatedTodayInr = todayKwh * tariffInrPerKwh;
  const activeCount = devices.filter((d) => d.isOn).length;

  const maxHourKwh = Math.max(...hourlyEnergy.map((p) => p.kwh), 0.5);

  const roomStats = useMemo(() => {
    return rooms
      .map((room) => {
        const roomDevices = devices.filter((d) => d.roomId === room.id);
        const kwh = roomDevices.reduce((s, d) => s + d.todayKwh, 0);
        const watts = roomDevices.reduce((s, d) => s + (d.isOn ? d.watts : 0), 0);
        return {
          room,
          deviceCount: roomDevices.length,
          watts,
          kwh,
          costInr: kwh * tariffInrPerKwh,
        };
      })
      .sort((a, b) => b.kwh - a.kwh);
  }, [rooms, devices, tariffInrPerKwh]);

  const sortedDevices = useMemo(
    () => [...devices].sort((a, b) => b.todayKwh - a.todayKwh),
    [devices]
  );

  const handleExportCsv = () => {
    const header = ['Device Name', 'Model', 'Room', 'Status', 'Live Watts (W)', 'Today Usage (kWh)', 'Estimated Cost (INR)'];
    const rows = sortedDevices.map((d) => {
      const rName = rooms.find((r) => r.id === d.roomId)?.name ?? 'Home';
      return [
        `"${d.name.replace(/"/g, '""')}"`,
        `"${d.model.replace(/"/g, '""')}"`,
        `"${rName}"`,
        d.isOn ? 'Active' : 'Standby',
        String(d.isOn ? d.watts : 0),
        d.todayKwh.toFixed(2),
        (d.todayKwh * tariffInrPerKwh).toFixed(2),
      ].join(',');
    });
    const csv = [header.join(','), ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `digitap-energy-report-${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate-900 dark:text-white">
            Energy & Load Telemetry
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Real-time appliance wattage, daily kWh consumption, and tariff cost breakdown at ₹{tariffInrPerKwh.toFixed(2)}/kWh.
          </p>
        </div>

        <button
          type="button"
          onClick={handleExportCsv}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#131A26] hover:bg-slate-50 dark:hover:bg-slate-800 text-sm font-medium text-slate-800 dark:text-slate-100 transition-colors whitespace-nowrap shrink-0 self-start sm:self-auto"
        >
          <Download className="h-4 w-4" />
          <span>Download CSV</span>
        </button>
      </div>

      {/* 4-Column Summary Strip */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-5">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Live Household Load</p>
          <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">
            {liveWatts.toLocaleString()} W
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-5">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Today&apos;s Consumption</p>
          <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">
            {todayKwh.toFixed(2)} kWh
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-5">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Estimated Today&apos;s Cost</p>
          <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">
            ₹{estimatedTodayInr.toFixed(2)}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-5">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Active Appliances</p>
          <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">
            {activeCount} / {devices.length}
          </p>
        </div>
      </section>

      {/* Hourly Consumption Chart + Room Share */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="lg:col-span-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-6 flex flex-col justify-between gap-4">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h2 className="font-display text-base font-semibold text-slate-900 dark:text-white">
                24-Hour Consumption Profile
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Hover bars for 2-hour block kWh and cost details
              </p>
            </div>
            {hoveredIdx !== null && hourlyEnergy[hoveredIdx] && (
              <div className="text-right font-mono text-xs tabular-nums">
                <p className="font-semibold text-slate-900 dark:text-white">
                  {hourlyEnergy[hoveredIdx].label} · {hourlyEnergy[hoveredIdx].kwh.toFixed(2)} kWh
                </p>
                <p className="text-slate-500 dark:text-slate-400">
                  ₹{hourlyEnergy[hoveredIdx].costInr.toFixed(2)}
                </p>
              </div>
            )}
          </div>

          <div className="pt-4">
            <div className="h-52 flex items-end justify-between gap-2 sm:gap-3">
              {hourlyEnergy.map((point, idx) => {
                const heightPct = Math.max(8, Math.round((point.kwh / maxHourKwh) * 100));
                const isHovered = hoveredIdx === idx;
                return (
                  <div
                    key={point.label}
                    onMouseEnter={() => setHoveredIdx(idx)}
                    onMouseLeave={() => setHoveredIdx(null)}
                    className="flex-1 h-full flex flex-col items-center justify-end gap-2 group cursor-pointer"
                  >
                    <div className="w-full flex-1 flex items-end">
                      <div
                        style={{ height: `${heightPct}%` }}
                        className={`w-full rounded-t-md transition-colors ${
                          isHovered
                            ? 'bg-red-600'
                            : 'bg-slate-800/85 dark:bg-slate-200/85 group-hover:bg-red-600'
                        }`}
                      />
                    </div>
                    <span className="font-mono text-[11px] tabular-nums text-slate-500 dark:text-slate-400">
                      {point.label.slice(0, 2)}h
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-6 space-y-4">
          <h2 className="font-display text-base font-semibold text-slate-900 dark:text-white">
            Room Breakdown
          </h2>
          <div className="space-y-4">
            {roomStats.map((item) => {
              const sharePct = todayKwh > 0 ? Math.round((item.kwh / todayKwh) * 100) : 0;
              return (
                <div key={item.room.id} className="space-y-1.5">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-slate-900 dark:text-white">
                      {item.room.name}
                    </span>
                    <span className="font-mono text-xs tabular-nums text-slate-600 dark:text-slate-300">
                      {item.kwh.toFixed(2)} kWh ({sharePct}%)
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div
                      style={{ width: `${sharePct}%` }}
                      className="h-full rounded-full bg-red-600"
                    />
                  </div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 font-mono tabular-nums">
                    {item.watts} W live · ₹{item.costInr.toFixed(2)} today
                  </p>
                </div>
              );
            })}
          </div>
        </section>
      </div>

      {/* Appliance Energy Table */}
      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800">
          <h2 className="font-display text-base font-semibold text-slate-900 dark:text-white">
            Appliance Telemetry Ledger
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-xs font-medium text-slate-500 dark:text-slate-400">
                <th className="py-3 px-6">Appliance</th>
                <th className="py-3 px-4">Room</th>
                <th className="py-3 px-4">State</th>
                <th className="py-3 px-4 text-right">Live Power</th>
                <th className="py-3 px-4 text-right">Today</th>
                <th className="py-3 px-6 text-right">Est. Cost</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80 text-sm">
              {sortedDevices.map((dev) => {
                const roomName = rooms.find((r) => r.id === dev.roomId)?.name ?? 'Home';
                return (
                  <tr key={dev.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/30">
                    <td className="py-3 px-6">
                      <p className="font-medium text-slate-900 dark:text-white">{dev.name}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{dev.model}</p>
                    </td>
                    <td className="py-3 px-4 text-slate-600 dark:text-slate-300">{roomName}</td>
                    <td className="py-3 px-4 text-xs font-medium">
                      <span
                        className={
                          dev.isOn
                            ? 'text-emerald-600 dark:text-emerald-400'
                            : 'text-slate-500 dark:text-slate-400'
                        }
                      >
                        {dev.isOn ? 'Active' : 'Standby'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right font-mono tabular-nums text-slate-700 dark:text-slate-200">
                      {dev.isOn ? `${dev.watts} W` : '0 W'}
                    </td>
                    <td className="py-3 px-4 text-right font-mono tabular-nums text-slate-700 dark:text-slate-200">
                      {dev.todayKwh.toFixed(2)} kWh
                    </td>
                    <td className="py-3 px-6 text-right font-mono tabular-nums font-medium text-slate-900 dark:text-white">
                      ₹{(dev.todayKwh * tariffInrPerKwh).toFixed(2)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
