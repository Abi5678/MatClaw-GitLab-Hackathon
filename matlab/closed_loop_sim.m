% closed_loop_sim.m
% DC Motor closed-loop PID position control simulation.
% Models the full 3rd-order linearised plant and a continuous PID
% controller, then analyses step-response performance metrics.
%
% MatClaw Self-Healing Test — intentionally contains 4 bugs:
%   BUG 1 : Ra defined as a STRING  → crashes on tf() computation
%   BUG 2 : Kp = 800               → system wildly unstable / huge overshoot
%   BUG 3 : 'output' used but never defined (should be 'y')
%   BUG 4 : scalar ' transpose inside row vector → dimension error

%% ── Motor & Plant Parameters ──────────────────────────────────────────────
J   = 0.02;          % Rotor inertia         [kg·m²]
b   = 0.15;          % Viscous friction      [N·m·s/rad]
Km  = 0.12;          % Torque / back-EMF constant [N·m/A]
Ra  = '2.5';         % BUG 1 ← should be 2.5 (number), not '2.5' (char)
La  = 0.005;         % Armature inductance   [H]

%% ── Plant Transfer Function: Theta(s)/V(s) ───────────────────────────────
% G(s) = Km / [ s·(J·La·s² + (J·Ra + b·La)·s + (b·Ra + Km²)) ]
num_G = Km;
den_G = [J*La, J*Ra + b*La, b*Ra + Km^2, 0];
G = tf(num_G, den_G);

%% ── PID Controller ────────────────────────────────────────────────────────
Kp = 800;            % BUG 2 ← far too large → step overshoot goes to ~600 %
Ki = 50;
Kd = 10;
C_pid = pid(Kp, Ki, Kd);

%% ── Closed-loop feedback system ──────────────────────────────────────────
sys_cl = feedback(C_pid * G, 1);

%% ── Step response ─────────────────────────────────────────────────────────
t_vec = 0:0.001:5;           % 5-second simulation window
[y, t_out] = step(sys_cl, t_vec);

%% ── Performance metrics ───────────────────────────────────────────────────
info      = stepinfo(y, t_out);
overshoot = info.Overshoot;       % [%]
t_rise    = info.RiseTime;        % [s]
t_settle  = info.SettlingTime;    % [s]

%% BUG 3 ← 'output' is never defined; should be y(end)
steady_state = output(end);

%% BUG 4 ← scalar' transpose inside a row-vector concat → error
metrics_vec = [overshoot, t_rise, t_settle, steady_state'];

%% ── Display results ───────────────────────────────────────────────────────
fprintf('Peak Overshoot  : %.2f %%\n', overshoot);
fprintf('Rise Time       : %.4f s\n',  t_rise);
fprintf('Settling Time   : %.4f s\n',  t_settle);
fprintf('Steady-State    : %.4f\n',    steady_state);
fprintf('Metrics Vector  : %s\n',      mat2str(metrics_vec, 4));

% MatClaw reads this line to check the constraint
disp(['Final Result: ', num2str(overshoot)]);
