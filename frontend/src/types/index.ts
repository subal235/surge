/**
 * TypeScript types for Surge Dashboard
 */

export interface Run {
  id: string;
  scenario_id?: string;
  robot_id: string;
  started_at: string;
  ended_at?: string;
  status: 'running' | 'completed' | 'failed';
  trust_score?: number;
  recommendation?: string;
}

export interface Telemetry {
  id: number;
  run_id: string;
  timestamp: string;
  robot_id: string;
  position: Position;
  velocity?: Position;
  rotation?: Rotation;
  sensors: Sensors;
  current_task?: string;
  decision?: string;
  confidence?: number;
  active_stress?: ActiveStress;
}

export interface ActiveStress {
  sensor_noise: number;
  battery_drain_rate: number;
  communication_latency_ms: number;
  emergency_stop: boolean;
  stop_reason?: string;
}

export interface Position {
  x: number;
  y: number;
  z: number;
}

export interface Rotation {
  roll: number;
  pitch: number;
  yaw: number;
}

export interface Sensors {
  proximity: number[];
  camera?: CameraData;
  battery: number;
}

export interface CameraData {
  width: number;
  height: number;
  format?: string;
  data?: string;  // Base64 encoded image data
  quality?: number;
  detected_objects?: any[];
}

export interface Event {
  id: number;
  run_id: string;
  timestamp: string;
  event_type: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  details: Record<string, any>;
}

export interface Score {
  safety_score: number;
  recovery_score: number;
  efficiency_score: number;
  communication_score: number;
  overall_score: number;
  recommendation?: string;
  component_scores?: {
    safety: number;
    recovery: number;
    efficiency: number;
    communication: number;
    reliability?: number;
    adaptability?: number;
  };
}

export interface RunDetail extends Run {
  latest_telemetry?: Telemetry;
  events: Event[];
  score?: Score;
}

export interface WSMessage {
  type: 'telemetry' | 'event' | 'score_update' | 'status' | 'log';
  run_id: string;
  payload: any;
}

export interface StressInjectionRequest {
  run_id: string;
  stress_type: 'sensor_noise' | 'communication_latency' | 'dynamic_obstacle' | 'task_conflict' | 'battery_drain' | 'random';
  severity: 'low' | 'medium' | 'high' | 'critical';
  duration?: number;
  parameters?: Record<string, any>;
}
