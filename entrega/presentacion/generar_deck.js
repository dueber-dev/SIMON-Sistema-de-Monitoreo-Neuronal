const pptxgen = require("pptxgenjs");
const sizeOf = require("image-size");
const path = require("path");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const ROOT = process.env.ROOT;
const F = p => path.join(ROOT, p);
const OUT = process.argv[2];

const THEME = {
  name: "SIMON Editorial",
  headFontFace: "Inter",
  bodyFontFace: "Inter",
  colors: {
    dk1: "111111", lt1: "FFFFFF", dk2: "5F5F5F", lt2: "F3F3F1",
    accent1: "1F4FBF", accent2: "111111", accent3: "8A8A8A", accent4: "D6D6D6",
    accent5: "1F4E79", accent6: "1E3A8A", hlink: "1F4FBF", folHlink: "1E3A8A",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "SIMON";
pres.author = "Equipo SIMON";
const C = pres.SchemeColor;
const W = 13.333, H = 7.5, M = 0.6;

pres.defineSlideMaster({
  title: "EDITORIAL",
  background: { color: "FFFFFF" },
  objects: [
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 9, color: C.text2, align: "right", margin: 0 },
  placeholders: [],
});
pres.defineSlideMaster({ title: "LIMPIA", background: { color: "FFFFFF" }, objects: [] });

// ---------- helpers ----------
function img(slide, p, box, align = "c", valign = "m", name) {
  const d = sizeOf(F(p)), r = d.width / d.height;
  let w = box.w, h = w / r;
  if (h > box.h) { h = box.h; w = h * r; }
  const x = align === "l" ? box.x : align === "r" ? box.x + box.w - w : box.x + (box.w - w) / 2;
  const y = valign === "t" ? box.y : valign === "b" ? box.y + box.h - h : box.y + (box.h - h) / 2;
  slide.addImage({ path: F(p), x, y, w, h, objectName: name || path.basename(p), altText: name || path.basename(p) });
  return { x, y, w, h };
}
const kicker = () => {};
// Imagen que llena la caja recortando lo que sobre (sangrado editorial)
function cover(slide, p, box, name) {
  const d = sizeOf(F(p)), r = d.width / d.height;
  slide.addImage({ path: F(p), x: box.x, y: box.y, w: box.h * r, h: box.h, sizing: { type: "cover", w: box.w, h: box.h }, objectName: name, altText: name });
}
const _kickerOld = (s, n, t, x = M, y = 0.55) =>
  s.addText(`${n}   ${t.toUpperCase()}`, { x, y, w: 8, h: 0.3, fontSize: 11, bold: true, color: C.accent1, charSpacing: 3, margin: 0, isTextBox: true, objectName: "kicker" });
const title = (s, t, o = {}) =>
  s.addText(t, { x: M, y: 0.6, w: o.w || 11.8, h: o.h || 1.2, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: o.size || 32, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "titulo", ...o.extra });
const body = (s, t, box, o = {}) =>
  s.addText(t, { ...box, fontSize: o.size || 16, color: o.color || C.text1, margin: 0, valign: o.valign || "top", lineSpacingMultiple: 1.25, isTextBox: true, objectName: o.name || "texto", ...o.extra });
const cap = (s, t, box) =>
  s.addText(t, { ...box, fontSize: 11, italic: true, color: C.text2, margin: 0, valign: "top", isTextBox: true, objectName: "pie" });
const rule = (s, x, y, w) => s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color: "D6D6D6", width: 0.75 }, objectName: "filete" });

// =====================================================================
// 1. Apertura: frase + QR
{
  const s = pres.addSlide({ masterName: "LIMPIA" });
  if (false) s.addText("", { x: M, y: 0.6, w: 8, h: 0.3, fontSize: 10, bold: true, color: C.accent1, charSpacing: 3, margin: 0, isTextBox: true });
  s.addText([
    { text: "Un panel solar sucio no avisa.", options: { breakLine: true, fontFace: THEME.headFontFace, bold: true } },
    { text: "Solo deja de producir.", options: { color: C.accent1, fontFace: THEME.headFontFace, bold: true } },
  ], { x: M, y: 1.7, w: 7.3, h: 3.2, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 44, color: C.text1, margin: 0, valign: "top", lineSpacingMultiple: 1.05, isTextBox: true, objectName: "frase" });
  body(s, "SIMON mide cada segundo lo que el panel entrega, lo compara con lo que debería entregar y avisa cuándo limpiarlo y por qué.",
    { x: M, y: 4.85, w: 6.6, h: 1.0 }, { size: 16, color: C.text2 });
  s.addText("Luis German Dueñas Bernal  ·  Eduardo Noé Figueroa Rodríguez  ·  Dennis Alejandro Palacios López\nSemiconductores  ·  Key Institute  ·  Ing. Karen Pimentel  ·  30 de noviembre de 2026",
    { x: M, y: 6.45, w: 8, h: 0.6, fontSize: 10, color: C.text2, margin: 0, isTextBox: true, lineSpacingMultiple: 1.3 });
  // QR grande
  s.addImage({ path: F("docs/qr-dashboard-simon.png"), x: 8.55, y: 1.15, w: 4.2, h: 4.2, objectName: "qr_dashboard", altText: "QR a dueber.dev/simon" });
  s.addText("Escaneen ahora", { x: 8.55, y: 5.5, w: 4.2, h: 0.4, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 20, color: C.text1, align: "center", margin: 0, isTextBox: true });
  s.addText("Los datos del panel en vivo, mientras hablamos  ·  dueber.dev/simon", { x: 8.3, y: 5.95, w: 4.7, h: 0.35, fontSize: 11, color: C.text2, align: "center", margin: 0, isTextBox: true });
  s.addNotes("Abrir sin saludo largo. Decir la frase y dejar 2 segundos de silencio. Luego: 'Les pedimos que escaneen el QR. Lo que van a ver no es una maqueta: es el panel que tenemos aquí, mandando datos a la nube cada segundo. Durante la presentación pueden ir viendo cómo cambia.' Esperar a que lo escaneen antes de pasar.");
}

// 2. Problema
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "01", "El problema");
  title(s, "Hoy la limpieza de un panel se decide a ojo o por calendario", { w: 7.2, h: 1.9 });
  body(s, [
    { text: "El polvo, una sombra nueva o una conexión floja bajan la producción sin que nada se vea mal desde el suelo.", options: { breakLine: true, paraSpaceAfter: 12 } },
    { text: "El inversor dice cuánta energía salió. No dice cuánta debió salir, ni por qué faltó.", options: { breakLine: true, paraSpaceAfter: 12 } },
    { text: "Resultado: se limpia tarde y se pierde energía, o se limpia de más y se paga mano de obra que no hacía falta.", options: {} },
  ], { x: M, y: 2.55, w: 6.6, h: 3.4 }, { size: 16 });
  s.addText("−20 %", { x: 8.3, y: 1.6, w: 4.4, h: 1.9, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 96, color: C.accent1, margin: 0, align: "left", isTextBox: true, objectName: "cifra" });
  rule(s, 8.35, 3.65, 4.3);
  body(s, "de energía con polvo ligero en nuestro panel. A la vista seguía pareciendo limpio.", { x: 8.35, y: 3.85, w: 4.3, h: 1.1 }, { size: 16 });
  cap(s, "Rendimiento mediano 0,80 frente a 1,00 limpio. Simulación calibrada con la sesión real del 13 de noviembre.", { x: 8.35, y: 5.1, w: 4.3, h: 0.8 });
  s.addNotes("La idea central: la pérdida es invisible. Nadie se sube al techo a medir. El dato de -20 % sale de nuestras sesiones simuladas, calibradas con datos reales del panel. Decirlo así, sin inflarlo.");
}

// 3. Qué hace SIMON (foto prototipo grande)
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "02", "La propuesta");
  title(s, "SIMON le dice al dueño cuándo limpiar, y por qué");
  cover(s, "entrega/informe-latex/figuras/prototipo_1.jpg", { x: 0, y: 1.45, w: W, h: 4.0 }, "foto_prototipo");
  const cols = [
    ["Mide", "Voltaje, corriente, temperatura y luz cada segundo, más una foto del panel cada pocos minutos."],
    ["Compara", "Un modelo entrenado con nuestros datos predice cuánto debería producir el panel limpio en ese momento."],
    ["Avisa", "Si rinde menos del 85 % de lo esperado, alerta con la causa probable y la acción: limpiar o revisar sombra."],
  ];
  cols.forEach(([h, t], i) => {
    const x = M + i * 4.1;
    s.addText(h, { x, y: 5.7, w: 3.8, h: 0.45, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 22, color: C.text1, margin: 0, isTextBox: true, objectName: "col_titulo" });
    body(s, t, { x, y: 6.15, w: 3.75, h: 0.85 }, { size: 13, color: C.text2 });
  });
  s.addNotes("Tres verbos. Mide, compara, avisa. Lo que nos diferencia es el segundo: no comparamos contra la ficha técnica, comparamos contra lo que el panel debería dar hoy, con esta luz y esta temperatura.");
}

// 4. CAD estación (imagen grande)
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "03", "Diseño mecánico");
  title(s, "Una estación pensada para quedarse en campo", { w: 11.8 });
  img(s, "entrega/informe-latex/figuras/cad_modulo.jpg", { x: 0, y: 1.5, w: W, h: 5.0 }, "c", "t", "cad_estacion");
  cap(s, "Módulo del panel en SolidWorks: inclinación ajustable con transportador, base giratoria y caja de la electrónica. Todo impreso en 3D.", { x: M, y: 6.6, w: 10, h: 0.4 });
  s.addNotes("Explicar en 20 segundos: el panel se inclina, la cámara mira el panel desde arriba para la inspección visual y la electrónica va protegida en su caja. Todo lo diseñamos e imprimimos nosotros.");
}

// 5. Caja + PCB
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "04", "Electrónica");
  cover(s, "entrega/informe-latex/figuras/pcb_fabricada.jpg", { x: 0, y: 0, w: 6.4, h: H }, "pcb_fabricada");
  s.addText("De la protoboard a una PCB propia", { x: 6.95, y: 0.6, w: 5.8, h: 1.3, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 32, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "titulo" });
  const a = img(s, "entrega/informe-latex/figuras/cad_caja.jpg", { x: 6.95, y: 2.25, w: 5.8, h: 2.6 }, "l", "t", "cad_caja");
  cap(s, "Caja de la electrónica, cerrada y abierta.", { x: 6.95, y: a.y + a.h + 0.15, w: 5.8, h: 0.35 });
  cap(s, "A la izquierda: PCB de una cara, 88 × 50 mm, fabricada por el equipo. ESP32, INA219, LM35 y LDR en una sola placa.", { x: 6.95, y: a.y + a.h + 0.6, w: 5.8, h: 0.6 });
  s.addNotes("ESP32, INA219 para voltaje y corriente, LM35 para temperatura y una LDR para la luz. Todo en una PCB de una cara que diseñamos y fabricamos, dentro de una caja ventilada.");
}

// 6. Arquitectura
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "05", "Cómo viaja el dato");
  title(s, "Del sensor al celular, cada segundo", { w: 11.8 });
  img(s, "entrega/informe-latex/figuras/f10_arquitectura.png", { x: 0.3, y: 1.45, w: W - 0.6, h: 4.3 }, "c", "m", "arquitectura");
  const items = [["1 Hz", "lecturas por segundo"], ["68 USD", "costo total del prototipo"], ["0", "servidores propios: corre en Cloudflare"]];
  items.forEach(([n, t], i) => {
    const x = M + i * 4.1;
    s.addText(n, { x, y: 5.85, w: 3.8, h: 0.6, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 30, color: C.accent1, margin: 0, isTextBox: true, objectName: "dato" });
    body(s, t, { x, y: 6.45, w: 3.8, h: 0.4 }, { size: 13, color: C.text2 });
  });
  s.addNotes("La ESP32 manda cada lectura por HTTPS a una API en Cloudflare, se guarda en una base SQLite y el dashboard la muestra. La cámara sube su foto aparte. El modelo corre en la misma nube. Es lo que están viendo en el QR.");
}

// 7. Modelo
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "06", "El modelo");
  title(s, "El modelo sabe cuánto debería producir el panel", { w: 11.8 });
  img(s, "entrega/informe-latex/figuras/f06_real_vs_predicho.png", { x: 0.3, y: 1.4, w: 8.9, h: 5.85 }, "l", "t", "real_vs_predicho");
  const st = [["0,87", "R² en datos reales de campo"], ["8,3 %", "error medio con buena luz"], ["2 103", "minutos reales, 12 sesiones"]];
  st.forEach(([n, t], i) => {
    const y = 2.1 + i * 1.55;
    s.addText(n, { x: 9.55, y, w: 3.3, h: 0.75, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 40, color: C.text1, margin: 0, isTextBox: true, objectName: "dato" });
    body(s, t, { x: 9.55, y: y + 0.75, w: 3.3, h: 0.4 }, { size: 14, color: C.text2 });
  });
  s.addNotes("Probamos cinco modelos: fórmula física, regresión lineal, gradient boosting, red neuronal y un híbrido. Gradient boosting ganó: R² 0,87 y 8,3 % de error en datos reales que el modelo no vio al entrenar. La fórmula física sola se queda en 18,5 %.");
}

// 8. Umbral
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "07", "El umbral de mantenimiento");
  s.addText("85 %", { x: M, y: 1.0, w: 5.2, h: 2.0, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 120, color: C.accent1, margin: 0, isTextBox: true, objectName: "umbral" });
  body(s, "Si el panel entrega menos del 85 % de lo que el modelo espera, durante 10 minutos seguidos y con sol directo, toca mantenimiento.",
    { x: M, y: 3.15, w: 5.4, h: 1.4 }, { size: 18 });
  s.addText("Rendimiento = potencia medida ÷ potencia esperada con el panel limpio", { x: M, y: 4.7, w: 5.4, h: 0.6, fontSize: 13, italic: true, color: C.text2, margin: 0, isTextBox: true });
  body(s, [
    { text: "Por qué 85 %: ", options: { bold: true } },
    { text: "limpio, el panel rinde 1,00; con polvo ligero cae a 0,80. El 85 % separa los dos casos: detectó las 21 ventanas sucias de prueba con 1 falsa alarma en 82 limpias.", options: {} },
  ], { x: M, y: 5.45, w: 5.4, h: 1.4 }, { size: 13 });
  // tabla de decisión
  const hdr = { bold: true, color: "111111", fontSize: 12, fill: { color: "F3F3F1" } };
  const rows = [
    [{ text: "Lo que ve SIMON", options: hdr }, { text: "Causa probable", options: hdr }, { text: "Qué hacer", options: hdr }],
    ["Rendimiento ≥ 85 %", "Sin pérdidas", "Nada"],
    ["< 85 % con caídas bruscas", "Sombra o nube", "Revisar qué tapa el panel"],
    ["< 85 % parejo y sostenido", "Suciedad", "Limpiar con agua y paño"],
    ["< 85 % después de limpiar", "Degradación o falla", "Revisar conexiones y curva I-V"],
  ];
  s.addTable(rows, { x: 6.55, y: 1.25, w: 6.18, colW: [2.3, 1.7, 2.18], fontSize: 12, color: "111111",
    border: { type: "solid", pt: 0.75, color: "D6D6D6" }, rowH: 0.62, valign: "middle", margin: 0.08, objectName: "tabla_decision" });
  cap(s, "La temperatura no cuenta como causa: el modelo ya la descuenta. Si el panel pasa de 45 °C se avisa como agravante.", { x: 6.55, y: 4.55, w: 6.18, h: 0.6 });
  body(s, [
    { text: "Por qué no contra la ficha técnica: ", options: { bold: true } },
    { text: "con la carga fija de 30 Ω el panel nunca llega a su máxima potencia. Su eficiencia real ronda 1,7 % frente a 9,1 % de ficha, y sube con la luz. Contra la ficha siempre parecería sucio; contra el modelo, solo cuando de verdad pierde.", options: {} },
  ], { x: 6.55, y: 5.3, w: 6.18, h: 1.5 }, { size: 13 });
  s.addNotes("Esta es la respuesta a la pregunta retadora. No usamos la eficiencia de ficha técnica, porque nuestro panel trabaja con una carga fija de 30 ohm y nunca llega a su punto de máxima potencia: contra la ficha siempre se vería 'malo'. Comparamos contra el modelo, que ya sabe cómo se comporta ESTE panel con ESTA carga. Si cae del 85 % de forma sostenida, toca mantenimiento, y la forma de la caída dice si es sombra o suciedad.");
}

// 9. Límite honesto del MVP
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "08", "Lo que aprendimos del prototipo");
  title(s, "El límite es un sensor de 0,50 USD, no el método", { w: 11.8 });
  img(s, "entrega/informe-latex/figuras/f03_ldr_saturacion.png", { x: 0.3, y: 1.4, w: 8.6, h: 5.85 }, "l", "t", "ldr_saturacion");
  body(s, [
    { text: "La fotorresistencia que mide la luz se satura a partir de unos 650 W/m². Justo con el sol fuerte, que es cuando se decide el mantenimiento, el modelo pierde su referencia.", options: { breakLine: true, paraSpaceAfter: 14 } },
    { text: "Por eso en campo todavía da falsas alarmas. La lógica funciona cuando la luz se mide bien; lo que falta es un mejor sensor de luz.", options: { breakLine: true, paraSpaceAfter: 14 } },
    { text: "Esto es un MVP: probamos la cadena completa con 68 USD.", options: { bold: true } },
  ], { x: 9.2, y: 1.6, w: 3.55, h: 5.2 }, { size: 14 });
  s.addNotes("Ser directos: preferimos decirlo nosotros antes que lo pregunten. El cuello de botella está identificado y medido. Y es barato de resolver. Esto lleva a la siguiente lámina: qué pasa con más inversión.");
}

// 10. Escala
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "09", "De MVP a producto");
  title(s, "Con mejores sensores y cómputo dedicado, el mismo método sirve a cualquier industria", { w: 11.8, h: 1.3, size: 28 });
  const hdr = { bold: true, color: "111111", fontSize: 12, fill: { color: "F3F3F1" } };
  const rows = [
    [{ text: "", options: hdr }, { text: "Hoy (MVP, 68 USD)", options: hdr }, { text: "Con inversión", options: hdr }],
    ["Luz", "Fotorresistencia que se satura", "Celda de referencia calibrada o piranómetro"],
    ["Potencia", "INA219 con carga fija de 30 Ω", "Medición en el inversor o el controlador MPPT"],
    ["Temperatura", "LM35 en la caja", "Sensor pegado al módulo (PT100)"],
    ["Conexión", "Wi-Fi", "4G o LoRa para sitios remotos"],
    ["Cómputo", "Un modelo en Cloudflare", "Servidores dedicados, un modelo por sitio que se reentrena solo"],
  ];
  s.addTable(rows, { x: M, y: 2.45, w: 7.4, colW: [1.5, 2.6, 3.3], fontSize: 12, color: "111111",
    border: { type: "solid", pt: 0.75, color: "D6D6D6" }, rowH: 0.62, valign: "middle", margin: 0.08, objectName: "tabla_escala" });
  s.addText("Dónde se implementa", { x: 8.55, y: 2.45, w: 4.2, h: 0.45, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 20, color: C.text1, margin: 0, isTextBox: true });
  const ind = ["Granjas solares", "Techos comerciales e industriales", "Agroindustria y bombeo solar", "Torres de telecomunicaciones", "Hospitales y escuelas con respaldo solar"];
  body(s, ind.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < ind.length - 1, paraSpaceAfter: 8 } })), { x: 8.55, y: 3.05, w: 4.2, h: 2.6 }, { size: 15 });
  cap(s, "El método no cambia: medir, comparar contra lo esperado, avisar con causa. Cambia la calidad del dato.", { x: 8.55, y: 5.85, w: 4.2, h: 0.8 });
  s.addNotes("Este es el punto de venta. Todo lo que hicimos es el método, y el método no depende del tamaño. Lo que cambia con inversión es la calidad de los sensores y el cómputo. En una granja solar, un punto de rendimiento perdido son miles de dólares al año; ahí el costo de mejores sensores se paga solo.");
}

// 11. Por qué SIMON
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "10", "Por qué SIMON");
  title(s, "No solo dice cuánto produjiste. Dice qué hacer", { w: 11.8 });
  const Y = "Sí", N = "No", P = "Parcial";
  const hdr = { bold: true, color: "111111", fontSize: 13, fill: { color: "F3F3F1" } };
  const hl = t => ({ text: t, options: { bold: true, color: "1F4FBF" } });
  const rows = [
    [{ text: "", options: hdr }, { text: "Limpieza por calendario", options: hdr }, { text: "Monitoreo del inversor", options: hdr }, { text: "Inspección manual", options: hdr }, { text: "SIMON", options: { ...hdr, color: "1F4FBF" } }],
    ["Detecta la pérdida en tiempo real", N, Y, N, hl(Y)],
    ["Compara contra lo que debería producir hoy", N, N, N, hl(Y)],
    ["Explica la causa: sombra o suciedad", N, N, P, hl(Y)],
    ["Evidencia visual remota (cámara)", N, N, Y, hl(Y)],
    ["Funciona en paneles pequeños y sin inversor", Y, N, Y, hl(Y)],
  ];
  s.addTable(rows, { x: M, y: 2.1, w: W - 2 * M, colW: [3.9, 1.95, 1.95, 1.95, 2.383], fontSize: 13, color: "111111",
    border: { type: "solid", pt: 0.75, color: "D6D6D6" }, rowH: 0.62, valign: "middle", align: "left", margin: 0.1, objectName: "tabla_comparacion" });
  body(s, "La limpieza se vuelve una decisión con datos: se limpia cuando la pérdida lo justifica, no antes ni después.", { x: M, y: 6.1, w: 12, h: 0.6 }, { size: 16 });
  s.addNotes("Comparar con lo que ya existe. El inversor da kWh, pero no sabe cuánto debió producir ni por qué faltó. SIMON cierra ese hueco y además manda una foto para confirmar sin subirse al techo.");
}

// 12. Hoja de ruta
{
  const s = pres.addSlide({ masterName: "EDITORIAL" });
  kicker(s, "11", "Siguiente paso");
  title(s, "Lo que sigue: un piloto en un techo real", { w: 11.8 });
  const steps = [
    ["Hoy", "MVP funcionando", "Cadena completa del sensor a la alerta, más de 2 000 minutos de datos reales, dashboard en la nube."],
    ["Fase 1", "Sensor de luz calibrado", "Cambiar la LDR por una celda de referencia y medir una semana sin limpiar para conocer la velocidad real de ensuciamiento."],
    ["Fase 2", "Piloto con un cliente", "Instalación en un techo comercial, conectada al inversor, con reporte semanal de pérdidas."],
    ["Fase 3", "Producto", "Un modelo por sitio, servidores dedicados y alertas por WhatsApp al encargado."],
  ];
  steps.forEach(([k, h, t], i) => {
    const x = M + i * 3.07;
    s.addText(k, { x, y: 2.35, w: 2.8, h: 0.3, fontSize: 13, bold: true, color: i === 0 ? C.accent1 : C.text2, margin: 0, isTextBox: true });
    rule(s, x, 2.8, 2.75);
    s.addText(h, { x, y: 3.0, w: 2.75, h: 0.9, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 21, color: C.text1, margin: 0, valign: "top", isTextBox: true });
    body(s, t, { x, y: 3.95, w: 2.75, h: 2.3 }, { size: 13, color: C.text2 });
  });
  s.addNotes("Cerrar con dirección. No es un proyecto que termina hoy: el siguiente paso concreto es el sensor de luz y una semana de datos sin limpiar. Con eso se puede proyectar la fecha de limpieza, que era la pregunta original.");
}

// 13. Cierre
{
  const s = pres.addSlide({ masterName: "LIMPIA" });
  s.addText([
    { text: "Que el panel avise", options: { breakLine: true, fontFace: THEME.headFontFace, bold: true } },
    { text: "antes de que deje de pagar.", options: { color: C.accent1, fontFace: THEME.headFontFace, bold: true } },
  ], { x: M, y: 1.9, w: 8.0, h: 2.4, fontFace: THEME.headFontFace, bold: true, charSpacing: -1, fontSize: 42, color: C.text1, margin: 0, valign: "top", lineSpacingMultiple: 1.05, isTextBox: true, objectName: "frase_cierre" });
  body(s, "Gracias. Preguntas.", { x: M, y: 4.55, w: 6, h: 0.5 }, { size: 20 });
  s.addText("Luis German Dueñas Bernal  ·  Eduardo Noé Figueroa Rodríguez  ·  Dennis Alejandro Palacios López", { x: M, y: 6.6, w: 9, h: 0.35, fontSize: 10, color: C.text2, margin: 0, isTextBox: true });
  s.addImage({ path: F("docs/qr-dashboard-simon.png"), x: 9.55, y: 2.0, w: 3.2, h: 3.2, objectName: "qr_dashboard", altText: "QR a dueber.dev/simon" });
  s.addText("dueber.dev/simon", { x: 9.55, y: 5.3, w: 3.2, h: 0.35, fontSize: 12, color: C.text2, align: "center", margin: 0, isTextBox: true });
  s.addNotes("Repetir la idea de la apertura, cerrando el círculo. Dejar el QR en pantalla durante las preguntas.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("ok", OUT);
})();
