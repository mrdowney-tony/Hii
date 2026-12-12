/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import { useEffect, useMemo, useState } from 'react';
import { AddDeviceModal } from './components/AddDeviceModal';
import { AutomationsView } from './components/AutomationsView';
import { DeviceInspector } from './components/DeviceInspector';
import { EnergyView } from './components/EnergyView';
import { FamilyVoiceView } from './components/FamilyVoiceView';
import { HomeControlView } from './components/HomeControlView';
import { NotificationsDrawer } from './components/NotificationsDrawer';
import { ScenesView } from './components/ScenesView';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { useDigiTapStore } from './hooks/useDigiTapStore';
import { RoomId, WorkspaceTab } from './types/digitap';

const THEME_STORAGE_KEY = 'digitap_desktop_theme';

export default function App() {
  const {
    state,
    toggleDevicePower,
    updateDevice,
    toggleSwitchGang,
    allDevicesOff,
    runScene,
    createScene,
    deleteScene,
    toggleRule,
    addRule,
    deleteRule,
    testRunRule,
    addDevice,
    removeDevice,
    addFamilyMember,
    removeFamilyMember,
    toggleIntegration,
    markAllAlertsRead,
    resetDemoData,
  } = useDigiTapStore();

  const [activeTab, setActiveTab] = useState<WorkspaceTab>('home');
  const [selectedRoom, setSelectedRoom] = useState<RoomId | 'all'>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDeviceId, setSelectedDeviceId] = useState<string | null>(null);
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [alertsOpen, setAlertsOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const [darkMode, setDarkMode] = useState<boolean>(() => {
    try {
      const saved = localStorage.getItem(THEME_STORAGE_KEY);
      if (saved === 'dark') return true;
      if (saved === 'light') return false;
    } catch {
      // Ignore storage errors
    }
    return false;
  });

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
    try {
      localStorage.setItem(THEME_STORAGE_KEY, darkMode ? 'dark' : 'light');
    } catch {
      // Ignore storage errors
    }
  }, [darkMode]);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => {
      setToastMessage((cur) => (cur === msg ? null : cur));
    }, 2400);
  };

  const selectedDevice = useMemo(
    () => state.devices.find((d) => d.id === selectedDeviceId) ?? null,
    [state.devices, selectedDeviceId]
  );

  const unreadAlertsCount = useMemo(
    () => state.activity.filter((a) => !a.read).length,
    [state.activity]
  );

  return (
    <div className="min-h-screen flex bg-[#F6F7F9] dark:bg-[#0B0F17] text-slate-900 dark:text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        selectedRoom={selectedRoom}
        onSelectRoom={setSelectedRoom}
        rooms={state.rooms}
        devices={state.devices}
        homeName={state.homeName}
        onMasterOff={() => {
          allDevicesOff();
          showToast('All connected appliances powered off');
        }}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex-1 min-w-0 flex flex-col">
        <TopBar
          activeTab={activeTab}
          selectedRoom={selectedRoom}
          rooms={state.rooms}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          darkMode={darkMode}
          onToggleTheme={() => setDarkMode((d) => !d)}
          unreadAlertsCount={unreadAlertsCount}
          onOpenAlerts={() => setAlertsOpen(true)}
          onOpenAddDevice={() => setAddModalOpen(true)}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
        />

        <main className="flex-1 px-4 sm:px-6 lg:px-8 py-6 lg:py-8 max-w-[1440px] w-full mx-auto">
          {activeTab === 'home' && (
            <HomeControlView
              homeName={state.homeName}
              rooms={state.rooms}
              devices={state.devices}
              scenes={state.scenes}
              selectedRoom={selectedRoom}
              onSelectRoom={setSelectedRoom}
              searchQuery={searchQuery}
              onClearSearch={() => setSearchQuery('')}
              selectedDeviceId={selectedDeviceId}
              onSelectDevice={(id) => setSelectedDeviceId(id)}
              onTogglePower={toggleDevicePower}
              onUpdateDevice={updateDevice}
              onToggleGang={toggleSwitchGang}
              onRunScene={(id) => {
                const sc = state.scenes.find((s) => s.id === id);
                runScene(id);
                if (sc) showToast(`Activated scene: ${sc.name}`);
              }}
              onMasterOffRoom={(roomId) => {
                allDevicesOff(roomId);
                showToast(roomId ? 'Room appliances turned off' : 'All appliances turned off');
              }}
            />
          )}

          {activeTab === 'scenes' && (
            <ScenesView
              scenes={state.scenes}
              devices={state.devices}
              onRunScene={(id) => {
                const sc = state.scenes.find((s) => s.id === id);
                runScene(id);
                if (sc) showToast(`Activated scene: ${sc.name}`);
              }}
              onCreateScene={(scene) => {
                createScene(scene);
                showToast(`Created scene: ${scene.name}`);
              }}
              onDeleteScene={deleteScene}
            />
          )}

          {activeTab === 'automations' && (
            <AutomationsView
              rules={state.rules}
              devices={state.devices}
              scenes={state.scenes}
              searchQuery={searchQuery}
              onToggleRule={toggleRule}
              onTestRunRule={(id) => {
                const rule = state.rules.find((r) => r.id === id);
                testRunRule(id);
                if (rule) showToast(`Executed rule: ${rule.name}`);
              }}
              onAddRule={(rule) => {
                addRule(rule);
                showToast(`Saved rule: ${rule.name}`);
              }}
              onDeleteRule={deleteRule}
            />
          )}

          {activeTab === 'energy' && (
            <EnergyView
              devices={state.devices}
              rooms={state.rooms}
              hourlyEnergy={state.hourlyEnergy}
              tariffInrPerKwh={state.tariffInrPerKwh}
            />
          )}

          {activeTab === 'family' && (
            <FamilyVoiceView
              members={state.members}
              rooms={state.rooms}
              integrations={state.integrations}
              onAddMember={(mem) => {
                addFamilyMember(mem);
                showToast(`Shared access with ${mem.name}`);
              }}
              onRemoveMember={removeFamilyMember}
              onToggleIntegration={toggleIntegration}
            />
          )}
        </main>
      </div>

      {/* Hardware Inspector Slide-Over */}
      <DeviceInspector
        device={selectedDevice}
        rooms={state.rooms}
        onClose={() => setSelectedDeviceId(null)}
        onTogglePower={() => selectedDevice && toggleDevicePower(selectedDevice.id)}
        onUpdateDevice={(patch, logTitle) =>
          selectedDevice && updateDevice(selectedDevice.id, patch, logTitle)
        }
        onToggleGang={(gangId) => selectedDevice && toggleSwitchGang(selectedDevice.id, gangId)}
        onRemoveDevice={() => {
          if (!selectedDevice) return;
          const name = selectedDevice.name;
          removeDevice(selectedDevice.id);
          showToast(`Removed ${name}`);
        }}
      />

      {/* Add / Pair Device Modal */}
      <AddDeviceModal
        open={addModalOpen}
        rooms={state.rooms}
        onClose={() => setAddModalOpen(false)}
        onPairDevice={(payload) => {
          const newId = addDevice(payload);
          setActiveTab('home');
          setSelectedRoom(payload.roomId);
          setSelectedDeviceId(newId);
          showToast(`Paired ${payload.model}`);
        }}
      />

      {/* Real-Time Activity Drawer */}
      <NotificationsDrawer
        open={alertsOpen}
        activity={state.activity}
        onClose={() => setAlertsOpen(false)}
        onMarkAllRead={markAllAlertsRead}
        onResetDemo={() => {
          resetDemoData();
          setSelectedDeviceId(null);
          showToast('Restored default DigiTap residence');
        }}
      />

      {/* Transient Confirmation Toast */}
      {toastMessage && (
        <div
          role="status"
          aria-live="polite"
          className="fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-lg bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-sm font-medium shadow-lg"
        >
          {toastMessage}
        </div>
      )}
    </div>
  );
}
