# -*- coding: utf-8 -*-
"""Interfaz acotada para captura/transmisión/decodificación, separada del
controlador. Ensayo temporal solo loopback (127.0.0.1, puerto efímero)
de imágenes sintéticas. No abre firewall, no publica puerto LAN, no transmite
escritorio. No afirma WebRTC, seguridad remota ni calidad real."""
from __future__ import annotations

import socket
import struct
import time
import random
from dataclasses import dataclass


@dataclass
class TransportMetrics:
    width: int = 0
    height: int = 0
    frame_count: int = 0
    interval_ms: int = 0
    bytes_sent: int = 0
    bytes_received: int = 0
    frames_sent: int = 0
    frames_received: int = 0
    frames_lost: int = 0
    elapsed_ms: int = 0
    avg_fps: float = 0.0
    process_working_set_kb: int = 0
    mode: str = "calidad"
    loopback_only: bool = True


class LoopbackTransport:
    def run_loopback_test(self, width: int, height: int, frame_count: int,
                          interval_ms: int) -> TransportMetrics:
        metrics = TransportMetrics(width=width, height=height,
                                   frame_count=frame_count, interval_ms=interval_ms,
                                   mode=("fluidez" if interval_ms <= 20 else "calidad"),
                                   loopback_only=True)
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]

        received_frames = []
        lost = [0]

        import threading
        def receiver():
            try:
                conn, _ = listener.accept()
                with conn:
                    while len(received_frames) + lost[0] < frame_count:
                        header = conn.recv(5)
                        if not header:
                            break
                        ok = header[0] == 1
                        (length,) = struct.unpack("!I", header[1:5])
                        data = b""
                        while len(data) < length:
                            chunk = conn.recv(length - len(data))
                            if not chunk:
                                break
                            data += chunk
                        if not ok:
                            lost[0] += 1
                            continue
                        received_frames.append(data)
                        metrics.bytes_received += len(data)
            except Exception:
                pass
            finally:
                listener.close()

        t = threading.Thread(target=receiver, daemon=True)
        t.start()

        start = time.perf_counter()
        with socket.create_connection(("127.0.0.1", port)) as s:
            rng = random.Random(42)
            for i in range(frame_count):
                frame = self._build_synthetic_frame(width, height, i, rng)
                metrics.frames_sent += 1
                metrics.bytes_sent += len(frame)
                s.sendall(struct.pack("!B", 1) + struct.pack("!I", len(frame)) + frame)
                if interval_ms > 0 and i < frame_count - 1:
                    time.sleep(interval_ms / 1000.0)
        elapsed = time.perf_counter() - start
        metrics.elapsed_ms = int(elapsed * 1000)
        t.join(timeout=30.0)

        metrics.frames_received = len(received_frames)
        metrics.frames_lost = lost[0] + (frame_count - metrics.frames_received)
        metrics.avg_fps = (metrics.frames_received * 1000.0 / metrics.elapsed_ms) if metrics.elapsed_ms > 0 else 0.0
        # Consumo aproximado del proceso (RSS actual).
        try:
            import resource
            metrics.process_working_set_kb = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        except Exception:
            metrics.process_working_set_kb = 0
        return metrics

    def _build_synthetic_frame(self, width, height, index, rng):
        # Frame sintético: texto, líneas finas y movimiento (índice).
        # No es una captura real del escritorio.
        pixels = bytearray(width * height * 4)
        line_y = (index * 7) % height
        for y in range(height):
            for x in range(width):
                i = (y * width + x) * 4
                r = (x * 255) // width
                g = (y * 255) // height
                b = (index * 255) // (1 + (index % 3)) % 256
                if abs(y - line_y) <= 1:
                    r, g, b = 255, 0, 0
                pixels[i] = b
                pixels[i + 1] = g
                pixels[i + 2] = r
                pixels[i + 3] = 255
        return bytes(pixels)
