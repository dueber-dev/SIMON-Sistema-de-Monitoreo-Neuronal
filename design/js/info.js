// Ficha de cada indicador: qué mide, por qué está en el dashboard, cómo se calcula y su umbral.
// Es la justificación de indicadores que pide la rúbrica, visible donde se usa el dato.
import { config } from './store.js';
import { etaNominal, etaThreshold } from './physics.js';
import { fmt } from './charts.js';

const n = (x, d = 1) => fmt(x, d);

export const INFO = {
  p: () => ({
    title: 'Potencia',
    que: 'Energía por segundo que entrega el panel, en mW. La mide el INA219 (V × I).',
    porque: 'Es el resultado final del sistema: todo lo demás explica por qué sube o baja. Por eso es la métrica protagonista.',
    como: 'P = V · I, calculada por el INA219 en cada muestra (1 Hz).',
    umbral: `Por debajo de ${n(config.alertas.pMin, 0)} mW con el panel conectado se avisa «Sin potencia»: falta de luz o circuito abierto.`,
  }),
  v: () => ({
    title: 'Voltaje',
    que: 'Tensión en bornes del panel, en V, medida en el bus del INA219.',
    porque: 'Cae con la temperatura y con conexiones flojas. Si el voltaje baja y la irradiancia no, hay un problema eléctrico, no de luz.',
    como: 'Lectura directa del registro de bus del INA219 (resolución 4 mV).',
    umbral: `Referencia: Voc del panel = ${n(config.panel.voc)} V. Valores cercanos a 0 V indican circuito abierto.`,
  }),
  i: () => ({
    title: 'Corriente',
    que: 'Corriente que entrega el panel, en mA, medida en la resistencia shunt del INA219.',
    porque: 'Es casi proporcional a la irradiancia: permite comprobar que el LDR y el panel «ven» la misma luz.',
    como: 'Lectura del INA219 en modo 32 V · 1 A (resolución ≈ 0,1 mA). Bajo el mínimo configurado se considera 0.',
    umbral: `Isc del panel = ${n(config.panel.isc, 0)} mA: no debería superarse.`,
  }),
  t: () => ({
    title: 'Temperatura del panel',
    que: 'Temperatura de la cara posterior del panel, en °C, medida con un LM35.',
    porque: 'El calor reduce el voltaje y la eficiencia (≈ 0,4 % por cada °C sobre 25 °C). Separa una pérdida por calor de una por suciedad.',
    como: 'LM35: 10 mV/°C leídos por el ADC de 12 bits del ESP32 (≈ 0,08 °C por paso) más el ajuste de calibración.',
    umbral: `Alerta de temperatura alta sobre ${n(config.alertas.tMax, 0)} °C (franja amarilla en la gráfica).`,
  }),
  g: () => ({
    title: 'Irradiancia',
    que: 'Potencia de la luz solar por metro cuadrado (W/m²) que llega al panel.',
    porque: 'Es la entrada del sistema. Sin ella no se puede calcular la eficiencia ni saber si una baja de potencia es por falta de sol.',
    como: `Calculada con la corriente del propio panel (el panel como celda de referencia): G ≈ 1000 · I / (k · I_sc · [1 + α·(T − 25)]). La LDR se satura cerca de 650 W/m², así que ya no se usa para mostrar la irradiancia; queda como referencia limpia para detectar suciedad (S = G_panel / G_LDR) y como entrada del modelo.`,
    umbral: `Por debajo de ${n(config.alertas.mantGmin, 0)} W/m² no se evalúa el mantenimiento (poca luz da lecturas poco confiables).`,
  }),
  e: () => ({
    title: 'Eficiencia real',
    que: 'Qué fracción de la energía solar que llega al panel se convierte en electricidad.',
    porque: 'Es el indicador que el modelo de ML va a predecir y el que revela suciedad o degradación, porque no depende de cuánta luz haya.',
    como: `η = P / (G · A), con A = ${n(config.panel.area, 0)} cm². Se compara con la nominal: ${n(etaNominal())} % = P_nom / (1000 W/m² · A).`,
    umbral: 'Línea amarilla = 85 % de la eficiencia que el modelo espera para el panel limpio en ese instante. Si la real queda debajo de forma sostenida (10 min con buena luz), toca mantenimiento. No se usa la nominal de ficha (9,1 %): con la carga fija de 30 Ω el panel nunca llega a su punto de máxima potencia y su eficiencia sube con la luz (P ≈ I²R, I ∝ G), así que contra la ficha siempre se vería «sucio». ¿Por qué 85 %? Limpio rinde 1,00 de lo esperado y con polvo ligero 0,80: el 85 % detectó las 21 ventanas sucias de prueba con 1 falsa alarma en 82 limpias.',
  }),
  pr: () => ({
    title: 'Rendimiento vs modelo',
    que: 'Lo que el panel entrega como porcentaje de lo que el modelo predice que daría limpio en las mismas condiciones.',
    porque: 'Un solo número: 100 % es el panel rindiendo lo esperado. A diferencia de la ficha técnica, ya toma en cuenta la carga de 30 Ω y la respuesta real de los sensores.',
    como: 'Σ P medida ÷ Σ P predicha, últimos 10 min con buena luz.',
    umbral: 'La marca negra del anillo es el umbral de mantenimiento (85 %).',
  }),
  mant: () => ({
    title: 'Alerta de mantenimiento',
    que: 'Avisa cuando el panel rinde menos de lo esperado de forma sostenida: suciedad, sombra parcial, conexión dañada o degradación.',
    porque: 'Es la decisión que el usuario final puede tomar con el dashboard: limpiar o revisar el panel.',
    como: 'Rendimiento = Σ potencia medida ÷ Σ potencia que predice el modelo para el panel limpio, en los últimos 10 min y solo cuando la predicción supera 50 mW (buena luz). Si queda bajo el umbral, se estima la causa: sombra o nube (la relación cambia mucho de un minuto a otro) o suciedad (pérdida pareja y sostenida). La temperatura no cuenta como causa porque el modelo ya la descuenta; si el panel pasa de 45 °C se avisa como agravante.',
    umbral: 'Revisar si el rendimiento baja de 85 %: es el umbral con el que el detector encontró todas las ventanas sucias de prueba con 1 % de falsas alarmas.',
  }),
  teorica: () => ({
    title: 'Potencia medida vs teórica',
    que: 'Lo que el panel debería entregar según su ficha técnica, comparado con lo que entrega.',
    porque: 'Contrasta la medición con el cálculo teórico. La diferencia son pérdidas (cableado, suciedad, error del LDR).',
    como: `P_teórica = P_nom · G/1000 · [1 + γ · (T − 25)], con P_nom = ${n(config.panel.nominal)} W, γ = ${n(config.panel.coefT, 2)} %/°C y G = irradiancia calculada con la corriente del panel. Supone que el panel trabaja en su punto de máxima potencia; con la carga fija de 30 Ω entrega menos, así que es un techo teórico.`,
    umbral: 'Una brecha mayor al 25 % sostenida coincide con la alerta de mantenimiento.',
  }),
  energia: () => ({
    title: 'Energía generada',
    que: 'Energía acumulada desde que empezó la sesión, en Wh.',
    porque: 'Resume la sesión en un número comparable entre días.',
    como: 'Suma de P · Δt, con Δt = 1 s.',
  }),
  pg: () => ({
    title: 'Potencia vs irradiancia',
    que: 'Cada punto es un segundo: cuánta potencia hubo para cada nivel de luz.',
    porque: 'Si el panel está sano los puntos forman una curva estrecha. Puntos por debajo indican pérdidas.',
    como: 'Dispersión con ajuste cuadrático por mínimos cuadrados. R² cerca de 1 significa una relación consistente.',
  }),
  ml: () => ({
    title: 'Eficiencia predicha',
    que: 'Eficiencia que el panel limpio debería tener con la luz, la temperatura y la hora de este momento.',
    porque: 'Si la real queda muy por debajo de la predicha, hay un problema que la física no explica.',
    como: 'Gradient boosting (300 árboles) entrenado con ml/entrenar_modelo.py. Corre en el Worker de Cloudflare (/simon/api/predecir): predice la potencia en mW y se divide entre la irradiancia × área para obtener la eficiencia.',
  }),
  camara: () => ({
    title: 'Cámara de inspección (ESP32-CAM)',
    que: 'Transmisión de video en vivo enfocada al centro del panel solar desde el soporte a 50°.',
    porque: 'Permite corroborar visualmente si una caída de eficiencia se debe a suciedad, polvo, sombras físicas o daños en las celdas.',
    como: `Stream HTTP MJPEG emitido por la ESP32-CAM en http://${config.camara?.ip || '192.168.4.2'}:${config.camara?.puerto || 81}${config.camara?.ruta || '/stream'}.`,
    umbral: 'Crucial ante la alerta «Revisar o limpiar el panel»: permite inspeccionar sin tener que acercarse físicamente a la instalación.',
  }),
};
