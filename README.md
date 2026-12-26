# Prisma Device Connect

**[Punto de reanudación — 26 de diciembre de 2026](docs/CONTINUIDAD-20261226.md)**: consultar primero para continuar el trabajo y preservar entregas anteriores.

Aplicación propuesta para convertir celulares y tablets Android en un monitor adicional real de una PC Windows, con conexión sencilla, imagen nítida y bajo consumo de recursos.

**Estado:** prototipos de host y transporte de ensayo; APK de laboratorio local, no validado en Android físico. El escritorio extendido real no está aprobado. Licencia de distribución y controlador definitivo pendientes.

## Estado de desarrollo — 25 de diciembre de 2026

- PDC-001G y PDC-001H: candidatos locales con refuerzo de sesión, revocación persistente, reconexión, estado incierto y simulación. Se reportaron 119 y 139 comprobaciones respectivamente.
- PDC-001I: candidato local con transmisor de patrones H.264 y APK Android de laboratorio (156 comprobaciones reportadas). Transporte TLS local de vídeo precomprimido comprobado; no equivale a reproducción inalámbrica en Android real. El APK de ensayo aún no conecta equipos por red privada y no debe instalarse como producto terminado.
- Prioridad: Wi-Fi local, con Wi-Fi Direct como alternativa a evaluar; no depender del cable. Emparejamiento sencillo, autorización explícita, calidad de texto y resolución/fluidez comprobables en pantallas 16:10 y otras geometrías. 
- PDC-001J: candidato de piloto privado, con selección explícita de conexión, autorización y APK de laboratorio. No instalado, ni validado en tablet física ni en red Wi-Fi real; falta prueba de cancelación, recuperación y calidad real.
- PDC-001K: candidato local con cancelación durante esperas, APK de laboratorio y patrones H.264 a 2560 × 1600 y 1600 × 2560. Evidencia de 102 comprobaciones correctas. Los acuses de transporte sintético local son 30,69 y 28,77 Hz; no son FPS de pantalla real. Codificar un segundo de esos patrones tardó 1,42 y 1,52 s; la codificación en tiempo real sigue pendiente. Sin instalación, conexión Wi-Fi real o validación física. PDC-002 permanece NO-GO.
- PDC-001L: candidato local de video continuo con patrones sintéticos, 109 comprobaciones registradas y APK de ensayo. En el PC de prueba, x264 alcanzó aproximadamente 30 FPS a 2560 × 1600 y 1600 × 2560 durante 30 s; transporte TLS local con cliente Python ~29,95 acuses/s. No acredita Wi-Fi, decodificación en Android, nitidez física ni escritorio extendido. Siguiente paso: ensayo limitado autorizado en tablet Android, sin controladores nuevos.
- PDC-002 de escritorio extendido permanece NO-GO: falta aprobar un controlador firmado, con derechos de distribución y creación/retirada exclusiva de su pantalla. El siguiente paso es validar un piloto inalámbrico limitado de patrones, separado del escritorio real. Sin instalación, fusión ni despliegue.

## 1. Experiencia deseada

- **Extender el escritorio**, no solamente duplicar la imagen. Windows deberá reconocer un monitor adicional; las aplicaciones siguen ejecutándose en la PC.
- Arrastrar ventanas entre ambos monitores, controlar Windows con teclado y mouse de la PC, usar toque en Android cuando el usuario lo permita y abrir/cerrar aplicaciones normalmente.
- Copiar y pegar entre ventanas de la misma sesión de Windows, incluso si están en monitores distintos. Compartir el portapapeles nativo de Android con Windows es una capacidad diferente, opcional y posterior, con permisos explícitos.
- Compatibilidad inicial: Windows 11 como primera plataforma; Windows 10 solo tras evaluación de compatibilidad y soporte de seguridad; celulares y tablets Android, tanto en horizontal como vertical. Evaluar dispositivos de distintas resoluciones, densidades y capacidades, sin asumir compatibilidad universal.

## 2. Conexión sencilla y privada

**Decisión de diseño (25 dic. 2026):** la pantalla de laboratorio con IP, puerto, huella e invitación manual se considera demasiado compleja y visualmente insuficiente. La interfaz de uso habitual debe presentar búsqueda de equipos, emparejamiento sencillo con confirmación bilateral e identidad verificada, conexión/desconexión, calidad y estado claros; reservar datos técnicos para un apartado avanzado. Mantener las protecciones de permisos, revocación y aislamiento. La prueba física del candidato actual no se modifica por esta decisión.

1. Instalar la aplicación de Windows y la app Android, con instrucciones breves.
2. Descubrir dispositivos en la misma red local. Mostrar un nombre identificable, confirmar el emparejamiento de ambos lados mediante código o QR y autorizar el dispositivo.
3. Elegir **Extender pantalla**; Windows crea el monitor virtual y ofrece disposición izquierda/derecha/arriba/abajo.
4. Recordar dispositivos autorizados, permitir reconexión voluntaria con un clic y ofrecer desconexión/revocación clara. Al desconectar, devolver las ventanas a una pantalla disponible, sin perder trabajo.

Objetivo de experiencia: configuración inicial guiada en menos de cinco minutos y reconexión habitual en pocos segundos, sujetos a validación. No exigir cuentas, direcciones IP manuales, técnicos ni acceso a internet para el funcionamiento local. Diagnóstico claro si la red impide descubrimiento o conexión. Wi-Fi local como opción principal; Wi-Fi Direct como alternativa a evaluar. El cable no debe ser un requisito. No recurrir a depuración USB ni a puentes inseguros.

## 3. Calidad visual y rendimiento

- Usar la resolución nativa del dispositivo cuando los recursos y la conexión lo permitan; evitar reescalado innecesario, priorizar claridad de textos, bordes y colores. Ajustar DPI/escalado para que los controles tengan tamaño usable en pantallas pequeñas.
- Modos de calidad y fluidez seleccionables (automático, alta calidad, fluidez, manual), con resolución efectiva y FPS visibles. Avisar si la calidad solicitada no es sostenible; no reducir calidad silenciosamente en modo manual.
- Objetivos de ensayo, no promesas: 1080p a 30 FPS como referencia, evaluar 60 FPS y resoluciones nativas superiores; medir latencia, FPS efectivos, tiempo de reconexión, nitidez de texto, artefactos al desplazarse, bitrate, CPU, GPU, RAM y batería.
- Evaluar codificación y decodificación de hardware cuando estén disponibles, con alternativas compatibles y límites de recursos. En equipos modestos, no interrumpir aplicaciones de la PC ni saturar el dispositivo Android. El tamaño del panel no garantiza calidad de transmisión: importan también el codec, bitrate, resolución virtual, red y capacidad de procesamiento.

## 4. Arquitectura candidata y seguridad

- Windows: estudiar Indirect Display Driver (IDD/IddCx) para crear un monitor virtual real, capturar fotogramas y transmitirlos; la app de control debe permanecer ligera y no duplicar el motor gráfico.
- Android: app nativa candidata para decodificar el flujo, representar la pantalla y transmitir entradas táctiles autorizadas, preservando mapeo correcto de coordenadas.
- Transporte local autenticado y cifrado, descubrimiento sin publicar pantalla ni credenciales; aprobar entradas de control separadamente, permitir modo solo visual, revocar e invalidar sesiones. No exponer la PC a conexiones de internet por defecto, no almacenar capturas ni historial de portapapeles.
- El controlador debe tener procedencia, licencia e integridad verificadas y firma válida para el escenario de distribución. No desactivar Secure Boot, protección de integridad de código ni instalar controladores no confiables para evitar restricciones. Examinar requisitos/costos de firma antes de prometer distribución.
- No intentar eludir protecciones de contenido ni permisos del sistema. Si una aplicación no se puede capturar o controlar legítimamente, avisar.

## 5. Referencias y ruta de evaluación

| Referencia | Qué estudiar | Límite |
|---|---|---|
| [spacedesk](https://www.spacedesk.net/) | Extensión real, descubrimiento, opciones Wi-Fi/USB | Revisar configuración, licencia y rendimiento; no copiar código propietario. |
| [SuperDisplay](https://superdisplay.app/) | Experiencia de monitor y respuesta táctil | Producto comercial; no asumir acceso gratuito. |
| [Deskreen](https://github.com/Deskreen-PC/Deskreen) | Emparejamiento, transmisión al navegador | Requiere una pantalla adicional virtual o física para extensión real; no asumir control remoto. |
| [TabletMonitor](https://github.com/hpixsel/TabletMonitor) | Proyecto pequeño con licencia MIT; estudiar pantalla virtual y transmisión Android | Auditar fuente, dependencias, firma y compatibilidad; no se ha probado. |
| [Microsoft IddCx](https://learn.microsoft.com/es-es/windows-hardware/drivers/display/indirect-display-driver-model-overview) y [firma de controladores](https://learn.microsoft.com/en-us/windows-hardware/drivers/develop/signing-a-driver) | Referencia técnica primaria | Firma y seguridad son condiciones de lanzamiento. |

### Fases
- **PDC-001:** [investigación Windows, calidad y quejas](docs/PDC-001-INVESTIGACION-WINDOWS.md) y [conexión local, Android y USB](docs/PDC-001-CONEXION-LOCAL-Y-ANDROID.md) documentadas; [protocolo de calidad, latencia y consumo](docs/PDC-001-PROTOCOLO-CALIDAD-LATENCIA.md) para medir la experiencia sin degradación silenciosa; [disposición, DPI y reconexión](docs/PDC-001-VENTANAS-DPI-Y-RECONEXION.md) para conservar ventanas y evitar entradas mal dirigidas. VDD 26.12.3 queda NO-GO por aislamiento insuficiente, firma y derechos sin verificar; transporte WebRTC/libdatachannel sigue como candidato. Falta validar permisos, calidad y rendimiento. Sin instalaciones ni gastos.
- **PDC-002:** prototipo aislado de segundo monitor real por Wi-Fi, solo con autorización para dependencias/controladores.
- **PDC-003:** emparejamiento seguro, control de entrada, reconexión, gestión de ventanas, resolución y optimización medida.
- **PDC-004:** USB, orientación, diversidad de dispositivos, pruebas de uso prolongado y experiencia de instalación/desinstalación.

### Investigación complementaria

- [Ciclo seguro del controlador y permisos](docs/PDC-001-CICLO-DRIVER-Y-PERMISOS.md): verificar paquete, separación de privilegios y retirada selectiva antes de probar PDC-002; firma y distribución pendientes.

### Criterios mínimos de aceptación
Windows identifica dos monitores y muestra ventanas distintas; el cursor cruza ambas pantallas; copiar/pegar funciona en la sesión Windows; una sesión autorizada funciona sin internet en la red local y un equipo ajeno no puede verla ni controlar entrada. Probar desconexión/reconexión, suspensión, cambio de red, rotación, legibilidad de texto, calidad real y fluidez con carga representativa. Cualquier fallo o restricción debe mostrarse claramente. Comparar con las alternativas actuales en equipos equivalentes y decidir si el proyecto aporta una mejora comprobable.

PDC-001E autoriza un prototipo aislado con simulador; no autoriza instalación de controladores, compra, firma, publicación de binarios ni despliegue. La documentación no es evidencia de funcionamiento.

## Encargo preparado — 24 dic 2026

- [PDC-001B: validación de paquete de controlador](docs/ENCARGO-PDC-001B-20261224.md). Auditoría documental completada; condiciones de firma y derechos pendientes.

- [PDC-001C: propiedad y admisión del controlador](docs/ENCARGO-PDC-001C-20261224.md): entrega revisada; NO-GO para instalación por falta de aislamiento.
- [PDC-001D: controlador seguro](docs/ENCARGO-PDC-001C-20261224.md#encargo-siguiente-pdc-001d-entregado-al-propietario-24-dic-1054-cr): entrega 29f5662 revisada: NO-GO del controlador, contrato de host documentado. Entrega histórica; retomado con PDC-001E.

- [PDC-001E: prototipo del host sin controlador](https://github.com/castrorios98/Prisma-Device-Connect/blob/4edee2898cedc1b332224988d993df37589bb7ca/docs/ENCARGO-PDC-001E-20261224.md): encargo a Kilo retomado; interfaz de monitor simulado, ciclo de sesión, cliente/imagen ficticia, pruebas de propiedad, desconexión y orientación. Mantener NO-GO de VDD; sin captura real, instalación ni prueba de segundo monitor. Entrega ceddc89 revisada; prototipo simulado y 75 comprobaciones reportadas. [Revisión y pendientes](docs/ENCARGO-PDC-001E-20261224.md#revisión-de-entrega--24-dic-2026-1553-cr): corregir permisos, reconexión, identidad del fotograma y transporte antes de integrar. 30/30 imágenes sintéticas por configuración; no demuestra rendimiento real ni habilita el controlador.

- [PDC-001F: robustez del host y simulación integrada](docs/ENCARGO-PDC-001F-20261224.md): entrega c129c61 publicada y revisada; mejoras parciales de permisos/estado, servidor loopback inicial. 95 comprobaciones reportadas; integración de HTML y métrica 30/30 no demostradas por el código. Pendientes precisos en revisión. Controlador real NO-GO.

- [PDC-001G — robustez de simulación integrada](docs/ENCARGO-PDC-001G-20261224.md): entrega local candidata, seguida de PDC-001H e I descritos arriba. Sin controlador ni acceso real al escritorio.

