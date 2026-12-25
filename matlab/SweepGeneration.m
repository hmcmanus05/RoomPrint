
% Room measurement logarithmic sine sweep
fs = 48000;       % Sampling frequency (Hz)
T = 20;           % Sweep duration (seconds)
f0 = 20;          % Starting frequency (Hz)
f1 = 20000;       % Ending frequency (Hz)
A = 0.5;          % Peak amplitude

t = (0:round(T*fs)-1)' / fs;

% Generate logarithmic chirp
x = A * chirp(t, f0, T, f1, 'logarithmic');

% Add 1 second silence before and 3 seconds after
silenceBefore = zeros(fs,1);
silenceAfter  = zeros(3*fs,1);

playback = [silenceBefore; x; silenceAfter];

% Export playback and save reference
audiowrite('room_sweep.wav', playback, fs, 'BitsPerSample', 32);
save('room_sweep_reference.mat', ...
     'x', 'playback', 'fs', 'f0', 'f1', 'T');

% Plot reference signal
figure;
subplot(2,1,1);
plot(t,x);
xlabel('Time (s)');
ylabel('Amplitude');
title('Logarithmic Sine Sweep');

subplot(2,1,2);
spectrogram(x,1024,768,2048,fs,'yaxis');
title('Sweep Spectrogram');
