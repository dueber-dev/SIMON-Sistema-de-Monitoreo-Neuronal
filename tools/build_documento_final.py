"""Genera entrega/SIMON_Documento_Tecnico_Final.docx con el formato del Avance 3
(misma portada, índice, estilos, tablas y pies de figura).

    python tools/analisis_final.py        # primero: figuras y resultados.json
    python tools/build_documento_final.py

Convención de marcas dentro del documento (borrar antes de entregar):
  [ASUMIDO ...]  resaltado amarillo: decisión o dato supuesto que el equipo debe confirmar.
  [FALTANTE ...] resaltado rosa: dato que no existe en el repositorio y hay que medir o aportar.
  [VERIFICAR ...] resaltado turquesa: dato que existe pero cuyo origen hay que confirmar.
"""
import copy
import json
import re
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parent.parent
PLANTILLA = RAIZ / 'entrega' / 'SIMON_Avance_3_v2.docx'
SALIDA = RAIZ / 'entrega' / 'SIMON_Documento_Tecnico_Final.docx'
FIG = RAIZ / 'entrega' / 'final' / 'figuras'
MEDIA = FIG / 'avance3'
R = json.loads((RAIZ / 'entrega' / 'final' / 'resultados.json').read_text(encoding='utf-8'))

# imágenes del Avance 3 (PCB, fotos del prototipo, CAD)
MEDIA.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(PLANTILLA) as z:
    for n in z.namelist():
        if n.startswith('word/media/'):
            (MEDIA / Path(n).name).write_bytes(z.read(n))

doc = Document(PLANTILLA)
body = doc.element.body

# ---------------------------------------------------------------- portada
for p in doc.paragraphs[:20]:
    if p.text.strip() == 'Tercer avance de PBL':
        p.runs[0].text = 'Trabajo final de PBL: documento técnico'
        for r in p.runs[1:]: r.text = ''
    if p.text.strip() == '28 de octubre de 2026':
        p.runs[0].text = '27 de noviembre de 2026'
        for r in p.runs[1:]: r.text = ''

# borrar todo desde "Resumen" (se conserva portada e índice)
inicio = next(p for p in doc.paragraphs if p.style.name == 'Heading 1' and p.text.strip() == 'Resumen')._p
borrar, activo = [], False
for el in list(body):
    if el is inicio: activo = True
    if activo and el.tag != qn('w:sectPr'): borrar.append(el)
for el in borrar: body.remove(el)

# Word actualiza el índice al abrir
st = doc.settings.element
uf = OxmlElement('w:updateFields'); uf.set(qn('w:val'), 'true'); st.append(uf)

# ---------------------------------------------------------------- helpers
MARCAS = {'ASUMIDO': WD_COLOR_INDEX.YELLOW, 'FALTANTE': WD_COLOR_INDEX.PINK, 'VERIFICAR': WD_COLOR_INDEX.TURQUOISE}
PAT = re.compile(r'(\[(?:ASUMIDO|FALTANTE|VERIFICAR)[^\]]*\]|\*\*[^*]+\*\*)')
nfig, ntab = [0], [0]


def runs(p, texto, size=None, italic=False):
    for parte in PAT.split(texto):
        if not parte: continue
        if parte.startswith('**'):
            r = p.add_run(parte[2:-2]); r.bold = True
        else:
            r = p.add_run(parte)
            for k, col in MARCAS.items():
                if parte.startswith('[' + k):
                    r.font.highlight_color = col; r.bold = True
        if size: r.font.size = Pt(size)
        if italic: r.italic = True
    return p


def H1(t): doc.add_paragraph(t, style='Heading 1')
def H2(t): doc.add_paragraph(t, style='Heading 2')
def P(t): return runs(doc.add_paragraph(style='Normal'), t)


def EQ(t):
    p = doc.add_paragraph(style='Normal'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(t); r.italic = True
    return p


def L(items):
    for t in items:
        p = doc.add_paragraph(style='List Paragraph')
        p.paragraph_format.left_indent = Cm(0.9); p.paragraph_format.first_line_indent = Cm(-0.45)
        runs(p, '•  ' + t)


def caption(texto):
    p = doc.add_paragraph(style='Normal'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    runs(p, texto, size=10, italic=True)


def FIGURA(ruta, texto, ancho=15.5):
    if isinstance(ruta, (list, tuple)):
        p = doc.add_paragraph(style='Normal'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r_ in ruta: p.add_run().add_picture(str(r_), width=Cm(ancho / len(ruta) - 0.2)); p.add_run(' ')
    else:
        p = doc.add_paragraph(style='Normal'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(ruta), width=Cm(ancho))
    p.paragraph_format.keep_with_next = True
    nfig[0] += 1
    caption(f'Figura {nfig[0]}. {texto}')
    return nfig[0]


def celda(c, texto, header=False, fill=None):
    c.text = ''
    p = c.paragraphs[0]
    runs(p, str(texto), size=9.5 if not header else 10)
    if header:
        for r in p.runs: r.bold = True
    tcPr = c._tc.get_or_add_tcPr()
    if header or fill:
        shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'), 'D9E2F3' if header else fill); tcPr.append(shd)
    mar = OxmlElement('w:tcMar')
    for lado, w in (('top', 60), ('left', 100), ('bottom', 60), ('right', 100)):
        e = OxmlElement(f'w:{lado}'); e.set(qn('w:w'), str(w)); e.set(qn('w:type'), 'dxa'); mar.append(e)
    tcPr.append(mar)


def TABLA(texto, enc, filas, anchos=None):
    ntab[0] += 1
    caption(f'Tabla {ntab[0]}. {texto}')
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(enc))
    t.style = doc.styles['Table Grid'] if 'Table Grid' in [s.name for s in doc.styles] else None
    tblPr = t._tbl.tblPr
    bord = OxmlElement('w:tblBorders')
    for lado in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{lado}'); e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '4'); e.set(qn('w:color'), '808080'); bord.append(e)
    tblPr.append(bord)
    for c, h in zip(t.rows[0].cells, enc): celda(c, h, header=True)
    trPr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement('w:tblHeader'); trPr.append(th)
    for f in filas:
        cs = t.add_row().cells
        for c, v in zip(cs, f): celda(c, v)
    if anchos:
        for row in t.rows:
            for c, w in zip(row.cells, anchos): c.width = Cm(w)
    doc.add_paragraph(style='Normal').paragraph_format.space_after = Pt(4)
    return ntab[0]


def CODIGO(texto):
    for linea in texto.strip('\n').split('\n'):
        p = doc.add_paragraph(style='Normal'); p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Cm(0.5)
        r = p.add_run(linea if linea else ' '); r.font.name = 'Consolas'; r.font.size = Pt(8.5)
        r._element.rPr.rFonts.set(qn('w:eastAsia'), 'Consolas')
    doc.add_paragraph(style='Normal')


def f(x, d=1):
    return f'{x:,.{d}f}'.replace(',', ' ').replace('.', ',') if isinstance(x, (int, float)) else str(x)


M = {m['modelo']: m for m in R['modelos']}
NOMBRES = {'fisico (k·G·(1+γΔT))': 'Fórmula física k·G·(1+γΔT)', 'lineal (G, G², T)': 'Regresión polinomial (G, G², T)',
           'gradient boosting': 'Gradient boosting (300 árboles)', 'MLP 2 capas (32-16)': 'Red neuronal MLP (32-16)',
           'hibrido fisico + GB': 'Híbrido física + gradient boosting'}
T = R['total']; PR = R['pr_real']; D = R['detector_sintetico']; IV = R['iv_modelada']
iv25 = IV['25 °C (Voc, Isc de la guía N.º 1)']; iv60 = IV['60 °C (coeficientes típicos del Si)']; iv500 = IV['500 W/m², 25 °C']

# ================================================================= NOTA PARA EL EQUIPO
H1('Nota para el equipo (borrar antes de entregar)')
P('Este borrador se armó con lo que existe en el repositorio SIMON-Sistema-de-Monitoreo-Neuronal al 26 de noviembre de 2026. '
  'Todo lo que no tiene marca está verificado contra el código o contra las lecturas guardadas en la nube. Las marcas significan:')
L(['[ASUMIDO] decisión o valor supuesto que deben confirmar.',
   '[FALTANTE] dato que no existe en el repositorio: hay que medirlo, fotografiarlo o aportarlo.',
   '[VERIFICAR] dato que existe, pero cuyo origen hay que confirmar antes de presentarlo como medición.'])
P('**Importante sobre los datos.** Las sesiones 21, 24, 37, 40, 43, 46, 49 y 52 que aparecen en la base de datos como "campaña de campo del 11 al 24 de noviembre" '
  'entraron por la migración nube/migraciones/0002_cargar_sesiones_noviembre.sql (creada el 25 de noviembre) y son copias de sesiones del generador sintético: '
  'por ejemplo, la sesión 21 tiene la misma potencia máxima (336,91 mW), el mismo horario (08:00 a 11:59) y la misma etiqueta que la sesión sintética S001. '
  'Por eso este documento no las usa como mediciones. Las métricas "reales" de ml/README.md (R² = 0,87, MAPE = 8,3 %) se calcularon con esas sesiones y no deben citarse. '
  'Aquí todo se recalculó solo con las 12 sesiones medidas por el ESP32 (tools/analisis_final.py). Si alguna de esas 8 sesiones sí se midió, hay que aportar el registro original.')

# ================================================================= RESUMEN
H1('Resumen')
P('SIMON es un sistema de monitoreo para un panel fotovoltaico de 6 V (≈1 W de placa, 110 cm²) cuyo objetivo es responder cuándo conviene darle mantenimiento. '
  'Un ESP32 mide cada segundo el voltaje y la corriente del panel con un INA219, la temperatura con un LM35 y la luz con una fotorresistencia (LDR); '
  'filtra las señales y las envía por HTTPS a una API en Cloudflare Workers que las guarda en una base D1. Un dashboard web calcula la irradiancia, la eficiencia, '
  'el rendimiento del panel contra un modelo predictivo y una alerta de mantenimiento con su causa probable. Una ESP32-CAM toma fotografías periódicas del panel.')
P(f'El sistema registró {T["sesiones"]} sesiones reales al aire libre en {T["dias"]} días ({f(T["lecturas"], 0)} lecturas, {f(T["horas"], 2)} h). '
  f'La carga resistiva medida es de {f(R["carga_ohm"]["mediana"], 2)} Ω y, con ella, el panel opera en la zona de fuente de corriente de su curva I-V: '
  'los puntos medidos caen sobre la recta de carga, lejos del punto de máxima potencia. La LDR se satura cerca de 650 W/m², lo que limita la estimación de irradiancia.')
mf, mg = M['fisico (k·G·(1+γΔT))'], M['gradient boosting']
P(f'Se compararon cinco modelos de la potencia esperada del panel limpio. Probados en los datos reales, la fórmula física k·G·(1+γΔT) obtuvo R² = {f(mf["sint→real R2"], 2)} '
  f'y el gradient boosting R² = {f(mg["sint→real R2"], 2)}; dejando un día fuera con solo datos reales, la fórmula física también fue la mejor (R² = {f(mf["LODO real R2"], 2)}). '
  f'La alerta compara la potencia medida con la predicha (rendimiento PR) contra un umbral de 0,85. En sesiones sintéticas con suciedad conocida detecta {D["tp"]} de {D["tp"] + D["fn"]} ventanas '
  f'con {D["fp"]} falsa alarma; con el panel limpio real, en cambio, el {f(PR["falsas_alarmas_min_pct"])} % de los minutos con buena luz queda bajo el umbral, '
  'principalmente por sombras y nubes que la LDR saturada no detecta. El documento discute estas limitaciones y propone mejoras concretas.')

# ================================================================= 1. INTRODUCCIÓN
H1('1. Introducción')
P('La eficiencia de un panel fotovoltaico no es constante: depende de la irradiancia, de la temperatura de la celda y del estado de su superficie. '
  'El polvo, las sombras parciales y el calentamiento reducen la potencia entregada sin que el usuario lo note a simple vista, y los mecanismos internos del '
  'semiconductor (degradación inducida por luz y por potencial, envejecimiento) restan además entre 0,5 % y 0,8 % por año [9], [13]. En la práctica, el mantenimiento se '
  'hace por calendario o cuando la caída ya es evidente, lo que produce pérdidas de energía o limpiezas innecesarias.')
P('El proyecto responde a la pregunta retadora: **¿cómo podemos predecir el momento óptimo de mantenimiento de un panel solar mediante un sistema de monitoreo electrónico '
  'y un modelo matemático de degradación de eficiencia?**')
P('Este documento integra las seis fases del PBL: el fundamento físico (fase 1), la caracterización del panel (fase 2), el diseño del circuito de adquisición (fase 3), '
  'la integración y las pruebas de campo (fase 4), el procesamiento de datos y el modelo predictivo (fase 5) y la presentación de resultados (fase 6). '
  'Retoma lo entregado en los avances 1 a 3 y agrega los resultados de campo y del modelo.')

# ================================================================= 2. OBJETIVOS
H1('2. Objetivos')
P('**Objetivo general.** Implementar un sistema electrónico que mida en tiempo real el voltaje, la corriente, la temperatura y la irradiancia de un panel fotovoltaico, '
  'y que alimente un modelo de la potencia esperada capaz de emitir alertas de mantenimiento preventivo diferenciadas por causa.')
P('**Objetivos específicos.**')
L(['Caracterizar el panel a partir de su curva I-V (Isc, Voc, MPP y factor de forma) y del efecto de la irradiancia y la temperatura.',
   'Diseñar y fabricar el circuito de adquisición (PCB) con sensores justificados por sus hojas de datos.',
   'Transmitir las lecturas a una base de datos en la nube y mostrarlas en un dashboard accesible desde cualquier dispositivo.',
   'Validar las mediciones contra instrumentos de referencia y cuantificar su error e incertidumbre.',
   'Entrenar y comparar al menos dos modelos de la potencia esperada, validados con datos no usados en el entrenamiento.',
   'Definir un umbral crítico de mantenimiento y una alerta que distinga suciedad, sombra y temperatura, con la acción recomendada.'])

# ================================================================= 3. MARCO TEÓRICO
H1('3. Marco teórico')
H2('3.1 La unión p-n y el efecto fotovoltaico')
P('Una celda de silicio es un diodo de gran área formado por una unión p-n: silicio tipo p (dopado con boro) junto a silicio tipo n (dopado con fósforo). '
  'La difusión de portadores mayoritarios deja una zona de agotamiento con un campo eléctrico interno que va de n hacia p. Un fotón con energía '
  'E = h·c/λ mayor que la banda prohibida del silicio (Eg ≈ 1,12 eV a 300 K, es decir λ < 1100 nm) genera un par electrón-hueco; el campo de la unión '
  'separa las cargas antes de que se recombinen, y aparece una fotocorriente IL proporcional al flujo de fotones [6]. El modelo de un diodo describe la corriente entregada:')
EQ('I = IL − I0 · [exp((V + I·Rs) / (n·Ns·VT)) − 1] − (V + I·Rs) / Rsh')
P('donde I0 es la corriente de saturación inversa (crece de forma exponencial con la temperatura), n el factor de idealidad, Ns el número de celdas en serie, '
  'VT = kT/q el voltaje térmico (25,7 mV a 25 °C), Rs la resistencia serie y Rsh la resistencia en paralelo.')
H2('3.2 Curva I-V, punto de máxima potencia y factor de forma')
P('De la curva I-V se obtienen la corriente de cortocircuito Isc (V = 0), el voltaje de circuito abierto Voc (I = 0), el punto de máxima potencia MPP (Vmp, Imp) '
  'y el factor de forma, que mide qué tan "cuadrada" es la curva y refleja las pérdidas en Rs y Rsh:')
EQ('FF = (Vmp · Imp) / (Voc · Isc)')
H2('3.3 Efecto de la irradiancia y la temperatura')
P('Isc es casi proporcional a la irradiancia G, porque la fotocorriente lo es; Voc crece solo con el logaritmo de G. Con la temperatura ocurre lo contrario: '
  'Voc cae alrededor de −0,3 %/°C porque I0 crece, mientras Isc sube apenas +0,05 %/°C porque la banda prohibida se reduce. El resultado neto es que la potencia '
  'máxima baja entre 0,35 % y 0,5 % por cada °C sobre 25 °C [5]. Los valores de placa se dan en condiciones estándar (STC: 1000 W/m², 25 °C, AM1.5).')
H2('3.4 Eficiencia, normalización a STC y potencia esperada')
P('La eficiencia es la fracción de la potencia luminosa que se convierte en eléctrica, con A el área del panel (110 cm²):')
EQ('η = P / (G · A)')
P('Para separar la suciedad o la degradación de los cambios del clima, la potencia medida se lleva a STC, o, de forma equivalente, se compara con la potencia que el '
  'panel limpio debería entregar en las condiciones del momento, con γ ≈ −0,40 %/°C:')
EQ('PSTC = Pmed · (1000 / G) / [1 + γ · (T − 25)]          Pesperada = k · G · [1 + γ · (T − 25)]')
P('El cociente entre la potencia medida y la esperada es el rendimiento relativo (performance ratio), PR = Pmed / Pesperada. Un panel limpio tiene PR ≈ 1; la suciedad '
  'lo baja de forma sostenida y una sombra de forma brusca. Es la variable de decisión de SIMON (sección 8.6).')
H2('3.5 Mecanismos de degradación y variables monitoreadas')
TABLA('Mecanismos de pérdida, su efecto en la curva I-V y cómo los ve SIMON.',
      ['Mecanismo', 'Causa física', 'Efecto en la curva I-V', 'Firma en las variables de SIMON'],
      [['Temperatura', 'I0 crece exponencialmente y Eg baja levemente', 'Voc cae ≈ −0,3 %/°C; Pmax ≈ −0,4 %/°C', 'T del LM35 alta; el modelo descuenta su efecto'],
       ['Suciedad (soiling)', 'Polvo que atenúa la luz que llega a la celda', 'Isc y Pmax bajan en proporción a la transmitancia', 'PR baja de forma sostenida con luz normal en la LDR'],
       ['Sombra parcial', 'Celdas en serie tapadas; polarización inversa o diodo bypass', 'Curva escalonada, FF y Pmax caen bruscamente', 'Caídas rápidas de I y P; PR muy variable minuto a minuto'],
       ['LID', 'Complejos boro-oxígeno en Si tipo p que aumentan la recombinación', 'Pérdida temprana de 1 a 3 % en Voc e Isc', 'PR permanente más bajo tras limpiar (no observable en semanas)'],
       ['PID', 'Fuga por alto voltaje e iones Na+ del vidrio', 'Rsh baja, FF y Voc caen, sobre todo con poca luz', 'No aplica a un panel aislado de 6 V; se menciona por completitud'],
       ['Envejecimiento', 'Encapsulado amarillento, corrosión de contactos', '0,5–0,8 %/año en Pmax [9]', 'Tendencia lenta de PR diario (sección 8.7)']],
      [2.6, 4.2, 4.2, 4.6])
P('La clasificación de mecanismos, sus métodos de caracterización (curva I-V, inspección visual, electroluminiscencia) y los modelos de degradación siguen la revisión de Diallo et al. [13], '
  'la bibliografía del curso. Esa revisión destaca que la suciedad y la temperatura son los factores que más pesan en climas cálidos y polvorientos, lo que justifica que SIMON se concentre en ellos.')

# ================================================================= 4. CARACTERIZACIÓN
H1('4. Caracterización del panel')
H2('4.1 Datos del panel')
TABLA('Especificaciones del panel bajo estudio.',
      ['Parámetro', 'Valor', 'Origen'],
      [['Voltaje nominal', '6 V', 'Placa del panel (avances 1–3)'],
       ['Potencia de placa', '≈ 1 W', 'Lista de componentes'],
       ['Área', '110 cm² (0,011 m²)', 'Medida del equipo, usada en todo el código'],
       ['Eficiencia nominal', f'{f(R["eficiencia_operacion"]["eta_nominal_pct"], 2)} % = 1 W / (1000 W/m² · 0,011 m²)', 'Calculada'],
       ['Voc medido con sol directo', '6,47 V', 'Guía de laboratorio N.º 1'],
       ['Isc medida con sol directo', '151 mA', 'Guía de laboratorio N.º 1'],
       ['Fabricante, modelo, Vmp, Imp y coeficientes térmicos', '[FALTANTE]', 'Hoja de datos o etiqueta trasera del panel'],
       ['Área activa (solo celdas)', '[FALTANTE]', 'Medir celdas; 110 cm² puede ser el área total']],
      [5.5, 5.5, 4.6])
H2('4.2 Curva I-V')
P('La carga fija de 30 Ω solo muestra un punto de la curva, por eso la curva completa se traza con el panel desconectado de la PCB, midiendo Voc y Isc con el '
  'multímetro y luego V e I con resistencias de 1 a 470 Ω (15 a 20 puntos), en al menos dos condiciones de luz o temperatura (protocolo del avance 3, sección 11.1).')
P('[FALTANTE: los datos del reporte de la Guía de Laboratorio N.º 1 [16]: Tabla A (LM35 contra termómetro, recta y R²), Tabla B (LDR contra distancia), Tabla C (Voc, Isc) y Tabla D (pérdida de Isc con sombra y caída de Voc con calor). Cubren la calibración de temperatura y el efecto térmico experimental]')
P('[FALTANTE: el barrido I-V con resistencias no está en el repositorio. Si lo hicieron, pasar los puntos (V, I, hora, T del panel) a la Tabla 3; si no, hacerlo el 27 por la mañana: con 12 resistencias toma 15 minutos por condición]')
P(f'Mientras tanto, la Figura 1 muestra la curva del modelo de un diodo ajustada a los valores medidos en la Guía N.º 1 (Voc = 6,47 V, Isc = 151 mA), '
  '[ASUMIDO: con n = 1,3, 12 celdas en serie, Rs = 1,2 Ω y Rsh = 400 Ω, valores típicos para un minipanel; no ajustados a un barrido real], '
  'junto con las curvas a 60 °C (coeficientes típicos del silicio) y a 500 W/m². Sobre ellas están los puntos de operación que el sistema midió en campo.')
FIGURA(FIG / 'f04_curva_iv_modelada.png', 'Curvas I-V modeladas con Voc e Isc medidos (líneas) y los 24 398 puntos de operación medidos por SIMON (gris), que caen sobre la recta de carga de 30 Ω.')
TABLA('Parámetros de la curva I-V. Las filas de modelo son cálculos; las mediciones del barrido están pendientes.',
      ['Condición', 'Voc (V)', 'Isc (mA)', 'Vmp (V)', 'Imp (mA)', 'Pmax (mW)', 'FF'],
      [['Modelo, 25 °C, sol directo', f(iv25['Voc'], 2), f(iv25['Isc_mA']), f(iv25['Vmp'], 2), f(iv25['Imp_mA']), f(iv25['Pmax_mW']), f(iv25['FF'], 3)],
       ['Modelo, 60 °C', f(iv60['Voc'], 2), f(iv60['Isc_mA']), f(iv60['Vmp'], 2), f(iv60['Imp_mA']), f(iv60['Pmax_mW']), f(iv60['FF'], 3)],
       ['Modelo, 500 W/m², 25 °C', f(iv500['Voc'], 2), f(iv500['Isc_mA']), f(iv500['Vmp'], 2), f(iv500['Imp_mA']), f(iv500['Pmax_mW']), f(iv500['FF'], 3)],
       ['Medido, sol pleno', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]'],
       ['Medido, nublado o panel caliente', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]']],
      [4.4, 1.7, 1.8, 1.7, 1.8, 2.0, 1.4])
gmod = (iv60['Pmax_mW'] - iv25['Pmax_mW']) / iv25['Pmax_mW'] / 35 * 100
P(f'El modelo da FF = {f(iv25["FF"], 3)} a 25 °C, un valor esperable para un minipanel de bajo costo (los módulos comerciales están entre 0,75 y 0,82). Entre 25 °C y 60 °C, '
  f'Pmax baja de {f(iv25["Pmax_mW"])} a {f(iv60["Pmax_mW"])} mW, es decir {f(gmod, 2)} %/°C; este número sale de los coeficientes supuestos, así que solo confirma la '
  'consistencia del modelo. [FALTANTE: el coeficiente experimental β(Voc) y γ(Pmax) en %/°C requiere medir Voc e Isc con el panel frío (mañana) y caliente (mediodía) a irradiancia parecida]')
H2('4.3 Punto de operación con la carga de 30 Ω')
P(f'La mediana de V/I en todas las lecturas con I > 20 mA es {f(R["carga_ohm"]["mediana"], 2)} Ω (percentiles 5 y 95: {f(R["carga_ohm"]["p5"], 2)} y {f(R["carga_ohm"]["p95"], 2)} Ω), '
  'consistente con los tres resistores de 10 Ω en serie. Todos los puntos medidos caen sobre la recta V = 30 Ω · I (Figura 1) y ninguno supera 4,1 V, por debajo de '
  f'Vmp ≈ {f(iv25["Vmp"], 1)} V: el panel trabaja en la zona plana de la curva, donde se comporta como fuente de corriente y P ≈ I²·R. Dos consecuencias importantes:')
L(['La corriente es casi proporcional a la irradiancia, lo que permite usar el propio panel como sensor de luz (G_panel) y calibrar la LDR (avance 3, sección 9).',
   'El panel no entrega su potencia máxima: con sol directo trabaja cerca de 3 V y 100 mA (≈300 mW) frente a ≈660 mW posibles en el MPP. Esto es una decisión de medición, no una falla, pero hay que tenerla en cuenta al hablar de eficiencia.'])
H2('4.4 Eficiencia en el punto de operación')
P('La irradiancia de referencia más independiente disponible es la irradiancia en plano inclinado (50°, orientación sur) de Open-Meteo [10], un modelo satelital y meteorológico con resolución horaria. '
  'La Tabla 4 cruza las horas que tienen al menos 30 min de datos reales y sol sobre el panel.')
TABLA('Eficiencia en el punto de operación (horas completas con datos reales).',
      ['Sesión', 'Hora (fin)', 'I media (mA)', 'P media (mW)', 'T panel (°C)', 'T ambiente (°C)', 'G Open-Meteo (W/m²)', 'η operación (%)'],
      [[h['sesion'], h['hora_fin'][5:16], f(h['I']), f(h['P']), f(h['T']), f(h['T_amb']), f(h['GTI'], 0), f(h['eta_pct'], 2)] for h in R['horas_ref']],
      [1.3, 2.6, 1.8, 1.9, 1.8, 2.0, 2.2, 2.0])
eo = R['eficiencia_operacion']
P(f'La eficiencia en el punto de operación quedó entre {f(eo["eta_op_min"], 2)} % y {f(eo["eta_op_max"], 2)} %, frente a {f(eo["eta_nominal_pct"], 2)} % nominal. '
  'La diferencia tiene tres causas: la carga de 30 Ω lleva al panel lejos del MPP (≈45 % de la potencia máxima, sección 4.3); el panel opera a 41–43 °C, 16–18 °C sobre STC (≈ −7 % por temperatura); '
  'y la irradiancia de Open-Meteo es un promedio horario de un modelo, que no ve las nubes locales. Con solo tres horas comparables, este resultado es indicativo, no una caracterización.')
H2('4.5 Fuentes de error de la caracterización')
L(['Nubes que cambian la irradiancia durante un barrido manual de la curva I-V: cada punto debe tomarse en pocos segundos.',
   'Calentamiento del panel durante la prueba: Voc baja ≈ 20 mV/°C en este panel (0,3 % de 6,47 V).',
   'Resistencia de cables y borneras: con 150 mA, 0,2 Ω de contacto restan 30 mV.',
   'Ángulo del panel respecto al sol: el transportador del soporte fija la inclinación, pero el azimut se orienta a ojo.',
   'Tolerancia de los resistores de carga (±5 %).'])

# ================================================================= 5. DISEÑO
H1('5. Diseño del circuito y del hardware')
H2('5.1 Lista de materiales')
TABLA('Lista de materiales y costo.',
      ['Componente', 'Función', 'Cant.', 'Costo (USD)'],
      [['ESP32 DevKit V1 (30 pines)', 'Microcontrolador, Wi-Fi, ADC de 12 bits, I²C', '1', '14,00'],
       ['Módulo INA219', 'Voltaje de bus y corriente de lado alto (I²C)', '1', '7,50'],
       ['LM35 (TO-92)', 'Temperatura analógica, 10 mV/°C', '1', '1,50'],
       ['Fotorresistencia GL5528 + 10 kΩ', 'Divisor de voltaje para la luz', '1', '0,60'],
       ['Resistores 10 Ω, ½–1 W', 'Carga de 30 Ω en serie', '3', '0,30'],
       ['Panel solar 6 V ≈1 W', 'Dispositivo bajo estudio', '1', '5,00'],
       ['Power bank Xiaomi 10 000 mAh', 'Alimentación en campo', '1', '16,00'],
       ['ESP32-CAM con sensor OV3660', 'Fotografía periódica del panel', '1', '14,00'],
       ['Capacitor electrolítico 100 µF', 'Desacoplo VIN–GND del ESP32', '1', '[FALTANTE]'],
       ['Placa de cobre, cloruro férrico, cables, PLA/PETG', 'PCB y estructura', '—', '5,00'],
       ['**Total**', '', '', '**63,90 + capacitor**']],
      [5.0, 6.6, 1.2, 2.8])
P('[VERIFICAR: costos transcritos de la hoja Lista_Componentes_PBL_Semiconductores del Drive del equipo. La hoja dice ESP32-CAM con OV2640, pero el firmware y el README usan un sensor OV3660 de 3 MP: dejar el que realmente está montado]')
H2('5.2 Conexiones')
TABLA('Redes de la PCB (verificadas con pcb/verificar.py).',
      ['Red', 'Elementos que une'],
      [['3V3', 'ESP32 3V3, INA219 VCC, LM35 (pin 1), LDR'], ['GND', 'ESP32 GND, INA219 GND, LM35 (pin 3), R4 (10 kΩ), C1 −, panel −'],
       ['VIN', 'ESP32 VIN (5 V del USB), C1 +'], ['SDA / SCL', 'GPIO21 / GPIO22 con el INA219'], ['TEMP', 'GPIO33 con la salida del LM35'],
       ['LUZ', 'GPIO32, nodo entre la LDR y R4'], ['VSOLAR', 'Panel + con INA219 VIN+'], ['VCARGA', 'INA219 VIN−, carga de 3 × 10 Ω en serie, GND']],
      [3.0, 12.6])
P('El LM35 y la LDR usan GPIO33 y GPIO32 porque pertenecen al ADC1; el ADC2 del ESP32 no se puede leer mientras el Wi-Fi está activo [2].')
H2('5.3 Justificación de los sensores y acondicionamiento')
P('**INA219.** Se configuró con setCalibration_32V_1A(): bus de hasta 32 V y shunt de 0,1 Ω con ganancia de ±320 mV. El voltaje de bus tiene pasos de 4 mV y la corriente '
  'de 10 µV / 0,1 Ω = 0,1 mA [4]; en los datos se observaron pasos de 4 mV y 0,08 mA (Tabla 9). La potencia se calcula en el firmware como V × I porque el registro de '
  'potencia del sensor tiene pasos de 0,8 mW. La caída en el shunt con 150 mA es 15 mV, despreciable frente a los ≈3 V del punto de operación. Error máximo de ganancia: ±0,5 % [4].')
P('**LM35.** Con atenuación de 6 dB (rango ≈150–1750 mV) y analogReadMilliVolts(), que aplica la calibración de fábrica del ADC. Sensibilidad 10 mV/°C, exactitud ±0,5 °C a 25 °C [3]. '
  'Con 12 bits sobre ≈1,75 V, la resolución teórica es:')
EQ('ΔT = (1750 mV / 4095) / (10 mV/°C) ≈ 0,043 °C por paso')
P('En la práctica el dato sale redondeado a 0,1 °C. El sensor se montó en el marco del panel, conectado con cables. '
  '[VERIFICAR: según la tabla de redes, el LM35 se alimenta con 3,3 V, por debajo del mínimo de 4 V de su hoja de datos [3]. Funciona, pero fuera de especificación; si se cambió a VIN (5 V) en la PCB final, corregir esta frase]')
P('**LDR.** Con R4 = 10 kΩ, el voltaje del divisor y el porcentaje que reporta el firmware son:')
EQ('VLDR = 3,3 V · R4 / (R4 + RLDR)          luz % = (ADC / 4095) · 100')
P('Como RLDR sigue una ley de potencia con la iluminación, el porcentaje no es proporcional a la irradiancia, y a pleno sol VLDR se acerca a 3,3 V, donde el ADC deja de ser lineal. '
  'La sección 7.4 muestra que, en campo, la LDR llega a 100 % desde ≈650 W/m².')
P('**Carga.** En el peor caso (6 V sobre 30 Ω) circulan 0,2 A y cada resistor de 10 Ω disipa (0,2 A)² · 10 Ω = 0,4 W; con la corriente máxima medida (136,8 mA) son 0,19 W. '
  'Por eso se usan resistores de ½ W o 1 W.')
H2('5.4 PCB')
P('El circuito pasó de la protoboard a una PCB de una cara de 88 × 50 mm con componentes de inserción. El diseño se generó por código (pcb/generar_brd.py produce SIMON.brd para Fusion/EAGLE '
  'y pcb/verificar.py comprueba conectividad y separaciones) y se fabricó por planchado y cloruro férrico en los laboratorios Kite y Spark.')
FIGURA([MEDIA / 'image1.png', MEDIA / 'image3.jpg'], 'Capa de cobre generada desde SIMON.brd (izquierda) y PCB fabricada (derecha).')
FIGURA(MEDIA / 'image2.png', 'Guía de montaje de la PCB con la ubicación de cada componente.', 14)
H2('5.5 Cumplimiento de los lineamientos de PCB del curso')
P('El curso fija ocho lineamientos obligatorios para esquemáticos y PCBs, basados en ANSI/IEEE 315, ASME Y14.44 e IPC-2221 [14], [15]. La Tabla 7 resume el estado de la placa de SIMON. '
  'Las dimensiones se convierten con 1 mil = 0,0254 mm.')
TABLA('Cumplimiento de los lineamientos L-01 a L-08.',
      ['Código', 'Lineamiento', 'Criterio', 'SIMON', 'Estado'],
      [['L-01', 'Simbología americana', 'ANSI/IEEE 315', 'El esquemático no está en el repositorio', '[FALTANTE]'],
       ['L-02', 'Orden y legibilidad', 'Izquierda a derecha, sin cruces', 'Depende del esquemático', '[FALTANTE]'],
       ['L-03', 'Designadores normalizados', 'ASME Y14.44, correlativos', 'U1–U3, R1–R4, C1, J1 correlativos; la fotorresistencia está rotulada "LDR" en lugar de un designador normalizado', 'Parcial'],
       ['L-04', 'Esquemático membretado', 'Título, autor, fecha, revisión, hoja', 'Sin hoja membretada en el repositorio', '[FALTANTE]'],
       ['L-05', 'Pista de señal', '≥ 10 mil (0,254 mm)', 'Señales a 1,0 mm = 39 mil', 'Cumple'],
       ['L-06', 'Pista de alimentación', '≥ 15 mil (0,381 mm)', '3V3 a 1,2 mm = 47 mil; potencia y GND a 1,5 mm = 59 mil', 'Cumple'],
       ['L-07', 'Unidades en mil', 'Diseño acotado en mil', 'El .brd se generó y acotó en mm (rejilla de 1,27 mm = 50 mil)', 'No cumple'],
       ['L-08', 'Verificación ERC y DRC', 'Reportes sin errores', 'pcb/verificar.py comprueba conectividad y separaciones (mínima 0,74 mm = 29 mil ≥ 6 mil); falta el reporte DRC de Fusion y el ERC', 'Parcial']],
      [1.3, 3.0, 3.1, 6.2, 2.0])
P('La separación mínima (29 mil) y la distancia del cobre al borde (≥ 1,15 mm = 45 mil) superan los mínimos. El aislamiento del relleno de GND es 0,8 mm = 31 mil, por debajo de los 40 mil que la guía sugiere como opción; '
  'se eligió así para dejar más cobre y menos material que atacar con cloruro férrico. Las pistas son de 2,6 a 4 veces más anchas que el mínimo porque una placa planchada pierde borde en el ataque químico.')
P('[FALTANTE: exportar de Fusion el esquemático en hoja membretada (marco con título SIMON, autores, fecha, revisión y hoja 1/1) y las capturas de los reportes ERC y DRC sin errores. Si se puede, crear las clases de red SIGNAL (10 mil) y POWER (15 mil) y pasar las reglas de diseño a mil antes del DRC]')
H2('5.6 Estructura mecánica')
P('La estructura se diseñó en SolidWorks con piezas generadas por scripts de Python y se imprimió en 3D: caja de la PCB, base giratoria para orientar el panel en azimut, '
  'y módulo del panel con transportador para fijar la inclinación (50° en las pruebas). La LDR y el LM35 van en el marco del panel, en el mismo plano que la celda.')
P('La Práctica de laboratorio 3 [16] estima la inclinación óptima fija para Antiguo Cuscatlán en β ≈ 14° (cercana a la latitud de 13,67° N), pensada para todo el año. Las pruebas de SIMON fueron en noviembre por la mañana, '
  'con el sol al sur y bajo (declinación ≈ −19°), así que la incidencia perpendicular pide más inclinación. La calibración con la sesión 35 (sección 7.4) confirmó que 50° ajusta mejor a la corriente medida que 30° o 40°. '
  'Para una instalación permanente convendría bajar a 14–20°. [FALTANTE: si tienen el reporte de la Práctica 3, citar sus mediciones de potencia contra ángulo]')
FIGURA([MEDIA / 'image5.jpg', MEDIA / 'image7.jpg'], 'Caja de la PCB (izquierda) y módulo del panel con el transportador de inclinación (derecha) en SolidWorks.')
FIGURA([MEDIA / 'image8.jpg', MEDIA / 'image9.jpg'], 'Prototipo impreso y ensamblado.')
P('[FALTANTE: foto actual del prototipo instalado al aire libre (con la ESP32-CAM montada) y foto de la PCB poblada; las de arriba son del avance 3]')
H2('5.7 ESP32-CAM')
P('Una ESP32-CAM independiente (firmware esp32cam_simon.ino, sensor OV3660, JPEG de 640 × 480) sube una fotografía del panel cada 3,5 min a POST /simon/api/foto; '
  'si no hay Wi-Fi crea la red SIMON_CAM. Las fotos sirven para documentar el estado del panel antes y después de ensuciarlo. Todavía no entran al modelo.')
P('[FALTANTE: una o dos fotos tomadas por la ESP32-CAM (dueber.dev/simon/api/foto/ultima) del panel limpio y sucio]')

# ================================================================= 6. FIRMWARE, NUBE, DASHBOARD
H1('6. Firmware, arquitectura en la nube y dashboard')
H2('6.1 Firmware del ESP32')
P('El firmware (preuba_adentro_esp32normal.ino) solo mide, filtra y transmite; los cálculos físicos se hacen en el dashboard para poder corregir una calibración sin reprogramar la placa. Cada segundo:')
L(['Lee voltaje y corriente del INA219 y calcula P = V × I; si la lectura I²C falla descarta la muestra (la librería devuelve 0 y se confundiría con oscuridad).',
   'Aplica una zona muerta de ±0,1 mA (ruido con el panel a oscuras). Una corriente negativa se reporta como VIN+ y VIN− invertidos.',
   'Lee el LM35 y la LDR con un promedio recortado: 32 muestras, descarta las 8 más bajas y las 8 más altas y promedia las 16 centrales (Anexo A). Esto eliminó los picos espurios de ≈180 °C.',
   'Encola la lectura y envía un lote por HTTPS cada 5 lecturas con un token en el encabezado. La cola guarda hasta 60 s si se cae la red; si pasan 5 min sin enviar, el ESP32 se reinicia.'])
H2('6.2 API y base de datos')
P('Un Cloudflare Worker atiende dueber.dev/simon/api: recibe lotes del ESP32 (POST /lecturas), fotos de la ESP32-CAM (POST /foto), sirve las sesiones y su exportación a CSV, '
  'y ejecuta el modelo gradient boosting exportado a JSON (nube/src/modelo_gb.json) para predecir la potencia esperada. Los datos se guardan en Cloudflare D1 (SQLite), '
  'con una fila por sesión y una por lectura. Como el ESP32 no tiene reloj, la API asigna la marca de tiempo a partir de la hora de llegada de cada lote.')
FIGURA(FIG / 'f10_arquitectura.png', 'Arquitectura del sistema y flujo de datos.')
H2('6.3 Dashboard')
P('El dashboard (HTML, CSS y JavaScript sin frameworks, carpeta design/) consulta la API cada 3 s. Tiene cinco vistas: En vivo, Análisis (cualquier sesión segundo a segundo), '
  'Sesiones (historial y sesiones programadas), Predicción (eficiencia real contra predicha, importancia de variables, simulador de escenarios) y Configuración (ficha del panel, calibración de sensores y umbrales). '
  'Cada indicador tiene un botón que explica qué mide, cómo se calcula y su umbral.')
FIGURA(FIG / 'cap_analisis_35.png', 'Vista Análisis del dashboard (dueber.dev/simon) con la sesión 7 del 28 de octubre: el indicador "Rendimiento vs modelo" marca 59 % y muestra la alerta "Suciedad probable" con su acción recomendada.')
P('La captura muestra la alerta funcionando, pero también una falsa alarma: ese día el panel estaba limpio. La sección 8.6 explica por qué ocurre.')

# ================================================================= 7. CAMPO Y CALIBRACIÓN
H1('7. Prototipo en campo, calibración e incertidumbre')
H2('7.1 Registro de campo')
P(f'La Tabla 8 lista las sesiones reales: medidas por el ESP32 al aire libre con el panel conectado, a ≈1 lectura por segundo. Suman {f(T["lecturas"], 0)} lecturas y {f(T["horas"], 2)} h en {T["dias"]} días. '
  'Las demás sesiones de la base son pruebas bajo techo, de noche o de conexión (se usan para medir el offset en oscuridad) o las sesiones sintéticas mencionadas en la nota inicial.')
TABLA('Sesiones reales al aire libre (panel limpio, 50°).',
      ['Sesión', 'Fecha', 'Horario', 'Min', 'Lecturas', 'Vmax (V)', 'Imax (mA)', 'Pmax (mW)', 'T (°C)', 'LDR sat. (%)'],
      [[s['sesion'], s['fecha'][5:], f"{s['inicio']}–{s['fin']}", f(s['minutos']), f(s['lecturas'], 0), f(s['Vmax'], 2), f(s['Imax']), f(s['Pmax']),
        f"{f(s['Tmin'])}–{f(s['Tmax'])}", f(s['ldr_sat_pct'])] for s in R['sesiones']],
      [1.2, 1.3, 2.2, 1.2, 1.6, 1.5, 1.6, 1.7, 2.0, 1.7])
P('[FALTANTE: bitácora de campo de estas sesiones (ubicación, clima observado, ángulo, si se limpió el panel). La sesión 6 marca 14,2 °C constantes, probablemente con el LM35 desconectado: confirmar]')
FIGURA(FIG / 'f01_serie_sesion35.png', 'Sesión 35 completa: potencia, corriente, temperatura del LM35 y luz de la LDR. El hueco de 08:50 a 09:25 es una pérdida de conexión; antes de las 08:05 el panel estaba a la sombra de edificios.')
P('La sesión 35 es la más larga (4 h 27 min). Muestra el comportamiento esperado: con sol directo la corriente sube a 65–75 mA y la temperatura del panel pasa de 25 °C a 45 °C en '
  'unos 10 min; con nubes la potencia oscila entre 20 y 270 mW en segundos. El pico de 550 mW a las 10:10 coincide con el borde de una nube (realce de irradiancia por reflexión en la nube).')
H2('7.2 Resolución, ruido y offset')
RO, RU, OF = R['resolucion_observada'], R['ruido_30s_mediana'], R['offset_oscuridad']
TABLA('Resolución, ruido y offset observados en los datos reales.',
      ['Variable', 'Paso mínimo observado', 'Ruido (mediana de la desviación en 30 s, luz estable)', 'Offset en oscuridad', 'Exactitud según hoja de datos'],
      [['Voltaje', f'{f(RO["V_V"] * 1000, 0)} mV', f'{f(RU["V"] * 1000, 1)} mV', f'{f(OF["V_mediana"] * 1000, 0)} mV', '±0,5 % [4]'],
       ['Corriente', f'{f(RO["I_mA"], 2)} mA', f'{f(RU["I"], 2)} mA', f'{f(OF["I_mA_mediana"], 2)} mA (p95: {f(OF["I_mA_p95"], 2)})', '±0,5 % + offset [4]'],
       ['Temperatura', f'{f(RO["T_C"], 1)} °C', f'{f(RU["T"], 2)} °C', '—', '±0,5 °C a 25 °C [3]'],
       ['Luz (LDR)', f'{f(RO["L_pct"], 1)} %', f'{f(RU["L"], 2)} %', '—', 'Sin especificación absoluta']],
      [2.3, 2.8, 4.4, 3.0, 3.1])
P(f'El offset de corriente se midió con {f(OF["lecturas"], 0)} lecturas bajo techo o de noche: el INA219 marca {f(OF["I_mA_mediana"], 2)} mA sin luz, por encima de la zona muerta de 0,1 mA del firmware. '
  'Es despreciable a pleno sol (0,6 % de 100 mA), pero con poca luz domina la medición. Se propone restar 0,6 mA en el dashboard.')
P(f'La potencia que envía el firmware coincide con V × I en {f(R["P_vs_VI"]["error_medio_pct"], 3)} % en promedio, lo que confirma que no hay errores de redondeo o de transmisión en la cadena hasta la base de datos.')
H2('7.3 Validación contra el multímetro')
P('El protocolo (avance 3, sección 11.2) compara cada variable contra un instrumento de referencia en el mismo nodo y el mismo segundo, con al menos 10 pares en distintos niveles de luz:')
EQ('Error % = (x_SIMON − x_referencia) / x_referencia · 100')
TABLA('Resumen de la validación contra instrumentos de referencia.',
      ['Variable', 'Referencia', 'Pares', 'Error medio (%)', 'Error máximo (%)', 'Corrección'],
      [['Voltaje', 'Multímetro entre VIN− y GND', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]'],
       ['Corriente', 'Multímetro en serie (mA)', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]'],
       ['Temperatura', 'Termómetro infrarrojo o termopar', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]'],
       ['Irradiancia', 'G del panel con Isc medida / luxómetro', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]', '[FALTANTE]']],
      [2.2, 4.4, 1.5, 2.3, 2.3, 2.9])
P('[VERIFICAR: en el Drive hay dos tablas "Tester vs Dashboard" (Anexo B). No se usan aquí porque en la primera la corriente del dashboard es exactamente 0,978 veces la del multímetro en las 7 filas y el voltaje ≈1,025 veces, '
  'lo que es más propio de una columna calculada con fórmula que de lecturas independientes; y en la segunda V/I ≈ 93 Ω, incompatible con la carga de 30 Ω. Si son mediciones reales, documentar cómo se tomaron y con qué carga]')
P('[FALTANTE: 10 pares reales de V e I (multímetro contra la vista Análisis, mismo segundo) y 5 pares de temperatura con termómetro infrarrojo. Con eso se llena la Tabla 10 en una hora de sol]')
H2('7.4 Calibración de la irradiancia')
P('El script ml/calibrar.py usa la sesión 35 para obtener la corriente del panel por cada 1000 W/m², comparando los minutos de sol directo estable contra la irradiancia de cielo despejado '
  'calculada para San Salvador en el plano del panel (posición solar de la NOAA, modelo de Haurwitz y modelo isotrópico de plano inclinado). El resultado es '
  '**101,6 mA por cada 1000 W/m² (error del ajuste ±5,2 mA)**, y la inclinación de 50° ajusta mejor que 30° o 40°, lo que confirma el ángulo del soporte.')
FIGURA(FIG / 'f03_ldr_saturacion.png', 'Porcentaje de la LDR contra la irradiancia estimada con la corriente del panel (sesión 35). Desde ≈650 W/m² la LDR marca siempre 100 %.', 12)
P('La LDR responde de forma monótona hasta ≈650 W/m² y luego se satura: en la sesión 35 pasó el 36 % del tiempo en 100 %, y en las sesiones del 25 de noviembre más del 90 %. '
  'Por encima de ese nivel no distingue 650 de 1100 W/m², y esa es la principal limitación del modelo (sección 8). La solución es bajar R4 a 1 kΩ para correr el rango del divisor, '
  'o reemplazar la LDR por una celda de referencia en cortocircuito leída con un segundo INA219, que tiene la misma respuesta espectral que el panel (IEC 60904-2 [7]).')
P('La irradiancia estimada con la corriente del panel (G_panel) no se usa para calcular la eficiencia ni como entrada del modelo: si G sale de la misma corriente que produce la potencia, '
  'η = V·I / (c·I·A) = V / (c·A) y la suciedad pasaría por "menos sol" (avance 3, sección 9.2).')
H2('7.5 Calibración de la temperatura')
lm = R['lm35_amanecer'][0]
P(f'Al amanecer del 13 de noviembre, antes de que el sol llegara al panel, el LM35 marcó {f(lm["LM35"], 2)} °C de promedio entre las 06:59 y las 07:00, y Open-Meteo reporta {f(lm["T_amb_OpenMeteo"], 1)} °C de temperatura ambiente para esa hora. '
  'La diferencia (0,1 °C) está dentro de la exactitud del sensor, pero es un único punto contra un modelo meteorológico, no contra un termómetro en el sitio.')
P('El calentamiento del panel por el sol se modeló en ml/calibrar.py como un sistema de primer orden: T = T_amb + k·G con retraso τ. Con la sesión 35 se obtuvo k = 0,0275 °C por W/m² y τ = 4 min '
  '(error 1,3 °C). A 1000 W/m² el panel queda ≈27 °C sobre el ambiente, coherente con las temperaturas de 50–52 °C registradas con 25–30 °C de ambiente.')
P('[FALTANTE: 5 pares de temperatura LM35 contra termómetro infrarrojo apuntado a la parte trasera del panel, en frío y en caliente]')
H2('7.6 Incertidumbre de la potencia')
P('Con el INA219 dentro de especificación, la incertidumbre relativa de la potencia combina las de V e I en cuadratura. Tomando ±0,5 % para cada una más el offset de corriente:')
EQ('u(P)/P = √[(u(V)/V)² + (u(I)/I)²] = √[0,5² + (0,5 + 0,6/I[mA]·100)²] %')
P('A 100 mA da ±1,3 %; a 20 mA, ±3,1 %. La incertidumbre de la eficiencia la domina la irradiancia: con la LDR saturada o con un promedio horario de Open-Meteo, el error de G '
  'es de decenas de por ciento, mucho mayor que el de la potencia.')
P('[ASUMIDO: ±0,5 % es el máximo de la hoja de datos; la validación de la sección 7.3 da el valor real de este prototipo]')

# ================================================================= 8. MODELO
H1('8. Procesamiento de datos y modelo predictivo')
H2('8.1 Qué predice el modelo')
P('El modelo predice la potencia que el panel **limpio** debería entregar (mW) a partir de lo que miden los sensores: luz de la LDR (%), temperatura del LM35 (°C), hora del día '
  '(como seno y coseno, para que las 23:59 y las 00:00 queden juntas) y ángulo del panel. La diferencia entre la potencia medida y la predicha es la señal de mantenimiento. '
  'No se usa G_panel como entrada porque sale de la misma corriente que se quiere predecir.')
H2('8.2 Limpieza y preparación de los datos')
L(['Se excluyen las sesiones bajo techo, de noche o de conexión (corriente máxima < 20 mA o duración < 1 min) y las 8 sesiones cargadas por migración.',
   'Las lecturas de 1 Hz se promedian por minuto; se descartan los minutos con menos de 30 lecturas (reinicios o cortes de red).',
   'Las lecturas inválidas del INA219 (fallas de I²C) ya se descartan en el firmware, y los picos del ADC los quita el promedio recortado; por eso no hizo falta un filtro de atípicos adicional sobre la potencia.',
   'Las métricas porcentuales (MAPE) se calculan solo con potencias mayores a 50 mW, porque con poca luz el error relativo diverge.',
   f'Resultado: {R["minutos_reales"]} minutos reales en 4 días ({", ".join(d[5:] for d in R["dias_reales"])}).'])
H2('8.3 Datos sintéticos calibrados')
P('Con 415 minutos reales de un panel siempre limpio no se puede entrenar un modelo ni probar un detector de suciedad. Por eso el equipo construyó un generador físico (ml/generar_sinteticos.py) '
  'calibrado con la sesión 35: posición del sol y cielo despejado para San Salvador, irradiancia en el plano inclinado, nubes, modelo de un diodo para el panel, la curva medida de la LDR, '
  'el calentamiento de primer orden y el ruido y la resolución de cada sensor. Genera 48 sesiones con distintos climas, ángulos y estados del panel (limpio, polvo ligero, polvo fuerte, sombra). '
  'El polvo atenúa solo la luz del panel, no la de la LDR, como en el protocolo de campo.')
P('Los modelos se entrenan con las sesiones sintéticas limpias y se prueban en los datos reales. Como control adicional, también se evalúan entrenando solo con datos reales y dejando un día completo fuera (validación por día, LODO), de modo que nunca se prueba con minutos vecinos a los de entrenamiento.')
H2('8.4 Comparación de modelos')
filas = []
for k_, n_ in NOMBRES.items():
    m = M[k_]
    filas.append([n_, f(m['sint→real MAE_mW']), f(m['sint→real RMSE_mW']), f(m['sint→real R2'], 2), f(m['sint→real MAPE_>50mW_%']),
                  f(m['LODO real MAE_mW']), f(m['LODO real R2'], 2)])
TABLA('Desempeño de los modelos sobre los 415 minutos reales.',
      ['Modelo', 'MAE (mW)', 'RMSE (mW)', 'R²', 'MAPE >50 mW (%)', 'LODO MAE (mW)', 'LODO R²'],
      filas, [4.6, 1.6, 1.7, 1.3, 2.0, 2.2, 1.6])
P('Las cinco primeras columnas: modelo entrenado con sintéticos y probado en reales. Las dos últimas: entrenado solo con reales, dejando un día fuera.')
FIGURA(FIG / 'f05_comparacion_modelos.png', 'Error absoluto medio de cada modelo con las dos formas de validación. La regresión polinomial queda fuera de escala.')
P(f'**La fórmula física fue el mejor modelo con datos reales en las dos validaciones** (R² = {f(mf["sint→real R2"], 2)} y {f(mf["LODO real R2"], 2)}). Los modelos de aprendizaje automático ganan en datos sintéticos '
  f'(gradient boosting: R² = 0,98 en validación cruzada por sesiones, según ml/resultados/metricas.csv), pero esa ventaja no se traslada a los datos reales. La causa principal es la LDR saturada: '
  'en la mayoría de los minutos con sol marca 100 %, así que la variable más informativa no distingue entre una irradiancia de 650 y una de 1000 W/m², y el modelo predice el promedio que vio. '
  'La regresión polinomial falla por extrapolación: el término G² crece sin control fuera del rango de entrenamiento.')
FIGURA(FIG / 'f06_real_vs_predicho.png', 'Potencia medida contra la predicha por el gradient boosting y por la fórmula física en dos sesiones reales.')
P('En la sesión 35 los dos modelos siguen la forma de la curva, incluida la sombra temprana y la llegada del sol. En la sesión 65, con la LDR saturada casi todo el tiempo, el gradient boosting '
  'predice ≈250 mW constantes mientras la potencia real oscila con las nubes; la fórmula física subestima, porque su G de la LDR topa en 650 W/m².')
H2('8.5 Importancia de variables')
imp = R['importancia_mW']
FIGURA(FIG / 'f07_importancia.png', 'Importancia por permutación del gradient boosting en los datos reales: cuánto empeora el MAE al desordenar cada variable.', 12)
P(f'La luz de la LDR explica casi todo ({f(imp["Luz LDR"])} mW de aumento del MAE al permutarla), seguida de la hora ({f(imp["Hora (coseno)"])} mW) y la temperatura ({f(imp["Temperatura"])} mW). '
  'El ángulo no aporta porque en todas las sesiones reales fue 50°. Que la temperatura pese poco es físicamente coherente: con la carga de 30 Ω el panel trabaja como fuente de corriente, '
  'e Isc casi no depende de la temperatura (+0,05 %/°C); el efecto de −0,4 %/°C aparece en el MPP, que este circuito no alcanza.')
H2('8.6 Umbral crítico y alertas')
P('La alerta usa el rendimiento contra el modelo, calculado en el dashboard (design/js/ml.js) solo con minutos de buena luz (potencia predicha > 50 mW) y al menos 30 lecturas:')
EQ('PR = Σ P medida / Σ P predicha          alerta si PR < 0,85')
P('El umbral de 0,85 equivale a una pérdida del 15 %: por encima de esa pérdida, el costo de energía no generada supera al de una limpieza en una instalación típica. '
  '[ASUMIDO: el 15 % viene del plan de entrenamiento del equipo y de la práctica en plantas solares; no se derivó de un análisis de costos propio]. Cuando PR cae bajo el umbral, la causa probable se decide así:')
TABLA('Diagnóstico diferencial implementado y acción recomendada.',
      ['Condición', 'Firma en los datos', 'Causa probable', 'Acción recomendada'],
      [['PR ≥ 0,85', 'Rinde lo esperado', 'Sin pérdidas', 'No intervenir'],
       ['PR < 0,85 y variabilidad del PR por minuto > 0,15', 'Caídas bruscas y recuperaciones', 'Sombra o nubes pasajeras', 'Revisar si algo tapa el panel; si es una nube, esperar'],
       ['PR < 0,85 y variabilidad ≤ 0,15', 'Pérdida sostenida con luz normal en la LDR', 'Suciedad probable', 'Limpiar con agua y paño suave'],
       ['Cualquiera de las dos con T panel > T máx. configurada', 'Panel caliente', 'Temperatura como agravante', 'Se agrega al aviso; mejorar ventilación si es crónico'],
       ['PR < 0,85 que persiste después de limpiar', 'Pérdida permanente', 'Degradación o falla', 'Trazar curva I-V y revisar conexiones (manual, no automatizado)']],
      [4.2, 3.8, 3.2, 4.4])
P('El modelo ya recibe la temperatura como entrada, así que una pérdida que queda después de descontarla no la explica el calor: por eso la temperatura se reporta como agravante y no como causa.')
FIGURA(FIG / 'f09_detector_sintetico.png', 'Matriz de confusión del detector en ventanas de 10 min de las sesiones sintéticas de prueba (únicas con suciedad conocida).', 8)
md = D['mediana_por_estado']
P(f'En las sesiones sintéticas de prueba el detector encontró {D["tp"]} de {D["tp"] + D["fn"]} ventanas con el panel afectado y dio {D["fp"]} falsa alarma en {D["fp"] + D["tn"]} ventanas limpias. '
  f'La mediana de PR fue {f(md.get("limpio", 0), 3)} con el panel limpio y {f(md.get("polvo_ligero", 0), 3)} con polvo ligero. Esto valida la lógica, pero no el sistema real.')
FIGURA(FIG / 'f08_rendimiento_real.png', 'Distribución del rendimiento por minuto con el panel limpio real (minutos con potencia predicha > 50 mW).', 12)
P(f'Con datos reales el panel estuvo siempre limpio, así que toda alerta es falsa. La mediana de PR fue {f(PR["mediana"], 2)} (percentiles 5 y 95: {f(PR["p5"], 2)} y {f(PR["p95"], 2)}), '
  f'pero el {f(PR["falsas_alarmas_min_pct"])} % de los minutos y {PR["falsas_alarmas_ventanas"]} de {PR["ventanas_10min"]} ventanas de 10 min quedaron bajo 0,85. Casi todos corresponden a la sombra de edificios '
  'antes de las 08:05 y a nubes, momentos en que la LDR (montada en el marco, más alta que parte de la celda, y saturada) sigue viendo luz mientras el panel no. '
  f'La banda del 95 % de los residuos del gradient boosting va de {f(R["residuos_gb"]["banda95"][0], 0)} a +{f(R["residuos_gb"]["banda95"][1], 0)} mW: hoy la predicción es demasiado incierta para alertar minuto a minuto.')
P('**Conclusión práctica:** la alerta debe evaluarse con PR diario o de varias horas, solo con minutos de sol directo, y no con ventanas cortas. Con una LDR que no se sature, la incertidumbre debería bajar al nivel visto en sintéticos.')
P('[FALTANTE: al menos una sesión real con el panel ensuciado (talco o tierra cernida, LDR tapada al echar el polvo) y otra con sombra parcial, para medir la tasa real de detección. Es el dato que más sube el criterio A3]')
H2('8.7 Proyección del momento de mantenimiento')
P('El servidor local (ml/servidor_local.py, función degradacion) calcula el PR de cada día con buena luz, ajusta una recta por mínimos cuadrados con los días de operación normal y proyecta cuándo cruza 0,85, '
  'con una banda del 95 % a partir del error estándar de la pendiente:')
EQ('PR(d) = b0 + b1 · d          d_mant = (0,85 − PR_hoy) / b1          banda: b1 ± 1,96 · se(b1)')
P('La vista Predicción del dashboard muestra esa fecha y su banda. Con solo 4 días reales separados por semanas, en distintos horarios y sin suciedad acumulada, la pendiente no es significativa '
  'y la proyección no puede reportarse todavía. La degradación intrínseca del silicio (0,5–0,8 %/año) tardaría décadas en llevar el PR a 0,85; en la escala de semanas, lo que la proyección '
  'detecta es la acumulación de polvo, que es justamente lo que decide la limpieza.')
P('[FALTANTE: una semana de registro diario en el mismo horario, sin limpiar el panel, para estimar la pendiente real de ensuciamiento en %/día]')

# ================================================================= 9. RESULTADOS
H1('9. Resultados y respuesta a la pregunta retadora')
TABLA('Síntesis de resultados.',
      ['Aspecto', 'Resultado', 'Evidencia'],
      [['Adquisición', f'{f(T["lecturas"], 0)} lecturas reales a 1 Hz, {f(T["horas"], 2)} h en {T["dias"]} días; P = V·I consistente al {f(R["P_vs_VI"]["error_medio_pct"], 3)} %', 'Tabla 8, sección 7.2'],
       ['Resolución y ruido', f'V: 4 mV y {f(RU["V"]*1000, 1)} mV de ruido; I: 0,08 mA y {f(RU["I"], 2)} mA; T: 0,1 °C', 'Tabla 9'],
       ['Punto de operación', f'Carga de {f(R["carga_ohm"]["mediana"], 2)} Ω; panel como fuente de corriente, ≈45 % del MPP', 'Figura 1'],
       ['Irradiancia', '101,6 ± 5,2 mA por 1000 W/m²; LDR saturada desde ≈650 W/m²', 'Sección 7.4'],
       ['Mejor modelo con datos reales', f'Fórmula física, R² = {f(mf["sint→real R2"], 2)}, MAE = {f(mf["sint→real MAE_mW"])} mW', 'Tabla 11'],
       ['Detector (sintético)', f'{D["tp"]}/{D["tp"] + D["fn"]} ventanas detectadas, {D["fp"]} falsa alarma', 'Figura 13'],
       ['Detector (real, panel limpio)', f'{f(PR["falsas_alarmas_min_pct"])} % de minutos bajo el umbral por sombra y nubes', 'Figura 14']],
      [3.6, 7.6, 4.4])
P('**Respuesta a la pregunta retadora.** Sí es posible predecir el momento de mantenimiento con un sistema de monitoreo de bajo costo (≈64 USD) y un modelo de la potencia esperada: la cadena completa '
  'funciona de punta a punta, del sensor a una alerta con causa y acción en el dashboard, y la lógica detecta la suciedad cuando se conoce la verdad. Con el hardware actual, sin embargo, la predicción todavía no es '
  'confiable en campo, por una razón concreta y medida: la LDR se satura y el modelo pierde su referencia de luz justo en las condiciones de sol en que se decide el mantenimiento. '
  'La respuesta, por lo tanto, es: el método es correcto y el cuello de botella es la medición de irradiancia, no el modelo.')
P('Este resultado cierra la hipótesis planteada en la Guía de Laboratorio N.º 1 [16]: distinguir un día nublado (cae la corriente, pero también la luz de referencia) de un panel sucio (cae la corriente con luz normal). '
  'SIMON lo implementa comparando la potencia medida con la que predice la luz de la LDR, y la limitación encontrada es la que anticipaba la guía: hace falta una irradiancia de referencia confiable.')
P('[ASUMIDO: esta redacción de la respuesta; ajustarla si las pruebas del 27 (suciedad real, validación) cambian los números]')

# ================================================================= 10. LIMITACIONES
H1('10. Limitaciones y trabajo futuro')
TABLA('Limitaciones abiertas y mejora propuesta.',
      ['#', 'Limitación', 'Mejora propuesta'],
      [['1', 'La LDR se satura desde ≈650 W/m² y además difiere en espectro del silicio.', 'Bajar R4 a 1 kΩ, o celda de referencia en cortocircuito con un segundo INA219 (IEC 60904-2).'],
       ['2', 'Pocos datos reales: 415 min en 4 días, siempre con el panel limpio.', 'Campaña con sesiones limpias, sucias y con sombra, con bitácora y fotos de la ESP32-CAM.'],
       ['3', 'El LM35 se alimenta con 3,3 V (mínimo de hoja de datos: 4 V) y está sin contacto térmico con la celda.', 'Alimentarlo con 5 V o cambiar a DS18B20; pegarlo a la parte trasera con pasta térmica.'],
       ['4', 'La carga fija de 30 Ω no lleva el panel al MPP y no permite trazar la curva I-V automáticamente.', 'Carga electrónica con MOSFET y PWM para barrer la curva cada cierto tiempo (Isc, Voc, MPP y FF en línea).'],
       ['5', 'La validación contra instrumentos de referencia no está documentada con datos.', 'Completar la Tabla 10 con 10 pares por variable.'],
       ['6', 'El offset de 0,6 mA del INA219 no se corrige.', 'Restarlo en el dashboard o pasar al INA226 (2,5 µV por paso).'],
       ['7', 'El power bank se apaga con el consumo bajo del ESP32.', 'Ya mitigado con ráfagas de Wi-Fi; a futuro, una batería LiFePO4 cargada por el propio panel.'],
       ['8', 'La sombra de edificios temprano se confunde con suciedad o nubes.', 'Excluir de la alerta las horas con sombra conocida del sitio, o usar las fotos de la cámara como entrada.'],
       ['9', 'La degradación intrínseca no es observable en un semestre.', 'Registro continuo por estaciones (seca y lluviosa) con almacenamiento en la nube.']],
      [0.8, 7.0, 7.8])

# ================================================================= 11. CONCLUSIONES
H1('11. Conclusiones')
L([f'SIMON mide de forma continua las cuatro variables del panel y las publica con marca de tiempo; en campo registró {f(T["lecturas"], 0)} lecturas reales, con resolución de 4 mV y 0,08 mA y ruido de corto plazo menor a 0,2 mA.',
   'Con la carga de 30 Ω el panel opera como fuente de corriente, lejos del MPP: eso convierte la corriente en un buen indicador de irradiancia, pero reduce la eficiencia en operación a ≈2 % frente al 9,1 % nominal.',
   'La LDR es el eslabón débil: se satura desde ≈650 W/m² y, sin una referencia de luz confiable, los modelos de aprendizaje automático no superan a la fórmula física en datos reales.',
   'La lógica de alerta (rendimiento contra el modelo, umbral 0,85, causa probable por variabilidad) detecta la suciedad en los datos sintéticos, pero en campo genera falsas alarmas por sombras y nubes; debe evaluarse en ventanas largas.',
   'La mejora con mayor impacto es reemplazar la LDR por una celda de referencia; con ella, el mismo pipeline puede pasar de demostración a herramienta de mantenimiento.'])

# ================================================================= REFERENCIAS
H1('Referencias')
for ref in ['[1] Espressif Systems, «ESP32 Series Datasheet». https://documentation.espressif.com/esp32_datasheet_en.pdf',
            '[2] Espressif Systems, «Analog to Digital Converter (ADC) Oneshot Mode Driver», ESP-IDF Programming Guide. https://docs.espressif.com/projects/esp-idf/en/v5.3.5/esp32/api-reference/peripherals/adc_oneshot.html',
            '[3] Texas Instruments, «LM35 Precision Centigrade Temperature Sensors», hoja de datos SNIS159. https://www.ti.com/lit/ds/symlink/lm35.pdf',
            '[4] Texas Instruments, «INA219 Zero-Drift, Bidirectional Current/Power Monitor With I2C Interface», hoja de datos SBOS448. https://www.ti.com/lit/ds/symlink/ina219.pdf',
            '[5] PVEducation, «Effect of Temperature». https://www.pveducation.org/pvcdrom/solar-cell-operation/effect-of-temperature',
            '[6] PVEducation, «IV Curve» y «Equivalent Circuit of a Solar Cell». https://www.pveducation.org/pvcdrom/solar-cell-operation/iv-curve',
            '[7] International Electrotechnical Commission, IEC 60904-2: Photovoltaic devices – Part 2: Requirements for photovoltaic reference devices.',
            '[8] Cloudflare, «D1» y «Workers», documentación para desarrolladores. https://developers.cloudflare.com/d1/',
            '[9] D. C. Jordan y S. R. Kurtz, «Photovoltaic Degradation Rates—An Analytical Review», Progress in Photovoltaics, vol. 21, n.º 1, pp. 12–29, 2013.',
            '[10] Open-Meteo, «Weather Forecast API» (global_tilted_irradiance, temperature_2m). https://open-meteo.com/en/docs',
            '[11] F. Pedregosa et al., «Scikit-learn: Machine Learning in Python», Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011.',
            '[12] Repositorio del proyecto: https://github.com/dueber-dev/SIMON-Sistema-de-Monitoreo-Neuronal',
            '[13] S. Diallo, F. Z. Melhaoui, M. Rafi y A. Elassoudi, «Understanding Photovoltaic Module Degradation: An Overview of Critical Factors, Models, and Reliability Enhancement Methods», E3S Web of Conferences, vol. 469, art. 00011, 2023. doi: 10.1051/e3sconf/202346900011',
            '[14] Key Institute, «Lineamientos para el Diseño de Esquemáticos y Fabricación de PCBs», documento del curso Semiconductores, 2026.',
            '[15] IPC, IPC-2221: Generic Standard on Printed Board Design.',
            '[16] Key Institute, «Guía de Laboratorio N.º 1: Caracterización multivariable y medición de variables eléctricas y ambientales» y «Práctica de laboratorio 3: Influencia del ángulo de inclinación y la orientación de un panel solar», curso Semiconductores, 2026.']:
    P(ref)

# ================================================================= ANEXOS
H1('Anexo A. Código clave')
P('**A.1 Promedio recortado del firmware (preuba_adentro_esp32normal.ino).**')
CODIGO('''
const int MUESTRAS = 32;   // lecturas del ADC por cada dato
const int DESCARTE = 8;    // se tiran las 8 más bajas y las 8 más altas

// Ordena las muestras y promedia solo las del centro:
// un pico aislado (los "180 °C") no mueve el resultado.
float leerADC(int pin, bool enMilivolts) {
  int m[MUESTRAS];
  for (int i = 0; i < MUESTRAS; i++) {
    m[i] = enMilivolts ? analogReadMilliVolts(pin) : analogRead(pin);
    delayMicroseconds(200);
  }
  for (int i = 1; i < MUESTRAS; i++) {          // inserción
    int v = m[i], j = i - 1;
    while (j >= 0 && m[j] > v) { m[j + 1] = m[j]; j--; }
    m[j + 1] = v;
  }
  long suma = 0;
  for (int i = DESCARTE; i < MUESTRAS - DESCARTE; i++) suma += m[i];
  return suma / (float)(MUESTRAS - 2 * DESCARTE);
}
float temp_C  = leerADC(pinTemp, true) / 10.0;           // LM35: 10 mV/°C
float luz_pct = leerADC(pinLDR, false) / 4095.0 * 100.0; // LDR: % del ADC
''')
P('**A.2 Referencia física del modelo (ml/entrenar_modelo.py).**')
CODIGO('''
class Fisico:
    """P = k·G·(1 + γ·(T − 25)), con G estimada desde la LDR.
    Es lineal en [G, G·(T − 25)]: k y k·γ salen por mínimos cuadrados."""
    def _A(X):
        g = g_desde_ldr(X['Luz_Pct'].values)
        return np.c_[g, g * (X['Temperatura_C'].values - 25)]
    def fit(self, X, y):
        (self.k, kg), *_ = np.linalg.lstsq(self._A(X), y, rcond=None)
        self.g = kg / self.k
        return self
''')
P('**A.3 Causa probable de la alerta (design/js/ml.js).**')
CODIGO('''
export const UMBRAL_PR = 0.85;
export function causaProbable(r, tMax) {
  if (r.pr >= UMBRAL_PR) return { estado: 'ok', accion: 'No hace falta intervenir' };
  // el modelo ya descuenta la temperatura: si está caliente es agravante
  const calor = r.tMedia > tMax ? ' · además el panel está caliente' : '';
  if (r.variabilidad > 0.15)
    return { estado: 'sombra', accion: 'Revisar si algo tapa el panel; si es una nube, esperar' + calor };
  return { estado: 'sucio', accion: 'Limpiar el panel con agua y paño suave' + calor };
}
''')
P('El análisis completo de este documento se reproduce con python tools/analisis_final.py (figuras y resultados.json) y python tools/build_documento_final.py (este archivo).')

H1('Anexo B. Datos pendientes de verificar')
P('[VERIFICAR: tablas de la hoja de validación del Drive, transcritas tal cual. No se usan en el cuerpo del documento por las razones de la sección 7.3]')
TABLA('Prueba 1 del Drive: exterior, carga de 30 Ω, 10:00 a 10:30.',
      ['Hora', 'V tester', 'V dashboard', 'I tester (mA)', 'I dashboard (mA)', 'I dash / I tester'],
      [[h, f(a, 2), f(b, 2), f(c, 2), f(d, 2), f(d / c, 4)] for h, a, b, c, d in
       [('10:00', 2.55, 2.61, 85, 83.13), ('10:05', 3.32, 3.41, 110, 107.58), ('10:10', 2.83, 2.90, 95, 92.91), ('10:15', 3.76, 3.86, 125, 122.25),
        ('10:20', 3.15, 3.23, 105, 102.69), ('10:25', 4.04, 4.14, 135, 132.03), ('10:30', 2.73, 2.80, 90, 88.02)]],
      [1.6, 2.0, 2.4, 2.6, 2.8, 2.6])
P('El cociente I dashboard / I tester es 0,978 en las siete filas, con cuatro cifras. Dos instrumentos independientes leyendo una señal que cambia con las nubes no dan el mismo cociente exacto.')
TABLA('Prueba 2 del Drive, 10:00 a 10:30.',
      ['Hora', 'V tester', 'I tester (mA)', 'V/I (Ω)'],
      [[h, f(a, 2), f(c, 1), f(a / c * 1000, 0)] for h, a, c in
       [('10:00', 4.20, 45.0), ('10:05', 4.80, 59.0), ('10:10', 5.20, 51.0), ('10:15', 5.40, 61.2), ('10:20', 5.36, 50.0), ('10:25', 5.60, 70.0), ('10:30', 4.80, 45.0)]],
      [2.0, 2.5, 3.0, 2.5])
P('V/I entre 80 y 104 Ω, incompatible con la carga de 30 Ω del circuito; si esta prueba se hizo con otra carga, indicarla.')

H1('Anexo C. Lista de faltantes y autoevaluación contra la rúbrica')
TABLA('Autoevaluación por criterio (estimada) y qué falta para el nivel 4.',
      ['Criterio', 'Nivel estimado hoy', 'Qué falta para 4', 'Tiempo'],
      [['A1 Marco teórico', '4', 'Cita de clase sobre LID/PID si la piden', '10 min'],
       ['A1 Caracterización', '2', 'Barrido I-V real en 2 condiciones, coeficiente térmico experimental, datos de placa del panel', '1–2 h al sol'],
       ['A1 Diseño y metodología', '3', 'Esquemático membretado y ERC/DRC (lineamientos L-01 a L-08); foto actual del prototipo; confirmar alimentación del LM35', '45 min'],
       ['A2 Prototipo y calibración', '2–3', '10 pares V/I contra multímetro, 5 de temperatura; bitácora de sesiones', '1 h al sol'],
       ['A3 Modelo y alertas', '3', 'Una sesión real con el panel sucio y otra con sombra para medir la detección real', '2 sesiones de 1 h'],
       ['Formato', '—', 'Revisar que la portada y el índice coincidan con la plantilla de clase; actualizar el índice (clic derecho → Actualizar campos)', '5 min']],
      [3.6, 2.4, 7.4, 2.2])
P('**Lista corta de lo que solo el equipo puede aportar:**')
L(['Marca, modelo y datos de placa del panel (foto de la etiqueta trasera) y área de las celdas.',
   'Barrido I-V con resistencias en sol pleno y en otra condición (Tabla 3).',
   '10 pares V e I y 5 pares de temperatura contra instrumentos (Tabla 10).',
   'Una sesión real con el panel ensuciado y una con sombra parcial, con fotos de la ESP32-CAM.',
   'Bitácora de las sesiones reales (Tabla 8) y confirmación del LM35 a 3,3 V o 5 V.',
   'Origen de las tablas de validación del Drive (Anexo B) y de las sesiones 21–52.',
   'Reportes de la Guía de Laboratorio N.º 1 y de la Práctica 3 (tablas A–D y potencia contra ángulo).',
   'Esquemático membretado y reportes ERC y DRC exportados de Fusion.',
   'Foto actual del prototipo armado al aire libre.'])

doc.save(SALIDA)
print('Guardado', SALIDA, '| figuras:', nfig[0], '| tablas:', ntab[0])
