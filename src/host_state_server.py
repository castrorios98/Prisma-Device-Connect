# -*- coding: utf-8 -*-
"""Servidor de estado acotado del host simulado (solo 127.0.0.1, puerto efimero).

Expone GET /state y POST /action con acciones predefinidas. No es una API
de comandos arbitrarios. No publica en LAN, no inventa seguridad de produccion.
"""
from __future__ import annotations
import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

from contract import *
from host_kernel import HostKernel
from simulated_driver_adapter import SimulatedDriverAdapter


class StateServer:
    def __init__(self):
        self.kernel = HostKernel(SimulatedDriverAdapter())
        self.device_id = None
        self.session_id = None
        self.monitor_id = None
        self.code = "INV-HOST-001"
        self._lock = threading.Lock()
        # Pre-registrar y autorizar un dispositivo demo.
        dev_res = self.kernel.register_device("Tablet Demo")
        self.device_id = dev_res.value
        self.kernel.add_invite(self.code, self.device_id, 600)
        self.kernel.authorize_device(self.device_id, self.code,
                                     AuthorizationLevel.AuthorizedControl)

    def state(self) -> dict:
        with self._lock:
            dev = self.kernel.get_device_info(self.device_id)
            mons = []
            if self.session_id is not None:
                r = self.kernel.consult_state(self.session_id)
                if r.ok:
                    mons = [m.id.value for m in (r.value or [])]
            surf_ready = False
            if self.session_id is not None and self.monitor_id is not None:
                s = self.kernel.get_surface(self.session_id, self.monitor_id)
                surf_ready = bool(s and s.image_ready)
            return {
                "device": self.device_id.value if self.device_id else None,
                "device_state": dev.state.name if dev else None,
                "authorized": dev.authorized if dev else False,
                "capability": dev.capability.name if dev else None,
                "session": self.session_id.value if self.session_id else None,
                "monitor": self.monitor_id.value if self.monitor_id else None,
                "monitors": mons,
                "image_ready": surf_ready,
                "code": self.code,
                "mode": "control" if (dev and dev.capability == AuthorizationLevel.AuthorizedControl) else "view",
            }

    def action(self, name: str, params: dict) -> dict:
        with self._lock:
            if name == "connect":
                level = AuthorizationLevel.AuthorizedControl
                r = self.kernel.create_session(self.device_id, level)
                if not r.ok:
                    return {"ok": False, "error": r.code}
                self.session_id = r.value
                # crear monitor
                mr = self.kernel.create_own_monitor(self.session_id, Resolution(1280, 720),
                                                   Orientation.Landscape)
                if mr.ok:
                    self.monitor_id = mr.value
                return {"ok": True, "session": self.session_id.value,
                        "monitor": (self.monitor_id.value if self.monitor_id else None)}
            if name == "disconnect":
                if self.session_id is not None:
                    self.kernel.end_session(self.session_id)
                self.session_id = None
                self.monitor_id = None
                return {"ok": True}
            if name == "revoke":
                self.kernel.revoke_device(self.device_id)
                self.session_id = None
                self.monitor_id = None
                return {"ok": True}
            if name == "present_frame":
                if self.session_id is not None and self.monitor_id is not None:
                    self.kernel.present_frame(self.session_id, self.monitor_id, int(params.get("frame", 1)))
                return {"ok": True}
            if name == "create_monitor":
                if self.session_id is None:
                    return {"ok": False, "error": "NO_SESSION"}
                mr = self.kernel.create_own_monitor(self.session_id, Resolution(1280, 720),
                                                   Orientation.Landscape)
                if mr.ok:
                    self.monitor_id = mr.value
                return {"ok": mr.ok, "monitor": (self.monitor_id.value if self.monitor_id else None),
                        "error": (None if mr.ok else mr.code)}
            if name == "remove_monitor":
                if self.session_id is None or self.monitor_id is None:
                    return {"ok": False, "error": "NO_MONITOR"}
                r = self.kernel.remove_own_monitor(self.session_id, self.monitor_id)
                if r.ok:
                    self.monitor_id = None
                return {"ok": r.ok, "error": (None if r.ok else r.code)}
            if name == "submit_touch":
                if self.session_id is None or self.monitor_id is None:
                    return {"ok": False, "error": "NO_SESSION"}
                ev = InputEvent()
                ev.session = self.session_id
                ev.monitor_id = self.monitor_id
                ev.kind = "touch"
                ev.x = int(params.get("x", 0))
                ev.y = int(params.get("y", 0))
                ev.timestamp_ms = int(__import__("time").time() * 1000)
                ev.sequence = int(params.get("sequence", 1))
                ev.geometry_generation = int(params.get("geometry_generation", 0))
                ev.presented_frame = int(params.get("presented_frame", 0))
                ev.image_ready = bool(params.get("image_ready", False))
                r = self.kernel.submit_input(ev)
                return {"ok": r.ok, "error": (None if r.ok else r.code)}
            return {"ok": False, "error": "UNKNOWN_ACTION"}


class _Handler(BaseHTTPRequestHandler):
    server: "ThreadingMixIn"

    def do_GET(self):
        if self.path == "/state":
            data = json.dumps(self.server.state_server.state()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            params = json.loads(body.decode() or "{}")
        except Exception:
            params = {}
        name = params.pop("action", None)
        if not name:
            self.send_response(400)
            self.end_headers()
            return
        result = self.server.state_server.action(name, params)
        data = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


def start_server(host="127.0.0.1", port=0):
    ss = StateServer()
    httpd = ThreadingHTTPServer((host, port), _Handler)
    httpd.state_server = ss
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, ss


if __name__ == "__main__":
    httpd, ss = start_server()
    print("host state server on 127.0.0.1:%d" % httpd.server_port)
    try:
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        httpd.shutdown()
