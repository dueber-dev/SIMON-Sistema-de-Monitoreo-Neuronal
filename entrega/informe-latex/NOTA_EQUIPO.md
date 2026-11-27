# Nota para el equipo (no subir a la entrega)

Informe final de SIMON en la plantilla LaTeX del taller de clase (9 nov). Se compila en Overleaf:
New Project → Upload Project → subir `informe-latex.zip` → compilador pdfLaTeX → Recompile (2 veces).

## Marcas que hay que resolver antes de entregar

- Recuadros rojos **FALTANTE** y celdas **FALTA**: datos que no existen todavía.
- Recuadros amarillos **ASUMIDO**: supuestos que hay que confirmar.
- Para ocultarlas todas: en `main.tex` cambiar `\mostrarnotastrue` por `\mostrarnotasfalse`.
- Portada: falta el carné de cada integrante (`portada.tex`).

## Qué falta, por prioridad (rúbrica final, Parte A)

1. Validación contra multímetro: 10 pares de V e I y 5 de temperatura (A2, calibración, 0.75 %).
2. Sesión real con el panel sucio y otra con sombra (A3, umbral y alerta, 0.75 %).
3. Barrido I-V con resistores en dos condiciones y tablas A–D del reporte de la Guía 1 (A1, caracterización, 0.5 %).
4. Esquemático de Fusion membretado + reportes ERC/DRC (A1, diseño, 0.5 %; lineamientos L-04 y L-08).
5. Foto actual del prototipo armado afuera (la foto de la ESP32-CAM ya está).

## Sobre los datos

Las sesiones 21, 24, 37, 40, 43, 46, 49 y 52 de la base de datos se cargaron con
`nube/migraciones/0002_cargar_sesiones_noviembre.sql` y son copias de sesiones sintéticas
(la 21 es la S001 del generador). El informe no las usa. Todo sale de las 13 sesiones medidas
por el ESP32 (`tools/analisis_final.py`), incluida la jornada completa del 26 de noviembre (sesión 67).
Para actualizar con sesiones nuevas: bajar sus JSON a `datos/reales/`, agregarlas a `REALES` en el script y correrlo.

Las dos tablas "Tester vs Dashboard" del Drive tampoco se usan: la primera tiene la corriente
del dashboard exactamente 0.978 veces la del multímetro en todas las filas, y la segunda son los
datos del día 2 de la Práctica 3 (carga de 100 Ω) con horas agregadas.
