# PDC-001 · Protocolo de nitidez, latencia y consumo

Fecha: 24 de diciembre de 2026. Investigación documental complementaria a Windows y conexión local; no se ha ejecutado el prototipo ni se ha validado ningún controlador o codec.

## 1. Calidad sin desperdiciar recursos

- [Desktop Duplication API](https://learn.microsoft.com/en-us/windows/win32/direct3ddxgi/desktop-dup-api) proporciona fotogramas en memoria GPU, regiones que cambiaron y regiones desplazadas, y datos del cursor. Una pantalla de texto quieta no necesita el mismo trabajo que un vídeo a 60 FPS. Evaluar si estas señales permiten reducir capturas/codificación repetidas; no añadir otro protocolo de imagen por defecto. Mantener la posibilidad de actualizar una imagen completa cuando cambie resolución, se recupere la conexión o se pierda el estado. No presumir que el controlador virtual elegido exponga esta API correctamente.
- Separar resolución de transmisión, escalado Windows y escalado Android. Capturar un patrón de píxeles, fuentes pequeñas, texto rojo/azul, bordes de un píxel y tablas. Mostrar con relación de aspecto correcta; en modo manual, permitir una vista 1:1 o desplazamiento si el panel no puede representar todo. No disfrazar una resolución inferior con nitidez artificial.
- [Modo de baja latencia de Media Foundation](https://learn.microsoft.com/en-us/windows/win32/medfound/codecapi-avlowlatencymode) puede reducir el retraso del codec pero también la calidad. Android 11 añadió [decodificación de baja latencia](https://developer.android.com/about/versions/11/features#media) y permite comprobar FEATURE_LowLatency; la existencia de la API no demuestra soporte del decoder. Medir con y sin esa opción, manteniendo resolución y bitrate; no modificar opciones de hardware si el codec no las soporta.
- No descartar fotogramas comprimidos de forma indiscriminada: distinguir imágenes que dependen de otras de imágenes independientes; medir colas y recuperación. El modo automático puede ajustar primero FPS/bitrate según la tarea; si precisa reducir resolución, mostrarlo y respetar el modo manual. No mostrar «60 FPS» como resultado si solo se negoció esa tasa.

## 2. Prueba de escritorio real, no solo vídeo

Con consentimiento y entorno de prueba, comparar el mismo contenido y las mismas dimensiones de pantalla en 1080p30, luego resolución nativa, y finalmente 60 FPS si hay margen. Preferir contenido propio o sintético. Mantener constantes Wi-Fi, brillo, alimentación, escalado, codec, bitrate, orientación, hardware y carga de fondo. No guardar imágenes de trabajo personal.

| Caso | Evidencia y criterio de aceptación propuesto |
|---|---|
| Texto quieto durante 5 min | Patrón original frente a imagen decodificada, visual a tamaño real; todas las líneas de texto de prueba legibles, sin clipping de controles. Registrar bitrate, uso de host y temperatura/batería; mantener nitidez incluso cuando disminuyan las actualizaciones. |
| Desplazar tabla, arrastrar ventana, vídeo ficticio | Cronómetro y contador de fotogramas visibles; registrar FPS realmente presentados, frames perdidos/repetidos, tiempo de respuesta y artefactos. Confirmar que el monitor físico sigue utilizable. |
| Respuesta de toque/mouse | Una acción cambia un contador o color en la ventana de prueba. Medir extremo a extremo con vídeo de cámara de alta velocidad si se dispone (una sola cámara/reloj que vea gesto y resultado, sin personas ni contenido personal). A 120 FPS la resolución temporal es ~8,3 ms; 240 FPS ~4,2 ms, no precisión garantizada. Separar estimación de programación interna y latencia visible. Al menos 20 gestos; mediana, p95 y fallos. |
| Wi-Fi degradado y reconexión | Ensayar en red de prueba controlada, sin alterar el router personal. No acumular segundos de retraso ni perder ventanas. Indicar resolución real, desconexión y próxima acción; revocación impide mostrar/recibir inputs nuevos. |
| Uso continuo 20 min | CPU/GPU (incluido encode y decode cuando sea medible), RAM total de componentes propios, tráfico, temperatura y batería al principio y fin, con una carga representativa. Comparar tres corridas, medir durante el estado estable y documentar procesos/condiciones. Un solo porcentaje de batería no prueba eficiencia. |

Registrar versión, dispositivo, captura/codec real y dimensiones entregadas; distinguir tasa objetivo, real y calidad a ojo. Acordar umbrales tras el primer benchmark, no anunciar «sin lag» ni ahorro de RAM sin datos. Si 1080p30 resulta legible y estable pero una resolución más alta no, documentar por qué y ofrecer elección explícita. Se prefiere claridad para trabajo de oficina frente a FPS innecesarios, sin sacrificar respuesta al usar mouse.

## 3. Orden de validación

Verificar primero monitor extendido firmado, distinto del principal; después capturar/representar patrón local sin red; después transportar ese mismo patrón a Android y medir. Solo entonces añadir control táctil y reconexión, siempre bajo permisos definidos. En el producto no se exige cámara, USB debugging ni herramientas de diagnóstico. Este protocolo no autoriza instalaciones, cambio de configuración, desarrollo ni pruebas por sí mismo.
