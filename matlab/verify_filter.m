% VERIFY_FILTER  Check the exported correction filter in MATLAB (run from the matlab/ folder).
%   Plots the frequency response and pole-zero map, checks stability, and confirms that
%   MATLAB's sosfilt reproduces the reference output made by scripts/design_filter.py.
fs  = 48000;
sos = readmatrix('../data/filter/sos_48k.csv');        % one row per section: [b0 b1 b2 a0 a1 a2]
sec = readmatrix('../data/filter/sections.csv');       % [f0_Hz gain_dB Q]
disp(array2table(sec, 'VariableNames', {'f0_Hz','gain_dB','Q'}))

% Frequency response of the cascade
f = logspace(log10(20), log10(20000), 2000);
h = freqz(sos, f, fs);
figure; semilogx(f, 20*log10(abs(h)), 'LineWidth', 1.5); grid on
xlim([20 2000]); xlabel('Frequency (Hz)'); ylabel('Gain (dB)'); title('Correction filter, fs = 48 kHz')

% Poles and zeros; every pole must sit inside the unit circle
[z, p, k] = sos2zp(sos);
figure; zplane(z, p); title('Pole-zero map')
fprintf('Largest pole radius: %.6f (must be < 1)\n', max(abs(p)));

% Reference signal check
x     = audioread('../data/filter/test_input_48k.wav');
y_ref = audioread('../data/filter/expected_output_48k.wav');
y     = sosfilt(sos, x(:,1));
fprintf('Max |MATLAB - reference| = %.2e (should be about 1e-4 or smaller)\n', max(abs(y - y_ref(:,1))));
