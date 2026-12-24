# PDC-001B — Validación verificable del paquete de controlador de pantalla virtual

**Fecha:** 24 de diciembre de 2026 (Costa Rica). **Repositorio:** Prisma-Device-Connect. **Rama:** `pdc-001b-validacion-driver`. **Base:** `main` @ `c407996` (verificación: HEAD real; `ee49d973` existe y tiene 2 entregas posteriores — `8719937` ENCARGO-PDC-001B y `c407996` índice README, ambas del 24/12 — por lo tanto se parte de `c407996`, el HEAD real de main). **Estado:** investigación concreta, análisis de fuentes y diagnóstico de solo lectura. **No se descargó, instaló, ejecutó ni modificó ningún controlador, ni se tocó configuración de pantalla, seguridad ni GPU.** Ningún binario instalado; comprobación binaria (signtool sobre .cat/.dll) dejada pendiente.

## 0. Resumen ejecutivo y veredicto

**Veredicto: GO condicional para solicitar el piloto PDC-002.**

Candidato provisional para la primera puerta (monitor extendido real, Windows 11 x64, no duplicar pantalla): reutilizar **Virtual Display Driver (MttVDD) 26.12.3, paquete prefirmado sin modificar**, como capa de controlador virtual, junto con una aplicación de usuario ligera (host normal) que gestione únicamente su propio monitor virtual a través de la interfaz de tubo nombrado del controlador. No desarrollar IddCx desde cero para PDC-002.

El GO es condicional porque: (a) la firma anunciada es SignPath Foundation (no verificada binariamente en este entorno — pendiente); (b) los derechos exactos de redistribución del paquete prefirmado sin modificar requieren confirmación legal (MIT permite redistribuir el código, pero no se asume derecho a redistribuir el binario prefirmado ni a usar otra firma sobre código modificado); (c) no se ha probado captura ni transporte en este equipo. Si cualquiera de estas tres condiciones falla, el veredicto pasa a NO-GO hasta resolverlo.

## 1. Base y alcance verificado

- Commit base consultado: `ee49d9733244c15df946d778f604219ef122ba31` existe en `main`.
- HEAD de `main`: `c407996` (2 commits posteriores a `ee49d973`: `8719937` y `c407996`, documentación del encargo; no contenido técnico de PDC-001). Rama creada desde `c407996`.
- Cinco documentos PDC-001 leídos: INVESTIGACION-WINDOWS, CICLO-DRIVER-Y-PERMISOS, VENTANAS-DPI-Y-RECONEXION, PROTOCOLO-CALIDAD-LATENCIA, CONEXION-LOCAL-Y-ANDROID, más ENCARGO-PDC-001B y README.
- Ninguna instalación, descarga de binarios, cambio de configuración de pantalla, ejecución de controlador, habilitación de componente, toque de seguridad, cierre de programa, gasto, reinicio, fusión ni despliegue realizado en esta tarea.

## 2. Auditoría de fuentes oficiales: VirtualDrivers VDD, controlador de gestión y TabletMonitor

### 2.1 Virtual Display Driver (MttVDD) — VirtualDrivers/Virtual-Display-Driver

| Campo | Valor (metadatos oficiales) | Estado de verificación |
|---|---|---|
| Repositorio oficial | github.com/VirtualDrivers/Virtual-Display-Driver | Confirmado (README, wiki, releases) |
| Release estable exacta | **26.12.3**, publicada 2026-12-03, target `baae153a41ab5f2fae47a29268456116ecc12599` | Metadatos GitHub |
| Release previa | 26.12.2 (Virtual Driver Control 2.0.0), 2026-12-03; 24.12.24 | Metadatos GitHub |
| Tecnología | IddCx 1.11 (user mode, UMDF), C++ y C; construido sobre Microsoft Indirect Display Driver sample | README oficial + CI workflow |
| Arquitecturas | x64 y ARM64 | README oficial (assets x64.Driver.Only.zip / ARM64.Driver.Only.zip) |
| Soporte Windows | Windows 10 y 11; HDR requiere Windows 11 23H2+ (IddCx 1.10); ARM64 en Win11 24H2+ puede requerir test signing | README oficial + PyroSoft |
| Licencia del código | MIT (LICENSE en master) | Confirmado (enlace LICENSE en README) |
| Paquetes de release (x64) | `VirtualDisplayDriver-x64.Driver.Only.zip` (MttVDD.dll, MttVDD.inf, MttVDD.cat, vdd_settings.xml) + `VirtualDriverControl-2.0.1-x64.exe` | Metadatos release 26.12.3 |
| WinGet | `VirtualDrivers.Virtual-Display-Driver`, versión 26.12.3, portable x64, SHA-256 `875B...F1CC` | winget manifest en repo |
| Distribución adicional | GitHub Releases, itch.io (mikethetech) | README oficial |
| Firma anunciada | SignPath Foundation (código abierto gratuito), firmante CN=SignPath Foundation | Anunciado en README/releases/CI |
| Firma de GitHub | releases creadas por `itsmikethetech` (firma de commit/tag de GitHub) | No es firma de controlador Windows |
| Firma Windows comprobada | PENDIENTE: requiere signtool sobre el binario real + catálogo MttVDD.cat (estado Valid, firmante SignPath Foundation). No se descargó ni instaló. | **Pendiente (binario no disponible localmente/autorizado)** |
| Instalación | requiere administrador; pnputil staging + SetupAPI creación de nodo de dispositivo; un prompt UAC por operación; configuración en `C:\VirtualDisplayDriver\vdd_settings.xml` | Virtual-Driver-Control README + wiki |
| Actualización | no durante sesión activa; desconectar/vaciar gestos, recuperar ventanas, validar ambos extremos; reinicio solo si Windows lo exige y con decisión explícita | PDC-001-CICLO-DRIVER-Y-PERMISOS |
| Retirada | separar cierre de sesión/desconexión de retiro de paquete; retirar solo instancia propia; paquete propio mediante herramientas oficiales (pnputil), nunca /force ni /reboot, no borrar DriverStore manualmente | PDC-001-CICLO-DRIVER-Y-PERMISOS |
| Comunicación host↔driver | tubo nombrado (named pipe), XML/Pipes; comandos enumerados (SETDISPLAYCOUNT, HDRPLUS, SDR10BIT, CUSTOMEDID, LIST_GPUS, LOGGING); RELOAD_DRIVER intencionalmente nunca enviado | Virtual-Driver-Control README + DeepWiki wiki |

Observaciones de firma (distinción requerida por el encargo):
1. **Firma anunciada:** SignPath Foundation, anunciada como código firmado en releases y README. Es una opción a estudiar, no aprobación ni garantía de firma de controladores.
2. **Firma de GitHub:** los releases están firmados/taggeados por su mantenedor en GitHub; esto **no** equivale a firma de un controlador Windows (Authenticode sobre .cat/.sys).
3. **Firma Windows comprobada:** solo se alcanza ejecutando `signtool verify /pa /c MttVDD.cat MttVDD.dll` sobre el binario real y comprobando estado `Valid` con firmante `CN=SignPath Foundation`. Esta comprobación está **pendiente** porque el paquete no está disponible localmente ni autorizado para descargar/instalar en esta tarea.

### 2.2 Virtual Driver Control — VirtualDrivers/Virtual-Driver-Control

| Campo | Valor |
|---|---|
| Repositorio | github.com/VirtualDrivers/Virtual-Driver-Control (default branch `main`, creado 2025-01-28, 104 commits) |
| Rol | Panel de control de referencia para MttVDD: instalación, estado, configuración, disposición y ciclo de vida del controlador |
| Versión que acompaña 26.12.3 | Virtual Driver Control 2.0.1 |
| Tecnología | Electron + React + TypeScript, habla con el driver por tubo nativo (named pipe) |
| Portable | .exe portable x64 para Windows, firmado vía SignPath (verificación con `Get-AuthenticodeSignature`: Status Valido y firmante CN=SignPath Foundation en CI) |
| Funciones relevantes | dashboard (PING heartbeat), añadir/quitar pantallas virtuales vía `SETDISPLAYCOUNT`, toggles HDR+/SDR 10-bit, cursor hardware, EDID, logging, reinicio de dispositivo, desinstalación, desc checksum-verified del driver firmado |
| Limitación explícita | `RELOAD_DRIVER` intencionalmente nunca enviado (comportamiento indefinido upstream); guarda cambios escribiendo XML + `SETDISPLAYCOUNT <count>` | README del repositorio |

Nota de alcance: Virtual-Driver-Control es una referencia de gestión, no se incorporan todas sus funciones en la interfaz final de Prisma Device Connect (PDC-001-INVESTIGACION-WINDOWS §2).

### 2.3 TabletMonitor (referencia en PDC-001: hpixsel/TabletMonitor)

| Campo | Valor |
|---|---|
| Referencia citada en PDC-001 | hpixsel/TabletMonitor: MIT, prototipo Windows/Android con monitor extendido y transmisión; declara Wi-Fi/USB y toque |
| Hallazgo adicional en búsqueda | proyecto posterior `GuZe96/tablet-monitor-desktop` (MIT, Windows 11, Android 11+, bundles adb de Platform-Tools con sus propias NOTICE, driver virtual y nefcon descargados por `scripts/install-driver.ps1` MIT) — proyecto distinto y más reciente (13/12/2026), no el citado en PDC-001 |
| Evaluación | Proyecto pequeño; no afirmar madurez ni seguridad del binario. Requeriría auditoría de código/licencias de componentes y driver antes de reutilizar. No depender de ADB o depuración USB para uso cotidiano. No seleccionado como candidato principal de PDC-001B. | Metadatos de búsqueda, sin descarga |

### 2.4 Otros candidatos mencionados en PDC-001 (no seleccionados para la capa VDD)

- Sunshine + Moonlight Android: Sunshine no crea monitores virtuales por sí mismo (requiere salida disponible); GPL-3.0; Virtual HID Broker de pago para ciertos dispositivos de entrada. Referencia de transmisión, no VDD.
- Deskreen: no crea salida de escritorio extendido por sí mismo; Electron; no confundir visualización con control táctil.
- spacedesk / SuperDisplay: productos existentes propietarios/Comerciales; referencias de experiencia, no copiar código; ninguno instalado ni medido.
- Microsoft Windows driver sample (video/IndirectDisplay): referencia oficial IddCx, ejemplo didáctico, no producto distribuible ni controlador firmado listo.

## 3. Comparativa: VDD prefirmado sin modificar vs desarrollo de IddCx propio

### 3.1 Opción A — Reutilizar Virtual Display Driver 26.12.3 prefirmado, sin modificar

Ventajas:
- **Seguridad:** driver ya firmado (SignPath Foundation, anunciado); CI valida firmas y membresía de catálogo con signtool; probado en Windows 11 con Secure Boot habilitado (run 46808614197).
- **Coste:** código MIT; firma gratuita vía SignPath para código abierto (opción a estudiar, no garantía).
- **Mantenimiento:** proyecto activo (releases 26.12.3/26.12.2/24.12.24 en días), IddCx 1.11, controlador de gestión propio (Virtual Driver Control).
- **Estabilidad:** targeted Windows 10/11, x64+ARM64, múltiples GPU vía LUID, restart-timeout corregido en 26.12.2.
- **Consumo esperado:** UMDF (modo usuario), mínimo de responsabilidades (crear/destruir monitor, ciclo PnP/energía, entrega de imagen); sin interfaz ni cuentas en el controlador (PDC-001-CICLO-DRIVER-Y-PERMISOS).

Riesgos / pendientes:
- Firma Windows no verificada binariamente en este entorno (pendiente).
- Derechos de redistribución del paquete prefirmado sin modificar: MIT cubre el código, pero no se asume derecho a redistribuir el binario prefirmado ni a re-firmar código modificado; requiere confirmación legal/términos de SignPath.
- Requiere administrador para instalar; un prompt UAC por operación (aceptable para pilotaje individual autorizado).

### 3.2 Opción B — Desarrollar IddCx propio desde cero

Desventajas:
- Microsoft Windows-driver-samples (video/IndirectDisplay) es referencia didáctica, **no** producto distribuible ni controlador firmado listo.
- Requeriría propia firma de controlador Windows (certificado EV para envío al portal HLK/WHCP; attestación no permite distribución minorista por Windows Update).
- Coste de desarrollo y mantenimiento elevado; sin evidencia de estabilidad ni consumo para el caso de uso.
- IddCx 1.11 y características nuevas (HDR, D3D12, cursor hardware) requieren validación contra GPU real.

### 3.3 Decisión y descartes

**Candidato provisional (PDC-001B → PDC-002):** Opción A, Virtual Display Driver 26.12.3 prefirmado sin modificar, como capa de controlador virtual; host de usuario ligero que gestione solo su propio monitor virtual vía tubo nombrado del driver (SETDISPLAYCOUNT para crear/retirar, consulta de estado). No se desarrolla IddCx propio en esta fase.

**Descartados y por qué:**
- IddCx propio: referencia no firmada/distribuible, alto coste de firma EV + HLK/WHCP, sin evidencia de beneficio; descartado para el piloto, queda como alternativa futura si el VDD prefirmado resulta inviable.
- Sunshine/Moonlight: no crean monitor virtual por sí mismos; GPL-3.0 y componentes de pago; no son capa VDD.
- Deskreen: no genera escritorio extendido real; Electron innecesario para host ligero.
- spacedesk/SuperDisplay: propietarios; no se copia código; ninguno medido.
- TabletMonitor (hpixsel/GuZe96): proyecto pequeño, madurez y seguridad no evidenciadas, requiere auditoría previa; no seleccionado.

**Incompatibilidades / falta de evidencia identificadas:**
- Falta verificación binaria de firma Windows (signtool) — pendiente.
- Falta confirmación legal de derechos de redistribución del binario prefirmado — pendiente.
- Falta prueba de captura (DXGI Desktop Duplication / Graphics Capture) sobre la salida virtual concreta — pendiente (PDC-002).
- ARM64 en Win11 24H2+ puede requerir test signing; objetivo es x64, no afecta a esta puerta.

## 4. Contrato mínimo host normal ↔ controlador/puente privilegiado limitado

### 4.1 Separación de privilegios (per PDC-001-CICLO-DRIVER-Y-PERMISOS)

- **Controlador (privilegiado, UMDF):** crear/destruir exclusivamente el monitor virtual propio, ciclo PnP/energía, entrega de imagen. Mínimo de responsabilidades. Sin cuentas, sin interfaz de usuario, sin acceso general a archivos, sin órdenes de escritorio, sin comandos arbitrarios.
- **Host interactivo (usuario normal):** emparejamiento, captura/codec/transporte cuando corresponda, ventana de configuración, entrada aprobada dentro de la sesión, recuperación de ventanas. Permisos de visualización y control separados. UAC, bloqueo de sesión y otros usuarios fuera de alcance; un servicio no elude límites de entrada o sesión.
- **Puente privilegiado (si fuera imprescindible):** alcance mínimo, protocolo de operaciones enumeradas, ACL/identidad de cliente y sesión, validación de parámetros, sin comandos libres, sin archivos arbitrarios, sin acceso desde la red. La interfaz remota solo llega al host autorizado.

### 4.2 Contrato mínimo del host normal con el controlador

El host normal (app de Windows, usuario sin administrador para operaciones de uso diario) se limita a:

1. **Crear y retirar exclusivamente el monitor virtual propio:** solicitar al driver (vía tubo nomeado) `SETDISPLAYCOUNT <n>` para crear/ajustar monitores virtuales propios y retirarlos al terminar. Nunca tocar monitores de otros programas ni el monitor físico principal.
2. **Enumerar estado:** consultar estado del driver (PING heartbeat, online/offline, número de pantallas virtuales, GPU seleccionada) vía tubo nombrado; consulta de rutas/modos activos con `QueryDisplayConfig` y `DisplayConfigGetDeviceInfo` (solo lectura).
3. **Tamaño/FPS:** configurar resolución y tasa de refresco del monitor virtual propio (vdd_settings.xml / comandos de pipe); negociar con el cliente Android; respetar modo manual (no bajar resolución en silencio).
4. **Conexión/desconexión:** conectar y desconectar el cliente autorizado; crear monitor solo mientras haya sesión autorizada; destruirlo al desconectar/revocar/expirar.
5. **Identidad estable:** asociar el ID del dispositivo emparejado con la identidad del monitor virtual (QueryDisplayConfig / nombre de dispositivo destino), no usar número de pantalla, nombre genérico ni IP como identidad de autorización.
6. **Recuperación de ventanas:** aprovechar comportamiento nativo de Windows (recordar ubicaciones por conexión, minimizar al desconectar); si una ventana queda fuera del área visible, ofrecer "Recuperar ventanas" previa autorización dentro del escritorio normal (Get/SetWindowPlacement limitado al conjunto elegido), sin recolocar todo el escritorio a ciegas ni cerrar aplicaciones.

### 4.3 Comprobaciones de inventario (solo lectura) y criterios positivos/negativos

**Solo lectura (no modificar):**
- Inventariar datos necesarios de pantalla física y candidato: identidad de instancia/hardware, proveedor, versión, INF publicado que realmente pertenece al VDD (no nombre fijo).
- Identificar si hay un VDD ya instalado por otro programa; nunca apropiárselo ni quitarlo automáticamente.
- Comparar inventario anterior/posterior de instalación/retirada e identificar exclusivamente el dispositivo virtual propio.

**Criterio positivo:** paquete coincide con versión/arquitectura/hash esperado; firma válida (pendiente signtool); monitor físico principal accesible antes y después; dispositivo virtual propio creado y visible en Device Manager; Windows reconoce segunda pantalla extendida; cursor cruza ambas pantallas; host no queda trabajando sin sesión.

**Criterio negativo (fallo seguro y visible, sin bypass):** paquete equivocado, firma alterada, versión/arquitectura incorrecta, equipo ya usa otro VDD, rechazo de elevación, conexión activa y reinicio requerido. Cualquier pantalla física afectada detiene el ensayo.

**Regla de no-tocar:** si hay otro VDD instalado, no tocarlo. Conservar la GPU física y no modificar su driver.

**Aprobaciones que requeriría registrar (no conceder ahora):**
- Instalación individual autorizada del paquete VDD (elevación explícita solo para sistema).
- Firma Windows comprobada (signtool) antes de cualquier instalación.
- Confirmación legal de derechos de redistribución del paquete prefirmado.
- Cualquier cambio en configuración de pantalla del usuario (disposición, escala, resolución) solo con consentimiento explícito.

## 5. Preparación del ensayo PDC-002 (puerta de instalación y monitor extendido)

El ensayo PDC-002 es el siguiente paso; esta tarea solo lo prepara y diagnostica de solo lectura. No se ejecuta aquí.

### 5.1 Requisitos previos (checklist de solo lectura antes de autorizar PDC-002)

- [ ] Confirmar versión exacta del paquete: Virtual Display Driver 26.12.3 (x64), target `baae153a...`, assets `VirtualDisplayDriver-x64.Driver.Only.zip` y `VirtualDriverControl-2.0.1-x64.exe`.
- [ ] Verificar firma Windows (signtool) sobre MttVDD.cat/MttVDD.dll: estado Valid, firmante CN=SignPath Foundation. (Pendiente: binario no disponible localmente.)
- [ ] Confirmar licencia MIT del código y consultar términos de SignPath sobre redistribución del paquete prefirmado sin modificar. (Pendiente: confirmación legal.)
- [ ] Autorización individual de instalación (elevación explícita solo para sistema), en equipo separado autorizado, Windows 11 x64.
- [ ] Comprobar UEFI/Secure Boot e integridad de código sin cambiarlos; no desactivar Secure Boot, ni integridad de código, ni antivirus, ni modo de prueba.
- [ ] Inventario de pantalla física antes/después; identificar exclusivamente el dispositivo virtual propio.

### 5.2 Flujo del ensayo PDC-002 (preparado, no ejecutado)

1. **Comprobar firma y versión exacta** del paquete VDD (signtool + hash) antes de instalar.
2. **Autorización individual de instalación:** elevación explícita, un prompt UAC por operación, instalación aislada del VDD (no tocar otro VDD ni GPU física).
3. **Windows reconoce segunda pantalla extendida:** Device Manager muestra el dispositivo virtual propio; Configuración → Sistema → Pantalla muestra el monitor extendido (no duplicado), disposición izquierda/derecha/arriba/abajo elegida por el usuario.
4. **Mover una ventana ficticia y devolverla:** arrastrar una ventana de prueba entre el monitor físico y el virtual; devolverla al físico; verificar que la ventana sigue abierta y accesible tras desconectar y reconectar Android.
5. **Captura y retirada de instancia propia:** iniciar captura del monitor virtual propio únicamente; al finalizar, retirar solo la instancia propia y (tras comprobar que nadie más lo usa y con autorización) el paquete propio mediante herramientas oficiales.
6. **Caso de desconexión:** revocación o expiración detiene captura e invalida sesión; liberar solo el monitor virtual propio; no reconectar automáticamente dispositivos revocados.
7. **Reversión:** si Windows exige reinicio o no reconoce el driver, detener y pedir decisión, no forzar; conservar paquete anterior verificable si aplica.
8. **Reinicio requerido:** registrar si queda reinicio pendiente sin efectuarlo; no reiniciar ni cerrar otros programas automáticamente.

### 5.3 Qué queda fuera de esta puerta (no confundir)

- El flujo local Android con imagen nítida y emparejamiento (PDC-003): transporte WebRTC/libdatachannel → MediaCodec, descubrimiento mDNS/NSD, código/QR de vida corta, cifrado de medios, entrada táctil autorizada. No es parte de PDC-002.
- Pruebas de uso prolongado, USB, orientación, diversidad de dispositivos (PDC-004).
- No presentar este plan como monitor funcionando: ninguna instalación, captura o medición se realizó en esta tarea.

## 6. Fuentes consultadas y versión exacta

Fuentes oficiales (metadatos, sin descarga de binarios):
- Virtual Display Driver release 26.12.3: https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/tag/26.12.3 (IddCx 1.11, Virtual Driver Control 2.0.1, assets x64/ARM64, publicados 2026-12-03)
- Releases: https://github.com/VirtualDrivers/Virtual-Display-Driver/releases
- README del repositorio: https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/README.md (MIT, SignPath, Windows 10/11, winget)
- Wiki (instalación, firmware): https://github.com/VirtualDrivers/Virtual-Display-Driver/wiki
- CI workflow (firma/verificación con signtool): https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/.github/workflows/ci-validation.yml
- winget manifest 26.12.3: https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/scripts/winget/26.12.3/VirtualDrivers.Virtual-Display-Driver.installer.yaml (SHA-256 `875B905FDC1B4B589F99BF96CDFA31CB3B813E7755738645326CEE80E275F1CC`)
- Virtual-Driver-Control: https://github.com/VirtualDrivers/Virtual-Driver-Control (Electron+React+TS, tubo nombrado, v2.0.1, SignPath)
- TabletMonitor referencia PDC-001: hpixsel/TabletMonitor (MIT, prototipo); hallazgo adicional GuZe96/tablet-monitor-desktop (MIT, 13/12/2026, distinto)
- Microsoft IddCx overview: https://learn.microsoft.com/en-us/windows-hardware/drivers/display/indirect-display-driver-model-overview
- Microsoft firma de controladores: https://learn.microsoft.com/en-us/windows-hardware/drivers/develop/signing-a-driver; opciones de firma/certificación: https://learn.microsoft.com/windows-hardware/drivers/dashboard/driver-signing-offerings
- SignPath (código abierto gratuito): https://signpath.org/terms (opción a estudiar, no aprobación)
- PDC-001 documentos del repositorio Prisma-Device-Connect (docs/).

## 7. Licencias verificadas vs pendientes

| Elemento | Licencia | Verificación |
|---|---|---|
| Código Virtual Display Driver | MIT | Verificado (LICENSE en master, enlace en README) |
| Código Virtual Driver Control | Pendiente de leer LICENSE en su repo | No leído en esta tarea |
| Binario prefirmado (paquete release) | No asumida | **Pendiente:** derechos de redistribución del binario sin modificar, términos de SignPath |
| Código propio de Prisma Device Connect | Sin elegir aún | README: "No se ha elegido licencia de distribución" |
| Componentes de TabletMonitor | MIT (código), adb/Platform-Tools propias NOTICE | Metadatos de búsqueda, sin auditoría |

## 8. Conclusión y veredicto GO/NO-GO para solicitar PDC-002

**GO condicional.**

El candidato provisional —Virtual Display Driver 26.12.3 prefirmado sin modificar (IddCx 1.11, x64, Windows 11, SignPath, MIT)— cumple los requisitos de seguridad (driver firmado, probado con Secure Boot), coste (firma gratuita vía SignPath a estudiar), mantenimiento (proyecto activo), estabilidad (releases recientes, restart-timeout corregido) y consumo esperado (UMDF mínimo). No se justifica desarrollar IddCx propio para el piloto.

Las condiciones para pasar de GO a ejecución son: (1) verificación binaria de firma Windows (signtool) sobre el paquete real, (2) confirmación legal de derechos de redistribución del paquete prefirmado sin modificar, (3) autorización individual de instalación en equipo separado autorizado. Si cualquiera falla → NO-GO hasta resolver.

No se presenta un monitor funcionando; ninguna instalación, captura o medición se realizó. El siguiente paso autorizado es el ensayo PDC-002 preparado en la sección 5.
