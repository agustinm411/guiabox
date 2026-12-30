# Pruebas con personas

Versión 0.1.0. Diciembre de 2026.

Son las comprobaciones que ninguna prueba automática reemplaza. Solo quien hizo la prueba puede marcarla como verificada. Usa máquinas virtuales sin datos valiosos y sin discos físicos conectados.

Para cada tanda anota: fecha, versión de Windows, de VirtualBox y de NVDA, si usaste el complemento y qué oíste cuando algo no coincidió.

## 1. Ventana, con NVDA y luego con Narrador

| Paso | Debe oírse |
|---|---|
| Abre GuíaBox | «Máquinas virtuales», lista, y la primera máquina con su estado |
| Pulsa Tab dos veces | «Encender y conectar, botón» y «Actualizar, botón» |
| Pulsa Alt y recorre los menús | Cada menú y cada opción |
| Abre Herramientas, Ajustes, y recorre con Tab | El nombre y el valor de cada control |
| Pulsa Escape | El foco vuelve a la lista |

Falla si un control queda sin nombre, si el foco se pierde o si algo se dice dos veces.

## 2. Sin lector de pantalla

1. Cierra NVDA y abre GuíaBox.
2. Repite la tanda 1. La voz de Windows debe leer cada control.
3. En una pantalla de riesgo, pulsa Intro en modo control. Deben oírse la pregunta y el botón «No enviar».

## 3. Instalar Debian

1. Crea una máquina de prueba con un disco vacío y la imagen de Debian.
2. Sigue la sección «Instalar Debian en modo texto» del manual, sin ayuda visual.
3. Anota cada pantalla donde la opción «probablemente activa» no era la correcta.
4. Anota si alguna pantalla de disco no pidió confirmación. Es el fallo más grave.

## 4. Instalar Windows 11

Igual que la tanda 3, con la sección «Instalar Windows 11». En la pantalla «Listo para instalar», GuíaBox debe pedir confirmación.

## 5. Durante la instalación

| Acción | Resultado esperado |
|---|---|
| Pulsa F12 en modo control | «Modo lectura». Las flechas vuelven a recorrer el texto |
| Apaga la máquina desde VirtualBox | «La máquina se apagó» y vuelve la lista |
| Cierra NVDA a la mitad | GuíaBox sigue hablando con la voz de Windows |
| Escribe una contraseña en modo privado | No se oye lo escrito por GuíaBox |
| Desconecta internet y pide una descripción con IA | Un mensaje claro. El resto sigue funcionando |

## 6. Descripción con IA

Con tu clave, pide la descripción de cinco pantallas. Anota cuánto tarda, qué dijo mal y el costo que muestra la consola de Anthropic.

## 7. Braille y complemento

1. Activa el visor de braille de NVDA y comprueba que muestre los anuncios.
2. Asigna gestos a las cinco órdenes del complemento y úsalas desde el Bloc de notas.
3. Desinstala el complemento. NVDA debe iniciar sin errores.
