# -*- coding: utf-8 -*-
"""Contrato tipado del host simulado PDC-001F."""
from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional


class AuthorizationLevel(Enum):
    None_ = 0
    ViewOnly = 1
    AuthorizedControl = 2


class HostState(Enum):
    Unpaired = 0
    Authorized = 1
    Waiting = 2
    SimulatedConnected = 3
    Disconnected = 4
    UncertainRemoval = 5
    Revoked = 6
    BlockedByDriver = 7


class Orientation(Enum):
    Portrait = 0
    Landscape = 1


class OpaqueId:
    def __init__(self, value: str):
        if not value:
            raise ValueError("id vacia")
        self._value = value

    @property
    def value(self) -> str:
        return self._value

    def __eq__(self, other):
        return isinstance(other, OpaqueId) and type(other) is type(self) and self._value == other._value

    def __hash__(self):
        return hash((type(self), self._value))

    def __str__(self):
        return self._value


class DeviceId(OpaqueId):
    @staticmethod
    def new(value: str) -> "DeviceId":
        return DeviceId(value)

    @staticmethod
    def random() -> "DeviceId":
        import uuid
        return DeviceId(uuid.uuid4().hex)


class SessionId(OpaqueId):
    @staticmethod
    def new(value: str) -> "SessionId":
        return SessionId(value)

    @staticmethod
    def random() -> "SessionId":
        import uuid
        return SessionId(uuid.uuid4().hex)


class MonitorId(OpaqueId):
    @staticmethod
    def new(value: str) -> "MonitorId":
        return MonitorId(value)

    @staticmethod
    def random() -> "MonitorId":
        import uuid
        return MonitorId(uuid.uuid4().hex)


class ClientId(OpaqueId):
    @staticmethod
    def new(value: str) -> "ClientId":
        return ClientId(value)

    @staticmethod
    def random() -> "ClientId":
        import uuid
        return ClientId(uuid.uuid4().hex)


class Resolution:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height

    def __eq__(self, other):
        return isinstance(other, Resolution) and self.width == other.width and self.height == other.height

    def __hash__(self):
        return hash((self.width, self.height))

    def __str__(self):
        return "%dx%d" % (self.width, self.height)


class Result:
    def __init__(self, ok: bool, value=None, error: Optional[str] = None, code: str = "OK"):
        self.ok = ok
        self.value = value
        self.error = error
        self.code = code

    @staticmethod
    def ok(value=None) -> "Result":
        return Result(True, value, None, "OK")

    @staticmethod
    def fail(error: str, code: str) -> "Result":
        return Result(False, None, error, code)


class ErrorCodes:
    Ok = "OK"
    NotFound = "NOT_FOUND"
    Unauthorized = "UNAUTHORIZED"
    ForeignMonitor = "FOREIGN_MONITOR"
    AmbiguousIdentity = "AMBIGUOUS_IDENTITY"
    SecondClient = "SECOND_CLIENT"
    SessionEnded = "SESSION_ENDED"
    InviteExpired = "INVITE_EXPIRED"
    InviteUsed = "INVITE_USED"
    Revoked = "REVOKED"
    DuplicateOrder = "DUPLICATE_ORDER"
    UncertainRemoval = "UNCERTAIN_REMOVAL"
    RebootRequired = "REBOOT_REQUIRED"
    ViewOnly = "VIEW_ONLY"
    OutOfArea = "OUT_OF_AREA"
    StaleEvent = "STALE_EVENT"
    BlockedByDriver = "BLOCKED_BY_DRIVER"
    Invalid = "INVALID"
    InvalidType = "INVALID_TYPE"
    NoImage = "NO_IMAGE"
    StaleImage = "STALE_IMAGE"
    AdapterFailed = "ADAPTER_FAILED"


class MonitorInfo:
    def __init__(self):
        self.id: Optional[MonitorId] = None
        self.device_id: Optional[DeviceId] = None
        self.session: Optional[SessionId] = None
        self.resolution: Optional[Resolution] = None
        self.orientation: Optional[Orientation] = None
        self.simulated: bool = True
        self.surface_id: Optional[str] = None
        self.client_id: Optional[str] = None
        self.geometry_generation: int = 0


class DeviceInfo:
    def __init__(self):
        self.id: Optional[DeviceId] = None
        self.name: str = ""
        self.authorized: bool = False
        self.capability: AuthorizationLevel = AuthorizationLevel.None_
        self.state: HostState = HostState.Unpaired
        self.resolution: Optional[Resolution] = None
        self.orientation: Optional[Orientation] = None
        self.monitors: List[MonitorId] = []
        self.last_client_id: Optional[str] = None


class InviteCode:
    def __init__(self, code: str, device_id: DeviceId, expires_at):
        self.code = code
        self.device_id = device_id
        self.expires_at = expires_at
        self.used = False

    @property
    def is_valid(self) -> bool:
        from datetime import datetime
        return not self.used and datetime.utcnow() < self.expires_at


class SyntheticSurface:
    """Superficie sintética. Identifica sesión, monitor, generación de
    geometría y fotograma presentado."""
    def __init__(self):
        import uuid
        self.surface_id = uuid.uuid4().hex
        self.resolution: Optional[Resolution] = None
        self.orientation: Orientation = Orientation.Landscape
        self.margin_x: int = 40
        self.margin_y: int = 40
        self.scale: int = 1
        self.text_lines: List[str] = []
        self.lines: List[str] = []
        self.frame: int = 0
        self.geometry_generation: int = 0
        self.presented_frame: int = 0
        self.image_ready: bool = False
        self.monitor_id: Optional[MonitorId] = None
        self.session_id: Optional[SessionId] = None

    @property
    def is_portrait(self) -> bool:
        return self.orientation == Orientation.Portrait

    def contains_point(self, x: int, y: int) -> bool:
        if self.resolution is None:
            return False
        # Convención única: la resolución describe la imagen tal como se
        # presenta. En retrato se intercambia ancho/alto.
        if self.is_portrait:
            w = self.resolution.height
            h = self.resolution.width
        else:
            w = self.resolution.width
            h = self.resolution.height
        return (self.margin_x <= x < w - self.margin_x and
                self.margin_y <= y < h - self.margin_y)

    def logical_resolution(self) -> Resolution:
        if self.resolution is None:
            return Resolution(0, 0)
        if self.is_portrait:
            return Resolution(self.resolution.height, self.resolution.width)
        return Resolution(self.resolution.width, self.resolution.height)


class InputEvent:
    def __init__(self):
        self.session: Optional[SessionId] = None
        self.monitor_id: Optional[MonitorId] = None
        self.kind: str = ""
        self.x: int = 0
        self.y: int = 0
        self.timestamp_ms: int = 0
        self.sequence: int = 0
        self.touch_id: Optional[str] = None
        self.geometry_generation: int = 0
        self.presented_frame: int = 0
        self.image_ready: bool = False


class ISimulatedDriverAdapter:
    def create_own_monitor(self, device_id: DeviceId, session: SessionId,
                           resolution: Resolution, orientation: Orientation) -> Result:
        raise NotImplementedError

    def consult_own_monitors(self, client_id: ClientId, device_id: DeviceId) -> Result:
        raise NotImplementedError

    def remove_own_monitor(self, monitor_id: MonitorId, client_id: ClientId) -> Result:
        raise NotImplementedError

    def recover_state_after_disconnect(self, device_id: DeviceId) -> Result:
        raise NotImplementedError

    def reconnect_by_stable_identity(self, device_id: DeviceId, new_session: SessionId) -> Result:
        raise NotImplementedError

    # Inyección de fallos explícitos para pruebas de retirada incierta.
    def set_failure_mode(self, mode: Optional[str]):
        raise NotImplementedError


class IHostKernel:
    def register_device(self, name: str) -> Result:
        raise NotImplementedError

    def authorize_device(self, device_id: DeviceId, invite_code: str,
                         level: AuthorizationLevel) -> Result:
        raise NotImplementedError

    def create_session(self, device_id: DeviceId, level: AuthorizationLevel) -> Result:
        raise NotImplementedError

    def end_session(self, session: SessionId) -> Result:
        raise NotImplementedError

    def create_own_monitor(self, session: SessionId, resolution: Resolution,
                           orientation: Orientation) -> Result:
        raise NotImplementedError

    def consult_state(self, session: SessionId) -> Result:
        raise NotImplementedError

    def remove_own_monitor(self, session: SessionId, monitor_id: MonitorId) -> Result:
        raise NotImplementedError

    def revoke_device(self, device_id: DeviceId) -> Result:
        raise NotImplementedError

    def recover_state(self, device_id: DeviceId) -> Result:
        raise NotImplementedError

    def reconnect(self, device_id: DeviceId) -> Result:
        raise NotImplementedError

    def get_device_info(self, device_id: DeviceId) -> Optional[DeviceInfo]:
        raise NotImplementedError

    def submit_input(self, input_event: InputEvent) -> Result:
        raise NotImplementedError

    def get_surface(self, session: SessionId,
                    monitor_id: Optional[MonitorId] = None) -> Optional[SyntheticSurface]:
        raise NotImplementedError

    def present_frame(self, session: SessionId, monitor_id: MonitorId,
                      frame_no: int) -> Result:
        raise NotImplementedError
