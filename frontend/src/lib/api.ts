/**
 * API client for Surge backend
 */

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000';

export async function fetchRuns() {
  const res = await fetch(`${BACKEND_URL}/api/runs`);
  if (!res.ok) throw new Error('Failed to fetch runs');
  return res.json();
}

export async function fetchRun(id: string) {
  const res = await fetch(`${BACKEND_URL}/api/runs/${id}`);
  if (!res.ok) throw new Error('Failed to fetch run');
  return res.json();
}

export async function createRun(robotId: string = 'robot_001') {
  const res = await fetch(`${BACKEND_URL}/api/runs`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      robot_id: robotId,
    }),
  });

  if (!res.ok) throw new Error('Failed to create run');
  return res.json();
}

export async function completeRun(id: string) {
  const res = await fetch(`${BACKEND_URL}/api/runs/${id}/complete`, {
    method: 'POST',
  });

  if (!res.ok) throw new Error('Failed to complete run');
  return res.json();
}

export async function fetchRunScore(id: string) {
  const res = await fetch(`${BACKEND_URL}/api/runs/${id}/score`);
  if (!res.ok) throw new Error('Failed to fetch score');
  return res.json();
}

export async function injectStress(params: {
  run_id: string;
  stress_type: string;
  severity: string;
  duration?: number;
  parameters?: Record<string, any>;
}) {
  const res = await fetch(`${BACKEND_URL}/api/stress/inject`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(params),
  });

  if (!res.ok) throw new Error('Failed to inject stress');
  return res.json();
}

export async function fetchStressTypes() {
  const res = await fetch(`${BACKEND_URL}/api/stress/types`);
  if (!res.ok) throw new Error('Failed to fetch stress types');
  return res.json();
}

export async function generateReport(runId: string, provider: string = 'openai') {
  const res = await fetch(`${BACKEND_URL}/api/runs/${runId}/report?provider=${provider}`, {
    method: 'POST',
  });

  if (!res.ok) throw new Error('Failed to generate report');
  return res.json();
}

// Chaos Scenario API
export async function fetchChaosScenarios() {
  const res = await fetch(`${BACKEND_URL}/api/chaos/scenarios`);
  if (!res.ok) throw new Error('Failed to fetch chaos scenarios');
  return res.json();
}

export async function injectChaosScenario(params: {
  run_id: string;
  scenario_id: string;
  severity?: string;
  parameters?: Record<string, any>;
}) {
  const res = await fetch(`${BACKEND_URL}/api/chaos/inject`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(params),
  });

  if (!res.ok) throw new Error('Failed to inject chaos scenario');
  return res.json();
}

export async function injectChaosScenarioChain(params: {
  run_id: string;
  scenario_chain: Array<{scenario_id: string; delay: number; duration?: number}>;
}) {
  const res = await fetch(`${BACKEND_URL}/api/chaos/inject-chain`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(params),
  });

  if (!res.ok) throw new Error('Failed to inject chaos scenario chain');
  return res.json();
}

// Webots Streaming API
export async function startWebotsStream(runId: string) {
  const res = await fetch(`${BACKEND_URL}/api/runs/${runId}/start-webots`, {
    method: 'POST',
  });

  if (!res.ok) throw new Error('Failed to start Webots stream');
  return res.json();
}

export async function stopWebotsStream(runId: string) {
  const res = await fetch(`${BACKEND_URL}/api/runs/${runId}/stop-webots`, {
    method: 'POST',
  });

  if (!res.ok) throw new Error('Failed to stop Webots stream');
  return res.json();
}
