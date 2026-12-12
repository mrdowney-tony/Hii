import { useCallback, useEffect, useState } from 'react';
import { INITIAL_DIGITAP_STATE } from '../data/initialHomeState';
import {
  ActivityEvent,
  AutomationRule,
  DeviceCategory,
  DigiTapState,
  FamilyMember,
  RoomId,
  SmartDevice,
  SmartScene,
} from '../types/digitap';

const STORAGE_KEY = 'havells_digitap_desktop_v1';

function computeDeviceWatts(device: SmartDevice): number {
  if (!device.isOn) return 0;
  switch (device.category) {
    case 'fan': {
      const speed = device.fanSpeed ?? 3;
      return Math.round(4 + speed * 4.5);
    }
    case 'ac': {
      const modeMultiplier =
        device.acMode === 'Fan'
          ? 0.08
          : device.acMode === 'Eco'
            ? 0.72
            : device.acMode === 'Dry'
              ? 0.58
              : 1.0;
      const tempDelta = Math.max(0, 30 - (device.targetTempC ?? 24));
      return Math.round((480 + tempDelta * 66) * modeMultiplier);
    }
    case 'light': {
      const pct = (device.brightness ?? 75) / 100;
      return Math.max(2, Math.round(18 * pct));
    }
    case 'geyser':
      return 2000;
    case 'plug':
      return device.watts > 0 ? device.watts : 85;
    case 'switchboard':
      return (device.gangs ?? []).reduce((sum, g) => sum + (g.isOn ? g.watts : 0), 0);
    default:
      return 15;
  }
}

function nowLabel(): string {
  const d = new Date();
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

export function useDigiTapStore() {
  const [state, setState] = useState<DigiTapState>(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as DigiTapState;
        if (parsed && Array.isArray(parsed.devices) && Array.isArray(parsed.rooms)) {
          return parsed;
        }
      }
    } catch {
      // Fallback to initial state if storage is unreadable
    }
    return INITIAL_DIGITAP_STATE;
  });

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      // Ignore quota errors
    }
  }, [state]);

  const appendActivity = useCallback(
    (
      title: string,
      detail: string,
      source: ActivityEvent['source'],
      severity: ActivityEvent['severity'] = 'info'
    ) => {
      setState((prev) => ({
        ...prev,
        activity: [
          {
            id: `act-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
            timestamp: nowLabel(),
            title,
            detail,
            source,
            severity,
            read: false,
          },
          ...prev.activity.slice(0, 29),
        ],
      }));
    },
    []
  );

  const toggleDevicePower = useCallback((deviceId: string) => {
    setState((prev) => {
      let targetName = '';
      let nextOn = false;
      const devices = prev.devices.map((dev) => {
        if (dev.id !== deviceId) return dev;
        nextOn = !dev.isOn;
        targetName = dev.name;
        const updated: SmartDevice = {
          ...dev,
          isOn: nextOn,
          gangs: dev.gangs
            ? dev.gangs.map((g, idx) =>
                nextOn ? (idx === 0 ? { ...g, isOn: true, watts: g.watts || 18 } : g) : { ...g, isOn: false }
              )
            : undefined,
        };
        updated.watts = computeDeviceWatts(updated);
        if (updated.category === 'plug' || updated.category === 'geyser') {
          updated.currentA = Number((updated.watts / (updated.voltageV ?? 230)).toFixed(2));
        }
        return updated;
      });

      const event: ActivityEvent = {
        id: `act-${Date.now()}`,
        timestamp: nowLabel(),
        title: `${targetName} turned ${nextOn ? 'On' : 'Off'}`,
        detail: 'Updated via DigiTap Desktop Console',
        source: 'Manual',
        severity: 'info',
        read: false,
      };

      return { ...prev, devices, activity: [event, ...prev.activity.slice(0, 29)] };
    });
  }, []);

  const updateDevice = useCallback((deviceId: string, patch: Partial<SmartDevice>, logTitle?: string) => {
    setState((prev) => {
      let devName = '';
      const devices = prev.devices.map((dev) => {
        if (dev.id !== deviceId) return dev;
        devName = patch.name ?? dev.name;
        const merged: SmartDevice = { ...dev, ...patch };
        if (merged.gangs) {
          merged.isOn = merged.gangs.some((g) => g.isOn);
        }
        merged.watts = computeDeviceWatts(merged);
        if (merged.category === 'plug' || merged.category === 'geyser') {
          merged.currentA = Number((merged.watts / (merged.voltageV ?? 230)).toFixed(2));
        }
        return merged;
      });

      const nextActivity = logTitle
        ? [
            {
              id: `act-${Date.now()}`,
              timestamp: nowLabel(),
              title: logTitle,
              detail: `${devName} updated`,
              source: 'Manual' as const,
              severity: 'info' as const,
              read: false,
            },
            ...prev.activity.slice(0, 29),
          ]
        : prev.activity;

      return { ...prev, devices, activity: nextActivity };
    });
  }, []);

  const toggleSwitchGang = useCallback((deviceId: string, gangId: string) => {
    setState((prev) => {
      const devices = prev.devices.map((dev) => {
        if (dev.id !== deviceId || !dev.gangs) return dev;
        const gangs = dev.gangs.map((g) => {
          if (g.id !== gangId) return g;
          const nextOn = !g.isOn;
          return { ...g, isOn: nextOn, watts: nextOn ? (g.watts > 0 ? g.watts : 16) : 0 };
        });
        const isOn = gangs.some((g) => g.isOn);
        const updated = { ...dev, gangs, isOn };
        updated.watts = computeDeviceWatts(updated);
        return updated;
      });
      return { ...prev, devices };
    });
  }, []);

  const allDevicesOff = useCallback((roomId?: RoomId) => {
    setState((prev) => {
      const devices = prev.devices.map((dev) => {
        if (roomId && dev.roomId !== roomId) return dev;
        const updated: SmartDevice = {
          ...dev,
          isOn: false,
          watts: 0,
          currentA: dev.currentA !== undefined ? 0 : undefined,
          gangs: dev.gangs?.map((g) => ({ ...g, isOn: false, watts: 0 })),
        };
        return updated;
      });
      const scopeLabel = roomId
        ? prev.rooms.find((r) => r.id === roomId)?.name ?? 'Room'
        : 'All Rooms';
      const event: ActivityEvent = {
        id: `act-${Date.now()}`,
        timestamp: nowLabel(),
        title: `Master Off executed for ${scopeLabel}`,
        detail: 'All active appliances powered down cleanly',
        source: 'Manual',
        severity: 'warning',
        read: false,
      };
      return { ...prev, devices, activity: [event, ...prev.activity.slice(0, 29)] };
    });
  }, []);

  const runScene = useCallback((sceneId: string) => {
    setState((prev) => {
      const scene = prev.scenes.find((s) => s.id === sceneId);
      if (!scene) return prev;
      const actionMap = new Map(scene.actions.map((a) => [a.deviceId, a]));

      const devices = prev.devices.map((dev) => {
        const act = actionMap.get(dev.id);
        if (!act) return dev;
        const updated: SmartDevice = {
          ...dev,
          isOn: act.turnOn,
          fanSpeed: act.fanSpeed ?? dev.fanSpeed,
          targetTempC: act.targetTempC ?? dev.targetTempC,
          brightness: act.brightness ?? dev.brightness,
          colorTempK: act.colorTempK ?? dev.colorTempK,
          colorHex: act.colorHex ?? dev.colorHex,
        };
        updated.watts = computeDeviceWatts(updated);
        if (updated.category === 'plug' || updated.category === 'geyser') {
          updated.currentA = Number((updated.watts / (updated.voltageV ?? 230)).toFixed(2));
        }
        return updated;
      });

      const scenes = prev.scenes.map((s) =>
        s.id === sceneId ? { ...s, lastRun: `Today, ${nowLabel()}` } : s
      );

      const event: ActivityEvent = {
        id: `act-${Date.now()}`,
        timestamp: nowLabel(),
        title: `Scene activated: ${scene.name}`,
        detail: `${scene.actions.length} connected devices updated`,
        source: 'Scene',
        severity: 'info',
        read: false,
      };

      return { ...prev, devices, scenes, activity: [event, ...prev.activity.slice(0, 29)] };
    });
  }, []);

  const createScene = useCallback((scene: Omit<SmartScene, 'id'>) => {
    setState((prev) => ({
      ...prev,
      scenes: [
        { ...scene, id: `scene-${Date.now()}` },
        ...prev.scenes,
      ],
    }));
  }, []);

  const deleteScene = useCallback((sceneId: string) => {
    setState((prev) => ({
      ...prev,
      scenes: prev.scenes.filter((s) => s.id !== sceneId),
    }));
  }, []);

  const toggleRule = useCallback((ruleId: string) => {
    setState((prev) => ({
      ...prev,
      rules: prev.rules.map((r) => (r.id === ruleId ? { ...r, enabled: !r.enabled } : r)),
    }));
  }, []);

  const addRule = useCallback((rule: Omit<AutomationRule, 'id' | 'runsCount'>) => {
    setState((prev) => ({
      ...prev,
      rules: [
        { ...rule, id: `rule-${Date.now()}`, runsCount: 0 },
        ...prev.rules,
      ],
    }));
  }, []);

  const deleteRule = useCallback((ruleId: string) => {
    setState((prev) => ({
      ...prev,
      rules: prev.rules.filter((r) => r.id !== ruleId),
    }));
  }, []);

  const testRunRule = useCallback((ruleId: string) => {
    setState((prev) => {
      const rule = prev.rules.find((r) => r.id === ruleId);
      if (!rule) return prev;

      let devices = prev.devices;
      let scenes = prev.scenes;

      if (rule.targetSceneId) {
        const scene = prev.scenes.find((s) => s.id === rule.targetSceneId);
        if (scene) {
          const actionMap = new Map(scene.actions.map((a) => [a.deviceId, a]));
          devices = prev.devices.map((dev) => {
            const act = actionMap.get(dev.id);
            if (!act) return dev;
            const updated: SmartDevice = {
              ...dev,
              isOn: act.turnOn,
              fanSpeed: act.fanSpeed ?? dev.fanSpeed,
              targetTempC: act.targetTempC ?? dev.targetTempC,
              brightness: act.brightness ?? dev.brightness,
              colorTempK: act.colorTempK ?? dev.colorTempK,
            };
            updated.watts = computeDeviceWatts(updated);
            return updated;
          });
          scenes = prev.scenes.map((s) =>
            s.id === scene.id ? { ...s, lastRun: `Today, ${nowLabel()}` } : s
          );
        }
      } else if (rule.targetDeviceId) {
        devices = prev.devices.map((dev) => {
          if (dev.id !== rule.targetDeviceId) return dev;
          const updated: SmartDevice = {
            ...dev,
            isOn: rule.targetTurnOn ?? !dev.isOn,
          };
          updated.watts = computeDeviceWatts(updated);
          return updated;
        });
      }

      const rules = prev.rules.map((r) =>
        r.id === ruleId
          ? { ...r, runsCount: r.runsCount + 1, lastTriggered: `Today, ${nowLabel()}` }
          : r
      );

      const event: ActivityEvent = {
        id: `act-${Date.now()}`,
        timestamp: nowLabel(),
        title: `Automation executed: ${rule.name}`,
        detail: rule.actionSummary,
        source: 'Automation',
        severity: 'info',
        read: false,
      };

      return { ...prev, devices, scenes, rules, activity: [event, ...prev.activity.slice(0, 29)] };
    });
  }, []);

  const addDevice = useCallback(
    (payload: { name: string; model: string; category: DeviceCategory; roomId: RoomId }) => {
      const id = `dev-${Date.now()}`;
      const base: SmartDevice = {
        id,
        name: payload.name,
        model: payload.model,
        category: payload.category,
        roomId: payload.roomId,
        isOn: true,
        online: true,
        connectivity: 'Wi-Fi',
        signalDbm: -47,
        firmware: '2.5.01',
        watts: 0,
        todayKwh: 0.01,
      };

      if (payload.category === 'fan') {
        base.fanSpeed = 3;
        base.breezeMode = false;
        base.reverseMode = false;
        base.timerHours = 0;
      } else if (payload.category === 'ac') {
        base.targetTempC = 24;
        base.acMode = 'Cool';
        base.acFanSpeed = 'Auto';
        base.swing = true;
        base.sleepCurve = false;
      } else if (payload.category === 'light') {
        base.brightness = 80;
        base.colorTempK = 4000;
        base.colorHex = '#FFF2DF';
        base.circadianSync = false;
        base.musicSync = false;
      } else if (payload.category === 'plug') {
        base.voltageV = 231.2;
        base.watts = 65;
        base.currentA = 0.28;
        base.overloadCutoffW = 3000;
        base.timerHours = 0;
      } else if (payload.category === 'geyser') {
        base.voltageV = 230.5;
        base.waterTargetC = 52;
        base.waterCurrentC = 32;
        base.overloadCutoffW = 2500;
        base.timerHours = 0;
      } else if (payload.category === 'switchboard') {
        base.gangs = [
          { id: 'g1', label: 'Primary Light', isOn: true, watts: 18 },
          { id: 'g2', label: 'Accent Strip', isOn: false, watts: 0 },
          { id: 'g3', label: 'Socket 1', isOn: false, watts: 0 },
          { id: 'g4', label: 'Exhaust', isOn: false, watts: 0 },
        ];
      }

      base.watts = computeDeviceWatts(base);

      setState((prev) => ({
        ...prev,
        devices: [base, ...prev.devices],
        activity: [
          {
            id: `act-${Date.now()}`,
            timestamp: nowLabel(),
            title: `New device paired: ${base.name}`,
            detail: `${base.model} added to ${prev.rooms.find((r) => r.id === base.roomId)?.name ?? 'Home'}`,
            source: 'Manual',
            severity: 'info',
            read: false,
          },
          ...prev.activity.slice(0, 29),
        ],
      }));
      return id;
    },
    []
  );

  const removeDevice = useCallback((deviceId: string) => {
    setState((prev) => ({
      ...prev,
      devices: prev.devices.filter((d) => d.id !== deviceId),
    }));
  }, []);

  const addFamilyMember = useCallback(
    (member: Omit<FamilyMember, 'id' | 'addedAt'>) => {
      setState((prev) => ({
        ...prev,
        members: [
          ...prev.members,
          {
            ...member,
            id: `mem-${Date.now()}`,
            addedAt: 'Dec 2026',
          },
        ],
      }));
    },
    []
  );

  const removeFamilyMember = useCallback((memberId: string) => {
    setState((prev) => ({
      ...prev,
      members: prev.members.filter((m) => m.id !== memberId || m.role === 'Owner'),
    }));
  }, []);

  const toggleIntegration = useCallback((integrationId: 'alexa' | 'google' | 'ifttt') => {
    setState((prev) => {
      const devicesCount = prev.devices.length;
      const integrations = prev.integrations.map((intg) => {
        if (intg.id !== integrationId) return intg;
        const nextConnected = !intg.connected;
        return {
          ...intg,
          connected: nextConnected,
          accountLabel: nextConnected ? 'aarav.sharma@gmail.com' : 'Not linked',
          syncedDevices: nextConnected ? devicesCount : 0,
        };
      });
      return { ...prev, integrations };
    });
  }, []);

  const markAllAlertsRead = useCallback(() => {
    setState((prev) => ({
      ...prev,
      activity: prev.activity.map((a) => ({ ...a, read: true })),
    }));
  }, []);

  const resetDemoData = useCallback(() => {
    setState(INITIAL_DIGITAP_STATE);
  }, []);

  return {
    state,
    appendActivity,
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
  };
}
