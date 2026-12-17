function check_take(file)
% CHECK_TAKE  Quick pass/fail on one sweep recording before moving the mic.
%   check_take('../data/raw/x4_t2.wav')
% Good take: 0 clipped samples, peak about 0.5, length >= 23 s,
% and the sweep line reaches the top of the spectrogram.
[y, fs] = audioread(file);  y = y(:,1);
fprintf('%s | peak %.3f (%.1f dBFS) | clipped samples %d | length %.1f s\n', ...
    file, max(abs(y)), 20*log10(max(abs(y))), sum(abs(y) >= 0.999), length(y)/fs);
figure;  spectrogram(y, 4096, 3072, 4096, fs, 'yaxis');
set(gca, 'YScale', 'log');  ylim([0.02 20]);   % kHz
title(file, 'Interpreter', 'none');
end
