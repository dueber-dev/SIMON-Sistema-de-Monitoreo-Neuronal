"""Análisis para el documento técnico final de SIMON (27 nov 2026).

Usa SOLO sesiones medidas por el ESP32 (lecturas a ~1 Hz bajadas de la nube).
Las sesiones 21, 24, 37, 40, 43, 46, 49 y 52 se excluyen: entraron a la base por
la migración nube/migraciones/0002_cargar_sesiones_noviembre.sql y coinciden con
las sesiones sintéticas (p. ej. la 21 es la S001 del generador).

    python tools/analisis_final.py

Salidas: entrega/final/figuras/*.png (300 dpi) y entrega/final/resultados.json
"""
import json
import sys
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ml'))
from entrenar_modelo import Fisico, X_COLS, Y, metricas, modelos  # noqa: E402
from solar import clear_sky, poa, sun_position  # noqa: E402

OUT = RAIZ / 'entrega' / 'final'
FIG = OUT / 'figuras'
FIG.mkdir(parents=True, exist_ok=True)

REALES = [6, 7, 8, 10, 12, 22, 25, 35, 63, 64, 65, 66, 67]     # al aire libre, panel conectado
OSCURAS = [2, 3, 14, 20, 26, 27, 31, 39, 57]               # bajo techo / de noche (offset)
EXCLUIDAS = [21, 24, 37, 40, 43, 46, 49, 52]               # cargadas por migración (sintéticas)
AREA = 110e-4                                              # m²
PNOM = 1.0                                                 # W (placa)
R_CARGA = 30.0
VOC_LAB, ISC_LAB = 6.47, 0.151                             # Guía de laboratorio N.º 1

C = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300']
INK, MUTED, GRID = '#1f1f1e', '#6b6a64', '#e4e3dd'
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.edgecolor': MUTED, 'axes.labelcolor': INK,
    'xtick.color': MUTED, 'ytick.color': MUTED, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6,
    'axes.spines.top': False, 'axes.spines.right': False, 'lines.linewidth': 1.6, 'legend.frameon': False,
    'figure.dpi': 110, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
})
RES = {}


def guardar(fig, nombre):
    fig.savefig(FIG / f'{nombre}.png'); plt.close(fig)


def cargar(sid):
    j = json.loads((RAIZ / 'datos' / 'reales' / f'sesion_{sid}.json').read_text())
    d = pd.DataFrame(j['filas'], columns=['ts', 'V', 'I', 'P', 'T', 'L'])
    d['sesion'] = sid
    d['t'] = pd.to_datetime(d.ts, unit='ms') - pd.Timedelta(hours=6)
    return d


raw = pd.concat([cargar(s) for s in REALES], ignore_index=True)
osc = pd.concat([cargar(s) for s in OSCURAS], ignore_index=True)

# ---------------------------------------------------------------- 1. inventario de sesiones
tab = []
for sid, g in raw.groupby('sesion'):
    dt = g.ts.diff().median() / 1000
    tab.append(dict(sesion=sid, fecha=str(g.t.min().date()), inicio=g.t.min().strftime('%H:%M'), fin=g.t.max().strftime('%H:%M'),
                    minutos=round((g.ts.max() - g.ts.min()) / 60000, 1), lecturas=len(g), cadencia_s=round(dt, 2),
                    Vmax=g.V.max(), Imax=g.I.max(), Pmax=g.P.max(), Tmin=g['T'].min(), Tmax=g['T'].max(),
                    ldr_sat_pct=round((g.L > 98.5).mean() * 100, 1)))
tab = pd.DataFrame(tab)
RES['sesiones'] = tab.to_dict('records')
RES['total'] = dict(lecturas=int(len(raw)), horas=round(tab.minutos.sum() / 60, 2), sesiones=len(tab),
                    dias=int(tab.fecha.nunique()))

# ---------------------------------------------------------------- 2. metrología del registro
sol = raw[raw.I > 20]
RES['carga_ohm'] = dict(mediana=round(float(np.median(sol.V / (sol.I / 1000))), 2),
                        p5=round(float(np.percentile(sol.V / (sol.I / 1000), 5)), 2),
                        p95=round(float(np.percentile(sol.V / (sol.I / 1000), 95)), 2))
RES['P_vs_VI'] = dict(error_medio_pct=round(float(((sol.P - sol.V * sol.I) / (sol.V * sol.I)).abs().mean() * 100), 3))
RES['offset_oscuridad'] = dict(I_mA_mediana=round(float(osc.I.median()), 3), I_mA_p95=round(float(osc.I.quantile(.95)), 3),
                               V_mediana=round(float(osc.V.median()), 4), lecturas=int(len(osc)))


def pasos(x):
    u = np.unique(np.round(x, 4)); d = np.diff(u); d = d[d > 1e-6]
    return float(np.round(np.min(d), 4)) if len(d) else None


s35 = raw[raw.sesion == 35].copy()
RES['resolucion_observada'] = dict(V_V=pasos(s35.V), I_mA=pasos(s35.I), T_C=pasos(s35['T']), L_pct=pasos(s35.L))
# ruido: desviación en ventanas de 30 s, solo con luz estable
r = s35.set_index('t')[['V', 'I', 'T', 'L']].rolling('30s')
sd = r.std().dropna()
est = s35.set_index('t').I.rolling('30s').std() < 0.5
RES['ruido_30s_mediana'] = {k: round(float(sd[k][est.reindex(sd.index).fillna(False)].median()), 4) for k in sd}

# ---------------------------------------------------------------- 3. referencia externa de irradiancia y temperatura
url = ('https://api.open-meteo.com/v1/forecast?latitude=13.69&longitude=-89.19&hourly=temperature_2m,shortwave_radiation,'
       'global_tilted_irradiance&tilt=50&azimuth=0&timezone=America%2FEl_Salvador&past_days=32&forecast_days=1')
cache = OUT / 'open_meteo.json'
if not cache.exists():
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'simon-analisis'}), timeout=30) as f:
        cache.write_bytes(f.read())
om = json.loads(cache.read_text())['hourly']
om = pd.DataFrame({'fin': pd.to_datetime(om['time']), 'T_amb': om['temperature_2m'], 'GHI': om['shortwave_radiation'],
                   'GTI': om['global_tilted_irradiance']})
# Open-Meteo: la radiación es el promedio de la hora ANTERIOR a la marca
raw['hora_fin'] = raw.t.dt.floor('h') + pd.Timedelta(hours=1)
hh = raw.groupby(['sesion', 'hora_fin']).agg(I=('I', 'mean'), P=('P', 'mean'), T=('T', 'mean'), L=('L', 'mean'),
                                             n=('I', 'size'), cad=('ts', lambda x: x.diff().median() / 1000)).reset_index()
hh['cobertura'] = hh.n * hh.cad / 3600
hh = hh.merge(om, left_on='hora_fin', right_on='fin')
hc = hh[(hh.cobertura > 0.5) & (hh.GTI > 50) & (hh.I > 20)].copy()   # I<20 mA con GTI alta = sombra de edificios
k = float((hc.GTI * hc.I).sum() / (hc.GTI ** 2).sum())        # mA por W/m², recta por el origen
pred_i = k * hc.GTI
r2 = 1 - ((hc.I - pred_i) ** 2).sum() / ((hc.I - hc.I.mean()) ** 2).sum()
hc['eta_pct'] = hc.P / 1000 / (hc.GTI * AREA) * 100
hc['dT'] = hc['T'] - hc.T_amb
RES['irradiancia_ref'] = dict(fuente='Open-Meteo (modelo satelital/numérico), GTI 50° sur, promedio horario',
                             horas=int(len(hc)), I_mA_por_1000Wm2=round(k * 1000, 1), R2=round(float(r2), 3),
                             rmse_mA=round(float(np.sqrt(((hc.I - pred_i) ** 2).mean())), 2))
RES['eficiencia_operacion'] = dict(eta_nominal_pct=round(PNOM / (1000 * AREA) * 100, 2),
                                   eta_op_mediana_pct=round(float(hc.eta_pct.median()), 2),
                                   eta_op_min=round(float(hc.eta_pct.min()), 2), eta_op_max=round(float(hc.eta_pct.max()), 2))
cal = np.polyfit(hc.GTI, hc.dT, 1)
RES['calentamiento'] = dict(dT_por_Wm2=round(float(cal[0]), 4), ordenada=round(float(cal[1]), 2),
                            dT_mediana=round(float(hc.dT.median()), 1))
RES['horas_ref'] = hc[['sesion', 'hora_fin', 'cobertura', 'I', 'P', 'T', 'L', 'GTI', 'T_amb', 'eta_pct']].round(3).astype(
    {'hora_fin': str}).to_dict('records')
# LM35 al amanecer contra T ambiente (panel sin sol: sesión 35 antes de las 7:15 y sesión 34)
madr = cargar(34)
madr = pd.concat([madr, s35[s35.t.dt.hour < 7]])
madr['hora_fin'] = madr.t.dt.floor('h') + pd.Timedelta(hours=1)
mm = madr.groupby('hora_fin')['T'].mean().reset_index().merge(om, left_on='hora_fin', right_on='fin')
RES['lm35_amanecer'] = [dict(hora=str(a.hora_fin), LM35=round(a.T, 2), T_amb_OpenMeteo=a.T_amb) for a in mm.itertuples()]

# ---------------------------------------------------------------- 4. figuras de campo
def serie(sid, fecha, nombre, ylim_ldr=(78, 101)):
    g = raw[raw.sesion == sid]
    n = len(g)
    g = g.set_index('t').resample('5s').mean(numeric_only=True).reset_index()   # huecos -> NaN, sin líneas falsas
    fig, ax = plt.subplots(4, 1, figsize=(9, 9), sharex=True)
    t = g.t
    ax[0].plot(t, g.P, color=C[0], lw=0.8); ax[0].set_ylabel('Potencia (mW)')
    ax[1].plot(t, g.I, color=C[0], lw=0.8); ax[1].set_ylabel('Corriente (mA)')
    ax[2].plot(t, g['T'], color=C[1], lw=1.0); ax[2].set_ylabel('Temp. LM35 (°C)')
    ax[3].plot(t, g.L, color=C[2], lw=1.0); ax[3].set_ylabel('LDR (%)'); ax[3].set_ylim(*ylim_ldr)
    ax[3].axhline(100, color=MUTED, lw=0.8, ls='--')
    ax[3].set_xlabel(f'Hora local, {fecha}')
    ax[3].xaxis.set_major_formatter(matplotlib.dates.DateFormatter('%H:%M'))
    fig.suptitle(f'Sesión {sid}: registro a 1 Hz con el panel a 50° ({n:,} lecturas)'.replace(',', ' '), x=0.01, ha='left', fontsize=11)
    fig.tight_layout(); guardar(fig, nombre)


serie(35, '13 de noviembre de 2026', 'f01_serie_sesion35')
serie(67, '26 de noviembre de 2026', 'f12_serie_sesion67', ylim_ldr=(-3, 103))

fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].scatter(hc.GTI, hc.I, s=28, color=C[0], edgecolor='white', linewidth=0.8, zorder=3)
x = np.linspace(0, hc.GTI.max() * 1.05, 50); ax[0].plot(x, k * x, color=MUTED, ls='--')
ax[0].set_xlabel('Irradiancia en el plano, Open-Meteo (W/m²)'); ax[0].set_ylabel('Corriente media medida (mA)')
ax[0].set_title(f'Corriente vs irradiancia horaria: {k*1000:.0f} mA por 1000 W/m², R² = {r2:.2f}', fontsize=9.5, loc='left')
ax[1].scatter(hc.GTI, hc.dT, s=28, color=C[1], edgecolor='white', linewidth=0.8, zorder=3)
ax[1].plot(x, np.polyval(cal, x), color=MUTED, ls='--')
ax[1].set_xlabel('Irradiancia en el plano, Open-Meteo (W/m²)'); ax[1].set_ylabel('T LM35 − T ambiente (°C)')
ax[1].set_title(f'Calentamiento del panel: {cal[0]:.3f} °C por W/m²', fontsize=9.5, loc='left')
fig.tight_layout(); guardar(fig, 'f02_referencia_externa')

# LDR contra irradiancia del panel (sesión 35) -> saturación
g_panel = s35.I / 0.1016
fig, ax = plt.subplots(figsize=(6.5, 4))
ax.scatter(g_panel[::5], s35.L[::5], s=4, color=C[2], alpha=0.35)
ax.axvline(650, color=MUTED, ls='--', lw=0.8); ax.text(665, 82, '≈650 W/m²:\nla LDR llega a 100 %', fontsize=8, color=MUTED)
ax.set_xlabel('Irradiancia estimada con la corriente del panel (W/m²)'); ax.set_ylabel('LDR (%)')
ax.set_title('Respuesta de la LDR en campo (sesión 35)', loc='left', fontsize=10)
guardar(fig, 'f03_ldr_saturacion')

# ---------------------------------------------------------------- 5. curva I-V modelada + puntos medidos
def iv(voc, isc, T=25, n=1.3, ns=12, rs=1.2, rsh=400):
    vt = 1.380649e-23 * (T + 273.15) / 1.602176634e-19 * n * ns
    i0 = isc / (np.exp(voc / vt) - 1)
    V = np.linspace(0, voc, 400); I = np.zeros_like(V)
    for _ in range(200):            # iteración de punto fijo con Rs
        I = isc - i0 * (np.exp((V + I * rs) / vt) - 1) - (V + I * rs) / rsh
        I = np.clip(I, 0, None)
    return V, I


fig, ax = plt.subplots(figsize=(8, 4.8))
curvas = {}
for (lab, voc, isc, col) in [('25 °C (Voc, Isc de la guía N.º 1)', VOC_LAB, ISC_LAB, C[0]),
                             ('60 °C (coeficientes típicos del Si)', VOC_LAB * (1 - 0.0033 * 35), ISC_LAB * (1 + 0.0005 * 35), C[1]),
                             ('500 W/m², 25 °C', VOC_LAB + 1.3 * 12 * 0.02569 * np.log(0.5), ISC_LAB * 0.5, C[2])]:
    V, I = iv(voc, isc, T=60 if '60' in lab[:3] else 25)
    P = V * I; j = P.argmax()
    curvas[lab] = dict(Voc=round(V[-1], 2), Isc_mA=round(I[0] * 1000, 1), Vmp=round(V[j], 2), Imp_mA=round(I[j] * 1000, 1),
                       Pmax_mW=round(P[j] * 1000, 1), FF=round(P[j] / (V[-1] * I[0]), 3))
    ax.plot(V, I * 1000, color=col, label=lab)
    ax.plot(V[j], I[j] * 1000, 'o', color=col, ms=7, mec='white', mew=1.5, zorder=4)
ax.plot(raw.V[raw.I > 3][::7], raw.I[raw.I > 3][::7], '.', ms=2, color=INK, alpha=0.25, label='Puntos medidos (todas las sesiones reales)')
vv = np.linspace(0, 6.5, 10); ax.plot(vv, vv / R_CARGA * 1000, color=MUTED, ls='--', lw=1, label='Recta de carga 30 Ω')
ax.set_xlim(0, 7); ax.set_ylim(0, 170); ax.set_xlabel('Voltaje (V)'); ax.set_ylabel('Corriente (mA)')
ax.set_title('Curvas I-V modeladas (un diodo) y puntos de operación medidos', loc='left', fontsize=10)
ax.legend(fontsize=8, loc='upper center', bbox_to_anchor=(0.5, -0.14), ncol=2)
guardar(fig, 'f04_curva_iv_modelada')
RES['iv_modelada'] = curvas

# ---------------------------------------------------------------- 6. modelos sobre datos reales verificados
def a_minuto(d):
    m = d.set_index('t').resample('1min')
    x = m[['V', 'I', 'P', 'T', 'L']].mean().assign(n=m.size()).dropna()
    x = x[x.n >= 30].reset_index()
    h = x.t.dt.hour + x.t.dt.minute / 60
    return pd.DataFrame({'t': x.t, 'Potencia_mW': x.P, 'Luz_Pct': x.L, 'Temperatura_C': x['T'], 'hora_sin': np.sin(2 * np.pi * h / 24),
                         'hora_cos': np.cos(2 * np.pi * h / 24), 'angulo': 50, 'V': x.V, 'I': x.I})


real = pd.concat([a_minuto(g).assign(sesion=s) for s, g in raw.groupby('sesion')], ignore_index=True)
real['dia'] = real.t.dt.date.astype(str)
sint = pd.read_csv(RAIZ / 'datos' / 'sinteticos' / 'simon_sintetico_1min.csv')
train = sint[(sint.estado_panel == 'limpio') & (sint.uso == 'entrenamiento')]
filas, preds = [], {}
for nombre, mod in modelos().items():
    mod.fit(train[X_COLS], train[Y])
    p = mod.predict(real[X_COLS]); preds[nombre] = p
    m = metricas(real[Y].values, p)
    # validación por día solo con datos reales (dejar un día fuera)
    loo = []
    for dia in real.dia.unique():
        tr, te = real[real.dia != dia], real[real.dia == dia]
        mm_ = modelos()[nombre].fit(tr[X_COLS], tr[Y]); loo.append(pd.DataFrame({'y': te[Y], 'p': mm_.predict(te[X_COLS])}))
    loo = pd.concat(loo); ml_ = metricas(loo.y.values, loo.p.values)
    filas.append({'modelo': nombre, **{f'sint→real {a}': round(b, 3) for a, b in m.items()},
                  **{f'LODO real {a}': round(b, 3) for a, b in ml_.items()}})
met = pd.DataFrame(filas)
RES['modelos'] = met.to_dict('records')
RES['minutos_reales'] = int(len(real)); RES['dias_reales'] = sorted(real.dia.unique().tolist())
print(met.to_string())

fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
nombres = ['Física k·G(1+γΔT)', 'Lineal G, G², T', 'Gradient boosting', 'MLP 32-16', 'Híbrido física+GB']
y = np.arange(len(met))
for a, col, tit in [(ax[0], 'sint→real MAE_mW', 'Entrenado con sintéticos, probado en reales'),
                    (ax[1], 'LODO real MAE_mW', 'Solo reales, dejando un día fuera')]:
    vals = met[col].clip(upper=75)
    a.barh(y, vals, color=C[0], height=0.55); a.set_xlim(0, 85)
    for yi, v, vr in zip(y, vals, met[col]): a.text(v + 0.8, yi, f'{vr:.1f}' + (' (fuera de escala)' if vr > 75 else ''), va='center', fontsize=8, color=INK)
    a.set_yticks(y, nombres if a is ax[0] else [''] * len(y)); a.invert_yaxis(); a.set_xlabel('MAE (mW), menor es mejor')
    a.set_title(tit, loc='left', fontsize=9.5); a.grid(axis='y', visible=False)
fig.tight_layout(); guardar(fig, 'f05_comparacion_modelos')

best = 'gradient boosting'
fis = 'fisico (k·G·(1+γΔT))'
fig, ax = plt.subplots(2, 1, figsize=(9, 6))
for a, sid in zip(ax, [35, 65]):
    m_ = real.sesion == sid
    a.plot(real.t[m_], real[Y][m_], color=INK, lw=1.4, label='Medida')
    a.plot(real.t[m_], preds[best][m_], color=C[0], lw=1.4, label='Gradient boosting')
    a.plot(real.t[m_], preds[fis][m_], color=C[1], lw=1.2, ls='--', label='Fórmula física')
    a.set_ylabel('Potencia (mW)'); a.set_title(f'Sesión {sid} ({real.dia[m_].iloc[0]})', loc='left', fontsize=9.5)
    a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter('%H:%M'))
ax[0].legend(fontsize=8, ncol=3, loc='upper left')
fig.tight_layout(); guardar(fig, 'f06_real_vs_predicho')

gb = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, random_state=0).fit(train[X_COLS], train[Y])
pi = permutation_importance(gb, real[X_COLS], real[Y], n_repeats=20, random_state=0, scoring='neg_mean_absolute_error')
imp = pd.Series(pi.importances_mean, index=['Luz LDR', 'Temperatura', 'Hora (seno)', 'Hora (coseno)', 'Ángulo']).sort_values()
RES['importancia_mW'] = imp.round(2).to_dict()
fig, ax = plt.subplots(figsize=(6.5, 3))
ax.barh(imp.index, imp.values, color=C[0], height=0.55); ax.grid(axis='y', visible=False)
for i, v in enumerate(imp.values): ax.text(v + 0.3, i, f'{v:.1f}', va='center', fontsize=8.5)
ax.set_xlabel('Aumento del MAE al permutar la variable (mW)')
ax.set_title('Importancia de variables (gradient boosting, datos reales)', loc='left', fontsize=9.5)
guardar(fig, 'f07_importancia')

# rendimiento medido / predicho por minuto con buena luz -> incertidumbre del indicador de la alerta
real['pr'] = real[Y] / np.maximum(preds[best], 1)
ok = preds[best] > 50
pr = real.pr[ok]
RES['pr_real'] = dict(minutos=int(ok.sum()), mediana=round(float(pr.median()), 3), p5=round(float(pr.quantile(.05)), 3),
                      p95=round(float(pr.quantile(.95)), 3),
                      falsas_alarmas_min_pct=round(float((pr < 0.85).mean() * 100), 1))
win = real[ok].assign(b=real[ok].groupby('sesion').cumcount() // 10).groupby(['sesion', 'b']).agg(
    med=(Y, 'sum'), n=(Y, 'size'))
win['pre'] = real[ok].assign(p=preds[best][ok], b=real[ok].groupby('sesion').cumcount() // 10).groupby(['sesion', 'b']).p.sum()
win = win[win.n >= 5]; win['pr'] = win.med / win.pre
RES['pr_real']['ventanas_10min'] = int(len(win))
RES['pr_real']['falsas_alarmas_ventanas'] = int((win.pr < 0.85).sum())
dres = real[Y][ok] - preds[best][ok]
RES['residuos_gb'] = dict(media=round(float(dres.mean()), 2), sd=round(float(dres.std()), 2),
                          banda95=[round(float(dres.quantile(.025)), 1), round(float(dres.quantile(.975)), 1)])
fig, ax = plt.subplots(figsize=(6.5, 3.6))
ax.text(0.43, 30, 'barra 0.4 = minutos con PR ≤ 0.4\n(sombra de edificios y nubes)', fontsize=7.5, color=MUTED)
ax.hist(pr.clip(0.4, 1.6), bins=40, color=C[0], edgecolor='white', linewidth=0.6)
ax.axvline(0.85, color=C[1], ls='--'); ax.text(0.86, ax.get_ylim()[1] * 0.85, 'umbral 0.85', color=INK, fontsize=8)
ax.set_xlabel('Rendimiento = P medida / P predicha (por minuto)'); ax.set_ylabel('Minutos')
ax.set_title('Rendimiento del panel limpio contra el modelo (datos reales)', loc='left', fontsize=9.5)
guardar(fig, 'f08_rendimiento_real')

# detector en sintéticos (único lugar donde hay suciedad con verdad de terreno)
s = sint[sint.uso == 'prueba'].copy(); s['pred'] = gb.predict(s[X_COLS]); s['b'] = s.groupby('sesion').cumcount() // 10
v = s[s.pred > 50].groupby(['sesion', 'b']).agg(m=(Y, 'sum'), p=('pred', 'sum'), f=('factor_suciedad', 'mean'),
                                                  e=('estado_panel', 'first'), n=('pred', 'size'))
v = v[v.n >= 5]; v['pr'] = v.m / v.p; v['sucio'] = v.f < 0.95; v['al'] = v.pr < 0.85
cm = dict(tp=int((v.al & v.sucio).sum()), fp=int((v.al & ~v.sucio).sum()), fn=int((~v.al & v.sucio).sum()), tn=int((~v.al & ~v.sucio).sum()))
RES['detector_sintetico'] = dict(**cm, mediana_por_estado=v.groupby('e').pr.median().round(3).to_dict())
fig, ax = plt.subplots(figsize=(4.2, 3.6))
mat = np.array([[cm['tn'], cm['fp']], [cm['fn'], cm['tp']]])
ax.imshow(mat, cmap='Blues', vmin=0, vmax=mat.max() * 1.3); ax.grid(False)
for i in range(2):
    for j in range(2): ax.text(j, i, mat[i, j], ha='center', va='center', fontsize=13, color=INK)
ax.set_xticks([0, 1], ['Sin alerta', 'Alerta']); ax.set_yticks([0, 1], ['Limpio', 'Sucio/sombra'])
ax.set_xlabel('Predicción del detector'); ax.set_ylabel('Estado real (sintético)')
ax.set_title('Detector (PR < 0.85), sesiones SINTÉTICAS de prueba', loc='left', fontsize=9)
guardar(fig, 'f09_detector_sintetico')

# ---------------------------------------------------------------- 7. arquitectura
fig, ax = plt.subplots(figsize=(11, 3.6)); ax.axis('off'); ax.set_xlim(0, 10.5); ax.set_ylim(0, 3.6)
cajas = [(0.1, 2.2, 'Panel 6 V ≈1 W\nINA219 · LM35 · LDR'), (2.25, 2.2, 'ESP32\n1 Hz, filtro recortado\ncola de 60 s'),
         (4.4, 2.2, 'API Cloudflare Worker\ntoken, marca de tiempo'), (6.55, 2.2, 'Base D1 (SQLite)\nsesiones · lecturas · fotos'),
         (8.7, 2.2, 'Dashboard web\nG, η, rendimiento,\nalerta y causa'),
         (2.25, 0.3, 'ESP32-CAM OV3660\nfoto JPEG periódica'), (6.55, 0.3, 'Modelo GB\n(Worker y servidor local)')]
for x0, y0, txt in cajas:
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x0, y0), 1.8, 1.1, boxstyle='round,pad=0.04', fc='#eef3fb', ec=C[0], lw=1))
    ax.text(x0 + 0.9, y0 + 0.55, txt, ha='center', va='center', fontsize=8)
for (x1, y1, x2, y2, l) in [(1.95, 2.75, 2.2, 2.75, 'I²C/ADC'), (4.1, 2.75, 4.35, 2.75, 'HTTPS'), (6.25, 2.75, 6.5, 2.75, 'SQL'),
                            (8.4, 2.75, 8.65, 2.75, 'GET'), (4.1, 0.85, 4.9, 2.15, ''), (7.45, 1.45, 7.45, 2.15, ''),
                            (8.4, 0.85, 9.2, 2.15, '')]:
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='->', color=MUTED, lw=1))
    if l: ax.text((x1 + x2) / 2, max(y1, y2) + 0.62, l, fontsize=7, color=MUTED, ha='center')
guardar(fig, 'f10_arquitectura')

(OUT / 'resultados.json').write_text(json.dumps(RES, indent=1, ensure_ascii=False, default=str), encoding='utf-8')
print(json.dumps({k: v for k, v in RES.items() if k not in ('sesiones', 'horas_ref', 'modelos')}, indent=1, ensure_ascii=False, default=str))
