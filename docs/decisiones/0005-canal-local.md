# 0005. Tubería con nombre para el complemento

Fecha: 2026-12-30
Estado: probada

## Contexto

El complemento necesita pedir datos a la aplicación sin abrir puertos de red.

## Decisión

Una tubería con nombre de Windows por sesión, que rechaza conexiones remotas y solo admite a la misma cuenta. Cada conexión lleva una orden y una respuesta en JSON. El complemento consulta en un hilo aparte y no deja que la aplicación actúe con los permisos de NVDA.

## Consecuencias

La aplicación y el complemento comparten un número de versión del protocolo. Las órdenes vienen sin gesto asignado, para no chocar con los de cada persona.
