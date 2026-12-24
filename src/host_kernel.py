# -*- coding: utf-8 -*-
"""Núcleo del host Windows (simulado). Orquesta dispositivos, sesiones,
monitores propios y autorización. Nunca toca el escritorio, pantallas
ni controladores reales; delega en el adaptador simulado."""
from __future__ import annotations

from contract import *
from datetime import datetime, timedelta


class SessionRecord:
    def __init__(self):
        self.id = None
        self.device_id = None
        self.level = AuthorizationLevel.None_
        self.connected = False
        self.client_id = None
        self.created_at = datetime.utcnow()
        self.last_activity = datetime.utcnow()
        self.input_sequence = 0
        self.active_touch_ids = set()
        self.last_orientation = Orientation.Landscape


class FictionalWindow:
    def __init__(self):
        self.id = ""
        self.title = ""
        self.on_monitor = None
        self.owned_by_session = False


class HostKernel(IHostKernel):
    def __init__(self, adapter: ISimulatedDriverAdapter):
        self.adapter = adapter
        self._devices: dict = {}
        self._sessions: dict = {}
        self._invites: dict = {}
        self._windows: dict = {}
        self._surface_by_device: dict = {}

    # ---- Registro y emparejamiento ----
    def register_device(self, name: str) -> Result:
        dev_id = DeviceId.random()
        info = DeviceInfo()
        info.id = dev_id
        info.name = name or "dispositivo"
        info.state = HostState.Unpaired
        info.capability = AuthorizationLevel.None_
        self._devices[dev_id.value] = info
        return Result.ok(dev_id)

    def authorize_device(self, device_id: DeviceId, invite_code: str,
                         level: AuthorizationLevel) -> Result:
        dev = self._devices.get(device_id.value)
        if dev is None:
            return Result.fail("dispositivo desconocido", ErrorCodes.NotFound)
        if dev.state == HostState.Revoked:
            return Result.fail("dispositivo revocado", ErrorCodes.Revoked)
        if dev.state == HostState.BlockedByDriver:
            return Result.fail("bloqueado por controlador", ErrorCodes.BlockedByDriver)
        inv = self._invites.get(invite_code)
        if inv is None:
            return Result.fail("código de invitación inválido", ErrorCodes.InviteExpired)
        if not inv.is_valid:
            if inv.used:
                return Result.fail("invitación ya usada", ErrorCodes.InviteUsed)
            return Result.fail("invitación vencida", ErrorCodes.InviteExpired)
        if inv.device_id != device_id:
            return Result.fail("invitación para otro dispositivo", ErrorCodes.AmbiguousIdentity)
        inv.used = True
        dev.authorized = True
        dev.capability = level
        dev.state = HostState.Authorized
        return Result.ok()

    def create_session(self, device_id: DeviceId, level: AuthorizationLevel) -> Result:
        dev = self._devices.get(device_id.value)
        if dev is None:
            return Result.fail("dispositivo desconocido", ErrorCodes.NotFound)
        if not dev.authorized:
            return Result.fail("dispositivo no autorizado", ErrorCodes.Unauthorized)
        if dev.state == HostState.Revoked:
            return Result.fail("dispositivo revocado", ErrorCodes.Revoked)
        if dev.state == HostState.BlockedByDriver:
            return Result.fail("bloqueado por controlador", ErrorCodes.BlockedByDriver)
        # Otro cliente: no permitir sesión concurrente sobre un dispositivo ya conectado.
        for s in self._sessions.values():
            if s.device_id == device_id and s.connected:
                return Result.fail("ya hay una sesión activa para este dispositivo",
                                  ErrorCodes.SecondClient)
        session = SessionId.random()
        rec = SessionRecord()
        rec.id = session
        rec.device_id = device_id
        rec.level = level
        rec.connected = True
        rec.client_id = session.value
        self._sessions[session.value] = rec
        dev.state = HostState.Authorized
        return Result.ok(session)

    def end_session(self, session: SessionId) -> Result:
        s = self._sessions.get(session.value)
        if s is None:
            return Result.fail("sesión inexistente", ErrorCodes.NotFound)
        s.connected = False
        dev = self._devices.get(s.device_id.value)
        if dev is not None:
            dev.state = HostState.Disconnected
        s.active_touch_ids.clear()
        return Result.ok()

    # ---- Monitores propios ----
    def create_own_monitor(self, session: SessionId, resolution: Resolution,
                           orientation: Orientation) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesión no activa", ErrorCodes.SessionEnded)
        dev = self._devices.get(s.device_id.value)
        if dev is not None and dev.state == HostState.Revoked:
            return Result.fail("dispositivo revocado", ErrorCodes.Revoked)
        result = self.adapter.create_own_monitor(s.device_id, session, resolution, orientation)
        if not result.ok:
            return result
        s.last_activity = datetime.utcnow()
        if s.device_id.value not in self._windows:
            self._windows[s.device_id.value] = []
        surface = SyntheticSurface()
        surface.resolution = resolution
        surface.orientation = orientation
        if s.device_id.value not in self._surface_by_device:
            self._surface_by_device[s.device_id.value] = {}
        self._surface_by_device[s.device_id.value][result.value.value] = surface
        s.last_orientation = orientation
        if dev is not None:
            dev.state = HostState.SimulatedConnected
            dev.resolution = resolution
            dev.orientation = orientation
            dev.monitors.append(result.value)
        return Result.ok(result.value)

    def consult_state(self, session: SessionId) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesión no activa", ErrorCodes.SessionEnded)
        s.last_activity = datetime.utcnow()
        client_id = ClientId.new(s.client_id)
        return self.adapter.consult_own_monitors(client_id, s.device_id)

    def remove_own_monitor(self, session: SessionId, monitor_id: MonitorId) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesión no activa", ErrorCodes.SessionEnded)
        client_id = ClientId.new(s.client_id)
        result = self.adapter.remove_own_monitor(monitor_id, client_id)
        if not result.ok:
            return result
        s.last_activity = datetime.utcnow()
        if s.device_id.value in self._surface_by_device:
            self._surface_by_device[s.device_id.value].pop(monitor_id.value, None)
        remaining = self.adapter.consult_own_monitors(client_id, s.device_id).value or []
        if len(remaining) == 0:
            dev = self._devices.get(s.device_id.value)
            if dev is not None:
                dev.state = HostState.Disconnected
                dev.monitors.clear()
        return Result.ok()

    # ---- Revocación y recuperación ----
    def revoke_device(self, device_id: DeviceId) -> Result:
        dev = self._devices.get(device_id.value)
        if dev is None:
            return Result.fail("dispositivo desconocido", ErrorCodes.NotFound)
        dev.state = HostState.Revoked
        dev.authorized = False
        dev.capability = AuthorizationLevel.None_
        for s in list(self._sessions.values()):
            if s.device_id == device_id:
                s.connected = False
                s.active_touch_ids.clear()
        if device_id.value in self._devices:
            self._devices[device_id.value].monitors.clear()
        return Result.ok()

    def recover_state(self, device_id: DeviceId) -> Result:
        dev = self._devices.get(device_id.value)
        if dev is None:
            return Result.fail("dispositivo desconocido", ErrorCodes.NotFound)
        info = self.adapter.recover_state_after_disconnect(device_id)
        if not info.ok:
            return info
        info.value.authorized = dev.authorized
        info.value.capability = dev.capability
        info.value.state = dev.state
        info.value.name = dev.name
        return info

    def reconnect(self, device_id: DeviceId) -> Result:
        dev = self._devices.get(device_id.value)
        if dev is None:
            return Result.fail("dispositivo desconocido", ErrorCodes.NotFound)
        if dev.state == HostState.Revoked:
            return Result.fail("dispositivo revocado", ErrorCodes.Revoked)
        if dev.state == HostState.BlockedByDriver:
            return Result.fail("bloqueado por controlador", ErrorCodes.BlockedByDriver)
        session = SessionId.random()
        rec = SessionRecord()
        rec.id = session
        rec.device_id = device_id
        rec.level = dev.capability
        rec.connected = True
        rec.client_id = session.value
        self._sessions[session.value] = rec
        new_session = session
        re = self.adapter.reconnect_by_stable_identity(device_id, session)
        if not re.ok:
            return re
        dev.state = HostState.SimulatedConnected
        # Devolvemos la sesión nueva en el value (envuelta en un holder).
        return Result.ok(new_session)

    def get_device_info(self, device_id: DeviceId) -> Optional[DeviceInfo]:
        dev = self._devices.get(device_id.value)
        if dev is None:
            return None
        info = DeviceInfo()
        info.id = dev.id
        info.name = dev.name
        info.authorized = dev.authorized
        info.capability = dev.capability
        info.state = dev.state
        info.resolution = dev.resolution
        info.orientation = dev.orientation
        info.monitors = list(dev.monitors)
        info.last_client_id = dev.last_client_id
        return info

    # ---- Superficie y entrada (sintética, nunca Windows) ----
    def get_surface(self, session: SessionId) -> Optional[SyntheticSurface]:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return None
        dev = self._devices.get(s.device_id.value)
        if s.device_id.value in self._surface_by_device:
            by_mon = self._surface_by_device[s.device_id.value]
            if dev is not None and dev.monitors:
                mon = dev.monitors[0]
                if mon.value in by_mon:
                    return by_mon[mon.value]
        return SyntheticSurface()

    def submit_input(self, input_event: InputEvent) -> Result:
        s = self._sessions.get(input_event.session.value if input_event.session else None)
        if s is None or not s.connected:
            return Result.fail("sesión no activa", ErrorCodes.SessionEnded)
        dev = self._devices.get(s.device_id.value)
        if dev is not None and (dev.state == HostState.Revoked or dev.state == HostState.BlockedByDriver):
            return Result.fail("dispositivo no disponible", ErrorCodes.Revoked)
        if s.level == AuthorizationLevel.ViewOnly:
            return Result.fail("modo solo visual no acepta entradas", ErrorCodes.ViewOnly)
        # Destinatario ambiguo: la sesión debe pertenecer al dispositivo del evento.
        if input_event.session is None or input_event.session.value != s.id.value:
            return Result.fail("destinatario ambiguo", ErrorCodes.AmbiguousIdentity)
        # Evento viejo: secuencia debe avanzar.
        if input_event.sequence <= s.input_sequence:
            return Result.fail("evento duplicado o obsoleto", ErrorCodes.DuplicateOrder)
        # Antigüedad del evento (retraso tras rotación/reconexión).
        import time as _time
        age_ms = int(_time.time() * 1000) - input_event.timestamp_ms
        if age_ms > 5000:
            return Result.fail("evento viejo tras rotación/reconexión", ErrorCodes.StaleEvent)
        surface = self.get_surface(input_event.session)
        if surface is None:
            return Result.fail("superficie no disponible", ErrorCodes.NotFound)
        if not surface.contains_point(input_event.x, input_event.y):
            return Result.fail("toque fuera del área de imagen", ErrorCodes.OutOfArea)
        s.input_sequence = input_event.sequence
        s.last_activity = datetime.utcnow()
        if input_event.touch_id is not None:
            if input_event.kind in ("touch-cancel", "touch-end"):
                s.active_touch_ids.discard(input_event.touch_id)
            else:
                s.active_touch_ids.add(input_event.touch_id)
        surface.frame += 1
        return Result.ok()

    def list_own_windows(self, session: SessionId) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesión no activa", ErrorCodes.SessionEnded)
        lst = self._windows.get(s.device_id.value)
        if lst is None:
            return Result.ok([])
        return Result.ok([w for w in lst if w.owned_by_session])

    def transfer_fictional_window(self, session: SessionId, window_id: str,
                                  target_monitor: MonitorId) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesión no activa", ErrorCodes.SessionEnded)
        lst = self._windows.get(s.device_id.value)
        if lst is None:
            return Result.fail("ventana no encontrada", ErrorCodes.NotFound)
        win = None
        for w in lst:
            if w.id == window_id and w.owned_by_session:
                win = w
                break
        if win is None:
            return Result.fail("ventana ajena o inexistente", ErrorCodes.ForeignMonitor)
        state = self.consult_state(session)
        if not state.ok or not any(m.id == target_monitor for m in (state.value or [])):
            return Result.fail("monitor destino no es propio", ErrorCodes.ForeignMonitor)
        win.on_monitor = target_monitor
        return Result.ok()

    # ---- Utilidades para pruebas ----
    def inject_window(self, session: SessionId, window_id: str, title: str, monitor: MonitorId):
        s = self._sessions.get(session.value)
        if s is None:
            return
        if s.device_id.value not in self._windows:
            self._windows[s.device_id.value] = []
        w = FictionalWindow()
        w.id = window_id
        w.title = title
        w.on_monitor = monitor
        w.owned_by_session = True
        self._windows[s.device_id.value].append(w)

    def set_driver_blocked(self, blocked: bool):
        self.adapter.blocked_by_driver = blocked

    def add_invite(self, code: str, device_id: DeviceId, ttl_seconds: int):
        self._invites[code] = InviteCode(code, device_id, datetime.utcnow() + timedelta(seconds=ttl_seconds))

    def expire_invite(self, code: str):
        inv = self._invites.get(code)
        if inv is not None:
            inv.expires_at = datetime.utcnow() - timedelta(seconds=1)

    def use_invite(self, code: str):
        inv = self._invites.get(code)
        if inv is not None:
            inv.used = True
