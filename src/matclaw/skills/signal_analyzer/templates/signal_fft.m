function r = signal_fft(signal_name, fs, n_harmonics, save_plot, plot_path)
%SIGNAL_FFT  FFT-based spectral analysis for MatClaw signal_analyzer skill.
%
%   r = signal_fft(signal_name, fs)
%   r = signal_fft(signal_name, fs, n_harmonics, save_plot, plot_path)
%
%   Inputs:
%     signal_name  - name of workspace variable (char/string)
%     fs           - sampling frequency in Hz (default 1000)
%     n_harmonics  - number of harmonic peaks to report (default 3)
%     save_plot    - 1 to save PNG, 0 to skip (default 1)
%     plot_path    - output PNG path (default 'spectrum.png')
%
%   Output struct r fields:
%     dominant_freq, snr_db, harmonics, sample_count, fs,
%     plot_saved, plot_path, error_msg

if nargin < 2, fs = 1000; end
if nargin < 3, n_harmonics = 3; end
if nargin < 4, save_plot = 1; end
if nargin < 5, plot_path = 'spectrum.png'; end

r.dominant_freq = NaN;
r.snr_db        = NaN;
r.harmonics     = [];
r.sample_count  = 0;
r.fs            = fs;
r.plot_saved    = 0;
r.plot_path     = plot_path;
r.error_msg     = '';

% --- load signal from base workspace -----------------------------------
try
    x = evalin('base', signal_name);
catch me
    r.error_msg = ['Cannot read variable ''' signal_name ''': ' me.message];
    return
end

x = double(x(:));   % ensure column vector
N = length(x);
r.sample_count = N;

if N < 64
    r.error_msg = 'Signal too short (< 64 samples) for meaningful FFT.';
    return
end

% --- compute power spectrum --------------------------------------------
Y  = fft(x);
P2 = (abs(Y) / N).^2;
P1 = P2(1:floor(N/2)+1);
P1(2:end-1) = 2 * P1(2:end-1);   % one-sided correction
f  = fs * (0:floor(N/2)) / N;

% --- dominant frequency ------------------------------------------------
[pk_val, pk_idx] = max(P1(2:end));   % skip DC
pk_idx = pk_idx + 1;                 % adjust for skipped DC
r.dominant_freq = f(pk_idx);

% --- SNR (peak / mean noise floor) ------------------------------------
noise_floor = mean(P1([1:max(1,pk_idx-5), min(end,pk_idx+5):end]));
if noise_floor > 0
    r.snr_db = 10 * log10(pk_val / noise_floor);
end

% --- harmonics ---------------------------------------------------------
harm_freqs = zeros(1, n_harmonics);
for h = 1:n_harmonics
    target_freq = r.dominant_freq * (h + 1);
    [~, hidx] = min(abs(f - target_freq));
    harm_freqs(h) = f(hidx);
end
r.harmonics = harm_freqs;

% --- plot ---------------------------------------------------------------
if save_plot
    try
        fig = figure('Visible', 'off');
        semilogy(f, P1, 'b', 'LineWidth', 1.2);
        hold on
        semilogy(f(pk_idx), pk_val, 'ro', 'MarkerSize', 10, 'LineWidth', 2);
        xlabel('Frequency (Hz)');
        ylabel('Power');
        title(['Power Spectrum — ' signal_name]);
        grid on
        saveas(fig, plot_path, 'png');
        close(fig);
        r.plot_saved = 1;
    catch me
        r.error_msg = ['Plot save failed: ' me.message];
    end
end
end
