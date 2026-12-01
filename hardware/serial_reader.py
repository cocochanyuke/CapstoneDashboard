"""Provisional CSF2 decoder verified against the supplied capture; CRC not verified."""
import threading
import time
import numpy as np

class Decoder:
    def __init__(self):
        self.buf = bytearray()
    def feed(self, data):
        self.buf.extend(data)
        while True:
            pos = self.buf.find(b'CSF2')
            if pos < 0:
                self.buf = self.buf[-3:]
                return
            del self.buf[:pos]
            if len(self.buf) < 562:
                return
            if self.buf[558:562] != b'CSF2' or self.buf[22] > 7:
                del self.buf[:1]
                continue
            frame = bytes(self.buf[:558]); del self.buf[:558]
            yield frame[22], np.frombuffer(frame[44:556], dtype='<u2')

class SerialReader:
    def __init__(self, port, path):
        import serial
        self.ser = serial.Serial(port, 1500000, timeout=0.15)
        try:
            self.file = open(path, 'xb')
        except Exception:
            self.ser.close(); raise
        self.path = path
        self.stop = threading.Event(); self.lock = threading.Lock()
        self.error = None; self.frames = 0; self.bytes = 0
        self.sums = np.zeros(8); self.counts = np.zeros(8, dtype=int)
        self.peaks = np.zeros(8); self.saturation = 0
        self.thread = threading.Thread(target=self.run, daemon=True); self.thread.start()
    def run(self):
        decoder = Decoder()
        try:
            while not self.stop.is_set():
                data = self.ser.read(4096)
                if not data: continue
                self.file.write(data)
                with self.lock:
                    self.bytes += len(data)
                    for ch, samples in decoder.feed(data):
                        self.frames += 1
                        self.sums[ch] += samples.sum(dtype=np.float64)
                        self.counts[ch] += len(samples)
                        self.peaks[ch] = max(self.peaks[ch], float(samples.max()))
                        self.saturation += int(np.count_nonzero(samples == 65535))
        except Exception as exc:
            self.error = str(exc)
        finally:
            self.file.close(); self.ser.close()
    def drain(self):
        with self.lock:
            vals = {i: self.sums[i]/self.counts[i] for i in range(8) if self.counts[i]}
            self.sums.fill(0); self.counts.fill(0); self.peaks.fill(0)
            return vals, self.frames, self.bytes, self.saturation
    def close(self):
        self.stop.set(); self.thread.join()
