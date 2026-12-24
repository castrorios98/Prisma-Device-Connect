# -*- coding: utf-8 -*-
"""Adaptador de controlador SIMULADO.

Nunca instala, toca ni consulta un controlador real de Windows.
Todas las respuestas son ficticias y están marcadas como simuladas:
una respuesta ficticia nunca se muestra como monitor real de Windows.
"""
from contract import *

import uuid


class SimulatedDriverAdapter(ISimulatedDriverAdapter):
    def __init__(self):
        self._monitors: dict = {}
        self.blocked_by_driver: bool = False

    def create_own_monitor(self, device_id: DeviceId, session: SessionId,
                           resolution: Resolution, orientation: Orientation) -> Result:
        if self.blocked_by_driver:
            return Result.fail("controlador bloqueado: puerta de admisión cerrada",
                               ErrorCodes.BlockedByDriver)
        monitor_id = MonitorId.random()
        info = MonitorInfo()
        info.id = monitor_id
        info.device_id = device_id
        info.session = session
        info.resolution = resolution
        info.orientation = orientation
        info.simulated = True
        info.surface_id = uuid.uuid4().hex
        info.client_id = session.value
        self._monitors[monitor_id.value] = info
        return Result.ok(monitor_id)

    def consult_own_monitors(self, client_id: ClientId, device_id: DeviceId) -> Result:
        own = []
        for m in self._monitors.values():
            if m.device_id == device_id and m.client_id == client_id.value:
                copy = MonitorInfo()
                copy.id = m.id
                copy.device_id = m.device_id
                copy.session = m.session
                copy.resolution = m.resolution
                copy.orientation = m.orientation
                copy.simulated = True
                copy.surface_id = m.surface_id
                copy.client_id = m.client_id
                own.append(copy)
        return Result.ok(own)

    def remove_own_monitor(self, monitor_id: MonitorId, client_id: ClientId) -> Result:
        m = self._monitors.get(monitor_id.value)
        if m is None:
            return Result.fail("monitor no encontrado", ErrorCodes.NotFound)
        # Propiedad por instancia: solo la sesión dueña (clientId) retira su propio monitor.
        if m.client_id != client_id.value:
            return Result.fail("monitor ajeno: solo se retira el monitor propio",
                               ErrorCodes.ForeignMonitor)
        del self._monitors[monitor_id.value]
        return Result.ok()

    def recover_state_after_disconnect(self, device_id: DeviceId) -> Result:
        info = DeviceInfo()
        info.id = device_id
        info.name = "dispositivo-" + device_id.value[:6]
        info.state = HostState.Disconnected
        for m in self._monitors.values():
            if m.device_id == device_id:
                info.monitors.append(m.id)
        return Result.ok(info)

    def reconnect_by_stable_identity(self, device_id: DeviceId, new_session: SessionId) -> Result:
        count = 0
        for kv in self._monitors.values():
            if kv.device_id == device_id:
                kv.session = new_session
                count += 1
        return Result.ok(count > 0)
