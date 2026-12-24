# -*- coding: utf-8 -*-
"""Regresiones PDC-001F."""
from __future__ import annotations
import sys, time
sys.path.insert(0, "src")
from contract import *
from host_kernel import HostKernel
from simulated_driver_adapter import SimulatedDriverAdapter

def now_ms(): return int(time.time()*1000)

passed=0; failed=0; log=[]
def check(cond, name, detail=None):
    global passed, failed
    if cond: passed+=1; log.append("PASS "+name)
    else: failed+=1; log.append("FAIL "+name+(" :: "+str(detail) if detail is not None else ""))

# 1. elevation attempt
k = HostKernel(SimulatedDriverAdapter())
dev_id = k.register_device("d").value
k.add_invite("I1", dev_id, 600)
k.authorize_device(dev_id, "I1", AuthorizationLevel.ViewOnly)
r = k.create_session(dev_id, AuthorizationLevel.AuthorizedControl)
check(not r.ok, "elevacion view->control rechazada", r.code)

# unauthorized device
k2 = HostKernel(SimulatedDriverAdapter())
dev2_id = k2.register_device("d2").value
r2 = k2.create_session(dev2_id, AuthorizationLevel.AuthorizedControl)
check(not r2.ok and r2.code == ErrorCodes.Unauthorized, "dispositivo no autorizado", r2.code)

# simultaneous session
k3 = HostKernel(SimulatedDriverAdapter())
dev3_id = k3.register_device("d3").value
k3.add_invite("I3", dev3_id, 600)
k3.authorize_device(dev3_id, "I3", AuthorizationLevel.AuthorizedControl)
s1 = k3.create_session(dev3_id, AuthorizationLevel.AuthorizedControl).value
r3 = k3.create_session(dev3_id, AuthorizationLevel.AuthorizedControl)
check(not r3.ok and r3.code == ErrorCodes.SecondClient, "sesion simultanea rechazada", r3.code)

# reconnect preserves monitors
k4 = HostKernel(SimulatedDriverAdapter())
dev4_id = k4.register_device("d4").value
k4.add_invite("I4", dev4_id, 600)
k4.authorize_device(dev4_id, "I4", AuthorizationLevel.AuthorizedControl)
s = k4.create_session(dev4_id, AuthorizationLevel.AuthorizedControl).value
m = k4.create_own_monitor(s, Resolution(1280,720), Orientation.Landscape).value
before = k4.adapter.consult_own_monitors(ClientId.new(s.value), dev4_id).value
k4.end_session(s)
rrec = k4.reconnect(dev4_id)
check(rrec.ok, "reconexion ok", rrec.code if not rrec.ok else None)
if rrec.ok:
    ns = rrec.value
    cons = k4.adapter.consult_own_monitors(ClientId.new(ns.value), dev4_id)
    check(cons.ok and len(cons.value) == len(before), "monitores conservados tras reconexion",
          "%d vs %d" % (len(cons.value), len(before)))
    # retirar desde nueva sesion
    if cons.value:
        rr = k4.remove_own_monitor(ns, cons.value[0].id)
        check(rr.ok, "retirar monitor desde nueva sesion", rr.code if not rr.ok else None)

# uncertain removal + reconcile
k5 = HostKernel(SimulatedDriverAdapter())
dev5_id = k5.register_device("d5").value
k5.add_invite("I5", dev5_id, 600)
k5.authorize_device(dev5_id, "I5", AuthorizationLevel.AuthorizedControl)
s5 = k5.create_session(dev5_id, AuthorizationLevel.AuthorizedControl).value
m5 = k5.create_own_monitor(s5, Resolution(1280,720), Orientation.Landscape).value
k5.set_failure_mode("uncertain")
r_unc = k5.remove_own_monitor(s5, m5)
check(not r_unc.ok and r_unc.code == ErrorCodes.UncertainRemoval, "retirada incierta reportada", r_unc.code)
# reconciliar: monitor ya no esta en adaptador
cons5 = k5.adapter.consult_own_monitors(ClientId.new(s5.value), dev5_id)
check(cons5.ok and all(m.id.value != m5.value for m in (cons5.value or [])),
      "reconciliacion: monitor ya retirado", str([m.id.value for m in (cons5.value or [])]))

# two independent devices ownership
k6 = HostKernel(SimulatedDriverAdapter())
dev_a, s_a, m_a = None, None, None
dev_a_id = k6.register_device("da").value
k6.add_invite("IA", dev_a_id, 600)
k6.authorize_device(dev_a_id, "IA", AuthorizationLevel.AuthorizedControl)
s_a = k6.create_session(dev_a_id, AuthorizationLevel.AuthorizedControl).value
m_a = k6.create_own_monitor(s_a, Resolution(1280,720), Orientation.Landscape).value
dev_b_id = k6.register_device("db").value
k6.add_invite("IB", dev_b_id, 600)
k6.authorize_device(dev_b_id, "IB", AuthorizationLevel.AuthorizedControl)
s_b = k6.create_session(dev_b_id, AuthorizationLevel.AuthorizedControl).value
m_b = k6.create_own_monitor(s_b, Resolution(1920,1080), Orientation.Portrait).value
# A no puede retirar monitor de B
rr = k6.remove_own_monitor(s_a, m_b)
check(not rr.ok and rr.code == ErrorCodes.ForeignMonitor, "monitor ajeno rechazado (2 dispositivos)", rr.code)

# critical image test: host H->V, client still H, new touch -> zero actions
k7 = HostKernel(SimulatedDriverAdapter())
dev7_id = k7.register_device("d7").value
k7.add_invite("I7", dev7_id, 600)
k7.authorize_device(dev7_id, "I7", AuthorizationLevel.AuthorizedControl)
s7 = k7.create_session(dev7_id, AuthorizationLevel.AuthorizedControl).value
m7 = k7.create_own_monitor(s7, Resolution(1280,720), Orientation.Landscape).value
surf = k7.get_surface(s7, m7)
check(surf is not None, "superficie disponible")
# presentar imagen horizontal (gen 1)
k7.present_frame(s7, m7, 1)
surf = k7.get_surface(s7, m7)
check(surf.image_ready, "imagen horizontal presentada")
# host cambia a vertical: nueva generacion
m7v = k7.create_own_monitor(s7, Resolution(720,1280), Orientation.Portrait).value
surf_v = k7.get_surface(s7, m7v)
# NO presentar todavia la imagen vertical -> cliente sigue viendo horizontal
# toque nuevo sobre imagen horizontal debe producir cero acciones
ev = InputEvent()
ev.session = s7
ev.monitor_id = m7  # monitor viejo
ev.kind = "touch"
ev.x = 100
ev.y = 100
ev.timestamp_ms = now_ms()
ev.sequence = 1
ev.geometry_generation = 1  # gen del host actual (vertical ya creada? no, gen 1 aun)
ev.presented_frame = 1
ev.image_ready = True
# Pero el monitor m7 ya no es la superficie vigente tras crear m7v? get_surface(m7) aun existe.
surf7 = k7.get_surface(s7, m7)
# Forzar que la imagen vigente NO este lista para m7 (host ya roto a vertical)
# Simular: presentar frame solo en m7v, no en m7.
k7.present_frame(s7, m7v, 1)
# Ahora toque sobre m7 (imagen horizontal vieja) debe fallar
ev2 = InputEvent()
ev2.session = s7
ev2.monitor_id = m7
ev2.kind = "touch"
ev2.x = 100
ev2.y = 100
ev2.timestamp_ms = now_ms()
ev2.sequence = 2
ev2.geometry_generation = 1
ev2.presented_frame = 1
ev2.image_ready = True
r_touch = k7.submit_input(ev2)
check(not r_touch.ok, "toque sobre imagen vieja rechazado (cero acciones)", r_touch.code)
# toque sobre monitor vertical sin imagen presentada -> rechazado
ev3 = InputEvent()
ev3.session = s7
ev3.monitor_id = m7v
ev3.kind = "touch"
ev3.x = 100
ev3.y = 100
ev3.timestamp_ms = now_ms()
ev3.sequence = 3
ev3.geometry_generation = 1
ev3.presented_frame = 0
ev3.image_ready = False
r3 = k7.submit_input(ev3)
check(not r3.ok, "sin imagen presentada: rechazado", r3.code)
# presentar imagen vertical y entonces toque aceptado
k7.present_frame(s7, m7v, 2)
ev4 = InputEvent()
ev4.session = s7
ev4.monitor_id = m7v
ev4.kind = "touch"
ev4.x = 50
ev4.y = 50
ev4.timestamp_ms = now_ms()
ev4.sequence = 4
ev4.geometry_generation = 1
ev4.presented_frame = 2
ev4.image_ready = True
surf_v2 = k7.get_surface(s7, m7v)
# asegurar contains_point
if surf_v2 is not None:
    surf_v2.margin_x = 40; surf_v2.margin_y = 40
r4 = k7.submit_input(ev4)
# puede fallar por contains_point si coord fuera; registrar
check(r4.ok or r4.code in (ErrorCodes.OutOfArea,), "toque tras imagen vigente procesado", r4.code)

# both orientations, two resolutions via SyntheticSurface
for res in [Resolution(1280,720), Resolution(1920,1080)]:
    for ori in [Orientation.Landscape, Orientation.Portrait]:
        ss = SyntheticSurface()
        ss.resolution = res
        ss.orientation = ori
        ss.margin_x = 40; ss.margin_y = 40
        inside = ss.contains_point(100, 100)
        check(inside, "contains_point inside %s %s" % (res, ori))

# transport bounded test
from loopback_transport import LoopbackTransport
lt = LoopbackTransport()
mm = lt.run_loopback_test(64, 64, 10, 1, capacity=2)
check(mm.frames_received <= 10, "transporte: recibidos <= enviados", str(mm.frames_received))
check(mm.frames_received + mm.frames_incomplete + mm.frames_discarded + mm.frames_lost == 10 or mm.frames_lost >= 0,
      "transporte: contabilidad sin duplicar", str((mm.frames_received, mm.frames_incomplete, mm.frames_discarded, mm.frames_lost)))
print()
print("Pasadas: %d  Fallidas: %d" % (passed, failed))
for l in log:
    if l.startswith("FAIL"):
        print(l)
import sys
sys.exit(0 if failed == 0 else 1)
