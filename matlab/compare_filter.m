function compare_filter(passFile, filtFile, label)
% COMPARE_FILTER  Measured effect of the correction filter at one position.
%   compare_filter('../data/raw/x4_pass.wav', '../data/raw/x4_filt.wav', 'x4')
%   Run from the matlab/ folder. Both files are recordings of room_sweep.wav at the
%   same mic position and the same gain settings: one with the filter bypassed
%   (passthrough), one with it on. Makes two figures and saves them to ../figures/:
%     1. filtered minus passthrough vs. the designed cascade (the biquads alone)
%     2. passthrough and filtered room response vs. the target curve
%   Also prints the measured vs. designed cut at each section and the RMS error
%   to target in each correction band.
if nargin < 3, label = 'x4'; end

fsD = 48000;                                           % filter design rate
sos = readmatrix('../data/filter/sos_48k.csv');        % [b0 b1 b2 a0 a1 a2] per section
sec = readmatrix('../data/filter/sections.csv');       % [f0_Hz gain_dB Q]

% ---- Load the sweep and both recordings ----
[x,  fsx] = audioread('../data/raw/room_sweep.wav');  x  = x(:,1);
[yp, fs ] = audioread(passFile);                       yp = yp(:,1);
[yf, fs2] = audioread(filtFile);                       yf = yf(:,1);
if fs2 ~= fs, error('Recordings have different sample rates (%d vs %d Hz).', fs, fs2); end
if fsx ~= fs, x = resample(x, fs, fsx); end
fprintf('Peak level: passthrough %.1f dBFS, filtered %.1f dBFS\n', ...
        20*log10(max(abs(yp))), 20*log10(max(abs(yf))));

% ---- Impulse responses, windowed like the design (-5 to +500 ms) ----
N  = 2^nextpow2(2*max([numel(x) numel(yp) numel(yf)]));
X  = fft(x, N);
lam = 1e-3 * max(abs(X).^2);
hp = irwindow(real(ifft(fft(yp, N) .* conj(X) ./ (abs(X).^2 + lam))), fs);
hf = irwindow(real(ifft(fft(yf, N) .* conj(X) ./ (abs(X).^2 + lam))), fs);
Pp = abs(fft(hp));  Pp = Pp(1:N/2+1).^2;
Pf = abs(fft(hf));  Pf = Pf(1:N/2+1).^2;
df = fs / N;
Rp = abs(fft(yp, N));  Rp = Rp(1:N/2+1).^2;           % raw spectra, for the filter-only ratio
Rf = abs(fft(yf, N));  Rf = Rf(1:N/2+1).^2;

% ---- Smooth onto a log frequency grid ----
fq  = logspace(log10(20), log10(20000), 800)';
Sp6 = octsmooth(Pp, df, fq, 6);   Sf6 = octsmooth(Pf, df, fq, 6);   % 1/6 octave
Sp1 = octsmooth(Pp, df, fq, 1);   Sf1 = octsmooth(Pf, df, fq, 1);   % 1 octave

% ---- Figure 1: filter effect alone ----
% The room cancels in the ratio, so use the raw spectra (no window): this stays
% accurate even below the speaker's range, where the windowed response is noise.
meas = 10*log10(octsmooth(Rf, df, fq, 6) ./ octsmooth(Rp, df, fq, 6));
des  = zeros(size(fq));
for k = 1:size(sos,1)
    hk = freqz(sos(k,1:3), sos(k,4:6), fq, fsD);  des = des + 20*log10(abs(hk(:)));
end
f1 = figure('Position', [100 100 900 420]);
semilogx(fq, meas, 'LineWidth', 1.5); hold on
semilogx(fq, des, '--k', 'LineWidth', 1.5);
for k = 1:size(sec,1), xline(sec(k,1), ':', 'Color', [0.5 0.5 0.5]); end
xlim([20 20000]); ylim([-15 5]); grid on
xlabel('Frequency (Hz)'); ylabel('Gain (dB)');
legend('Measured (filtered - passthrough)', 'Designed cascade', 'Location', 'southeast');
saveas(f1, sprintf('../figures/measured_filter_effect_%s.png', label));

% ---- Figure 2: room response vs. target ----
inRef = fq >= 400 & fq <= 2000;
ref = mean(10*log10(Sp6(inRef)));                      % same reference as the design
Lp  = 10*log10(Sp6) - ref;   Lf = 10*log10(Sf6) - ref;
tgt = lowshelf_db(fq, 6, 105, fsD) - 1.5*log2(max(fq/2000, 1));
f2 = figure('Position', [100 100 900 420]);
semilogx(fq, Lp, 'LineWidth', 1.2); hold on
semilogx(fq, Lf, 'LineWidth', 1.2);
semilogx(fq, tgt, '--k', 'LineWidth', 1.5);
xlim([20 20000]); grid on
xlabel('Frequency (Hz)'); ylabel('Level re 400-2000 Hz (dB)');
legend('Passthrough', 'Filtered', 'Target', 'Location', 'southwest');
saveas(f2, sprintf('../figures/measured_before_after_%s.png', label));

% ---- Numbers for the report ----
fprintf('\nGain of the full cascade at each section center\n');
fprintf('Section   f0 (Hz)   designed (dB)   measured (dB)\n');
for k = 1:size(sec,1)
    fprintf('%4d   %9.1f   %13.1f   %13.1f\n', k, sec(k,1), ...
        interp1(fq, des, sec(k,1)), interp1(fq, meas, sec(k,1)));
end
b1 = fq >= 70 & fq <= 300;   b2 = fq >= 300 & fq <= 5000;
L1p = 10*log10(Sp1) - ref;   L1f = 10*log10(Sf1) - ref;
fprintf('\nRMS error to target     passthrough   filtered\n');
fprintf('Bass 70-300 Hz (1/6 oct)  %8.1f dB  %8.1f dB\n', rmsd(Lp(b1)-tgt(b1)),  rmsd(Lf(b1)-tgt(b1)));
fprintf('Mids 300-5000 Hz (1 oct)  %8.1f dB  %8.1f dB\n', rmsd(L1p(b2)-tgt(b2)), rmsd(L1f(b2)-tgt(b2)));
fprintf('Figures saved to ../figures/measured_*_%s.png\n', label);
end

function h = irwindow(h, fs)
% Shift the peak to 5 ms and keep -5 to +500 ms (same as the Python design).
pre = round(0.005*fs);  post = round(0.500*fs);
[~, i] = max(abs(h));
h = circshift(h(:), pre + 1 - i);
h(pre + post + 1:end) = 0;
end

function S = octsmooth(P, df, fq, n)
% Average power over a 1/n-octave band around each frequency in fq.
c  = [0; cumsum(P(:))];
lo = max(1, ceil(fq * 2^(-1/(2*n)) / df) + 1);
hi = min(numel(P), floor(fq * 2^(1/(2*n)) / df) + 1);
hi = max(hi, lo);
S  = (c(hi+1) - c(lo)) ./ (hi - lo + 1);
end

function g = lowshelf_db(f, G, fc, fs)
% RBJ low shelf (S = 1), same as the Python design.
A = 10^(G/40); w0 = 2*pi*fc/fs; al = sin(w0)/2*sqrt(2); c = cos(w0); sA = 2*sqrt(A)*al;
b = [A*((A+1)-(A-1)*c+sA), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-sA)];
a = [(A+1)+(A-1)*c+sA, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-sA];
g = 20*log10(abs(freqz(b, a, f, fs)));  g = g(:);
end

function r = rmsd(v)
r = sqrt(mean(v.^2));
end
