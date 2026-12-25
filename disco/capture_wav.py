"""Record from the RoomPrint Disco capture board and save a WAV file.

Usage: python capture_wav.py COMx out.wav
"""

import struct
import sys
import wave

import serial

BAUD = 921600   # must match initUart() in init.c


def main():
    port, out = sys.argv[1], sys.argv[2]

    with serial.Serial(port, BAUD, timeout=60) as s:
        s.reset_input_buffer()
        s.write(b"C")                       # any character starts a capture
        print("Recording started")

        window = b""
        while window != b"WAV0":            # header is sent when recording ends
            b = s.read(1)
            if not b:
                sys.exit("Recording failed: no response from the board")
            window = (window + b)[-4:]
        print("Recording done")

        fs, n = struct.unpack("<II", s.read(8))
        data = s.read(2 * n)

    if len(data) < 2 * n:
        sys.exit(f"Transfer failed: received {len(data)} of {2 * n} bytes")

    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(data)
    print(f"Transfer completed: saved {out}")


if __name__ == "__main__":
    main()
