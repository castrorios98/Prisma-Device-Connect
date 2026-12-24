# PDC-001D — Puerta de seguridad del monitor virtual y alternativa viable

**Fecha:** 24 de diciembre de 2026. **Rama:** `pdc-001d-driver-seguro` (desde `d004a92`, sin fusión). **Estado:** investigación y diseño; sin instalación, descarga/ejecución de binarios, cambios de pantalla/seguridad/GPU, reinicio, gasto, fusión ni despliegue.

## 0. Veredicto

**NO-GO para operación directa** sobre Virtual Display Driver 26.12.3 y para cualquier variante que siga usando su pipe global sin autenticación. El upstream no ofrece una versión o parche posterior que cierre el acceso directo ni que identifique instancias/monitores propios (última release publicada: **26.12.3**, 2026-12-03, target `baae153a41ab5f2fae47a29268456116ecc12599`). Un mediador privilegiado **no** protege mientras terceros puedan acceder directamente al pipe. No se escoge ninguna opción por obligación; ninguna de las tres rutas comparadas cumple hoy el contrato de aislamiento.

## 1. Evidencia upstream (fuentes exactas)

- Repositorio: `VirtualDrivers/Virtual-Display-Driver` — https://github.com/VirtualDrivers/Virtual-Display-Driver
- Release estable más reciente: **26.12.3** (publicada 2026-12-03), target `baae153a41ab5f2fae47a29268456116ecc12599`, tag `26.12.3`. Assets x64/ARM64 + `VirtualDriverControl-2.0.1-x64.exe`. Fuente: API de releases (consultada 2026-12-24).
- Release anterior: 26.12.2 (target `d2ad2d565a740b47db2f890fdd31b3e65e6952e7`), 2026-12-03.
- No existe release posterior a 26.12.3 ni commit/PR visible que cierre la ACL del pipe o añada identidad por cliente/monitor. El código auditado en PDC-001C sigue siendo la última base disponible.
- Licencia del código: MIT (LICENSE en master). Firma anunciada: SignPath Foundation (no verificada binariamente; pendiente signtool). Firma de GitHub ≠ Authenticode.
- Instrucciones oficiales: README/wiki, CI con signtool, winget manifest 26.12.3 con SHA-256 `875B905FDC1B4B589F99BF96CDFA31CB3B813E7755738645326CEE80E275F1CC`.
- Historial/mantenimiento: proyecto activo (releases 26.12.3/26.12.2/24.12.24), IddCx 1.11. No hay evidencia de un parche de seguridad para el pipe.

## 2. Comparación de rutas (máximo tres)

| Ruta | Aislamiento real | Crear/retirar solo propio | Efecto en otras pantallas | Reinicio/reversión | Win11 x64 | Coste | Firma | Redistribución |
|---|---|---|---|---|---|---|---|---|
| A. Upstream corregido | No disponible (no existe versión posterior) | No demostrado | No demostrado | No demostrado | Sí (metadatos) | Bajo (reutilizar) | SignPath anunciado, no verificado | Pendiente legal |
| B. Otro controlador OSS firmado y mantenido | No identificado con evidencia suficiente (TabletMonitor pequeño, madurez no evidenciada; Sunshine/Deskreen no crean monitor) | No demostrado | No demostrado | No demostrado | No verificado | Desconocido | Pendiente | Pendiente |
| C. IddCx propio | Posible por diseño, pero requiere firma EV + HLK/WHCP | Sí (por diseño) | Controlable (por diseño) | Controlable (por diseño) | Sí (teórico) | Alto (desarrollo + certificado EV + pruebas) | Requiere firma propia | Depende de la firma propia |

Ninguna ruta cumple hoy. La ruta A no existe; la B no tiene evidencia; la C es viable a largo plazo pero no para el piloto ni sin presupuesto/firma.

## 3. Diseño del host independiente del controlador

El host se define independiente del controlador para poder avanzar sin tocar el sistema. Contrato mínimo (solo operaciones enumeradas, sin comandos arbitrarios):

1. **Crear monitor propio** — solicitar al controlador la creación de un monitor virtual asociado a un `monitorId` estable y a un `clientId`.
2. **Consultar estado** — enumerar monitores propios, estado online/offline, resolución/FPS, GPU seleccionada.
3. **Retirar monitor propio** — retirar únicamente el monitor cuyo `monitorId` y `clientId` coincidan; rechazar operaciones sobre monitores ajenos.
4. **Identidad estable** — asociar el dispositivo emparejado con el monitor virtual mediante `QueryDisplayConfig`/nombre de dispositivo destino; no usar número de pantalla, nombre genérico ni IP como identidad de autorización.
5. **Recuperación de ventanas** — comportamiento nativo de Windows (recordar ubicaciones); ofrecer "Recuperar ventanas" previa autorización dentro del conjunto elegido, sin recolocar todo el escritorio ni cerrar aplicaciones.

**Interfaz simulada (mock)** para preparar captura/transporte Android sin tocar el sistema: un adaptador que implementa el contrato con respuestas ficticias y estados, permitiendo desarrollar captura/transporte contra la interfaz sin ejecutar comandos reales de pantalla.

Casos de prueba positivos y negativos:

- Positivos: crear monitor propio; consultar estado; retirar monitor propio; recuperar ventanas de un conjunto elegido; reconexión con identidad estable.
- Negativos: monitor ajeno (rechazar); identidad ambigua (rechazar); segundo cliente (rechazar o aislar); pérdida de conexión (liberar solo el monitor propio); retirada fallida (reportar, no reintentar efectos inciertos); reinicio requerido (registrar sin ejecutar); paquete equivocado/firma alterada (fallo seguro).

## 4. Plan verificable y qué falta

- No instalar, descargar ni ejecutar binarios. No hay autorización para instalar el VDD.
- Si aparece una opción admisible, dejar lista la solicitud concreta de verificación de paquete para Andrés: URL exacta, tamaño, hash SHA-256, firma (signtool sobre `.cat`/`.dll`), derechos de redistribución. La instalación requerirá autorización posterior separada.
- Falta exactamente: (a) una versión/parche upstream que cierre el acceso directo al pipe y añada identidad por cliente/monitor, o (b) una ruta de firma propia y legal para un driver modificado, o (c) un controlador alternativo con evidencia suficiente de aislamiento y firma.

## 5. Índice

- `docs/PDC-001D-DRIVER-SEGURO.md` (este documento)
- `docs/PDC-001C-ADMISION-DRIVER.md` (auditoría previa)
- `docs/PDC-001B-VALIDACION-PAQUETE.md` (validación de paquete)
- `docs/PDC-001-*.md` (investigación base)

## 6. Fuentes

- Virtual Display Driver releases: https://github.com/VirtualDrivers/Virtual-Display-Driver/releases (última: 26.12.3, 2026-12-03, target `baae153a...`)
- README: https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/README.md
- CI (firma/verificación): https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/.github/workflows/ci-validation.yml
- winget manifest 26.12.3: https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/scripts/winget/26.12.3/VirtualDrivers.Virtual-Display-Driver.installer.yaml
- Microsoft IddCx: https://learn.microsoft.com/en-us/windows-hardware/drivers/display/indirect-display-driver-model-overview
- Microsoft firma de controladores: https://learn.microsoft.com/en-us/windows-hardware/drivers/develop/signing-a-driver
- SignPath (código abierto): https://signpath.org/terms

Conclusión: se mantiene **NO-GO** para operación directa. No se escoge ninguna opción por obligación. La puerta PDC-002 no se solicita hasta resolver (a)/(b)/(c).