# PDC-001 · Conexión local, Android y USB

**Fecha:** 24 de diciembre de 2026 (Costa Rica). Complementa la investigación de Windows. Estado: análisis documental; no se instaló, programó ni probó ninguna opción.

## 1. Qué debe conseguir la primera versión

Un monitor de Windows extendido a un solo teléfono o tablet Android, con ambos en una LAN alcanzable, sin cuenta ni dependencia de internet o servidor de terceros. Debe ser capaz de reproducir una imagen nítida y recibir las acciones autorizadas, sin bloquear la ventana principal. No incluir por ahora control remoto desde internet, sincronización general de archivos, streaming de juegos ni audio si no aporta a la validación principal.

## 2. Transporte: comparar una pila existente, no crear protocolos criptográficos

| Ruta | Ventaja | Límite |
|---|---|---|
| [WebRTC](https://webrtc.org/getting-started/peer-connections) | Estandariza transporte de medios y datos; sirve tanto para cliente nativo como para futura visualización de navegador. | Señalización no incluida; negociar codecs, tamaños, ancho de banda, buffers y reconexión. No asumir latencia, calidad ni coste del runtime. |
| [libdatachannel](https://github.com/paullouisageneau/libdatachannel) (MPL-2.0) | Biblioteca C++ con C API para Windows/Android, transporte WebRTC de medios/datos, presentada por autor como ligera. | No contiene captura ni codecs; se necesitan Media Foundation/MediaCodec u otra ruta legítima. Verificar dependencias, incluido SRTP, licencia, tamaño y RAM reales; integración nativa Android aumenta complejidad. |
| WebRTC de referencia / cliente web de ensayo | Interoperabilidad y medición temprana de un flujo ficticio. | Navegador no equivale a aplicación Android final; decodificación y calidad dependen del cliente. No exigir navegador adicional en Windows ni adoptar Electron por esta prueba. |
| Transporte TLS sobre conexión local ya disponible | Control fiable y señalización simples; útil para ensayo de interoperabilidad. | Enviar continuamente vídeo por TCP puede acumular retraso ante pérdida; no diseñar sistema de retransmisión/criptografía propio. Solo justificar si medidas comparables lo favorecen. |

**Recomendación de estudio:** WebRTC + codecs del sistema, evaluar libdatachannel como alternativa de bajo peso para el host y cliente. Usar un solo transporte para medios en producto, no sumar servidores paralelos. Los [ejemplos del proyecto](https://github.com/paullouisageneau/libdatachannel/discussions/922) hacen la separación entre captura, codec y transporte visible; no son prueba de rendimiento propio.

En LAN directa no se necesita un servidor TURN externo si ambos extremos pueden comunicarse ([referencia](https://webrtc.org/getting-started/turn-server)). Diseñar y probar candidatos locales sin STUN/TURN públicos por defecto; señalización local autenticada entre los extremos. Si una red de invitados aísla dispositivos, explicar el problema y ofrecer conexión por cable u otra red propia autorizada; no perforar firewall, crear túnel ni puentear tráfico a internet silenciosamente.

## 3. Emparejamiento seguro y descubrimiento Android

- Anunciar un servicio específico mediante DNS-SD/mDNS sin exponer información personal innecesaria. La lista encontrada no implica confianza. Mostrar al usuario qué PC/dispositivo acepta y qué rol recibe (solo pantalla o control).
- Código/QR de emparejamiento de vida corta vinculado criptográficamente a la identidad pública del extremo y a la sesión; usar biblioteca y protocolos auditados. La verificación de la huella/clave debe proteger también la señalización, no solo cifrar el vídeo. [RFC 8827](https://www.rfc-editor.org/rfc/rfc8827.html) explica el riesgo de sustituir huellas en señalización no autenticada. La red local no es inherentemente confiable.
- Cifrado de medios y canal de datos mediante mecanismo estándar; almacenar credenciales de emparejamiento con almacenes seguros del sistema (no texto ni logs). Recordar deliberadamente solo dispositivos aprobados; bloquear conexiones de pares nuevos, revocación y cierre inmediato de la sesión, sin enviar entrada durante reconexión hasta renegociar identidad/permiso. El mismo QR no puede conceder acceso indefinido.
- La entrada del usuario debe diferenciar puntero, toques, teclado y acciones de sesión. Limitar mensajes, secuencia y coordenadas a la pantalla virtual/estado autorizados; rechazar mensajes inválidos, no capturar fuera de la pantalla seleccionada. Mantener canal de control con entrega fiable para cambios de estado; evitar que una cola de eventos de movimiento antigua produzca acciones tardías. No inyectar entrada en escritorio seguro y no almacenar portapapeles.
- **Compatibilidad importante:** Android 17 (API 37) introdujo acceso restringido a red local para aplicaciones que apuntan a SDK 37 o posterior. [Guía de permisos](https://developer.android.com/privacy-and-security/local-network-permission) y [NsdManager](https://developer.android.com/reference/android/net/nsd/NsdManager). Evaluar selector de servicios del sistema (`FLAG_SHOW_PICKER`) para conceder acceso al dispositivo elegido sin exigir permiso amplio, respetando cancelación y revocación. Algunas versiones antiguas requieren recibir multicast con mecanismo OS apropiado; usar detección por versión, no escaneo indiscriminado de toda la LAN. Si el selector no sirve para la pila nativa elegida, documentar por qué y solicitar solo el permiso requerido. No esconder restricciones rebajando targetSDK.
- Guardar modo y resolución acordados, no dirección IP fija como autoridad. En cambios de red, resolver de nuevo dirección del par autorizado. Un nombre duplicado o dirección reasignada jamás concede acceso. Mostrar estado de red, permiso y disponibilidad con un siguiente paso sencillo.

## 4. USB sin depuración obligatoria

| Opción | Evaluación |
|---|---|
| Wi-Fi LAN | Primera entrega. Ambos extremos pueden usar TCP/UDP sin servicios remotos, cuando no hay aislamiento de red. |
| USB con conexión de red por tethering | Puede permitir reutilizar el transporte IP entre dispositivos; [Android describe tethering como método de compartir internet/datos móviles](https://support.google.com/android/answer/9059108/share-a-mobile-connection-on-android). No activarlo automáticamente, no asumir modo local sin costes. Evaluar rutas/interfaz, acceso sin WAN, impacto en conexión existente y posibilidad de uso legítimo con datos móviles apagados si el fabricante lo soporta. |
| USB Accessory/AOA | [Android USB accessory](https://developer.android.com/develop/connectivity/usb/accessory) permite datos con un host USB y permiso. Soporte depende del dispositivo y firmware. Windows podría usar [WinUSB](https://learn.microsoft.com/windows-hardware/drivers/usbcon/automatic-installation-of-winusb) cuando el dispositivo anuncie el identificador compatible; no asumir que cualquier teléfono lo hace. Si requiere cambiar el driver de un dispositivo multifunción o INF propio, debe evaluarse firma, impacto, desinstalación y compatibilidad. No alterar MTP, carga o configuraciones de desarrollador. |
| ADB | Útil solo en desarrollo aislado previamente autorizado. Descartado como requisito para usuarios finales: no exigir depuración, no puertos de depuración expuestos, no conceder acceso de shell al cliente. |

No prometer USB universal. Probar cable de datos real (no solo carga), conexión/desconexión repetida, permisos denegados, compatibilidad con distintos fabricantes y ausencia de datos móviles/autoconfiguración de red no autorizada. Preferir reutilizar la capa de protocolo si se desarrolla un transporte USB; no duplicar lógica de monitor/codec. Esta fase depende del monitor extendido Wi-Fi validado.

## 5. Puertas de prueba posteriores

1. Descubrimiento y emparejamiento en red aislada sin internet; validar par legítimo con confirmación; identidad/nombre falsificados y QR vencido/reutilizado rechazados antes de vídeo/entrada.
2. Modo solo visual: contenido ficticio se ve; mensajes de control son rechazados. Revocación detiene ambas direcciones aunque el dispositivo intente reconectar.
3. Diferenciar conexión de imagen efectiva: monitor Windows creado y cuadro recibido/visible, con identificación inequívoca del monitor correcto. Permitir error recuperable sin dejar ventanas fuera de pantalla.
4. Pruebas Android: permiso local denegado/revocado, Wi-Fi invitados, cambio de red y dirección, bloqueo y regreso, orientación y ajuste de escala, estado Android en segundo plano. No transmitir cuando no hay sesión autorizada.
5. Desempeño: mismo contenido ficticio de texto/scroll/vídeo en resolución y FPS efectivos, tres corridas por modo, pérdida de paquetes representativa, latencia p50/p95, bitrate y CPU/GPU/RAM en PC y Android. Comparar con alternativas antes de seleccionar biblioteca; no inferir calidad de límites publicados.
6. USB como fase separada: no modificar rutas de red, usar datos móviles ni instalar controladores adicionales sin autorización; confirmar retorno seguro al desconectar. Documentar si no hay método sin depuración compatible con el equipo ensayado.

**Siguiente decisión técnica:** mantener Windows VDD como primera puerta, estudiar factibilidad de Media Foundation → WebRTC/libdatachannel → MediaCodec con un caso de medios ficticios tras permiso de ensayo. No elegir aún la licencia del producto ni crear protocolo nuevo. Fuentes y posibilidades comprobadas documentalmente, no pruebas de funcionamiento.
