import React, { useMemo, useState } from 'react';
import { Play, Plus, Trash2, X } from 'lucide-react';
import { AutomationRule, SmartDevice, SmartScene, TriggerType } from '../types/digitap';

interface AutomationsViewProps {
  rules: AutomationRule[];
  devices: SmartDevice[];
  scenes: SmartScene[];
  searchQuery: string;
  onToggleRule: (ruleId: string) => void;
  onTestRunRule: (ruleId: string) => void;
  onAddRule: (rule: Omit<AutomationRule, 'id' | 'runsCount'>) => void;
  onDeleteRule: (ruleId: string) => void;
}

export function AutomationsView({
  rules,
  devices,
  scenes,
  searchQuery,
  onToggleRule,
  onTestRunRule,
  onAddRule,
  onDeleteRule,
}: AutomationsViewProps) {
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState('');
  const [triggerType, setTriggerType] = useState<TriggerType>('Schedule');
  const [triggerSummary, setTriggerSummary] = useState('Every weekday at 07:30');
  const [conditionSummary, setConditionSummary] = useState('Always when enabled');
  const [actionMode, setActionMode] = useState<'device' | 'scene'>('device');
  const [targetDeviceId, setTargetDeviceId] = useState(devices[0]?.id ?? '');
  const [targetTurnOn, setTargetTurnOn] = useState(true);
  const [targetSceneId, setTargetSceneId] = useState(scenes[0]?.id ?? '');

  const filteredRules = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return rules;
    return rules.filter(
      (r) =>
        r.name.toLowerCase().includes(q) ||
        r.triggerSummary.toLowerCase().includes(q) ||
        r.actionSummary.toLowerCase().includes(q)
    );
  }, [rules, searchQuery]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;

    const targetDevice = devices.find((d) => d.id === targetDeviceId);
    const targetScene = scenes.find((s) => s.id === targetSceneId);

    const actionSummary =
      actionMode === 'scene' && targetScene
        ? `Run scene: ${targetScene.name}`
        : `${targetTurnOn ? 'Power on' : 'Power off'} ${targetDevice?.name ?? 'Appliance'}`;

    onAddRule({
      name: name.trim(),
      enabled: true,
      triggerType,
      triggerSummary: triggerSummary.trim() || 'Manual or scheduled trigger',
      conditionSummary: conditionSummary.trim() || 'No extra condition',
      actionSummary,
      targetDeviceId: actionMode === 'device' ? targetDeviceId : undefined,
      targetTurnOn: actionMode === 'device' ? targetTurnOn : undefined,
      targetSceneId: actionMode === 'scene' ? targetSceneId : undefined,
      lastTriggered: 'Not yet triggered',
    });

    setName('');
    setCreating(false);
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate-900 dark:text-white">
            Automation Rules & Triggers
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Configure schedule, ambient temperature, sunset, and IFTTT rules for autonomous home operation.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setCreating(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-medium transition-colors whitespace-nowrap shrink-0 self-start sm:self-auto"
        >
          <Plus className="h-4 w-4" />
          <span>New Rule</span>
        </button>
      </div>

      {/* Rules Data Table */}
      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-xs font-medium text-slate-500 dark:text-slate-400">
                <th className="py-3.5 px-5">Rule & Trigger</th>
                <th className="py-3.5 px-4">Condition</th>
                <th className="py-3.5 px-4">Action</th>
                <th className="py-3.5 px-4 text-right">Runs</th>
                <th className="py-3.5 px-4 text-right">State</th>
                <th className="py-3.5 px-5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80 text-sm">
              {filteredRules.map((rule) => (
                <tr
                  key={rule.id}
                  className="hover:bg-slate-50/80 dark:hover:bg-slate-800/30 transition-colors"
                >
                  <td className="py-4 px-5">
                    <p className="font-semibold text-slate-900 dark:text-white">{rule.name}</p>
                    <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                      {rule.triggerType} · {rule.triggerSummary}
                    </p>
                  </td>
                  <td className="py-4 px-4 text-slate-600 dark:text-slate-300 text-xs">
                    {rule.conditionSummary}
                  </td>
                  <td className="py-4 px-4 text-slate-700 dark:text-slate-200 text-xs font-medium">
                    {rule.actionSummary}
                  </td>
                  <td className="py-4 px-4 text-right font-mono tabular-nums text-xs text-slate-600 dark:text-slate-300">
                    <div>{rule.runsCount}</div>
                    <div className="text-slate-400 dark:text-slate-500">{rule.lastTriggered}</div>
                  </td>
                  <td className="py-4 px-4 text-right">
                    <button
                      type="button"
                      role="switch"
                      aria-checked={rule.enabled}
                      onClick={() => onToggleRule(rule.id)}
                      className={`px-3 py-1 rounded-md text-xs font-medium transition-colors whitespace-nowrap ${
                        rule.enabled
                          ? 'bg-emerald-600/10 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-400'
                          : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400'
                      }`}
                    >
                      {rule.enabled ? 'Enabled' : 'Paused'}
                    </button>
                  </td>
                  <td className="py-4 px-5 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => onTestRunRule(rule.id)}
                        title="Execute rule now"
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 whitespace-nowrap"
                      >
                        <Play className="h-3 w-3" />
                        <span>Run</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => onDeleteRule(rule.id)}
                        aria-label={`Delete ${rule.name}`}
                        className="p-1.5 rounded-md text-slate-400 hover:text-red-600 dark:hover:text-red-400"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {filteredRules.length === 0 && (
          <div className="p-10 text-center text-sm text-slate-500 dark:text-slate-400">
            No automation rules match your current search filter.
          </div>
        )}
      </section>

      {/* Rule Builder Modal */}
      {creating && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-[#131A26] border border-slate-200 dark:border-slate-800 shadow-2xl overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
                Create Automation Rule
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

            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div>
                <label
                  htmlFor="rule-name"
                  className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                >
                  Rule Name
                </label>
                <input
                  id="rule-name"
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Nighttime Study Shutdown"
                  className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label
                    htmlFor="rule-trigger-type"
                    className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                  >
                    Trigger Event
                  </label>
                  <select
                    id="rule-trigger-type"
                    value={triggerType}
                    onChange={(e) => setTriggerType(e.target.value as TriggerType)}
                    className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                  >
                    <option value="Schedule">Schedule</option>
                    <option value="Temperature">Temperature</option>
                    <option value="Device State">Device State</option>
                    <option value="Sunset">Sunset</option>
                    <option value="IFTTT Webhook">IFTTT Webhook</option>
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="rule-trigger-detail"
                    className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                  >
                    Trigger Detail
                  </label>
                  <input
                    id="rule-trigger-detail"
                    type="text"
                    value={triggerSummary}
                    onChange={(e) => setTriggerSummary(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="rule-cond"
                  className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                >
                  Condition
                </label>
                <input
                  id="rule-cond"
                  type="text"
                  value={conditionSummary}
                  onChange={(e) => setConditionSummary(e.target.value)}
                  className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                />
              </div>

              <div className="pt-2 border-t border-slate-100 dark:border-slate-800 space-y-3">
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setActionMode('device')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium ${
                      actionMode === 'device'
                        ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
                    }`}
                  >
                    Control Appliance
                  </button>
                  <button
                    type="button"
                    onClick={() => setActionMode('scene')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium ${
                      actionMode === 'scene'
                        ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
                    }`}
                  >
                    Activate Scene
                  </button>
                </div>

                {actionMode === 'device' ? (
                  <div className="grid grid-cols-3 gap-3">
                    <select
                      value={targetDeviceId}
                      onChange={(e) => setTargetDeviceId(e.target.value)}
                      className="col-span-2 h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                    >
                      {devices.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.name}
                        </option>
                      ))}
                    </select>
                    <select
                      value={targetTurnOn ? 'on' : 'off'}
                      onChange={(e) => setTargetTurnOn(e.target.value === 'on')}
                      className="h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                    >
                      <option value="on">Turn On</option>
                      <option value="off">Turn Off</option>
                    </select>
                  </div>
                ) : (
                  <select
                    value={targetSceneId}
                    onChange={(e) => setTargetSceneId(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                  >
                    {scenes.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                )}
              </div>

              <div className="pt-3 flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setCreating(false)}
                  className="px-4 py-2 rounded-lg border border-slate-200 dark:border-slate-700 text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-medium"
                >
                  Save Rule
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
