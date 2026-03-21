% test_control.m
% Goal: Simulate a simple motor and find the final position.

motor_data.gain = '5.0';      % BUG 1: STRING, not a number — will crash

time = 0:0.1:10;

Kp = 1000000;                  % BUG 2: Gain too high — output explodes to Inf

% This crashes: cannot multiply a char array by a number
output = time * Kp * motor_data.gain;

disp(['Final Result: ', num2str(output(end))]);
