# -*- coding: utf-8 -*-
"""Punto de entrada PDC-001E (host simulado)."""
from __future__ import annotations

import sys

from contract import *
from host_kernel import HostKernel
from simulated_driver_adapter import SimulatedDriverAdapter
from loopback_transport import LoopbackTransport
from contract_tests import ContractTests


def main() -> int:
    print("Prisma Device Connect - PDC-001E (host simulado)")
    print("Rama: pdc-001e-host-simulado  |  Base: pdc-001d-driver-seguro @ 29f5662")
    print()

    rc = ContractTests().run()
    print()

    print("=== Ensayo loopback de transporte (imagenes sinteticas) ===")
    transport = LoopbackTransport()
    configs = [(1280, 720, 33), (1920, 1080, 33), (1280, 720, 16)]
    for w, h, interval in configs:
        m = transport.run_loopback_test(w, h, 30, interval)
        print("Modo={0} {1}x{2} frames={3} enviados={4} recibidos={5} perdidos={6} "
              "bytesTx={7} bytesRx={8} ms={9} fps={10:.2f} worksetKb={11}".format(
            m.mode, m.width, m.height, m.frame_count, m.frames_sent, m.frames_received,
            m.frames_lost, m.bytes_sent, m.bytes_received, m.elapsed_ms, m.avg_fps,
            m.process_working_set_kb))
    print("Nota: ensayo sintetico en loopback. No demuestra WebRTC, seguridad remota, "
          "calidad real ni 60 FPS.")
    print()
    return rc


if __name__ == "__main__":
    sys.exit(main())
