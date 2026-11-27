"""Figura de la Práctica de laboratorio 3 (ángulo y orientación del panel).

Datos transcritos del reporte del equipo (Reporte practica 3.docx, 21 y 28 de
septiembre de 2026, Antiguo Cuscatlán, carga de 100 ohm, multímetro).

    python tools/figura_lab3.py
"""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
SALIDAS = [RAIZ / 'entrega' / 'final' / 'figuras', RAIZ / 'entrega' / 'informe-latex' / 'figuras']
C = ['#2a78d6', '#eb6834']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.grid': True, 'grid.color': '#e4e3dd',
                     'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'savefig.dpi': 300,
                     'savefig.bbox': 'tight'})

beta = np.array([0, 15, 30, 45, 60, 75, 90])
p_beta = {'Día 1 (21 sep, nublado)': [16.20, 37.51, 44.00, 53.32, 73.95, 52.21, 35.85],
          'Día 2 (28 sep, parcial)': [189.00, 283.20, 392.00, 330.48, 268.00, 285.60, 216.00]}
az = np.array([0, 45, 90, 135, 180, 225, 270, 315])
p_az = {'Día 1 (21 sep, nublado)': [18.09, 35.72, 20.25, 47.84, 77.52, 19.40, 9.50, 11.76],
        'Día 2 (28 sep, parcial)': [48.40, 218.50, 235.20, 249.10, 264.60, 275.60, 130.20, 75.40]}

fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
for (lab, p), c in zip(p_beta.items(), C):
    ax[0].plot(beta, p, 'o-', color=c, label=lab, ms=6, mec='white', mew=1.2)
ax[0].set_xlabel('Inclinación β (°)'); ax[0].set_ylabel('Potencia (mW)'); ax[0].set_xticks(beta)
ax[0].set_title('Potencia contra inclinación (orientación sur)', loc='left', fontsize=9.5)
for (lab, p), c in zip(p_az.items(), C):
    ax[1].plot(az, p, 'o-', color=c, label=lab, ms=6, mec='white', mew=1.2)
ax[1].set_xticks(az, ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO'])
ax[1].set_xlabel('Orientación'); ax[1].set_ylabel('Potencia (mW)')
ax[1].set_title('Potencia contra orientación', loc='left', fontsize=9.5)
ax[0].legend(fontsize=8, loc='upper left')
fig.tight_layout()
for s in SALIDAS:
    s.mkdir(parents=True, exist_ok=True); fig.savefig(s / 'f11_lab3_angulo.png')
print('ok')
