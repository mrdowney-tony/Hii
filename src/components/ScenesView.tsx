import React, { useState } from 'react';
import { Check, Play, Plus, Sun, Trash2, X } from 'lucide-react';
import { SceneAction, SmartDevice, SmartScene } from '../types/digitap';

interface ScenesViewProps {
  scenes: SmartScene[];
  devices: SmartDevice[];
  onRunScene: (sceneId: string) => void;
  onCreateScene: (scene: Omit<SmartScene, 'id'>) => void;
  onDeleteScene: (sceneId: string) => void;
}

const BUILTIN_IDS = new Set(['scene-morning', 'scene-focus', 'scene-cinema', 'scene-away']);

export function ScenesView({
  scenes,
  devices,
  onRunScene,
  onCreateScene,
  onDeleteScene,
}: ScenesViewProps) {
  const [creating, setCreating] = useState(false);
  const [justRanId, setJustRanId] = useState<string | null>(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<SmartScene['category']>('Comfort');
  const [selectedActions, setSelectedActions] = useState<Record<string, boolean>>({});

  const handleRun = (id: string) => {
    onRunScene(id);
    setJustRanId(id);
    setTimeout(() => setJustRanId((cur) => (cur === id ? null : cur)), 1600);
  };

  const handleToggleDeviceInBuilder = (deviceId: string) => {
    setSelectedActions((prev) => {
      const next = { ...prev };
      if (deviceId in next) {
        delete next[deviceId];
      } else {
        next[deviceId] = true;
      }
      return next;
    });
  };

  const handleSaveScene = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = name.trim();
    const entries = Object.entries(selectedActions);
    if (!trimmed || entries.length === 0) return;

    const actions: SceneAction[] = entries.map(([deviceId, turnOn]) => ({
      deviceId,
      turnOn,
    }));

    onCreateScene({
      name: trimmed,
      description:
        description.trim() ||
        `Updates ${actions.length} connected Havells appliances in one tap.`,
      category,
      actions,
      lastRun: 'Never run',
    });

    setName('');
    setDescription('');
    setSelectedActions({});
    setCreating(false);
  };

  return (
    <div className="space-y-8">
      {/* Header Row */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate-900 dark:text-white">
            Scenes & Lighting Moods
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Coordinate multiple fans, ACs, and circadian lighting presets across your residence in a single click.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setCreating(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-medium transition-colors whitespace-nowrap shrink-0 self-start sm:self-auto"
        >
          <Plus className="h-4 w-4" />
          <span>Create Scene</span>
        </button>
      </div>

      {/* Circadian Rhythm Banner */}
      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-6 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="flex items-start gap-4">
          <span className="h-11 w-11 rounded-xl bg-amber-500/10 text-amber-600 dark:text-amber-400 flex items-center justify-center shrink-0">
            <Sun className="h-5 w-5" />
          </span>
          <div>
            <h2 className="font-display text-base font-semibold text-slate-900 dark:text-white">
              Circadian Rhythm Lighting Schedule
            </h2>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400 max-w-2xl">
              Glaze & Lumeno tunable lights automatically shift from energizing 5400K daylight at midday to warm 2700K amber after dusk to match natural sleep cycles.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-6 text-xs font-mono tabular-nums text-slate-600 dark:text-slate-300 shrink-0">
          <div>
            <p className="text-slate-400">Morning</p>
            <p className="mt-0.5 font-semibold">4500K · 85%</p>
          </div>
          <div>
            <p className="text-slate-400">Midday</p>
            <p className="mt-0.5 font-semibold">5400K · 95%</p>
          </div>
          <div>
            <p className="text-slate-400">Evening</p>
            <p className="mt-0.5 font-semibold">2700K · 35%</p>
          </div>
        </div>
      </section>

      {/* Scenes Grid */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {scenes.map((scene) => {
          const isBuiltIn = BUILTIN_IDS.has(scene.id);
          const didRun = justRanId === scene.id;

          return (
            <article
              key={scene.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-6 flex flex-col justify-between gap-5"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {scene.category} · {scene.actions.length} appliances ·{' '}
                      {scene.lastRun ?? 'Ready'}
                    </p>
                    <h3 className="mt-1 font-display text-lg font-semibold text-slate-900 dark:text-white">
                      {scene.name}
                    </h3>
                  </div>

                  {!isBuiltIn && (
                    <button
                      type="button"
                      onClick={() => onDeleteScene(scene.id)}
                      aria-label={`Delete ${scene.name}`}
                      className="p-1.5 rounded-md text-slate-400 hover:text-red-600 dark:hover:text-red-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>

                <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                  {scene.description}
                </p>
              </div>

              <div className="pt-4 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between gap-4">
                <div className="text-xs text-slate-500 dark:text-slate-400 truncate">
                  {scene.actions
                    .slice(0, 3)
                    .map((a) => devices.find((d) => d.id === a.deviceId)?.name ?? 'Device')
                    .join(', ')}
                  {scene.actions.length > 3 ? ` +${scene.actions.length - 3} more` : ''}
                </div>

                <button
                  type="button"
                  onClick={() => handleRun(scene.id)}
                  className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors whitespace-nowrap shrink-0 ${
                    didRun
                      ? 'bg-emerald-600 text-white'
                      : 'bg-slate-900 dark:bg-white text-white dark:text-slate-900 hover:opacity-90'
                  }`}
                >
                  {didRun ? <Check className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                  <span>{didRun ? 'Activated' : 'Run Scene'}</span>
                </button>
              </div>
            </article>
          );
        })}
      </section>

      {/* Create Scene Modal */}
      {creating && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-[#131A26] border border-slate-200 dark:border-slate-800 shadow-2xl overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
                Create Custom Scene
              </h2>
              <button
                type="button"
                onClick={() => setCreating(false)}
                aria-label="Close modal"
                className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSaveScene} className="p-6 space-y-5 max-h-[80vh] overflow-y-auto">
              <div>
                <label
                  htmlFor="scene-name"
                  className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                >
                  Scene Name
                </label>
                <input
                  id="scene-name"
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Afternoon Reading"
                  className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label
                    htmlFor="scene-cat"
                    className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                  >
                    Category
                  </label>
                  <select
                    id="scene-cat"
                    value={category}
                    onChange={(e) => setCategory(e.target.value as SmartScene['category'])}
                    className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                  >
                    <option value="Daily">Daily</option>
                    <option value="Focus">Focus</option>
                    <option value="Comfort">Comfort</option>
                    <option value="Security">Security</option>
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="scene-desc"
                    className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                  >
                    Short Note
                  </label>
                  <input
                    id="scene-desc"
                    type="text"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Optional summary"
                    className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                  />
                </div>
              </div>

              <div>
                <p className="text-sm font-medium text-slate-900 dark:text-white mb-2">
                  Include Appliances & Target Power State
                </p>
                <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                  {devices.map((dev) => {
                    const included = dev.id in selectedActions;
                    const turnOn = selectedActions[dev.id] ?? true;

                    return (
                      <div
                        key={dev.id}
                        className="flex items-center justify-between gap-3 p-2.5 rounded-lg border border-slate-200 dark:border-slate-800"
                      >
                        <label className="flex items-center gap-2.5 text-sm text-slate-900 dark:text-slate-100 cursor-pointer min-w-0">
                          <input
                            type="checkbox"
                            checked={included}
                            onChange={() => handleToggleDeviceInBuilder(dev.id)}
                            className="h-4 w-4 accent-red-600 rounded"
                          />
                          <span className="truncate">{dev.name}</span>
                        </label>

                        {included && (
                          <button
                            type="button"
                            onClick={() =>
                              setSelectedActions((prev) => ({ ...prev, [dev.id]: !turnOn }))
                            }
                            className={`px-2.5 py-1 rounded-md text-xs font-medium shrink-0 ${
                              turnOn
                                ? 'bg-emerald-600 text-white'
                                : 'bg-slate-200 dark:bg-slate-700 text-slate-800 dark:text-slate-200'
                            }`}
                          >
                            {turnOn ? 'Turn On' : 'Turn Off'}
                          </button>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="pt-2 flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setCreating(false)}
                  className="px-4 py-2 rounded-lg border border-slate-200 dark:border-slate-700 text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!name.trim() || Object.keys(selectedActions).length === 0}
                  className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white text-sm font-medium"
                >
                  Save Scene
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
