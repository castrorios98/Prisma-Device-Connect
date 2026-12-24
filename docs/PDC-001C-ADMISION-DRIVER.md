# PDC-001C — Auditoría de admisión del VDD 26.12.3: ACL, propiedad de monitores y derechos/firma

**Fecha:** 24 de diciembre de 2026. **Código auditado:** `Virtual-Display-Driver` @ `baae153a41ab5f2fae47a29268456116ecc12599` (tag **26.12.3**; commit "Select Direct3D 12 automatically and report I2C support"). **Documentación:** Prisma-Device-Connect, rama `pdc-001c-admision-driver`. **Estado:** auditoría de solo lectura sobre el código fuente; **no se descargó, instaló ni ejecutó ningún binario**, no se modificó pantalla/seguridad/GPU, no se reinició, no se gastó y no se fusionó.

## 0. Veredicto

Auditoría realizada sobre el código fuente 26.12.3. Hallazgos:

1. **ACL del pipe:** pipe global `\\.\pipe\MTTVirtualDisplayPipe` con DACL `D:(A;;GA;;;WD)` (acceso completo para Everyone/World) y dispatch sin autenticación de cliente. Solo `ReencodeCount` verifica administrador; `SETDISPLAYCOUNT`, `RELOAD_DRIVER`, los toggles y `SETGPU` no requieren admin y cualquiera puede cambiar el conteo/recargar el driver.
2. **Propiedad de monitores:** no hay identidad/ownership por cliente en el protocolo; `SETDISPLAYCOUNT` es global y `ReloadDriver` reinicia el controlador. El host no puede restringir la operación a su monitor propio ni evitar afectar otros monitores.
3. **Derechos/firma:** código MIT; firma anunciada SignPath Foundation (binario no verificado); firma de GitHub del release/tag no es Authenticode; binario prefirmado sin descargar/verificar; redistribución del binario sin modificar no asumida (pendiente legal).

Conclusión: el VDD prefirmado es usable como capa, pero la operación directa `SETDISPLAYCOUNT`/`RELOAD_DRIVER` no cumple un contrato de aislamiento por cliente. Para PDC-002 exige un mediador/host con privilegio y validación, o aceptación explícita del riesgo; modificar el driver invalida la firma y los derechos de redistribución del binario prefirmado (no asumir).

## 1. Versión exacta y base

- Release: **26.12.3** (2026-12-03), target `baae153a41ab5f2fae47a29268456116ecc12599`, tag `26.12.3`.
- Commit auditado: `baae153` — "Select Direct3D 12 automatically and report I2C support".
- Alcance: código fuente del controlador (`MttVDD\Driver.cpp`, `LICENSE`, `README.md`), no binarios.

## 2. ACL del tubo nombrado (Driver.cpp)

| Elemento | Ubicación | Valor / hallazgo |
|---|---|---|
| Nombre del pipe | `Driver.cpp:51` | `\\.\pipe\MTTVirtualDisplayPipe` (global, todas las sesiones) |
| Creación / DACL | `Driver.cpp:2396-2417` | `SECURITY_ATTRIBUTES` con SDDL `D:(A;;GA;;;WD)`; `CreateNamedPipeW` con `PIPE_UNLIMITED_INSTANCES` |
| SDDL | `Driver.cpp:2399` | `D:(A;;GA;;;WD)` → ACE de access allowed (GA) para `WD` (Everyone/World): cualquier principal local |
| Despacho | `Driver.cpp:2163` (`HandleClient`) | Lee un buffer de texto y dispatch por prefijos; **no** verifica identidad/admin antes del dispatch |
| Impersonación/admin | `Driver.cpp:145-160` (`IsPipeClientAdministrator`) | `ImpersonateNamedPipeClient` + `CheckTokenMembership(WinBuiltinAdministratorsSid)` + `RevertToSelf` |

Comandos y control de administrador observados:

| Comando | Línea | Efecto | ¿Requiere admin? |
|---|---|---|---|
| `RELOAD_DRIVER` | 2176-2178 | Recarga/reinicia el driver | No |
| `LOG_DEBUG`, `LOGGING` | 2181-2206 | Ajusta logica/debug | No |
| `HDRPLUS`, `SDR10`, `CUSTOMEDID`, `PREVENTSPOOF`, `CEAOVERRIDE`, `HARDWARECURSOR` | 2208-2284 | Cambian toggles y recargan | No |
| `SETGPU` | 2306-2321 | Cambia GPU y recarga | No |
| `SETDISPLAYCOUNT` | 2323-2338 | Cambia conteo total y recarga | No |
| `REENCODECOUNT` | 2359-2367 | Cambia recuento de reencode | **Sí** (`IsPipeClientAdministrator`) |

Conclusión de ACL: el pipe es global, accesible por Everyone con acceso completo, y el dispatch no autentica al cliente; solo `REENCODECOUNT` está restringido a administrador. Cualquier proceso local puede enviar comandos de configuración o reinicio del driver. No hay ACL por identidad/sesión del host.

## 3. Propiedad y ámbito de monitores

- `SETDISPLAYCOUNT` (`Driver.cpp:2323-2338`): parsea un entero, actualiza `vdd_settings.xml` (`UpdateXmlDisplayCountSetting`) y llaman `ReloadDriver(hPipe)` (`2338`). No transporta identidad de cliente ni objetivo de monitor; afecta el **conteo total** de displays.
- `ReloadDriver` (`2321`/`2338`) reinicia el controlador.
- No se observa en el despacho un concepto de ownership/owner por cliente o por monitor; las operaciones son globales sobre el dispositivo virtual gestionado por el driver.
- Implicación: el host no puede garantizar "crear/retirar exclusivamente el monitor propio" ni evitar afectar monitores de otros programas; el contrato mínimo PDC-001B §4.2 requiere un mediador/validación o cambios en el controlador (con los costes de firma/derechos correspondientes).

## 4. Derechos y firma

- **Licencia del código:** MIT (vdd-source `LICENSE`; copyright 2024 Virtual Display).
- **Firma anunciada:** README (`README.md:128`) indica free code signing por SignPath.io / SignPath Foundation. Es anunciada; **no verificada binariamente** (pendiente signtool sobre el paquete real).
- **Firma de GitHub:** los releases/tags firmados por el mantenedor en GitHub **no** son Authenticode del `.cat`/`.sys` (distinción PDC-001B §2.1).
- **Binario prefirmado:** no descargado/verificado (sin autorización); comprobación signtool pendiente.
- **Redistribución:** MIT cubre el código, no se asume derecho a redistribuir el binario prefirmado ni a re-firmar código modificado; requiere confirmación legal/términos SignPath.
- **Modificaciones:** añadir ACL/validación al driver cambia el binario → requiere firma propia y afecta derechos; no asumir.

## 5. Matriz de admisión (solo lectura)

| Aspecto | Estado 26.12.3 | Consecuencia para PDC-002 |
|---|---|---|
| Pipe / ACL | Global, Everyone GA, sin auth de cliente | Cualquier proceso local puede configurar/reiniciar; requiere mediador o aceptación de riesgo |
| Admin solo en | `REENCODECOUNT` | Restricción insuficiente para operaciones de monitor |
| Propiedad de monitores | Sin ownership; conteo global | No cumple exclusividad de monitor propio sin mediador |
| Firma | MIT; SignPath anunciado; binario pendiente | Verificar signtool y derechos antes de instalar |
| Modificar | Invalida firma/derechos del binario prefirmado | No modificar sin ruta de firma/legal |

## 6. Conclusión y GO/NO-GO para solicitar PDC-002

**Condicionado / NO-GO para operación directa no privilegiada con aislamiento.** El VDD 26.12.3 prefirmado es candidato viable como capa, pero el pipe no aísla por cliente y `SETDISPLAYCOUNT`/`RELOAD_DRIVER` son globales sin admin. Antes de PDC-002: (a) definir mediador/host con privilegio y validación, o aceptar explícitamente el riesgo; (b) verificación binaria de firma y derechos de redistribución; (c) autorización individual de instalación en equipo separado. Si no se resuelve (a)/(b), NO-GO para esa puerta.

## 7. Restricciones y limpieza

Sin installs/descargas de binarios, sin cambios de pantalla/seguridad/GPU, sin reinicios, gastos, merges ni despliegues. Rama `pdc-001c-admision-driver` documentada, sin fusión. El código VDD se auditó en un checkout temporal fuera de cualquier instalación.
