# -*- coding: utf-8 -*-
from __future__ import annotations
import socket
import struct
import time
import random
import threading
from dataclasses import dataclass, field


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
    frames_incomplete: int = 0
    frames_discarded: int = 0
    frames_lost: int = 0
    elapsed_ms: int = 0
    gen_ms: int = 0
    tx_ms: int = 0
    avg_fps: float = 0.0
    process_working_set_kb: object = None  # None => N/D
    mode: str = "calidad"
    loopback_only: bool = True
    ok: bool = True
    error: str = ""
    max_frame_bytes: int = 0


class LoopbackTransport:
    MAX_FRAME_BYTES = 4 * 1024 * 1024  # 4 MiB limite de tamano
    RECV_TIMEOUT = 10.0

    def run_loopback_test(self, width: int, height: int, frame_count: int,
                          interval_ms: int, capacity: int = 8) -> TransportMetrics:
        metrics = TransportMetrics(width=width, height=height,
                                   frame_count=frame_count, interval_ms=interval_ms,
                                   mode=("fluidez" if interval_ms <= 20 else "calidad"),
                                   loopback_only=True)
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]

        # Buffer acotado: descarta si supera capacidad.
        buffer = []
        lock = threading.Lock()
        received = [0]
        incomplete = [0]
        discarded = [0]
        done = threading.Event()

        def recv_exact(sock, n):
            data = b""
            while len(data) < n:
                chunk = sock.recv(n - len(data))
                if not chunk:
                    return None
                data += chunk
            return data

        def receiver():
            try:
                listener.settimeout(self.RECV_TIMEOUT)
                conn, _ = listener.accept()
                conn.settimeout(self.RECV_TIMEOUT)
                with conn:
                    for _ in range(frame_count):
                        header = recv_exact(conn, 5)
                        if header is None:
                            incomplete[0] += 1
                            break
                        ok_flag = header[0] == 1
                        (length,) = struct.unpack("!I", header[1:5])
                        if length <= 0 or length > self.MAX_FRAME_BYTES:
                            # descartar carga si existe
                            if 0 < length <= self.MAX_FRAME_BYTES:
                                recv_exact(conn, length)
                            discarded[0] += 1
                            continue
                        data = recv_exact(conn, length)
                        if data is None or len(data) != length:
                            incomplete[0] += 1
                            continue
                        if not ok_flag:
                            discarded[0] += 1
                            continue
                        with lock:
                            if len(buffer) >= capacity:
                                discarded[0] += 1
                            else:
                                buffer.append(data)
                                received[0] += 1
                                metrics.bytes_received += len(data)
            except socket.timeout:
                metrics.error = "timeout"
                metrics.ok = False
            except Exception as e:
                metrics.error = str(e)
                metrics.ok = False
            finally:
                done.set()
                try:
                    listener.close()
                except Exception:
                    pass

        t = threading.Thread(target=receiver, daemon=True)
        t.start()

        # Generacion separada de transmision.
        gen_start = time.perf_counter()
        frames = []
        rng = random.Random(42)
        for i in range(frame_count):
            frames.append(self._build_synthetic_frame(width, height, i, rng))
        gen_ms = int((time.perf_counter() - gen_start) * 1000)

        tx_start = time.perf_counter()
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=self.RECV_TIMEOUT) as s:
                s.settimeout(self.RECV_TIMEOUT)
                for i, frame in enumerate(frames):
                    metrics.frames_sent += 1
                    metrics.bytes_sent += len(frame)
                    s.sendall(struct.pack("!B", 1) + struct.pack("!I", len(frame)) + frame)
                    if interval_ms > 0 and i < frame_count - 1:
                        time.sleep(interval_ms / 1000.0)
        except Exception as e:
            metrics.error = str(e)
            metrics.ok = False
        tx_ms = int((time.perf_counter() - tx_start) * 1000)

        done.wait(timeout=self.RECV_TIMEOUT + 5.0)
        t.join(timeout=5.0)

        metrics.gen_ms = gen_ms
        metrics.tx_ms = tx_ms
        metrics.elapsed_ms = gen_ms + tx_ms
        metrics.frames_received = received[0]
        metrics.frames_incomplete = incomplete[0]
        metrics.frames_discarded = discarded[0]
        metrics.frames_lost = (frame_count - metrics.frames_received -
                               metrics.frames_incomplete - metrics.frames_discarded)
        if metrics.frames_lost < 0:
            metrics.frames_lost = 0
        metrics.avg_fps = (metrics.frames_received * 1000.0 / metrics.tx_ms) if metrics.tx_ms > 0 else 0.0
        # Memoria: intentar medir RSS real; si no se puede, N/D (None), no 0.
        try:
            import resource
            metrics.process_working_set_kb = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        except Exception:
            metrics.process_working_set_kb = None
        # Codigo de salida no cero si fallo.
        if not metrics.ok or metrics.frames_received == 0:
            metrics.ok = False
        return metrics

    def _build_synthetic_frame(self, width, height, index, rng):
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
