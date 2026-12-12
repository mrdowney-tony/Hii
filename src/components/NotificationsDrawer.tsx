import { CheckCheck, RotateCcw, X } from 'lucide-react';
import { ActivityEvent } from '../types/digitap';

interface NotificationsDrawerProps {
  open: boolean;
  activity: ActivityEvent[];
  onClose: () => void;
  onMarkAllRead: () => void;
  onResetDemo: () => void;
}

export function NotificationsDrawer({
  open,
  activity,
  onClose,
  onMarkAllRead,
  onResetDemo,
}: NotificationsDrawerProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/40">
      <div className="fixed inset-0" onClick={onClose} aria-hidden="true" />
      <aside
        aria-label="Real-Time Activity & Alerts"
        className="relative z-10 w-full max-w-md h-full bg-white dark:bg-[#131A26] border-l border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col"
      >
        <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div>
            <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
              Real-Time Activity
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Live appliance state, automation, and scene events
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close activity drawer"
            className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="px-6 py-3 border-b border-slate-100 dark:border-slate-800/80 flex items-center justify-between">
          <button
            type="button"
            onClick={onMarkAllRead}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white"
          >
            <CheckCheck className="h-3.5 w-3.5" />
            <span>Mark all read</span>
          </button>

          <button
            type="button"
            onClick={() => {
              onResetDemo();
              onClose();
            }}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-red-600 dark:hover:text-red-400"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>Reset Default Home</span>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800/80">
          {activity.map((ev) => (
            <div
              key={ev.id}
              className={`px-6 py-4 space-y-1 ${
                !ev.read ? 'bg-slate-50/70 dark:bg-slate-800/25' : ''
              }`}
            >
              <div className="flex items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
                <span>{ev.source}</span>
                <span className="font-mono tabular-nums">{ev.timestamp}</span>
              </div>
              <p className="text-sm font-medium text-slate-900 dark:text-white">{ev.title}</p>
              <p className="text-xs text-slate-600 dark:text-slate-300">{ev.detail}</p>
            </div>
          ))}
        </div>
      </aside>
    </div>
  );
}
