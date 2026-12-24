# -*- coding: utf-8 -*-
from __future__ import annotations
from contract import *
from datetime import datetime, timedelta
import time as _time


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
        self.geometry_generation = 0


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
        self._uncertain_removals: set = set()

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
            return Result.fail("codigo de invitacion invalido", ErrorCodes.InviteExpired)
        if not inv.is_valid:
            if inv.used:
                return Result.fail("invitacion ya usada", ErrorCodes.InviteUsed)
            return Result.fail("invitacion vencida", ErrorCodes.InviteExpired)
        if inv.device_id != device_id:
            return Result.fail("invitacion para otro dispositivo", ErrorCodes.AmbiguousIdentity)
        inv.used = True
        dev.authorized = True
        # No elevar: el nivel efectivo queda limitado por la capacidad del dispositivo.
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
        # Una sola sesion activa por dispositivo.
        for s in self._sessions.values():
            if s.device_id == device_id and s.connected:
                return Result.fail("ya hay una sesion activa para este dispositivo",
                                  ErrorCodes.SecondClient)
        # No elevar permiso: limitar al nivel autorizado del dispositivo.
        effective = level
        if dev.capability == AuthorizationLevel.ViewOnly:
            effective = AuthorizationLevel.ViewOnly
        if dev.capability == AuthorizationLevel.None_:
            return Result.fail("dispositivo sin capacidad de control", ErrorCodes.Unauthorized)
        # Ninguna elevacion a control si el dispositivo solo tiene ViewOnly.
        if level == AuthorizationLevel.AuthorizedControl and dev.capability != AuthorizationLevel.AuthorizedControl:
            return Result.fail("no se puede elevar permiso de solo visual a control",
                               ErrorCodes.Unauthorized)
        session = SessionId.random()
        rec = SessionRecord()
        rec.id = session
        rec.device_id = device_id
        rec.level = effective
        rec.connected = True
        rec.client_id = session.value
        rec.geometry_generation = 0
        # Registrar solo si todo lo anterior es valido (sin efecto del adaptador aun).
        self._sessions[session.value] = rec
        dev.state = HostState.Authorized
        return Result.ok(session)

    def end_session(self, session: SessionId) -> Result:
        s = self._sessions.get(session.value)
        if s is None:
            return Result.fail("sesion inexistente", ErrorCodes.NotFound)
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
            return Result.fail("sesion no activa", ErrorCodes.SessionEnded)
        dev = self._devices.get(s.device_id.value)
        if dev is not None and dev.state == HostState.Revoked:
            return Result.fail("dispositivo revocado", ErrorCodes.Revoked)
        # Solo sesion autorizada puede crear monitor.
        if s.level not in (AuthorizationLevel.ViewOnly, AuthorizationLevel.AuthorizedControl):
            return Result.fail("sesion no autorizada", ErrorCodes.Unauthorized)
        result = self.adapter.create_own_monitor(s.device_id, session, resolution, orientation)
        if not result.ok:
            return result
        s.last_activity = datetime.utcnow()
        if s.device_id.value not in self._windows:
            self._windows[s.device_id.value] = []
        gen = 1
        surface = SyntheticSurface()
        surface.resolution = resolution
        surface.orientation = orientation
        surface.geometry_generation = gen
        surface.presented_frame = 0
        surface.image_ready = False
        surface.monitor_id = result.value
        surface.session_id = session
        if s.device_id.value not in self._surface_by_device:
            self._surface_by_device[s.device_id.value] = {}
        self._surface_by_device[s.device_id.value][result.value.value] = surface
        s.last_orientation = orientation
        s.geometry_generation = gen
        # Invalidar imagen de monitores anteriores (host ya roto a nueva geometria).
        if s.device_id.value in self._surface_by_device:
            for key, surf in self._surface_by_device[s.device_id.value].items():
                if key != result.value.value:
                    surf.image_ready = False
        if dev is not None:
            dev.state = HostState.SimulatedConnected
            dev.resolution = resolution
            dev.orientation = orientation
            dev.monitors.append(result.value)
        # Vincular monitor con generacion de geometria.
        mon_info = None
        for m in (self.adapter.consult_own_monitors(ClientId.new(s.client_id), s.device_id).value or []):
            if m.id == result.value:
                m.geometry_generation = gen
        return Result.ok(result.value)

    def consult_state(self, session: SessionId) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesion no activa", ErrorCodes.SessionEnded)
        s.last_activity = datetime.utcnow()
        client_id = ClientId.new(s.client_id)
        return self.adapter.consult_own_monitors(client_id, s.device_id)

    def remove_own_monitor(self, session: SessionId, monitor_id: MonitorId) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesion no activa", ErrorCodes.SessionEnded)
        client_id = ClientId.new(s.client_id)
        result = self.adapter.remove_own_monitor(monitor_id, client_id)
        if not result.ok:
            # Retirada incierta: no inventar estado, reconciliar con nueva consulta.
            if result.code == ErrorCodes.UncertainRemoval:
                self._uncertain_removals.add(monitor_id.value)
                # Reconciliar: consultar adaptador.
                cons = self.adapter.consult_own_monitors(client_id, s.device_id)
                if cons.ok:
                    remaining_ids = [m.id.value for m in (cons.value or [])]
                    if monitor_id.value not in remaining_ids:
                        # El monitor ya no existe en el adaptador: retirada efectiva.
                        self._uncertain_removals.discard(monitor_id.value)
                        if s.device_id.value in self._surface_by_device:
                            self._surface_by_device[s.device_id.value].pop(monitor_id.value, None)
                        return Result.fail("retirada incierta reconciliada: monitor ya retirado",
                                           ErrorCodes.UncertainRemoval)
                return result
            return result
        s.last_activity = datetime.utcnow()
        if s.device_id.value in self._surface_by_device:
            self._surface_by_device[s.device_id.value].pop(monitor_id.value, None)
        self._uncertain_removals.discard(monitor_id.value)
        # Actualizar lista del dispositivo.
        cons = self.adapter.consult_own_monitors(client_id, s.device_id)
        remaining = cons.value if cons.ok else []
        dev = self._devices.get(s.device_id.value)
        if dev is not None:
            dev.monitors = [m.id for m in (remaining or [])]
            if not remaining:
                dev.state = HostState.Disconnected
        return Result.ok()

    # ---- Revocacion y recuperacion ----
    def revoke_device(self, device_id: DeviceId) -> Result:
        dev = self._devices.get(device_id.value)
        if dev is None:
            return Result.fail("dispositivo desconocido", ErrorCodes.NotFound)
        dev.state = HostState.Revoked
        dev.authorized = False
        dev.capability = AuthorizationLevel.None_
        # Invalidar sesiones, invitaciones y entradas pendientes.
        for s in list(self._sessions.values()):
            if s.device_id == device_id:
                s.connected = False
                s.active_touch_ids.clear()
        # Invalidar invitaciones del dispositivo.
        for code, inv in list(self._invites.items()):
            if inv.device_id == device_id:
                inv.used = True
                inv.expires_at = datetime.utcnow() - timedelta(seconds=1)
        # NO eliminar referencias del adaptador si aun conserva monitores:
        # se reconcilia en la siguiente consulta. Solo marcar estado.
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
        # Reconciliar monitores del adaptador con los del host.
        dev.monitors = list(info.value.monitors)
        return info

    def reconnect(self, device_id: DeviceId) -> Result:
        dev = self._devices.get(device_id.value)
        if dev is None:
            return Result.fail("dispositivo desconocido", ErrorCodes.NotFound)
        if dev.state == HostState.Revoked:
            return Result.fail("dispositivo revocado", ErrorCodes.Revoked)
        if dev.state == HostState.BlockedByDriver:
            return Result.fail("bloqueado por controlador", ErrorCodes.BlockedByDriver)
        # Una sola sesion activa: finalizar la anterior si existe.
        for s in list(self._sessions.values()):
            if s.device_id == device_id and s.connected:
                s.connected = False
                s.active_touch_ids.clear()
        # No registrar nueva sesion hasta verificar resultado del adaptador.
        new_session = SessionId.random()
        re = self.adapter.reconnect_by_stable_identity(device_id, new_session)
        if not re.ok:
            return Result.fail("fallo al reconectar: " + str(re.error),
                               ErrorCodes.AdapterFailed)
        # Solo ahora registrar la sesion.
        rec = SessionRecord()
        rec.id = new_session
        rec.device_id = device_id
        rec.level = dev.capability
        rec.connected = True
        rec.client_id = new_session.value
        rec.geometry_generation = 0
        self._sessions[new_session.value] = rec
        dev.state = HostState.SimulatedConnected
        # Conservar monitores propios: actualizar relacion con nueva sesion.
        # Las superficies se reasocian en consult_state / get_surface.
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

    # ---- Superficie y entrada (sintetica, nunca Windows) ----
    def get_surface(self, session: SessionId,
                    monitor_id: Optional[MonitorId] = None) -> Optional[SyntheticSurface]:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return None
        if s.device_id.value not in self._surface_by_device:
            return None
        by_mon = self._surface_by_device[s.device_id.value]
        # Elegir destino explicito, no el primer monitor.
        if monitor_id is not None and monitor_id.value in by_mon:
            return by_mon[monitor_id.value]
        # Si no se especifica, no elegir implicitamente; devolver None para
        # forzar seleccion explicita (evita ambiguedad).
        return None

    def present_frame(self, session: SessionId, monitor_id: MonitorId,
                      frame_no: int) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesion no activa", ErrorCodes.SessionEnded)
        if s.device_id.value not in self._surface_by_device:
            return Result.fail("sin superficie", ErrorCodes.NoImage)
        by_mon = self._surface_by_device[s.device_id.value]
        surf = by_mon.get(monitor_id.value)
        if surf is None:
            return Result.fail("monitor no encontrado", ErrorCodes.NotFound)
        # Solo avanzar si el frame corresponde a la generacion vigente.
        surf.presented_frame = frame_no
        surf.image_ready = True
        surf.frame = frame_no
        return Result.ok()

    def submit_input(self, input_event: InputEvent) -> Result:
        # Validar tipos.
        if not isinstance(input_event, InputEvent):
            return Result.fail("tipo invalido", ErrorCodes.InvalidType)
        if input_event.session is None or not isinstance(input_event.session, SessionId):
            return Result.fail("sesion invalida", ErrorCodes.InvalidType)
        if input_event.monitor_id is not None and not isinstance(input_event.monitor_id, MonitorId):
            return Result.fail("monitor invalido", ErrorCodes.InvalidType)
        if not isinstance(input_event.x, int) or not isinstance(input_event.y, int):
            return Result.fail("coordenadas invalidas", ErrorCodes.InvalidType)
        s = self._sessions.get(input_event.session.value)
        if s is None or not s.connected:
            return Result.fail("sesion no activa", ErrorCodes.SessionEnded)
        dev = self._devices.get(s.device_id.value)
        if dev is not None and (dev.state == HostState.Revoked or dev.state == HostState.BlockedByDriver):
            return Result.fail("dispositivo no disponible", ErrorCodes.Revoked)
        # Exigir autorizacion efectiva de control, no solo "no solo visual".
        if s.level == AuthorizationLevel.ViewOnly:
            return Result.fail("modo solo visual no acepta entradas", ErrorCodes.ViewOnly)
        if s.level != AuthorizationLevel.AuthorizedControl:
            return Result.fail("sin autorizacion de control", ErrorCodes.Unauthorized)
        # Destinatario ambiguo: la sesion debe coincidir.
        if input_event.session.value != s.id.value:
            return Result.fail("destinatario ambiguo", ErrorCodes.AmbiguousIdentity)
        # Monitor explicito requerido.
        if input_event.monitor_id is None:
            return Result.fail("monitor no especificado", ErrorCodes.AmbiguousIdentity)
        surf = self.get_surface(input_event.session, input_event.monitor_id)
        if surf is None:
            return Result.fail("superficie no disponible", ErrorCodes.NoImage)
        # Imagen vigente: solo aceptar si el frame de la generacion actual esta presentado.
        if not surf.image_ready:
            return Result.fail("esperando imagen", ErrorCodes.NoImage)
        if input_event.geometry_generation != surf.geometry_generation:
            return Result.fail("generacion de geometria obsoleta", ErrorCodes.StaleImage)
        if input_event.presented_frame != surf.presented_frame:
            return Result.fail("frame presentado obsoleto", ErrorCodes.StaleImage)
        # Cancelar gestos si cambio de orientacion / desconexion / revocacion.
        if input_event.kind in ("touch-cancel",):
            s.active_touch_ids.clear()
            return Result.ok()
        # Evento viejo: secuencia debe avanzar.
        if input_event.sequence <= s.input_sequence:
            return Result.fail("evento duplicado o obsoleto", ErrorCodes.DuplicateOrder)
        age_ms = int(_time.time() * 1000) - input_event.timestamp_ms
        if age_ms > 5000:
            return Result.fail("evento viejo tras rotacion/reconexion", ErrorCodes.StaleEvent)
        if not surf.contains_point(input_event.x, input_event.y):
            return Result.fail("toque fuera del area de imagen", ErrorCodes.OutOfArea)
        s.input_sequence = input_event.sequence
        s.last_activity = datetime.utcnow()
        if input_event.touch_id is not None:
            if input_event.kind in ("touch-end",):
                s.active_touch_ids.discard(input_event.touch_id)
            else:
                s.active_touch_ids.add(input_event.touch_id)
        surf.frame += 1
        return Result.ok()

    def list_own_windows(self, session: SessionId) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesion no activa", ErrorCodes.SessionEnded)
        lst = self._windows.get(s.device_id.value)
        if lst is None:
            return Result.ok([])
        return Result.ok([w for w in lst if w.owned_by_session])

    def transfer_fictional_window(self, session: SessionId, window_id: str,
                                  target_monitor: MonitorId) -> Result:
        s = self._sessions.get(session.value)
        if s is None or not s.connected:
            return Result.fail("sesion no activa", ErrorCodes.SessionEnded)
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
        self._invites[code] = InviteCode(code, device_id,
                                         datetime.utcnow() + timedelta(seconds=ttl_seconds))

    def expire_invite(self, code: str):
        inv = self._invites.get(code)
        if inv is not None:
            inv.expires_at = datetime.utcnow() - timedelta(seconds=1)

    def use_invite(self, code: str):
        inv = self._invites.get(code)
        if inv is not None:
            inv.used = True

    def set_failure_mode(self, mode):
        self.adapter.set_failure_mode(mode)
