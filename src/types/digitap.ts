export type DeviceCategory = 'fan' | 'ac' | 'light' | 'plug' | 'geyser' | 'switchboard';

export type RoomId = 'living' | 'bedroom' | 'study' | 'kitchen';

export interface Room {
  id: RoomId;
  name: string;
  floor: string;
  ambientTempC: number;
  humidityPct: number;
}

export type AcMode = 'Cool' | 'Eco' | 'Dry' | 'Fan' | 'Auto';
export type AcFanSpeed = 'Auto' | 'Low' | 'Med' | 'High';

export interface SwitchGang {
  id: string;
  label: string;
  isOn: boolean;
  watts: number;
}

export interface SmartDevice {
  id: string;
  name: string;
  model: string;
  category: DeviceCategory;
  roomId: RoomId;
  isOn: boolean;
  online: boolean;
  connectivity: 'Wi-Fi' | 'BLE Mesh';
  signalDbm: number;
  firmware: string;
  watts: number;
  todayKwh: number;
  // Fan specifics
  fanSpeed?: number; // 1-6
  breezeMode?: boolean;
  reverseMode?: boolean;
  timerHours?: number; // 0 = off
  // AC specifics
  targetTempC?: number; // 16-30
  acMode?: AcMode;
  acFanSpeed?: AcFanSpeed;
  swing?: boolean;
  sleepCurve?: boolean;
  // Light specifics
  brightness?: number; // 1-100
  colorTempK?: number; // 2700-6500
  colorHex?: string;
  circadianSync?: boolean;
  musicSync?: boolean;
  // Plug & Geyser specifics
  voltageV?: number;
  currentA?: number;
  overloadCutoffW?: number;
  waterTargetC?: number; // 35-75 for geyser
  waterCurrentC?: number;
  // Switchboard specifics
  gangs?: SwitchGang[];
}

export interface SceneAction {
  deviceId: string;
  turnOn: boolean;
  fanSpeed?: number;
  targetTempC?: number;
  brightness?: number;
  colorTempK?: number;
  colorHex?: string;
}

export interface SmartScene {
  id: string;
  name: string;
  description: string;
  category: 'Daily' | 'Focus' | 'Comfort' | 'Security';
  lastRun?: string;
  actions: SceneAction[];
}

export type TriggerType = 'Schedule' | 'Temperature' | 'Device State' | 'Sunset' | 'IFTTT Webhook';

export interface AutomationRule {
  id: string;
  name: string;
  enabled: boolean;
  triggerType: TriggerType;
  triggerSummary: string;
  conditionSummary: string;
  actionSummary: string;
  targetSceneId?: string;
  targetDeviceId?: string;
  targetTurnOn?: boolean;
  runsCount: number;
  lastTriggered?: string;
}

export interface FamilyMember {
  id: string;
  name: string;
  email: string;
  role: 'Owner' | 'Admin' | 'Member' | 'Guest';
  avatarUrl?: string;
  allowedRooms: RoomId[];
  addedAt: string;
}

export interface VoiceIntegration {
  id: 'alexa' | 'google' | 'ifttt';
  name: string;
  provider: string;
  connected: boolean;
  accountLabel: string;
  syncedDevices: number;
  sampleCommands: string[];
}

export interface ActivityEvent {
  id: string;
  timestamp: string;
  title: string;
  detail: string;
  source: 'Manual' | 'Scene' | 'Automation' | 'Voice';
  severity: 'info' | 'warning';
  read: boolean;
}

export interface HourlyEnergyPoint {
  label: string;
  kwh: number;
  costInr: number;
}

export type WorkspaceTab = 'home' | 'scenes' | 'automations' | 'energy' | 'family';

export interface DigiTapState {
  homeName: string;
  rooms: Room[];
  devices: SmartDevice[];
  scenes: SmartScene[];
  rules: AutomationRule[];
  members: FamilyMember[];
  integrations: VoiceIntegration[];
  activity: ActivityEvent[];
  hourlyEnergy: HourlyEnergyPoint[];
  tariffInrPerKwh: number;
}
