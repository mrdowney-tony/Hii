import React, { useState } from 'react';
import { Check, Copy, Mic, Plus, Trash2, UserPlus, X } from 'lucide-react';
import { FamilyMember, Room, RoomId, VoiceIntegration } from '../types/digitap';

interface FamilyVoiceViewProps {
  members: FamilyMember[];
  rooms: Room[];
  integrations: VoiceIntegration[];
  onAddMember: (member: Omit<FamilyMember, 'id' | 'addedAt'>) => void;
  onRemoveMember: (memberId: string) => void;
  onToggleIntegration: (id: 'alexa' | 'google' | 'ifttt') => void;
}

export function FamilyVoiceView({
  members,
  rooms,
  integrations,
  onAddMember,
  onRemoveMember,
  onToggleIntegration,
}: FamilyVoiceViewProps) {
  const [inviting, setInviting] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState<FamilyMember['role']>('Member');
  const [allowedRooms, setAllowedRooms] = useState<RoomId[]>(['living', 'study']);
  const [copiedCmd, setCopiedCmd] = useState<string | null>(null);
  const [avatarFailed, setAvatarFailed] = useState(false);

  const toggleRoomAccess = (roomId: RoomId) => {
    setAllowedRooms((prev) =>
      prev.includes(roomId) ? prev.filter((r) => r !== roomId) : [...prev, roomId]
    );
  };

  const handleInviteSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.trim() || allowedRooms.length === 0) return;

    onAddMember({
      name: name.trim(),
      email: email.trim(),
      role,
      allowedRooms,
    });

    setName('');
    setEmail('');
    setInviting(false);
  };

  const handleCopyCommand = async (cmd: string) => {
    try {
      await navigator.clipboard.writeText(cmd);
    } catch {
      // Clipboard fallback ignored if blocked
    }
    setCopiedCmd(cmd);
    setTimeout(() => setCopiedCmd((cur) => (cur === cmd ? null : cur)), 1500);
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate-900 dark:text-white">
            Family Sharing & Voice Assistants
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Share room permissions with household members and link Alexa, Google Home, or IFTTT cloud automation.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setInviting(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-medium transition-colors whitespace-nowrap shrink-0 self-start sm:self-auto"
        >
          <UserPlus className="h-4 w-4" />
          <span>Share Access</span>
        </button>
      </div>

      {/* Household Members */}
      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <h2 className="font-display text-base font-semibold text-slate-900 dark:text-white">
            Household Members ({members.length})
          </h2>
        </div>

        <div className="divide-y divide-slate-100 dark:divide-slate-800/80">
          {members.map((member) => {
            const roomLabels = member.allowedRooms
              .map((rid) => rooms.find((r) => r.id === rid)?.name ?? rid)
              .join(', ');

            return (
              <div
                key={member.id}
                className="px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div className="flex items-center gap-3.5 min-w-0">
                  {member.avatarUrl && !avatarFailed ? (
                    <img
                      src={member.avatarUrl}
                      alt={member.name}
                      referrerPolicy="no-referrer"
                      onError={() => setAvatarFailed(true)}
                      className="h-11 w-11 rounded-full object-cover border border-slate-200 dark:border-slate-700 shrink-0"
                    />
                  ) : (
                    <span className="h-11 w-11 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 font-display font-semibold text-sm flex items-center justify-center shrink-0">
                      {member.name
                        .split(' ')
                        .map((part) => part[0])
                        .slice(0, 2)
                        .join('')}
                    </span>
                  )}

                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-900 dark:text-white truncate">
                      {member.name}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                      {member.email} · {member.role} · Added {member.addedAt}
                    </p>
                  </div>
                </div>

                <div className="flex items-center justify-between sm:justify-end gap-4">
                  <p className="text-xs text-slate-600 dark:text-slate-300 truncate max-w-xs">
                    Rooms: {roomLabels}
                  </p>
                  {member.role !== 'Owner' && (
                    <button
                      type="button"
                      onClick={() => onRemoveMember(member.id)}
                      aria-label={`Remove ${member.name}`}
                      className="p-1.5 rounded-md text-slate-400 hover:text-red-600 dark:hover:text-red-400 shrink-0"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Voice & Third-Party Ecosystem */}
      <section className="space-y-4">
        <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
          Voice & Third-Party Ecosystem
        </h2>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {integrations.map((item) => (
            <article
              key={item.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#131A26] p-6 flex flex-col justify-between gap-5"
            >
              <div className="space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-display text-base font-semibold text-slate-900 dark:text-white">
                      {item.name}
                    </h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                      {item.provider}
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={() => onToggleIntegration(item.id)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                      item.connected
                        ? 'bg-emerald-600/10 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-400 hover:bg-red-50 hover:text-red-700 dark:hover:bg-red-950/30 dark:hover:text-red-400'
                        : 'bg-slate-900 text-white dark:bg-white dark:text-slate-900 hover:opacity-90'
                    }`}
                  >
                    {item.connected ? 'Connected' : 'Connect'}
                  </button>
                </div>

                <p className="text-xs text-slate-500 dark:text-slate-400 font-mono tabular-nums">
                  {item.connected
                    ? `${item.accountLabel} · ${item.syncedDevices} synced devices`
                    : 'Not linked to DigiTap Cloud'}
                </p>

                <div className="pt-3 border-t border-slate-100 dark:border-slate-800/80 space-y-2">
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400 inline-flex items-center gap-1.5">
                    <Mic className="h-3.5 w-3.5" />
                    <span>Sample Phrases & Triggers</span>
                  </p>

                  <div className="space-y-1.5">
                    {item.sampleCommands.map((cmd) => (
                      <div
                        key={cmd}
                        className="flex items-center justify-between gap-2 p-2 rounded-lg bg-slate-50 dark:bg-slate-900/70 text-xs text-slate-700 dark:text-slate-300"
                      >
                        <span className="truncate">&ldquo;{cmd}&rdquo;</span>
                        <button
                          type="button"
                          onClick={() => handleCopyCommand(cmd)}
                          aria-label="Copy command"
                          className="p-1 text-slate-400 hover:text-slate-900 dark:hover:text-white shrink-0"
                        >
                          {copiedCmd === cmd ? (
                            <Check className="h-3.5 w-3.5 text-emerald-600" />
                          ) : (
                            <Copy className="h-3.5 w-3.5" />
                          )}
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* Invite Member Modal */}
      {inviting && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white dark:bg-[#131A26] border border-slate-200 dark:border-slate-800 shadow-2xl overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
                Share Home Access
              </h2>
              <button
                type="button"
                onClick={() => setInviting(false)}
                aria-label="Close modal"
                className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleInviteSubmit} className="p-6 space-y-4">
              <div>
                <label
                  htmlFor="mem-name"
                  className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                >
                  Full Name
                </label>
                <input
                  id="mem-name"
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Ananya Sharma"
                  className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label
                  htmlFor="mem-email"
                  className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                >
                  DigiTap Account Email
                </label>
                <input
                  id="mem-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@example.com"
                  className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label
                  htmlFor="mem-role"
                  className="block text-sm font-medium text-slate-900 dark:text-white mb-1.5"
                >
                  Permission Level
                </label>
                <select
                  id="mem-role"
                  value={role}
                  onChange={(e) => setRole(e.target.value as FamilyMember['role'])}
                  className="w-full h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm text-slate-900 dark:text-white"
                >
                  <option value="Admin">Admin (Devices + Rules)</option>
                  <option value="Member">Member (Control Assigned Rooms)</option>
                  <option value="Guest">Guest (Temporary Access)</option>
                </select>
              </div>

              <div>
                <p className="text-sm font-medium text-slate-900 dark:text-white mb-2">
                  Allowed Rooms
                </p>
                <div className="grid grid-cols-2 gap-2">
                  {rooms.map((r) => (
                    <label
                      key={r.id}
                      className="flex items-center gap-2 p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 text-xs font-medium text-slate-800 dark:text-slate-200 cursor-pointer"
                    >
                      <input
                        type="checkbox"
                        checked={allowedRooms.includes(r.id)}
                        onChange={() => toggleRoomAccess(r.id)}
                        className="accent-red-600"
                      />
                      <span>{r.name}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="pt-2 flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setInviting(false)}
                  className="px-4 py-2 rounded-lg border border-slate-200 dark:border-slate-700 text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!name.trim() || !email.trim() || allowedRooms.length === 0}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white text-sm font-medium"
                >
                  <Plus className="h-4 w-4" />
                  <span>Send Invite</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
