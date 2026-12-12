import React, { useState } from 'react';
import { Wifi, X } from 'lucide-react';
import { DeviceCategory, Room, RoomId } from '../types/digitap';

interface AddDeviceModalProps {
  open: boolean;
  rooms: Room[];
  onClose: () => void;
  onPairDevice: (payload: {
    name: string;
    model: string;
    category: DeviceCategory;
    roomId: RoomId;
  }) => void;
}

const HAVELLS_CATALOG: { category: DeviceCategory; label: string; models: string[] }[] = [
  {
    category: 'fan',
    label: 'Smart BLDC Fan',
    models: ['Havells Stealth Air BLDC', 'Havells Carnesia-I Smart', 'Havells Ambrose BLDC'],
  },
  {
    category: 'ac',
    label: 'Inverter Split AC',
    models: ['Lloyd Stylus 1.5T Split', 'Lloyd Grande 1.5T Inverter', 'Lloyd Stellar 2.0T Wi-Fi'],
  },
  {
    category: 'light',
    label: 'Smart Lighting',
    models: ['Havells Glaze RGBW 5m', 'Havells Lumeno 12W RGBW', 'Havells Glaze Tunable 18W'],
  },
  {
    category: 'plug',
    label: 'Smart Plug / Socket',
    models: ['Crabtree Smart Plug 16A', 'Havells DigiTap Plug 10A'],
  },
  {
    category: 'geyser',
    label: 'Smart Water Heater',
    models: ['Havells Adonia-I 25L Smart', 'Havells Monza-I 15L Wi-Fi'],
  },
  {
    category: 'switchboard',
    label: 'Smart Switchboard',
    models: ['Crabtree Signia 4-Gang', 'Crabtree Verona 6-Gang Wi-Fi'],
  },
];

export function AddDeviceModal({ open, rooms, onClose, onPairDevice }: AddDeviceModalProps) {
  const [category, setCategory] = useState<DeviceCategory>('fan');
  const [model, setModel] = useState(HAVELLS_CATALOG[0].models[0]);
  const [name, setName] = useState('');
  const [roomId, setRoomId] = useState<RoomId>('living');
  const [wifiSsid, setWifiSsid] = useState('Sharma_Home_2.4GHz');

  if (!open) return null;

  const activeCatalog = HAVELLS_CATALOG.find((c) => c.category === category) ?? HAVELLS_CATALOG[0];

  const handleCategoryChange = (nextCat: DeviceCategory) => {
    setCategory(nextCat);
    const catObj = HAVELLS_CATALOG.find((c) => c.category === nextCat);
    if (catObj) setModel(catObj.models[0]);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onPairDevice({
      name: name.trim() || model.split(' ').slice(1, 3).join(' '),
      model,
      category,
      roomId,
    });
    setName('');
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
      <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-[#131A26] border border-slate-200 dark:border-slate-800 shadow-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div>
            <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
              Pair Havells Smart Device
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              EZ-Mode 2.4 GHz Wi-Fi & BLE provisioning
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <p className="text-sm font-medium text-slate-900 dark:text-white mb-2">
              Appliance Category
            </p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {HAVELLS_CATALOG.map((cat) => (
                <button
                  key={cat.category}
                  type="button"
                  onClick={() => handleCategoryChange(cat.category)}
                  className={`px-3 py-2 rounded-lg text-xs font-medium border text-left transition-colors ${
                    category === cat.category
                      ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 text-red-700 dark:text-red-300'
                      : 'border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                  }`}
                >
                  {cat.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label
                htmlFor="pair-model"
                className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
              >
                Havells / Lloyd Model
              </label>
              <select
                id="pair-model"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
              >
                {activeCatalog.models.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="pair-room"
                className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
              >
                Assign Room
              </label>
              <select
                id="pair-room"
                value={roomId}
                onChange={(e) => setRoomId(e.target.value as RoomId)}
                className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
              >
                {rooms.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label
              htmlFor="pair-name"
              className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
            >
              Custom Label
            </label>
            <input
              id="pair-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={`e.g. Guest Room ${activeCatalog.label}`}
              className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
            />
          </div>

          <div>
            <label
              htmlFor="pair-ssid"
              className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
            >
              2.4 GHz Home Network
            </label>
            <div className="relative">
              <Wifi className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                id="pair-ssid"
                type="text"
                value={wifiSsid}
                onChange={(e) => setWifiSsid(e.target.value)}
                className="w-full h-10 pl-9 pr-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
              />
            </div>
          </div>

          <div className="pt-2 flex items-center justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-lg border border-slate-200 dark:border-slate-700 text-sm font-medium text-slate-700 dark:text-slate-300"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-medium"
            >
              Pair & Add Device
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
