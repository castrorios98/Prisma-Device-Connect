# -*- coding: utf-8 -*-
"""Pruebas automatizadas del contrato del host simulado.
Datos ficticios, ejecución en proceso, sin red externa, sin tocar el escritorio,
pantallas ni controladores reales."""
from __future__ import annotations

from contract import *
from host_kernel import HostKernel
from simulated_driver_adapter import SimulatedDriverAdapter


def now_ms() -> int:
    import time
    return int(time.time() * 1000)


class ContractTests:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.log = []

    def check(self, condition: bool, name: str, detail=None):
        if condition:
            self.passed += 1
            self.log.append("PASS " + name)
        else:
            self.failed += 1
            self.log.append("FAIL " + name + (" :: " + str(detail) if detail is not None else ""))

    def register_and_authorize(self, k, level, code=None):
        dev_res = k.register_device("tablet-" + __import__("uuid").uuid4().hex[:4])
        dev_id = dev_res.value
        if code is None:
            code = "INV-" + __import__("uuid").uuid4().hex[:8]
        k.add_invite(code, dev_id, 600)
        self.check(k.authorize_device(dev_id, code, level).ok,
                   "autorizar dispositivo " + dev_id.value[:6])
        session_res = k.create_session(dev_id, level)
        session = session_res.value
        self.check(session is not None, "crear sesion " + session.value[:6])
        mon_res = k.create_own_monitor(session, Resolution(1280, 720), Orientation.Landscape)
        mon = mon_res.value
        self.check(mon is not None, "crear monitor propio " + mon.value[:6])
        return dev_id, session, mon

    def run(self) -> int:
        self.test_create_and_remove_own_monitor()
        self.test_foreign_monitor_rejected()
        self.test_ambiguous_id_rejected()
        self.test_second_client_rejected()
        self.test_reconnect_new_session()
        self.test_expired_invite()
        self.test_used_invite()
        self.test_revocation()
        self.test_duplicate_orders()
        self.test_unremovable_monitor()
        self.test_reboot_required_state_only()
        self.test_view_only_rejects_input()
        self.test_coordinates_aspect_and_rotation()
        self.test_error_does_not_repeat_removal_nor_invent_state()
        self.test_other_sessions_intact()
        self.report()
        return 0 if self.failed == 0 else 1

    def test_create_and_remove_own_monitor(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, session, mon = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        state = k.consult_state(session)
        self.check(state.ok and len(state.value) == 1,
                   "consultar estado: 1 monitor propio",
                   len(state.value) if state.ok else state.error)
        self.check(k.get_device_info(dev).state == HostState.SimulatedConnected,
                   "estado simulado-conectado")
        self.check(k.remove_own_monitor(session, mon).ok, "retirar monitor propio")
        after = k.consult_state(session)
        self.check(after.ok and len(after.value) == 0,
                   "estado tras retirada: 0 monitores",
                   len(after.value) if after.ok else after.error)

    def test_foreign_monitor_rejected(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev_a, s_a, mon_a = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        dev_b_id = k.register_device("otro").value
        k.add_invite("INV-B", dev_b_id, 600)
        k.authorize_device(dev_b_id, "INV-B", AuthorizationLevel.AuthorizedControl)
        s_b = k.create_session(dev_b_id, AuthorizationLevel.AuthorizedControl).value
        r = k.remove_own_monitor(s_b, mon_a)
        self.check(not r.ok and r.code == ErrorCodes.ForeignMonitor,
                   "monitor ajeno rechazado", r.code)

    def test_ambiguous_id_rejected(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev_id = k.register_device("d").value
        k.add_invite("INV-X", dev_id, 600)
        k.authorize_device(dev_id, "INV-X", AuthorizationLevel.AuthorizedControl)
        dev2_id = k.register_device("d2").value
        k.add_invite("INV-Y", dev2_id, 600)
        r = k.authorize_device(dev_id, "INV-Y", AuthorizationLevel.AuthorizedControl)
        self.check(not r.ok and r.code == ErrorCodes.AmbiguousIdentity,
                   "invitacion de otro dispositivo rechazada (ID ambiguo)", r.code)

    def test_second_client_rejected(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s1, m1 = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        r = k.create_session(dev, AuthorizationLevel.AuthorizedControl)
        self.check(not r.ok and r.code == ErrorCodes.SecondClient,
                   "segundo cliente rechazado", r.code)
        self.check(k.consult_state(s1).ok, "primera sesion intacta")

    def test_reconnect_new_session(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s1, m1 = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        k.end_session(s1)
        r = k.reconnect(dev)
        self.check(r.ok and isinstance(r.value, SessionId) and r.value != s1,
                   "reconexion con nueva sesion", r.code if not r.ok else None)
        if r.ok:
            self.check(k.consult_state(r.value).ok, "estado recuperado tras reconexion")

    def test_expired_invite(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev_id = k.register_device("d").value
        k.add_invite("INV-EXP", dev_id, 1)
        k.expire_invite("INV-EXP")
        r = k.authorize_device(dev_id, "INV-EXP", AuthorizationLevel.AuthorizedControl)
        self.check(not r.ok and r.code == ErrorCodes.InviteExpired,
                   "invitacion vencida rechazada", r.code)

    def test_used_invite(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev_id = k.register_device("d").value
        k.add_invite("INV-USE", dev_id, 600)
        k.use_invite("INV-USE")
        r = k.authorize_device(dev_id, "INV-USE", AuthorizationLevel.AuthorizedControl)
        self.check(not r.ok and r.code == ErrorCodes.InviteUsed,
                   "invitacion ya usada rechazada", r.code)

    def test_revocation(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s, m = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        self.check(k.revoke_device(dev).ok, "revocar dispositivo")
        self.check(k.get_device_info(dev).state == HostState.Revoked, "estado revocado")
        ev = InputEvent()
        ev.session = s
        ev.kind = "touch"
        ev.x = 100
        ev.y = 100
        ev.timestamp_ms = now_ms()
        ev.sequence = 1
        r = k.submit_input(ev)
        self.check(not r.ok and r.code in (ErrorCodes.SessionEnded, ErrorCodes.Revoked),
                   "sesion revocada no acepta acciones", r.code)
        r2 = k.reconnect(dev)
        self.check(not r2.ok and r2.code == ErrorCodes.Revoked,
                   "reconexion de revocado rechazada", r2.code)

    def test_duplicate_orders(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s, m = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        k.present_frame(s, m, 1)
        # Primero probar entrada duplicada (con monitor aun existente).
        ev1 = InputEvent()
        ev1.session = s
        ev1.monitor_id = m
        ev1.kind = "touch"
        ev1.x = 100
        ev1.y = 100
        ev1.timestamp_ms = now_ms()
        ev1.sequence = 5
        ev1.touch_id = "t1"
        ev1.geometry_generation = 1
        ev1.presented_frame = 1
        ev1.image_ready = True
        k.submit_input(ev1)
        ev2 = InputEvent()
        ev2.session = s
        ev2.monitor_id = m
        ev2.kind = "touch"
        ev2.x = 100
        ev2.y = 100
        ev2.timestamp_ms = now_ms()
        ev2.sequence = 5
        ev2.touch_id = "t1"
        ev2.geometry_generation = 1
        ev2.presented_frame = 1
        ev2.image_ready = True
        r3 = k.submit_input(ev2)
        self.check(not r3.ok and r3.code == ErrorCodes.DuplicateOrder,
                   "secuencia duplicada rechazada", r3.code)
        # Luego probar retirada duplicada.
        self.check(k.remove_own_monitor(s, m).ok, "primera retirada OK")
        r2 = k.remove_own_monitor(s, m)
        self.check(not r2.ok and r2.code == ErrorCodes.NotFound,
                   "segunda retirada del mismo monitor rechazada", r2.code)

    def test_unremovable_monitor(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s, m = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        r = k.remove_own_monitor(s, MonitorId.new("no-existe"))
        self.check(not r.ok, "monitor inexistente no se retira", r.code)
        self.check(len(k.consult_state(s).value) == 1,
                   "monitor propio permanece tras intento fallido")

    def test_reboot_required_state_only(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s, m = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        k.set_driver_blocked(True)
        r = k.create_own_monitor(s, Resolution(1280, 720), Orientation.Landscape)
        self.check(not r.ok and r.code == ErrorCodes.BlockedByDriver,
                   "bloqueado por controlador deniega operacion", r.code)
        self.check(k.get_device_info(dev) is not None,
                   "host sigue accesible (no se reinicio)")

    def test_view_only_rejects_input(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s, m = self.register_and_authorize(k, AuthorizationLevel.ViewOnly)
        ev = InputEvent()
        ev.session = s
        ev.kind = "touch"
        ev.x = 100
        ev.y = 100
        ev.timestamp_ms = now_ms()
        ev.sequence = 1
        r = k.submit_input(ev)
        self.check(not r.ok and r.code == ErrorCodes.ViewOnly,
                   "solo visual rechaza entradas", r.code)

    def test_coordinates_aspect_and_rotation(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s, m = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        surface = k.get_surface(s, m)
        self.check(surface is not None, "superficie sintetica disponible")
        k.present_frame(s, m, 1)
        surface = k.get_surface(s, m)
        ev_ok = InputEvent()
        ev_ok.session = s
        ev_ok.monitor_id = m
        ev_ok.kind = "touch"
        ev_ok.x = surface.margin_x + 10
        ev_ok.y = surface.margin_y + 10
        ev_ok.timestamp_ms = now_ms()
        ev_ok.sequence = 1
        ev_ok.geometry_generation = surface.geometry_generation
        ev_ok.presented_frame = surface.presented_frame
        ev_ok.image_ready = True
        self.check(k.submit_input(ev_ok).ok, "toque dentro del area aceptado")
        ev_out = InputEvent()
        ev_out.session = s
        ev_out.monitor_id = m
        ev_out.kind = "touch"
        ev_out.x = 5
        ev_out.y = 5
        ev_out.timestamp_ms = now_ms()
        ev_out.sequence = 2
        ev_out.geometry_generation = surface.geometry_generation
        ev_out.presented_frame = surface.presented_frame
        ev_out.image_ready = True
        r_out = k.submit_input(ev_out)
        self.check(not r_out.ok and r_out.code == ErrorCodes.OutOfArea,
                   "toque fuera del area rechazado", r_out.code)
        # Rotación: nueva superficie, coordenadas revalidadas contra la nueva orientación.
        rot = SyntheticSurface()
        rot.resolution = Resolution(720, 1280)
        rot.orientation = Orientation.Portrait
        rot.margin_x = 40
        rot.margin_y = 40
        self.check(rot.contains_point(700, 100),
                   "retrato: x=700 dentro del ancho efectivo")
        self.check(not rot.contains_point(1300, 100),
                   "retrato: x=1300 fuera del area")
        # Aspect ratio distinto: 1080p vs 720p.
        s1080 = SyntheticSurface()
        s1080.resolution = Resolution(1920, 1080)
        s1080.orientation = Orientation.Landscape
        self.check(s1080.contains_point(1000, 500), "1080p punto valido")
        self.check(not s1080.contains_point(2000, 500), "1080p punto fuera de ancho")

    def test_error_does_not_repeat_removal_nor_invent_state(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev, s, m = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        before = len(k.consult_state(s).value)
        r = k.remove_own_monitor(s, MonitorId.new("ajeno"))
        self.check(not r.ok, "retirada incierta falla", r.code)
        after = len(k.consult_state(s).value)
        self.check(after == before, "monitores intactos tras error",
                   "%d vs %d" % (before, after))
        self.check(k.get_device_info(dev).state == HostState.SimulatedConnected,
                   "estado no inventado")

    def test_other_sessions_intact(self):
        k = HostKernel(SimulatedDriverAdapter())
        dev_a, s_a, m_a = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl)
        dev_b, s_b, m_b = self.register_and_authorize(k, AuthorizationLevel.AuthorizedControl,
                                                     code="INV-B2")
        k.revoke_device(dev_a)
        self.check(k.consult_state(s_b).ok, "sesion B intacta tras revocar A")
        self.check(k.get_device_info(dev_b).state == HostState.SimulatedConnected,
                   "dispositivo B sigue conectado")

    def report(self):
        print("=== Pruebas del contrato PDC-001E ===")
        for line in self.log:
            print(line)
        print("=====================================")
        print("Pasadas: %d  Fallidas: %d" % (self.passed, self.failed))


if __name__ == "__main__":
    import sys
    sys.exit(ContractTests().run())
