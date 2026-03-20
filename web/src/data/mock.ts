export const runs = [
  { id: 'RUN-001', project: 'Motor PID Tuning', status: 'COMPLETED', model: 'Nemotron-9B', activity: '2 min ago', skill: 'pid_optimizer', kp: 1.2, ki: 0.3, kd: 0.05 },
  { id: 'RUN-002', project: 'Signal FFT Analysis', status: 'ACTIVE', model: 'Nemotron-9B', activity: '12 min ago', skill: 'signal_analyzer', kp: null, ki: null, kd: null },
  { id: 'RUN-003', project: 'Workspace Audit', status: 'COMPLETED', model: 'Claude-3.5', activity: '1 hr ago', skill: 'workspace_auditor', kp: null, ki: null, kd: null },
  { id: 'RUN-004', project: 'Simulink Runner', status: 'ARCHIVED', model: 'Nemotron-9B', activity: '3 hr ago', skill: 'simulink_runner', kp: null, ki: null, kd: null },
  { id: 'RUN-005', project: 'Code Review — pid_eval.m', status: 'COMPLETED', model: 'Nemotron-9B', activity: '5 hr ago', skill: 'code_reviewer', kp: null, ki: null, kd: null },
  { id: 'RUN-006', project: 'GitLab Bug Report #3', status: 'COMPLETED', model: 'Claude-3.5', activity: '1 day ago', skill: 'gitlab_reporter', kp: null, ki: null, kd: null },
  { id: 'RUN-007', project: 'Adaptive Cruise Control', status: 'ARCHIVED', model: 'Nemotron-9B', activity: '2 days ago', skill: 'pid_optimizer', kp: 0.9, ki: 0.15, kd: 0.08 },
]

export const sparkData = [
  [3,5,2,8,6,9,4,7,5,8],
  [1,4,6,3,7,5,8,2,9,6],
  [5,3,8,1,6,4,9,7,2,5],
  [2,7,4,9,3,6,1,8,5,7],
]

export const pidHistory = [
  { iter: 1, rise: 2.1, overshoot: 54.8 },
  { iter: 2, rise: 1.7, overshoot: 38.2 },
  { iter: 3, rise: 1.4, overshoot: 22.1 },
  { iter: 4, rise: 1.1, overshoot: 11.4 },
  { iter: 5, rise: 0.9, overshoot: 5.2 },
  { iter: 6, rise: 0.84, overshoot: 3.4 },
]

export const memoryUsage = [
  { name: 'wave_sin', mb: 2825, cls: 'double' },
  { name: 'X', mb: 120, cls: 'double' },
  { name: 'Y', mb: 88, cls: 'double' },
  { name: 'pid_gains', mb: 0.1, cls: 'struct' },
  { name: 't', mb: 12, cls: 'double' },
]

export const chatHistory = [
  { role: 'user', text: 'run pid optimizer', ts: '14:22' },
  { role: 'ai', text: '✅ PID tuning succeeded! Rise time: 0.84s — moderate response.\n📈 Overshoot: 3.43% — excellent.\n🎛️ Final gains: Kp=1.2000, Ki=0.3000, Kd=0.0500', ts: '14:22' },
  { role: 'user', text: 'analyze signal wave_sin', ts: '14:25' },
  { role: 'ai', text: '📡 Signal analysis complete for `wave_sin`.\n🎵 Dominant frequency: 1.00 Hz\n📶 SNR: 52.3 dB — clean signal 🟢\n📏 10,000 samples at 1000 Hz (10.00s)', ts: '14:25' },
  { role: 'user', text: 'review matclaw_demo.m', ts: '14:28' },
  { role: 'ai', text: '🔍 Code review complete for `matclaw_demo.m`.\n🟢 Quality score: 84/100 (Grade B)\n🟡 2 warnings, 0 errors.\n💡 Consider adding nargin checks to exported functions.', ts: '14:28' },
]

export const visionArtifacts = [
  { id: 1, title: 'PID Step Response', subtitle: 'pid_optimizer · 2 min ago', color: '#06b6d4', icon: '📈', desc: 'Rise 0.84s, Overshoot 3.4%' },
  { id: 2, title: 'Power Spectrum', subtitle: 'signal_analyzer · 12 min ago', color: '#a855f7', icon: '📡', desc: 'Dominant 1 Hz, SNR 52 dB' },
  { id: 3, title: 'Workspace Usage', subtitle: 'workspace_auditor · 1 hr ago', color: '#10b981', icon: '🔬', desc: '6 vars, 2827 MB total' },
  { id: 4, title: 'Simulink Sim', subtitle: 'simulink_runner · 3 hr ago', color: '#f59e0b', icon: '⚙️', desc: 'flight_control.slx, T=10s' },
  { id: 5, title: 'Code Quality Map', subtitle: 'code_reviewer · 5 hr ago', color: '#06b6d4', icon: '🔍', desc: 'Score 84/100, Grade B' },
  { id: 6, title: 'Memory Heatmap', subtitle: 'workspace_auditor · 1 day ago', color: '#a855f7', icon: '🧠', desc: 'wave_sin dominates at 2.8 GB' },
]

export const skills = [
  { name: 'pid_optimizer', label: 'PID Optimizer', color: '#06b6d4', active: true },
  { name: 'workspace_auditor', label: 'Workspace Auditor', color: '#10b981', active: true },
  { name: 'signal_analyzer', label: 'Signal Analyzer', color: '#a855f7', active: true },
  { name: 'code_reviewer', label: 'Code Reviewer', color: '#06b6d4', active: false },
  { name: 'report_generator', label: 'Report Generator', color: '#f59e0b', active: false },
  { name: 'gitlab_reporter', label: 'GitLab Reporter', color: '#fc6d26', active: true },
  { name: 'simulink_runner', label: 'Simulink Runner', color: '#10b981', active: false },
]

export const telemetry = [
  { label: 'Latency', value: '142ms', trend: '+3ms', up: false },
  { label: 'Throughput', value: '2.4 MB/s', trend: '+0.2', up: true },
  { label: 'Memory', value: '2827 MB', trend: '-48 MB', up: true },
  { label: 'Iterations', value: '6', trend: 'converged', up: true },
]
