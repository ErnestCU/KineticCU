import os
import sys
import json
import math
import datetime
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
from scipy import stats
from lmfit import Model

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.figure import Figure
from matplotlib.backends.backend_pdf import PdfPages

from PyQt6.QtCore import Qt, QObject, QEvent, QTimer
from PyQt6.QtGui import QAction, QColor, QKeySequence
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QInputDialog, QLabel, QMessageBox, QPushButton, QTableWidgetItem,
    QVBoxLayout,
)


# =====================================================================
# DATASET INTEGRADO DE 1 CLIC: TITULACIÓN TIGHT-BINDING DE MORRISON
# [E]t = 10.0 nM | Inhibidor A: Ki_app = 0.8 nM | Inhibidor B: Ki_app = 4.5 nM
# =====================================================================
DATOS_EJEMPLO_MORRISON = {
    "et_texto": "10.0",
    "columnas": [
        "[I]t",
        "v(Inhibidor A, pot.)",
        "v(Inhibidor B, mod.)",
    ],
    "columnas_en": [
        "[I]t",
        "v(Inhibitor A, potent)",
        "v(Inhibitor B, mod.)",
    ],
    "filas": [
        ["0", "100.09", "100.26"],
        ["1", "90.50", "93.49"],
        ["2.5", "77.57", "83.76"],
        ["5", "56.51", "69.97"],
        ["7.5", "37.45", "57.96"],
        ["10", "24.18", "48.00"],
        ["15", "11.55", "34.81"],
        ["25", "4.82", "20.56"],
        ["40", "2.57", "12.85"],
        ["80", "0.87", "5.98"],
    ],
}


# =====================================================================
# DICCIONARIO BILINGÜE AUTOCONTENIDO: clave -> (Español, English)
# =====================================================================
TEXTOS_MORRISON = {
    "item_combo_morrison": (
        "4. Ecuación de Morrison (Tight-Binding)",
        "4. Morrison Equation (Tight-Binding)",
    ),
    "nombre_modelo_reporte": (
        "Ecuación Cuadrática de Morrison (Inhibición Tight-Binding)",
        "Morrison Quadratic Equation (Tight-Binding Inhibition)",
    ),
    "ph_et_morrison": (
        "Requerido [E]t > 0 (Morrison)",
        "Required [E]t > 0 (Morrison)",
    ),
    "ph_et_normal": (
        "Enzima Total [E]t (Opcional)",
        "Total Enzyme [E]t (Optional)",
    ),
    "tt_et_morrison": (
        "Concentración total de enzima activa [E]t (en las mismas unidades molares que [I]t).\n"
        "Parámetro mecanicista obligatorio en la ecuación cuadrática de Morrison.",
        "Total active enzyme concentration [E]t (in the same molar units as [I]t).\n"
        "Required mechanistic parameter in the Morrison quadratic equation.",
    ),
    "tt_et_normal": (
        "Concentración total de enzima [E]t (opcional: habilita kcat y kcat/Km).",
        "Total enzyme concentration [E]t (optional: unlocks kcat and kcat/Km).",
    ),
    "tt_lin_deshabilitada": (
        "Las linealizaciones clásicas de sustrato (Lineweaver-Burk, Eadie-Hofstee, Hanes-Woolf)\n"
        "no son válidas en titulaciones tight-binding v vs [I]t con agotamiento enzimático.",
        "Classical substrate linearizations (Lineweaver-Burk, Eadie-Hofstee, Hanes-Woolf)\n"
        "do not apply to tight-binding v vs [I]t titrations with enzyme depletion.",
    ),
    "btn_cfg_ki": ("⚙ Ki", "⚙ Ki"),
    "tt_btn_cfg_ki": (
        "Configurar conversión opcional Ki_app → Ki intrínseca ([S], Km y mecanismo)… (Ctrl+Shift+M)",
        "Configure optional Ki_app → intrinsic Ki conversion ([S], Km & mechanism)… (Ctrl+Shift+M)",
    ),
    "act_cfg_ki": (
        "🧬 Conversión Ki_app → Ki de Morrison ([S], Km)…",
        "🧬 Morrison Ki_app → Intrinsic Ki Conversion ([S], Km)…",
    ),
    "act_ejemplo_morrison": (
        "🧬 Ejemplo Tight-Binding de Morrison ([I]t ≈ [E]t)",
        "🧬 Morrison Tight-Binding Example ([I]t ≈ [E]t)",
    ),
    "dlg_confirm_ej_tit": (
        "Cargar ejemplo de Morrison",
        "Load Morrison Example",
    ),
    "dlg_confirm_ej_txt": (
        "Se cargará una titulación de dos inhibidores tight-binding ([E]t = 10.0) "
        "y se activará el modelo «4. Ecuación de Morrison».\n¿Desea reemplazar los datos actuales?",
        "A two-inhibitor tight-binding titration ([E]t = 10.0) will be loaded "
        "and '4. Morrison Equation' will be selected.\nReplace current table data?",
    ),
    "msg_ejemplo_cargado": (
        "✓ Ejemplo Tight-Binding de Morrison cargado ([E]t = 10.0; Ki_app ≈ 0.8 y 4.5).",
        "✓ Morrison Tight-Binding example loaded ([E]t = 10.0; Ki_app ≈ 0.8 and 4.5).",
    ),
    "dlg_pedir_et_tit": (
        "Concentración de Enzima Activa [E]t",
        "Active Enzyme Concentration [E]t",
    ),
    "dlg_pedir_et_lbl": (
        "La ecuación cuadrática de Morrison requiere conocer [E]t > 0\n"
        "(en las mismas unidades de concentración que la columna [I]t):\n\n"
        "Ingrese la concentración total de enzima activa [E]t:",
        "The Morrison quadratic equation requires [E]t > 0\n"
        "(in the same concentration units as column [I]t):\n\n"
        "Enter total active enzyme concentration [E]t:",
    ),
    "err_sin_datos_tit": ("Datos insuficientes", "Insufficient Data"),
    "err_sin_datos_morrison": (
        "Para ajustar la Ecuación de Morrison se requieren al menos 3 puntos válidos "
        "([I]t ≥ 0, v > 0) con al menos una concentración [I]t > 0.",
        "Fitting the Morrison Equation requires at least 3 valid points "
        "([I]t ≥ 0, v > 0) including at least one [I]t > 0 concentration.",
    ),
    # Encabezados de tabla_resultados en modo Morrison
    "col_cond": ("Condición", "Condition"),
    "col_ki_app": ("Ki_app [IC 95%]", "Ki_app [95% CI]"),
    "col_v0": ("v₀ [IC 95%]", "v₀ [95% CI]"),
    "col_ki_int": ("Ki [IC 95%]", "Ki [95% CI]"),
    "col_ic50": ("IC₅₀ [IC 95%]", "IC₅₀ [95% CI]"),
    "col_kobs": ("v₀/[E]t", "v₀/[E]t"),
    "col_ratio": ("[E]t / Ki_app", "[E]t / Ki_app"),
    "col_r2": ("R²", "R²"),
    "col_r2_wls": ("R² (WLS)", "R² (WLS)"),
    "col_rmse": ("RMSE", "RMSE"),
    "col_shapiro": ("Shapiro (p-val)", "Shapiro (p-val)"),
    "fila_fallida": ("Fallo / Puntos insuficientes", "Failed / Insufficient points"),
    # Tooltips de columnas en tabla_resultados
    "tt_ki_app": (
        "Constante aparente de disociación tight-binding Ki_app con IC 95 % exacto t-Student (gl = n − 2).",
        "Apparent tight-binding dissociation constant Ki_app with exact Student-t 95% CI (df = n − 2).",
    ),
    "tt_v0": (
        "Velocidad inicial sin inhibidor v₀ (en [I]t = 0) con IC 95 % exacto t-Student (gl = n − 2).",
        "Uninhibited initial velocity v₀ (at [I]t = 0) with exact Student-t 95% CI (df = n − 2).",
    ),
    "tt_ki_int": (
        "Constante termodinámica intrínseca Ki corregida por [S] y Km (ecuación de Morrison / Cheng–Prusoff).",
        "Intrinsic thermodynamic Ki corrected for [S] and Km (Morrison / Cheng–Prusoff equation).",
    ),
    "tt_ic50": (
        "Relación exacta de Morrison: IC₅₀ = Ki_app + 0.5 · [E]t.\n"
        "Nota: IC₅₀ tiene un límite físico inferior de [E]t / 2.",
        "Exact Morrison relation: IC₅₀ = Ki_app + 0.5 · [E]t.\n"
        "Note: IC₅₀ has a theoretical lower limit of [E]t / 2.",
    ),
    "tt_ratio": (
        "Índice de agotamiento enzimático [E]t / Ki_app:\n"
        "  • < 0.01 : Régimen clásico ([I]_libre ≈ [I]t)\n"
        "  • 0.01 – 10 : Régimen tight-binding óptimo para Morrison\n"
        "  • > 100 : Límite de titulación estequiométrica (conviene reducir [E]t)",
        "Enzyme depletion ratio [E]t / Ki_app:\n"
        "  • < 0.01 : Classical regime ([I]_free ≈ [I]t)\n"
        "  • 0.01 – 10 : Optimal tight-binding regime for Morrison\n"
        "  • > 100 : Stoichiometric titration limit (consider lowering [E]t)",
    ),
    # Gráficas
    "tit_plot_morrison": (
        "Ajuste Cuadrático de Morrison (Tight-Binding, [E]t = {et:g}{u})",
        "Morrison Quadratic Fit (Tight-Binding, [E]t = {et:g}{u})",
    ),
    "tit_plot_residuos": (
        "Gráfico de Residuos de Morrison (v_exp − v_calc)",
        "Morrison Residuals Plot (v_exp − v_calc)",
    ),
    "ax_x_morrison": (
        "Concentración Total de Inhibidor [I]t{u}",
        "Total Inhibitor Concentration [I]t{u}",
    ),
    "ax_y_morrison": (
        "Velocidad Inicial (vᵢ){u}",
        "Initial Velocity (vᵢ){u}",
    ),
    "ax_y_residuos": ("Residuo", "Residual"),
    "lbl_linea_et": ("[E]t = {et:g}", "[E]t = {et:g}"),
    "lbl_tangente": ("Tangente estequiométrica", "Stoichiometric tangent"),
    "warn_estequiometrico": (
        "⚠ Titulación casi estequiométrica ([E]t/Ki_app = {ratio:.0f} > 100 en «{nom}»): reduzca [E]t para mayor precisión.",
        "⚠ Near-stoichiometric titration ([E]t/Ki_app = {ratio:.0f} > 100 in '{nom}'): lower [E]t for higher precision.",
    ),
    # Diálogo de configuración Ki intrínseca
    "dlg_ki_tit": (
        "Conversión Ki_app → Ki Intrínseca (Morrison)",
        "Ki_app → Intrinsic Ki Conversion (Morrison)",
    ),
    "chk_activar_ki_int": (
        "Calcular y mostrar columna Ki intrínseca [IC 95%] en la tabla de resultados",
        "Calculate and display Intrinsic Ki [95% CI] column in the results table",
    ),
    "grp_params_ki": (
        "Condiciones del ensayo enzimático",
        "Enzymatic Assay Conditions",
    ),
    "lbl_mec_ki": ("Mecanismo de inhibición:", "Inhibition mechanism:"),
    "lbl_s_ki": ("Concentración de sustrato [S]:", "Assay substrate concentration [S]:"),
    "lbl_km_ki": ("Constante Km (sin inhibidor):", "Uninhibited Michaelis constant Km:"),
    "lbl_alpha_ki": ("Factor α = Kiu / Kic (solo Mixta):", "Factor α = Kiu / Kic (Mixed only):"),
    "mec_comp": ("Competitiva — Ki = Ki_app / (1 + [S]/Km)", "Competitive — Ki = Ki_app / (1 + [S]/Km)"),
    "mec_nocomp": ("No Competitiva (α = 1) — Ki = Ki_app", "Non-Competitive (α = 1) — Ki = Ki_app"),
    "mec_uncomp": ("Acompetitiva — Ki = Ki_app / (1 + Km/[S])", "Uncompetitive — Ki = Ki_app / (1 + Km/[S])"),
    "mec_mixed": ("Mixta — Kic = Ki_app · (Km + [S]/α) / ([S] + Km)", "Mixed — Kic = Ki_app · (Km + [S]/α) / ([S] + Km)"),
    "resumen_factor_ki": (
        "Factor Cheng–Prusoff φ = Ki_app / Ki = <b>{phi:.4g}</b>  →  Ki = Ki_app / {phi:.4g}",
        "Cheng–Prusoff factor φ = Ki_app / Ki = <b>{phi:.4g}</b>  →  Ki = Ki_app / {phi:.4g}",
    ),
    # Exportaciones
    "exp_guardado_kcu": (
        "Proyecto .kcu guardado correctamente.",
        ".kcu project saved successfully.",
    ),
    "exp_sin_resultados": (
        "No hay resultados calculados para exportar. Presione «Calcular» primero.",
        "No calculated results to export. Press 'Calculate' first.",
    ),
    "exp_exito_xlsx": ("Reporte Excel exportado en:\n{ruta}", "Excel report exported to:\n{ruta}"),
    "exp_exito_csv": ("Reporte CSV exportado en:\n{ruta}", "CSV report exported to:\n{ruta}"),
    "exp_exito_xml": (
        "Archivo EnzymeML / STRENDA generado en:\n{ruta}",
        "EnzymeML / STRENDA file generated at:\n{ruta}",
    ),
    "exp_archivo_abierto": (
        "El archivo está abierto en otro programa (ej. Excel).\nCiérrelo e intente nuevamente.",
        "The file is currently open in another program (e.g., Excel).\nPlease close it and try again.",
    ),
}


def _detectar_idioma(ventana=None) -> str:
    try:
        from idiomas import GestorIdioma
        lang = GestorIdioma.idioma_actual()
        if lang in ("es", "en"):
            return lang
    except Exception:
        pass
    if ventana is not None:
        lang_attr = getattr(ventana, "idioma_actual", None)
        if lang_attr in ("es", "en"):
            return lang_attr
        btn = getattr(ventana, "btn_calcular", None)
        if btn is not None:
            txt = btn.text().lower()
            if "calculate" in txt or "calculating" in txt:
                return "en"
            if "calcula" in txt:
                return "es"
    return "es"


def _tr(clave: str, ventana=None, **kwargs):
    idx = 1 if _detectar_idioma(ventana) == "en" else 0
    par = TEXTOS_MORRISON.get(clave)
    val = par[idx] if par is not None else clave
    if kwargs and isinstance(val, str):
        try:
            return val.format(**kwargs)
        except Exception:
            return val
    return val


def _es_finito(x) -> bool:
    if x is None:
        return False
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def _detectar_paleta_ui(ventana=None) -> dict:
    tema_id = getattr(ventana, "tema_actual", None) if ventana is not None else None
    if not tema_id and ventana is not None:
        bg = ventana.palette().window().color()
        if bg.lightness() < 110:
            tema_id = "oscuro"
        elif bg.red() - bg.blue() > 16:
            tema_id = "sepia_calido"
        else:
            tema_id = "claro_suave"

    clave = str(tema_id or "claro_suave").lower()
    if "oscuro" in clave or "dark" in clave:
        return {
            "id": "oscuro", "bg_dialog": "#181D27", "bg_alt": "#222938",
            "bg_bar": "#1E2430", "border": "#333D52", "fg": "#E6ECF5",
            "fg_muted": "#9AA6BC", "accent": "#60A5FA", "accent_bg": "#1E293B",
            "alerta_bg": "#4C1D24", "nan_bg": "#3B1D26", "et_line": "#F59E0B",
        }
    if "sepia" in clave:
        return {
            "id": "sepia_calido", "bg_dialog": "#F6F0E4", "bg_alt": "#FAF6EE",
            "bg_bar": "#EFE6D5", "border": "#CFC0A6", "fg": "#3B3126",
            "fg_muted": "#6E5F4E", "accent": "#8C5A2B", "accent_bg": "#FBF6EC",
            "alerta_bg": "#FADBD8", "nan_bg": "#FDEBD0", "et_line": "#9A3412",
        }
    return {
        "id": "claro_suave", "bg_dialog": "#F5F7FA", "bg_alt": "#FFFFFF",
        "bg_bar": "#EEF2F7", "border": "#CBD5E1", "fg": "#1E293B",
        "fg_muted": "#526075", "accent": "#2563EB", "accent_bg": "#EFF6FF",
        "alerta_bg": "#FFC8C8", "nan_bg": "#FFEBEE", "et_line": "#D97706",
    }


# =====================================================================
# MOTOR MATEMÁTICO EXACTO DE LA ECUACIÓN CUADRÁTICA DE MORRISON
# =====================================================================
def evaluar_morrison(
    I_t: np.ndarray, Et: float, v0: float, Ki_app: float
) -> np.ndarray:
    """
    Evalúa v([I]t) mediante la ecuación cuadrática exacta de Morrison libre de
    cancelación catastrófica para todo Et > 0, Ki_app > 0 e [I]t >= 0:
      Δ = (Et − It)² + 2·(Et + It)·Ki_app + Ki_app²  (> 0 estrictamente)
      s = √Δ,  a = Et − It + Ki_app,  b = Et + It + Ki_app
      f_libre = (a + s)/(b + s) si a >= 0, y (4·It·Ki_app)/((s − a)·(b + s)) si a < 0.
    """
    I_arr = np.asarray(I_t, dtype=float)
    et_f = max(float(Et), 1e-18)
    ki_f = max(float(Ki_app), 1e-18)
    v0_f = float(v0)

    a = et_f - I_arr + ki_f
    b = et_f + I_arr + ki_f
    disc = (et_f - I_arr) ** 2 + 2.0 * (et_f + I_arr) * ki_f + (ki_f ** 2)
    s = np.sqrt(np.maximum(disc, 0.0))

    # Evitar división 0/0 en la rama no seleccionada de np.where cuando I_arr == 0
    s_menos_a_seguro = np.where(a < 0.0, np.maximum(s - a, 1e-30), 1.0)
    numerador = np.where(a >= 0.0, a + s, (4.0 * I_arr * ki_f) / s_menos_a_seguro)
    f_libre = numerador / np.maximum(b + s, 1e-30)
    return v0_f * f_libre


def jacobiano_morrison(
    I_t: np.ndarray, Et: float, v0: float, Ki_app: float
) -> np.ndarray:
    """
    Jacobiano analítico exacto J(I_t) de dimensiones (N, 2) respecto a (v0, Ki_app):
      ∂v / ∂v0     = f_libre(I_t)
      ∂v / ∂Ki_app = 2 · v0 · I_t / (s · (b + s))
    """
    I_arr = np.asarray(I_t, dtype=float)
    et_f = max(float(Et), 1e-18)
    ki_f = max(float(Ki_app), 1e-18)
    v0_f = float(v0)

    b = et_f + I_arr + ki_f
    disc = (et_f - I_arr) ** 2 + 2.0 * (et_f + I_arr) * ki_f + (ki_f ** 2)
    s = np.sqrt(np.maximum(disc, 1e-36))

    dv_dv0 = evaluar_morrison(I_arr, et_f, 1.0, ki_f)
    dv_dki = (2.0 * v0_f * I_arr) / np.maximum(s * (b + s), 1e-30)
    return np.column_stack([dv_dv0, dv_dki])


def factor_cheng_prusoff_morrison(
    mecanismo: str, S_ensayo: float, Km_ensayo: float, alpha: float = 2.0
) -> float:
    """
    Devuelve el factor adimensional φ = Ki_app / Ki según las relaciones de
    Morrison (1969) y Copeland (Cap. 7):
      • Competitive    : φ = 1 + [S]/Km
      • Non-Competitive: φ = 1.0
      • Uncompetitive  : φ = 1 + Km/[S]
      • Mixed          : φ = ([S] + Km) / (Km + [S]/α)
    """
    if S_ensayo <= 0 or Km_ensayo <= 0:
        return 1.0
    if mecanismo == "Competitive":
        return 1.0 + (S_ensayo / Km_ensayo)
    if mecanismo == "Non-Competitive":
        return 1.0
    if mecanismo == "Uncompetitive":
        return 1.0 + (Km_ensayo / S_ensayo)
    if mecanismo == "Mixed":
        alp = max(float(alpha), 1e-9)
        denom = Km_ensayo + (S_ensayo / alp)
        return ((S_ensayo + Km_ensayo) / denom) if denom > 0 else 1.0
    return 1.0


def ajustar_curva_morrison(
    I_data: np.ndarray,
    v_data: np.ndarray,
    Et_val: float,
    usar_ponderacion: bool = False,
    config_ki: dict = None,
) -> dict:
    """
    Ajusta una curva de titulación tight-binding ([I]t >= 0, v > 0) mediante la
    ecuación cuadrática exacta de Morrison con [E]t conocida.
    """
    if Et_val is None or not _es_finito(Et_val) or float(Et_val) <= 0.0:
        raise ValueError("Total active enzyme concentration [E]t > 0 is required for the Morrison equation.")

    et_f = float(Et_val)
    I_arr = np.asarray(I_data, dtype=float)
    v_arr = np.asarray(v_data, dtype=float)

    mascara = (I_arr >= 0.0) & (v_arr > 0.0) & np.isfinite(I_arr) & np.isfinite(v_arr)
    I_fit = I_arr[mascara]
    v_fit = v_arr[mascara]
    n = int(len(v_fit))

    if n < 3 or not np.any(I_fit > 0.0):
        raise ValueError("At least 3 valid points ([I]t >= 0, v > 0) including [I]t > 0 are required.")

    # Estimación inicial bioquímica exacta: v0 desde el punto de menor [I]t e IC50 ≈ Ki_app + 0.5·[E]t
    orden = np.argsort(I_fit)
    I_ord = I_fit[orden]
    v_ord = v_fit[orden]

    mask_min_i = np.isclose(I_fit, I_ord[0], atol=1e-12)
    v0_seed = max(float(np.mean(v_fit[mask_min_i])), float(np.max(v_fit)), 1e-9)

    mitad_v0 = 0.5 * v0_seed
    idx_50 = int(np.argmin(np.abs(v_ord - mitad_v0)))
    i50_emp = float(I_ord[idx_50])
    ki_seed_base = max(i50_emp - 0.5 * et_f, 0.05 * et_f, 1e-9)

    pesos_lmfit = (1.0 / np.clip(v_fit, 1e-8, None)) if usar_ponderacion else None

    # Pre-búsqueda logarítmica rápida (25 candidatos) para garantizar óptimo global
    max_i = float(np.max(I_fit))
    rejilla_ki = np.geomspace(
        max(1e-5 * et_f, 1e-10),
        max(100.0 * max_i, 20.0 * et_f, 1.0),
        25,
    )
    rejilla_ki = np.unique(np.append(rejilla_ki, ki_seed_base))
    mejor_ki = ki_seed_base
    mejor_ssr = float("inf")
    for ki_cand in rejilla_ki:
        pred_c = evaluar_morrison(I_fit, et_f, v0_seed, float(ki_cand))
        res_c = (v_fit - pred_c) * (pesos_lmfit if pesos_lmfit is not None else 1.0)
        ssr_c = float(np.sum(res_c ** 2))
        if ssr_c < mejor_ssr:
            mejor_ssr = ssr_c
            mejor_ki = float(ki_cand)

    def _fn_morrison_lmfit(S, v0, Ki_app):
        return evaluar_morrison(S, et_f, v0, Ki_app)

    modelo = Model(_fn_morrison_lmfit, independent_vars=["S"])
    LIMITE = 1e-12
    params = modelo.make_params(v0=v0_seed, Ki_app=mejor_ki)
    params["v0"].min = LIMITE
    params["Ki_app"].min = LIMITE

    resultado = modelo.fit(v_fit, params, S=I_fit, weights=pesos_lmfit)

    v0_val = float(resultado.params["v0"].value)
    v0_err = float(resultado.params["v0"].stderr) if (resultado.params["v0"].stderr is not None and _es_finito(resultado.params["v0"].stderr)) else 0.0
    ki_val = float(resultado.params["Ki_app"].value)
    ki_err = float(resultado.params["Ki_app"].stderr) if (resultado.params["Ki_app"].stderr is not None and _es_finito(resultado.params["Ki_app"].stderr)) else 0.0

    p = 2
    gl = n - p
    t_crit = float(stats.t.ppf(0.975, gl)) if gl >= 1 else np.nan

    def _ci_exacto(val_p: float, err_p: float):
        if _es_finito(val_p) and err_p > 0.0 and _es_finito(t_crit):
            return (val_p - t_crit * err_p, val_p + t_crit * err_p)
        return None

    v0_ci = _ci_exacto(v0_val, v0_err)
    ki_ci = _ci_exacto(ki_val, ki_err)

    # IC50 exacta de Morrison = Ki_app + 0.5 · [E]t (misma desviación estándar que Ki_app)
    ic50_val = ki_val + 0.5 * et_f
    ic50_ci = (ki_ci[0] + 0.5 * et_f, ki_ci[1] + 0.5 * et_f) if ki_ci is not None else None
    razon_et_ki = (et_f / ki_val) if ki_val > 0 else np.nan

    # Predicción y R² exacto (OLS o WLS 1/v² estilo GraphPad Prism)
    v_pred = evaluar_morrison(I_fit, et_f, v0_val, ki_val)
    res_puros = v_fit - v_pred
    ss_res_ols = float(np.sum(res_puros ** 2))
    rmse_ols = math.sqrt(ss_res_ols / n)

    if usar_ponderacion:
        w2 = 1.0 / (np.clip(v_fit, 1e-8, None) ** 2)
        v_media_w = float(np.sum(w2 * v_fit) / np.sum(w2))
        ss_tot_w = float(np.sum(w2 * ((v_fit - v_media_w) ** 2)))
        ss_res_w = float(np.sum(w2 * (res_puros ** 2)))
        r2_val = (1.0 - (ss_res_w / ss_tot_w)) if ss_tot_w > 0 else np.nan
    else:
        ss_tot_ols = float(np.sum((v_fit - np.mean(v_fit)) ** 2))
        r2_val = (1.0 - (ss_res_ols / ss_tot_ols)) if ss_tot_ols > 0 else np.nan

    try:
        _, shapiro_p = stats.shapiro(res_puros) if n >= 3 else (np.nan, np.nan)
    except Exception:
        shapiro_p = np.nan

    # Matriz de covarianza 2x2 ordenada como (v0, Ki_app) para bandas de confianza al 95 %
    covar_2x2 = None
    if getattr(resultado, "covar", None) is not None and resultado.covar.shape == (2, 2):
        nombres_var = list(getattr(resultado, "var_names", ["v0", "Ki_app"]))
        if nombres_var == ["v0", "Ki_app"]:
            covar_2x2 = np.array(resultado.covar, dtype=float)
        elif set(nombres_var) == {"v0", "Ki_app"}:
            i_v0 = nombres_var.index("v0")
            i_ki = nombres_var.index("Ki_app")
            covar_2x2 = np.array(resultado.covar, dtype=float)[np.ix_([i_v0, i_ki], [i_v0, i_ki])]

    # Conversión opcional Ki_app -> Ki intrínseca
    ki_int_val = np.nan
    ki_int_err = 0.0
    ki_int_ci = None
    phi_usado = 1.0
    if isinstance(config_ki, dict) and config_ki.get("activa", False):
        phi_usado = factor_cheng_prusoff_morrison(
            config_ki.get("mecanismo", "Competitive"),
            float(config_ki.get("S", 10.0)),
            float(config_ki.get("Km", 5.0)),
            float(config_ki.get("alpha", 2.0)),
        )
        if phi_usado > 0:
            ki_int_val = ki_val / phi_usado
            ki_int_err = ki_err / phi_usado
            ki_int_ci = (ki_ci[0] / phi_usado, ki_ci[1] / phi_usado) if ki_ci is not None else None

    def _fn_pred(x_eval, _cond=None):
        return evaluar_morrison(x_eval, et_f, v0_val, ki_val)

    return {
        "RMSE": rmse_ols,
        "R2": r2_val,
        "Shapiro_p": float(shapiro_p) if _es_finito(shapiro_p) else np.nan,
        "Vmax": v0_val,
        "Vmax_err": v0_err,
        "Vmax_ci_95": v0_ci,
        "K_name": "Ki_app",
        "K_val": ki_val,
        "K_err": ki_err,
        "K_ci_95": ki_ci,
        "IC50_morrison": ic50_val,
        "IC50_err": ki_err,
        "IC50_ci_95": ic50_ci,
        "Et_usado": et_f,
        "razon_et_ki": razon_et_ki,
        "Ki_intrinseca": ki_int_val,
        "Ki_intrinseca_err": ki_int_err,
        "Ki_intrinseca_ci_95": ki_int_ci,
        "phi_cheng_prusoff": phi_usado,
        "n_puntos": n,
        "n_params": p,
        "gl": gl,
        "t_crit_95": t_crit,
        "_incluir_x_cero": True,
        "_v_pred_fn": _fn_pred,
        "_morrison_covar": covar_2x2,
    }


def _formatear_valor_con_ci(val: float, ci_tupla) -> str:
    if not _es_finito(val):
        return "—"
    if ci_tupla is None or not (_es_finito(ci_tupla[0]) and _es_finito(ci_tupla[1])):
        return f"{val:.4g} [N/A]"
    return f"{val:.4g} [{ci_tupla[0]:.4g}, {ci_tupla[1]:.4g}]"


# =====================================================================
# DIÁLOGO DE CONFIGURACIÓN OPCIONAL Ki_app -> Ki INTRÍNSECA
# =====================================================================
class DialogoConfigKiMorrison(QDialog):
    def __init__(self, gestor):
        super().__init__(gestor.ventana)
        self.gestor = gestor
        self.ventana = gestor.ventana
        p = _detectar_paleta_ui(self.ventana)
        cfg = gestor.config_ki_intrinseca

        self.setWindowTitle(_tr("dlg_ki_tit", self.ventana))
        self.resize(470, 290)
        self.setStyleSheet(f"""
            QDialog {{ background-color: {p['bg_dialog']}; color: {p['fg']}; }}
            QGroupBox {{
                font-weight: bold; color: {p['fg']};
                border: 1px solid {p['border']}; border-radius: 6px;
                margin-top: 8px; padding-top: 10px;
            }}
            QLabel, QCheckBox {{ color: {p['fg']}; font-size: 9.2pt; }}
            QComboBox, QDoubleSpinBox {{
                background-color: {p['bg_alt']}; color: {p['fg']};
                border: 1px solid {p['border']}; border-radius: 4px;
                padding: 4px 6px; font-size: 9pt;
            }}
        """)

        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        self.chk_activa = QCheckBox(_tr("chk_activar_ki_int", self.ventana))
        self.chk_activa.setChecked(bool(cfg.get("activa", False)))
        lay.addWidget(self.chk_activa)

        self.grp = QGroupBox(_tr("grp_params_ki", self.ventana))
        form = QFormLayout(self.grp)
        form.setSpacing(8)

        self.combo_mec = QComboBox()
        self.combo_mec.addItem(_tr("mec_comp", self.ventana), "Competitive")
        self.combo_mec.addItem(_tr("mec_nocomp", self.ventana), "Non-Competitive")
        self.combo_mec.addItem(_tr("mec_uncomp", self.ventana), "Uncompetitive")
        self.combo_mec.addItem(_tr("mec_mixed", self.ventana), "Mixed")
        idx_mec = max(0, self.combo_mec.findData(cfg.get("mecanismo", "Competitive")))
        self.combo_mec.setCurrentIndex(idx_mec)

        self.spin_s = QDoubleSpinBox()
        self.spin_s.setDecimals(4)
        self.spin_s.setRange(0.0001, 1e9)
        self.spin_s.setValue(float(cfg.get("S", 10.0)))

        self.spin_km = QDoubleSpinBox()
        self.spin_km.setDecimals(4)
        self.spin_km.setRange(0.0001, 1e9)
        self.spin_km.setValue(float(cfg.get("Km", 5.0)))

        self.spin_alpha = QDoubleSpinBox()
        self.spin_alpha.setDecimals(4)
        self.spin_alpha.setRange(0.001, 1e6)
        self.spin_alpha.setValue(float(cfg.get("alpha", 2.0)))

        form.addRow(_tr("lbl_mec_ki", self.ventana), self.combo_mec)
        form.addRow(_tr("lbl_s_ki", self.ventana), self.spin_s)
        form.addRow(_tr("lbl_km_ki", self.ventana), self.spin_km)
        form.addRow(_tr("lbl_alpha_ki", self.ventana), self.spin_alpha)
        lay.addWidget(self.grp)

        self.lbl_preview = QLabel()
        self.lbl_preview.setWordWrap(True)
        self.lbl_preview.setStyleSheet(
            f"background-color: {p['bg_bar']}; color: {p['fg']}; "
            f"border: 1px solid {p['border']}; border-radius: 5px; padding: 7px;"
        )
        lay.addWidget(self.lbl_preview)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        lay.addWidget(botones)

        self.chk_activa.toggled.connect(self._actualizar_estado)
        self.combo_mec.currentIndexChanged.connect(self._actualizar_estado)
        self.spin_s.valueChanged.connect(self._actualizar_estado)
        self.spin_km.valueChanged.connect(self._actualizar_estado)
        self.spin_alpha.valueChanged.connect(self._actualizar_estado)
        self._actualizar_estado()

    def _actualizar_estado(self):
        act = self.chk_activa.isChecked()
        self.grp.setEnabled(act)
        mec = self.combo_mec.currentData()
        es_nocomp = mec == "Non-Competitive"
        self.spin_s.setEnabled(act and not es_nocomp)
        self.spin_km.setEnabled(act and not es_nocomp)
        self.spin_alpha.setEnabled(act and (mec == "Mixed"))

        phi = factor_cheng_prusoff_morrison(
            mec, self.spin_s.value(), self.spin_km.value(), self.spin_alpha.value()
        )
        self.lbl_preview.setText(_tr("resumen_factor_ki", self.ventana, phi=phi))

    def obtener_config(self) -> dict:
        return {
            "activa": bool(self.chk_activa.isChecked()),
            "mecanismo": str(self.combo_mec.currentData()),
            "S": float(self.spin_s.value()),
            "Km": float(self.spin_km.value()),
            "alpha": float(self.spin_alpha.value()),
        }


# =====================================================================
# CONTROLADOR PRINCIPAL ACOPLABLE EN 1 LÍNEA (GestorMorrisonKCU)
# =====================================================================
class GestorMorrisonKCU(QObject):
    """
    Se conecta al final de KineticCU_App.__init__:
        self.gestor_morrison = GestorMorrisonKCU(self)
    """

    INDICE_MORRISON = 3

    def __init__(self, ventana):
        super().__init__(ventana)
        self.ventana = ventana
        self.config_ki_intrinseca = {
            "activa": False,
            "mecanismo": "Competitive",
            "S": 10.0,
            "Km": 5.0,
            "alpha": 2.0,
        }
        self._estilo_et_base = ventana.input_et.styleSheet()
        self._btn_cfg_ki = None

        # Guardar referencias originales antes de envolver métodos
        self._orig_ajustar_curva = ventana.motor_cinetico.ajustar_curva
        self._orig_validar_btn = ventana.validar_estado_boton_calcular
        self._orig_extraer_datos = ventana.extraer_datos_multivariables
        self._orig_ejecutar_calculo = ventana.ejecutar_calculo
        self._orig_alternar_controles = ventana.alternar_estado_controles
        self._orig_llenar_tabla = ventana.llenar_tabla_resultados
        self._orig_dibujar_mm = ventana.dibujar_michaelis_menten
        self._orig_dibujar_res = ventana.dibujar_residuos
        self._orig_dibujar_lb = ventana.dibujar_lineweaver_burk
        self._orig_dibujar_eh = ventana.dibujar_eadie_hofstee
        self._orig_dibujar_hw = ventana.dibujar_hanes_woolf
        self._orig_exportar_kcu = ventana.exportar_proyecto_kcu

        self._instalar_modelo_en_combo_y_acciones()
        self._instalar_hooks_motor_y_ui()
        self._parchear_worker_pdf()
        self._integrar_persistencia_proyectos()
        self._conectar_observadores_idioma_tema()
        ventana.installEventFilter(self)

        # Permitir elegir cualquiera de los 4 modelos antes o después de cargar datos
        ventana.combo_modelos.setEnabled(True)
        self._actualizar_indicadores_modo_morrison()

    # -----------------------------------------------------------------
    # 1. REGISTRO DEL 4.º MODELO EN COMBO_MODELOS Y ACCIONES DE MENÚ
    # -----------------------------------------------------------------
    def es_modo_morrison_seleccionado(self) -> bool:
        return self.ventana.combo_modelos.currentIndex() == self.INDICE_MORRISON

    def es_resultado_morrison_activo(self) -> bool:
        return getattr(self.ventana, "tipo_modelo", 0) == self.INDICE_MORRISON

    def _asegurar_item_combo_morrison(self, restaurar_idx: int = None):
        combo = self.ventana.combo_modelos
        texto_m4 = _tr("item_combo_morrison", self.ventana)
        idx_previo = restaurar_idx if restaurar_idx is not None else combo.currentIndex()

        combo.blockSignals(True)
        if combo.count() <= self.INDICE_MORRISON:
            combo.addItem(texto_m4)
        else:
            combo.setItemText(self.INDICE_MORRISON, texto_m4)
        if 0 <= idx_previo < combo.count():
            combo.setCurrentIndex(idx_previo)
        combo.blockSignals(False)

    def _instalar_modelo_en_combo_y_acciones(self):
        v = self.ventana
        self._asegurar_item_combo_morrison()

        # Reconectar combo_modelos para actualizar UI y no disparar falsas alertas en tablas vacías
        try:
            v.combo_modelos.currentIndexChanged.disconnect(v.ejecutar_calculo)
        except Exception:
            pass
        v.combo_modelos.currentIndexChanged.connect(self._al_cambiar_combo_modelos)

        # Permitir recalcular con Enter en input_et cuando Morrison está seleccionado
        v.input_et.returnPressed.connect(self._al_confirmar_input_et)

        # Intentar añadir botón compacto '⚙ Ki' junto a combo_modelos si su contenedor usa QBoxLayout
        cont_combo = v.combo_modelos.parentWidget()
        lay_padre = cont_combo.layout() if cont_combo is not None else None
        if isinstance(lay_padre, QHBoxLayout):
            idx_c = lay_padre.indexOf(v.combo_modelos)
            if idx_c >= 0:
                self._btn_cfg_ki = QPushButton(_tr("btn_cfg_ki", v), cont_combo)
                self._btn_cfg_ki.setCursor(Qt.CursorShape.PointingHandCursor)
                self._btn_cfg_ki.setMaximumWidth(64)
                self._btn_cfg_ki.clicked.connect(self.abrir_configuracion_ki_intrinseca)
                lay_padre.insertWidget(idx_c + 1, self._btn_cfg_ki)

        # Acción en menú Editar: Conversión Ki_app -> Ki (Ctrl+Shift+M)
        self.act_cfg_ki = QAction(self)
        self.act_cfg_ki.setShortcut(QKeySequence("Ctrl+Shift+M"))
        self.act_cfg_ki.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        self.act_cfg_ki.triggered.connect(self.abrir_configuracion_ki_intrinseca)
        menu_edit = getattr(v, "menuEdit", None)
        if menu_edit is not None:
            menu_edit.addAction(self.act_cfg_ki)
        else:
            v.addAction(self.act_cfg_ki)

        # Acción de 1 clic en menú Archivo: Ejemplo Tight-Binding de Morrison
        self.act_ejemplo_morrison = QAction(self)
        self.act_ejemplo_morrison.triggered.connect(
            lambda: self.cargar_ejemplo_morrison(confirmar=True)
        )
        menu_archivo = getattr(v, "menuArchivo", None)
        if menu_archivo is not None:
            ref_guardar = getattr(v, "action_guardar", None)
            if ref_guardar is not None:
                menu_archivo.insertAction(ref_guardar, self.act_ejemplo_morrison)
            else:
                menu_archivo.addAction(self.act_ejemplo_morrison)

        self._retraducir_textos_morrison()

    def _al_cambiar_combo_modelos(self, _idx: int):
        v = self.ventana
        self._actualizar_indicadores_modo_morrison()
        v.validar_estado_boton_calcular()
        if v.btn_calcular.isEnabled():
            v.ejecutar_calculo()

    def _al_confirmar_input_et(self):
        v = self.ventana
        if self.es_modo_morrison_seleccionado() and v.btn_calcular.isEnabled():
            v.ejecutar_calculo()

    def _actualizar_indicadores_modo_morrison(self):
        v = self.ventana
        en_morrison = self.es_modo_morrison_seleccionado()
        p = _detectar_paleta_ui(v)

        # 1. Estilizar y actualizar placeholder/tooltip de input_et
        if en_morrison:
            v.input_et.setPlaceholderText(_tr("ph_et_morrison", v))
            v.input_et.setToolTip(_tr("tt_et_morrison", v))
            v.input_et.setStyleSheet(
                f"QLineEdit {{ border: 1.5px solid {p['accent']}; border-radius: 4px; "
                f"background-color: {p['accent_bg']}; color: {p['fg']}; padding: 2px 5px; font-weight: 600; }}"
            )
        else:
            v.input_et.setPlaceholderText(_tr("ph_et_normal", v))
            v.input_et.setToolTip(_tr("tt_et_normal", v))
            v.input_et.setStyleSheet(self._estilo_et_base)

        if self._btn_cfg_ki is not None:
            self._btn_cfg_ki.setVisible(en_morrison)
            self._btn_cfg_ki.setToolTip(_tr("tt_btn_cfg_ki", v))

        # 2. Actualizar cabecera de columna 0 entre 'c(S)' y '[I]t' si no fue personalizada
        h0 = v.tabla_datos.horizontalHeaderItem(0)
        if h0 is not None:
            txt_h0 = h0.text().strip()
            if en_morrison and txt_h0 in ("c(S)", "[S]"):
                h0.setText("[I]t")
            elif (not en_morrison) and txt_h0 == "[I]t":
                h0.setText("c(S)")

        # 3. Sincronizar disponibilidad de linealizaciones clásicas
        tiene_res = len(getattr(v, "resultados_cineticos", [])) > 0
        self._sincronizar_radiobuttons_lineales(tiene_res)

    def _sincronizar_radiobuttons_lineales(self, estado_calculado: bool):
        v = self.ventana
        en_morrison = self.es_modo_morrison_seleccionado()
        rbs_lin = (v.rb_lb, v.rb_eh, v.rb_hw)
        if en_morrison:
            if any(rb.isChecked() for rb in rbs_lin):
                v.grupo_botones_graficas.blockSignals(True)
                v.rb_mm.setChecked(True)
                v.grupo_botones_graficas.blockSignals(False)
            for rb in rbs_lin:
                rb.setEnabled(False)
                rb.setToolTip(_tr("tt_lin_deshabilitada", v))
        else:
            for rb in rbs_lin:
                rb.setEnabled(bool(estado_calculado))
                rb.setToolTip("")

    def abrir_configuracion_ki_intrinseca(self):
        dlg = DialogoConfigKiMorrison(self)
        if dlg.exec():
            self.config_ki_intrinseca = dlg.obtener_config()
            gp = getattr(self.ventana, "gestor_proyectos", None)
            if gp is not None and hasattr(gp, "marcar_modificado"):
                gp.marcar_modificado(True)
            else:
                self.ventana._proyecto_modificado = True

            if self.es_modo_morrison_seleccionado() and self.ventana.btn_calcular.isEnabled():
                self.ventana.ejecutar_calculo()

    # -----------------------------------------------------------------
    # 2. EXTRACCIÓN DE DATOS ([I]t >= 0), MOTOR Y TABLA DE RESULTADOS
    # -----------------------------------------------------------------
    def _obtener_simbolo_unidad(self, tipo: str) -> str:
        gu = getattr(self.ventana, "gestor_unidades", None)
        if gu is not None and hasattr(gu, "motor"):
            return gu.motor.simbolo(tipo, _detectar_idioma(self.ventana))
        return ""

    def _extraer_series_morrison(self) -> list:
        """
        Extrae series de tabla_datos aceptando [I]t >= 0 y v > 0 (mínimo 3 puntos y al
        menos un [I]t > 0). Preserva agrupación de réplicas si gestor_incertidumbre está activo.
        """
        v = self.ventana
        td = v.tabla_datos
        filas = td.rowCount()
        cols = td.columnCount()

        # Verificar si gestor_incertidumbre tiene modo réplicas activo
        gi = getattr(v, "gestor_incertidumbre", None)
        modo_rep_activo = bool(
            gi is not None
            and getattr(gi, "modo_replicas_activo", False)
            and callable(getattr(gi, "_agrupar_columnas_replicas", None))
        )

        if modo_rep_activo:
            grupos = gi._agrupar_columnas_replicas()
            series = []
            for nom_grupo, indices_cols in grupos:
                x_vals, v_meds, v_sds, v_sems, v_ci95s, v_reps = [], [], [], [], [], []
                for r in range(filas):
                    it_x = td.item(r, 0)
                    if not (it_x and it_x.text().strip()):
                        continue
                    try:
                        xv = float(it_x.text().replace(",", "."))
                    except ValueError:
                        continue
                    if xv < 0.0:
                        continue

                    vals_fila = []
                    for c_idx in indices_cols:
                        it_v = td.item(r, c_idx)
                        if it_v and it_v.text().strip():
                            try:
                                vv = float(it_v.text().replace(",", "."))
                                if vv > 0.0:
                                    vals_fila.append(vv)
                            except ValueError:
                                pass
                    if vals_fila:
                        arr_r = np.array(vals_fila, dtype=float)
                        m_r = float(np.mean(arr_r))
                        sd_r = float(np.std(arr_r, ddof=1)) if len(arr_r) > 1 else 0.0
                        sem_r = sd_r / math.sqrt(len(arr_r)) if len(arr_r) > 1 else 0.0
                        tc_r = float(stats.t.ppf(0.975, len(arr_r) - 1)) if len(arr_r) > 1 else 0.0
                        x_vals.append(xv)
                        v_meds.append(m_r)
                        v_sds.append(sd_r)
                        v_sems.append(sem_r)
                        v_ci95s.append(tc_r * sem_r)
                        v_reps.append(arr_r)

                x_np = np.array(x_vals, dtype=float)
                if len(x_np) >= 3 and np.any(x_np > 0.0):
                    series.append({
                        "name": nom_grupo,
                        "S": x_np,
                        "v": np.array(v_meds, dtype=float),
                        "v_sd": np.array(v_sds, dtype=float),
                        "v_sem": np.array(v_sems, dtype=float),
                        "v_ci95": np.array(v_ci95s, dtype=float),
                        "v_reps": v_reps,
                    })
            return series

        # Extracción estándar columna por columna con soporte de [I]t == 0
        datos_extraidos = []
        for col in range(1, cols):
            h_item = td.horizontalHeaderItem(col)
            nombre_condicion = h_item.text() if h_item else f"Col {col}"
            x_list, v_list = [], []
            for row in range(filas):
                item_x = td.item(row, 0)
                item_v = td.item(row, col)
                if item_x and item_v and item_x.text().strip() and item_v.text().strip():
                    try:
                        x_val = float(item_x.text().replace(",", "."))
                        v_val = float(item_v.text().replace(",", "."))
                        if x_val >= 0.0 and v_val > 0.0:
                            x_list.append(x_val)
                            v_list.append(v_val)
                    except ValueError:
                        continue
            x_np = np.array(x_list, dtype=float)
            if len(x_np) >= 3 and np.any(x_np > 0.0):
                datos_extraidos.append({
                    "name": nombre_condicion,
                    "S": x_np,
                    "v": np.array(v_list, dtype=float),
                })
        return datos_extraidos

    def _instalar_hooks_motor_y_ui(self):
        v = self.ventana

        # 1. Envolver motor_cinetico.ajustar_curva para tipo_modelo == 3
        def _ajustar_curva_con_morrison(S_data, v_data, tipo_modelo, usar_ponderacion=False):
            if tipo_modelo == self.INDICE_MORRISON:
                et_actual = getattr(v, "Et_val", None)
                return ajustar_curva_morrison(
                    S_data,
                    v_data,
                    et_actual,
                    usar_ponderacion=usar_ponderacion,
                    config_ki=self.config_ki_intrinseca,
                )
            return self._orig_ajustar_curva(S_data, v_data, tipo_modelo, usar_ponderacion)

        v.motor_cinetico.ajustar_curva = _ajustar_curva_con_morrison

        # 2. Envolver validar_estado_boton_calcular para aceptar [I]t == 0 en modo Morrison
        def _validar_con_morrison():
            if not self.es_modo_morrison_seleccionado():
                self._orig_validar_btn()
                v.combo_modelos.setEnabled(True)
                return
            v._proyecto_modificado = True
            series_ok = len(self._extraer_series_morrison()) > 0
            v.btn_calcular.setEnabled(series_ok)
            v.combo_modelos.setEnabled(True)

        v.validar_estado_boton_calcular = _validar_con_morrison

        # 3. Envolver extraer_datos_multivariables para modo Morrison
        def _extraer_con_morrison():
            if self.es_modo_morrison_seleccionado():
                return self._extraer_series_morrison()
            return self._orig_extraer_datos()

        v.extraer_datos_multivariables = _extraer_con_morrison

        # 4. Envolver ejecutar_calculo para validar/solicitar [E]t > 0 cuando Morrison está seleccionado
        def _ejecutar_calculo_con_morrison():
            if self.es_modo_morrison_seleccionado():
                series = self._extraer_series_morrison()
                if not series:
                    QMessageBox.warning(
                        v,
                        _tr("err_sin_datos_tit", v),
                        _tr("err_sin_datos_morrison", v),
                    )
                    return

                et_ok = self._asegurar_et_valida_para_morrison(series)
                if not et_ok:
                    return
            return self._orig_ejecutar_calculo()

        v.ejecutar_calculo = _ejecutar_calculo_con_morrison

        # Re-conectar btn_calcular al método envuelto
        try:
            v.btn_calcular.clicked.disconnect()
        except Exception:
            pass
        v.btn_calcular.clicked.connect(v.ejecutar_calculo)

        # 5. Envolver alternar_estado_controles
        def _alternar_con_morrison(estado: bool):
            self._orig_alternar_controles(estado)
            v.combo_modelos.setEnabled(True)
            self._sincronizar_radiobuttons_lineales(estado)

        v.alternar_estado_controles = _alternar_con_morrison

        # 6. Envolver llenar_tabla_resultados para presentar columnas específicas de Morrison
        def _llenar_tabla_con_morrison():
            if not self.es_resultado_morrison_activo():
                return self._orig_llenar_tabla()
            self._poblar_tabla_resultados_morrison()

        v.llenar_tabla_resultados = _llenar_tabla_con_morrison

        # 7. Envolver métodos de graficado para tipo_modelo == 3
        def _dibujar_mm_env():
            if self.es_resultado_morrison_activo():
                return self._dibujar_curva_morrison()
            return self._orig_dibujar_mm()

        def _dibujar_res_env():
            if self.es_resultado_morrison_activo():
                return self._dibujar_residuos_morrison()
            return self._orig_dibujar_res()

        def _dibujar_lin_guardia(fn_orig):
            def _env():
                if self.es_resultado_morrison_activo():
                    return self._dibujar_curva_morrison()
                return fn_orig()
            return _env

        v.dibujar_michaelis_menten = _dibujar_mm_env
        v.dibujar_residuos = _dibujar_res_env
        v.dibujar_lineweaver_burk = _dibujar_lin_guardia(self._orig_dibujar_lb)
        v.dibujar_eadie_hofstee = _dibujar_lin_guardia(self._orig_dibujar_eh)
        v.dibujar_hanes_woolf = _dibujar_lin_guardia(self._orig_dibujar_hw)

        # 8. Envolver exportar_proyecto_kcu para evitar IndexError en modelos_nombres[3]
        def _exportar_con_morrison(*a, **kw):
            if self.es_modo_morrison_seleccionado() or self.es_resultado_morrison_activo():
                return self._exportar_proyecto_modo_morrison()
            return self._orig_exportar_kcu(*a, **kw)

        v.exportar_proyecto_kcu = _exportar_con_morrison
                # Conectar también Guardar como / Exportar con Morrison.
        # Para los modelos clásicos se conserva el exportador anterior.
        gp = getattr(v, "gestor_proyectos", None)

        if gp is not None and callable(
            getattr(gp, "_orig_exportar_proyecto", None)
        ):
            exportador_anterior = gp._orig_exportar_proyecto

            def _exportar_desde_proyectos(*a, **kw):
                if (
                    self.es_modo_morrison_seleccionado()
                    or self.es_resultado_morrison_activo()
                ):
                    return self._exportar_proyecto_modo_morrison()

                return exportador_anterior(*a, **kw)

            gp._orig_exportar_proyecto = _exportar_desde_proyectos

    def _asegurar_et_valida_para_morrison(self, series: list) -> bool:
        v = self.ventana
        txt_et = v.input_et.text().strip().replace(",", ".")
        try:
            val_et = float(txt_et) if txt_et else None
        except ValueError:
            val_et = None

        if val_et is not None and val_et > 0.0:
            return True

        # Sugerir un valor inicial bioquímicamente razonable (~20 % de la mediana de [I]t > 0)
        todos_i_pos = [x for s in series for x in s["S"] if x > 0]
        sugerencia = round(max(float(np.median(todos_i_pos)) * 0.25, 0.001), 4) if todos_i_pos else 1.0

        nuevo_et, ok = QInputDialog.getDouble(
            v,
            _tr("dlg_pedir_et_tit", v),
            _tr("dlg_pedir_et_lbl", v),
            sugerencia,
            1e-9,
            1e9,
            4,
        )
        if not ok or nuevo_et <= 0.0:
            return False

        v.input_et.setText(f"{nuevo_et:g}")
        return True

    # -----------------------------------------------------------------
    # 3. TABLA DE RESULTADOS BIOQUÍMICA DE MORRISON
    # -----------------------------------------------------------------
    def _poblar_tabla_resultados_morrison(self):
        v = self.ventana
        resultados = getattr(v, "resultados_cineticos", [])
        if not resultados:
            return

        p = _detectar_paleta_ui(v)
        tr_w = v.tabla_resultados
        mostrar_ki_int = bool(self.config_ki_intrinseca.get("activa", False))
        es_wls = bool(v.chk_ponderacion.isChecked())

        headers = [
            _tr("col_cond", v),
            _tr("col_ki_app", v),
            _tr("col_v0", v),
        ]
        tooltips = [
            "",
            _tr("tt_ki_app", v),
            _tr("tt_v0", v),
        ]
        if mostrar_ki_int:
            headers.append(_tr("col_ki_int", v))
            tooltips.append(_tr("tt_ki_int", v))

        headers.extend([
            _tr("col_ic50", v),
            _tr("col_kobs", v),
            _tr("col_ratio", v),
            _tr("col_r2_wls", v) if es_wls else _tr("col_r2", v),
            _tr("col_rmse", v),
            _tr("col_shapiro", v),
        ])
        tooltips.extend([
            _tr("tt_ic50", v),
            "",
            _tr("tt_ratio", v),
            "",
            "",
            "",
        ])

        tr_w.setColumnCount(len(headers))
        tr_w.setHorizontalHeaderLabels(headers)
        for idx_h, tt in enumerate(tooltips):
            h_item = tr_w.horizontalHeaderItem(idx_h)
            if h_item is not None and tt:
                h_item.setToolTip(tt)

        tr_w.verticalHeader().setVisible(False)
        tr_w.setRowCount(len(resultados))

        color_alerta = QColor(p["alerta_bg"])
        color_nan = QColor(p["nan_bg"])

        for fila, cond in enumerate(resultados):
            if cond.get("failed", False):
                msg_f = _tr("fila_fallida", v)
                datos_fallo = [cond.get("name", f"#{fila + 1}")] + [msg_f] * (len(headers) - 1)
                for col, txt in enumerate(datos_fallo):
                    it = QTableWidgetItem(txt)
                    it.setBackground(color_alerta)
                    tr_w.setItem(fila, col, it)
                continue

            ki_str = _formatear_valor_con_ci(cond.get("K_val", np.nan), cond.get("K_ci_95"))
            v0_str = _formatear_valor_con_ci(cond.get("Vmax", np.nan), cond.get("Vmax_ci_95"))
            ic50_str = _formatear_valor_con_ci(
                cond.get("IC50_morrison", np.nan), cond.get("IC50_ci_95")
            )

            et_u = cond.get("Et_usado", getattr(v, "Et_val", None))
            kobs_val = (cond["Vmax"] / et_u) if (et_u and et_u > 0 and _es_finito(cond.get("Vmax"))) else np.nan
            kobs_str = f"{kobs_val:.4g}" if _es_finito(kobs_val) else None

            ratio_val = cond.get("razon_et_ki", np.nan)
            ratio_str = f"{ratio_val:.3g}" if _es_finito(ratio_val) else None

            r2_val = cond.get("R2", np.nan)
            r2_str = f"{r2_val:.4f}" if _es_finito(r2_val) else None

            rmse_val = cond.get("RMSE", np.nan)
            rmse_str = f"{rmse_val:.4g}" if _es_finito(rmse_val) else None

            p_val = cond.get("Shapiro_p", np.nan)
            falla_norm = False
            if _es_finito(p_val):
                p_str = f"{p_val:.3f}"
                if p_val < 0.05:
                    p_str += " *"
                    falla_norm = True
            else:
                p_str = None

            fila_celdas = [cond.get("name", ""), ki_str, v0_str]
            if mostrar_ki_int:
                ki_int_s = _formatear_valor_con_ci(
                    cond.get("Ki_intrinseca", np.nan), cond.get("Ki_intrinseca_ci_95")
                )
                fila_celdas.append(ki_int_s)

            fila_celdas.extend([ic50_str, kobs_str, ratio_str, r2_str, rmse_str, p_str])

            for col, texto in enumerate(fila_celdas):
                if texto is None or texto == "—":
                    it = QTableWidgetItem("—")
                    it.setBackground(color_nan)
                else:
                    it = QTableWidgetItem(texto)
                    if col > 0:
                        it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    if col == len(fila_celdas) - 1 and falla_norm:
                        it.setBackground(color_alerta)
                tr_w.setItem(fila, col, it)

        tr_w.resizeColumnsToContents()

    # -----------------------------------------------------------------
    # 4. GRAFICADO CIENTÍFICO DE LA CURVA Y RESIDUOS DE MORRISON
    # -----------------------------------------------------------------
    def _color_texto_lienzo_actual(self) -> tuple:
        """Detecta si el lienzo actual se está renderizando en fondo oscuro o blanco de exportación."""
        rgba = self.ventana.figura.patch.get_facecolor()
        luminancia = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
        if luminancia < 0.45:
            return ("#E6ECF5", "#FBBF24", "#F87171")
        p = _detectar_paleta_ui(self.ventana)
        if p["id"] == "sepia_calido" and rgba[0] < 0.995:
            return ("#3B3126", "#9A3412", "#DC2626")
        return ("#111827", "#D97706", "#DC2626")

    def _bandas_ic_activas(self) -> bool:
        gi = getattr(self.ventana, "gestor_incertidumbre", None)
        if gi is None:
            return False
        for attr in ("mostrar_ic95", "mostrar_bandas_ic", "bandas_ic_activas"):
            val = getattr(gi, attr, None)
            if isinstance(val, bool):
                return val
        act = getattr(gi, "act_bandas_ic", None)
        if act is not None and hasattr(act, "isChecked"):
            return bool(act.isChecked())
        return False

    def _dibujar_curva_morrison(self):
        v = self.ventana
        ax = v.ax
        fg_col, et_col, warn_col = self._color_texto_lienzo_actual()

        u_i = self._obtener_simbolo_unidad("i") or self._obtener_simbolo_unidad("s")
        u_v = self._obtener_simbolo_unidad("v")
        suf_i = f" ({u_i})" if u_i else ""
        suf_v = f" ({u_v})" if u_v else ""
        suf_et = f" {u_i}" if u_i else ""

        et_plot = getattr(v, "Et_val", None)
        for c in v.resultados_cineticos:
            if not c.get("failed", False) and _es_finito(c.get("Et_usado")):
                et_plot = c["Et_usado"]
                break
        et_num = float(et_plot) if (_es_finito(et_plot) and et_plot > 0) else 1.0

        ax.set_title(
            _tr("tit_plot_morrison", v, et=et_num, u=suf_et),
            fontsize=11,
            fontweight="bold",
            color=fg_col,
        )
        ax.set_xlabel(_tr("ax_x_morrison", v, u=suf_i), fontsize=10, color=fg_col)
        ax.set_ylabel(_tr("ax_y_morrison", v, u=suf_v), fontsize=10, color=fg_col)

        ax.xaxis.set_major_formatter(
            ticker.FuncFormatter(lambda x, pos: "0" if np.isclose(x, 0) else f"{x:g}")
        )
        ax.yaxis.set_major_formatter(
            ticker.FuncFormatter(lambda y, pos: "" if np.isclose(y, 0) else f"{y:g}")
        )

        lw = getattr(v, "_grosor_plot", 2.0)
        ms = getattr(v, "_markersize_plot", 6)
        dibujar_bandas = self._bandas_ic_activas()

        curvas_validas = [c for c in v.resultados_cineticos if not c.get("failed", False)]
        max_x_global = max(
            [float(np.max(c["S"])) for c in curvas_validas] + [et_num * 1.2]
        )

        advertencia_emitida = False
        modo_bw = getattr(v, "modo_grafico", "color") == "bw"

        for idx, cond in enumerate(v.resultados_cineticos):
            if cond.get("failed", False):
                continue
            color = v.colores[idx % len(v.colores)]
            marcador = v.marcadores[idx % len(v.marcadores)]

            mascara = (cond["S"] >= 0.0) & (cond["v"] > 0.0)
            I_exp = cond["S"][mascara]
            v_exp = cond["v"][mascara]
            if len(I_exp) == 0:
                continue

            ax.plot(I_exp, v_exp, marcador, color=color, markersize=ms, label=cond["name"])

            x_tope = max(float(np.max(I_exp)) * 1.15, et_num * 1.2)
            I_teo = np.linspace(0.0, x_tope, 240)
            et_c = float(cond.get("Et_usado", et_num))
            v0_c = float(cond["Vmax"])
            ki_c = float(cond["K_val"])

            v_teo = evaluar_morrison(I_teo, et_c, v0_c, ki_c)
            ax.plot(I_teo, v_teo, "-", color=color, linewidth=lw)

            # Banda de confianza al 95 % exacta (método delta analítico + t-Student)
            cov_m = cond.get("_morrison_covar")
            t_c = cond.get("t_crit_95", np.nan)
            if dibujar_bandas and cov_m is not None and _es_finito(t_c):
                J = jacobiano_morrison(I_teo, et_c, v0_c, ki_c)
                var_pred = np.einsum("ni,ij,nj->n", J, cov_m, J)
                se_pred = np.sqrt(np.maximum(var_pred, 0.0))
                banda_inf = np.maximum(v_teo - t_c * se_pred, 0.0)
                banda_sup = v_teo + t_c * se_pred
                ax.fill_between(I_teo, banda_inf, banda_sup, color=color, alpha=0.16)

            # Tangente inicial estequiométrica si solo hay 1 curva y [E]t / Ki_app >= 3
            ratio_c = cond.get("razon_et_ki", 0.0)
            if len(curvas_validas) == 1 and _es_finito(ratio_c) and ratio_c >= 3.0:
                x_tang = np.array([0.0, et_c])
                y_tang = np.array([v0_c, 0.0])
                ax.plot(
                    x_tang,
                    y_tang,
                    ":",
                    color="dimgray" if modo_bw else et_col,
                    linewidth=1.3,
                    alpha=0.85,
                    label=_tr("lbl_tangente", v),
                )

            # Alerta diagnóstica si se cae en el límite de titulación estequiométrica (> 100)
            if (not advertencia_emitida) and _es_finito(ratio_c) and ratio_c > 100.0:
                advertencia_emitida = True
                ax.set_title(ax.get_title(), pad=20, color=fg_col)
                ax.text(
                    0.5,
                    1.02,
                    _tr("warn_estequiometrico", v, ratio=ratio_c, nom=cond["name"]),
                    color=warn_col,
                    fontsize=8.5,
                    ha="center",
                    va="bottom",
                    transform=ax.transAxes,
                )

        # Marcador vertical sutil de equivalencia enzimática [I]t = [E]t
        if et_num <= max_x_global * 1.15:
            ax.axvline(
                et_num,
                color="gray" if modo_bw else et_col,
                linestyle="--",
                linewidth=1.2,
                alpha=0.75,
                label=_tr("lbl_linea_et", v, et=et_num),
            )

        ax.set_xlim(left=0.0)
        ax.set_ylim(bottom=0.0)
        ax.spines["left"].set_position("zero")
        ax.spines["bottom"].set_position("zero")
        ax.spines["right"].set_color("none")
        ax.spines["top"].set_color("none")

    def _dibujar_residuos_morrison(self):
        v = self.ventana
        ax = v.ax
        fg_col, _, _ = self._color_texto_lienzo_actual()

        u_i = self._obtener_simbolo_unidad("i") or self._obtener_simbolo_unidad("s")
        suf_i = f" ({u_i})" if u_i else ""

        ax.set_title(_tr("tit_plot_residuos", v), fontsize=11, fontweight="bold", color=fg_col)
        ax.set_xlabel(_tr("ax_x_morrison", v, u=suf_i), fontsize=10, color=fg_col)
        ax.set_ylabel(_tr("ax_y_residuos", v), fontsize=10, labelpad=6, color=fg_col)
        ax.axhline(0.0, color=fg_col, linestyle="--", linewidth=1.0, alpha=0.75)

        v.figura.subplots_adjust(left=0.16)
        lw = getattr(v, "_grosor_plot", 2.0)
        ms = getattr(v, "_markersize_plot", 6)

        for idx, cond in enumerate(v.resultados_cineticos):
            if cond.get("failed", False):
                continue
            color = v.colores[idx % len(v.colores)]
            marcador = v.marcadores[idx % len(v.marcadores)]

            mascara = (cond["S"] >= 0.0) & (cond["v"] > 0.0)
            I_exp = cond["S"][mascara]
            v_exp = cond["v"][mascara]
            if len(I_exp) == 0:
                continue

            et_c = float(cond.get("Et_usado", getattr(v, "Et_val", 1.0) or 1.0))
            v_calc = evaluar_morrison(I_exp, et_c, float(cond["Vmax"]), float(cond["K_val"]))
            residuos = v_exp - v_calc

            ax.plot(I_exp, residuos, marcador, color=color, markersize=ms, label=cond["name"])

            orden = np.argsort(I_exp, kind="stable")
            ax.plot(
                I_exp[orden], residuos[orden],
                "-", color=color, alpha=0.3, linewidth=lw
            )

        ax.spines["left"].set_position("zero")
        ax.spines["bottom"].set_position(("outward", 0))
        ax.spines["right"].set_color("none")
        ax.spines["top"].set_color("none")

    # -----------------------------------------------------------------
    # 5. EXPORTACIONES: EXCEL, CSV, STRENDA XML Y REPORTE PDF DE 2 PÁG.
    # -----------------------------------------------------------------
    def _exportar_proyecto_modo_morrison(self):
        v = self.ventana
        filtros = (
            "KineticCU Project (*.kcu);;Excel Workbook (*.xlsx);;"
            "Comma Separated Values (*.csv);;EnzymeML / STRENDA (*.xml)"
        )
        ruta, filtro_sel = QFileDialog.getSaveFileName(v, "Save / Export", "", filtros)
        if not ruta:
            return

        try:
            # 1. Proyecto nativo .kcu
            if "kcu" in filtro_sel.lower() or ruta.lower().endswith(".kcu"):
                gp = getattr(v, "gestor_proyectos", None)
                if gp is not None and hasattr(gp, "guardar_en_ruta"):
                    gp.guardar_en_ruta(ruta)
                    return

                estado_sesion = {
                    "columnas": [
                        v.tabla_datos.horizontalHeaderItem(c).text()
                        for c in range(v.tabla_datos.columnCount())
                    ],
                    "datos": [
                        [
                            v.tabla_datos.item(r, c).text() if v.tabla_datos.item(r, c) else ""
                            for c in range(v.tabla_datos.columnCount())
                        ]
                        for r in range(v.tabla_datos.rowCount())
                    ],
                    "configuracion": {
                        "modelo_idx": v.combo_modelos.currentIndex(),
                        "ponderacion": v.chk_ponderacion.isChecked(),
                        "et_texto": v.input_et.text(),
                        "calculado": len(v.resultados_cineticos) > 0,
                        "morrison_ki_config": dict(self.config_ki_intrinseca),
                    },
                }
                with open(ruta, "w", encoding="utf-8") as f:
                    json.dump(estado_sesion, f, indent=4, ensure_ascii=False)
                v._proyecto_modificado = False
                QMessageBox.information(v, "KineticCU", _tr("exp_guardado_kcu", v))
                return

            if not v.resultados_cineticos:
                QMessageBox.warning(v, "KineticCU", _tr("exp_sin_resultados", v))
                return

            nombre_modelo = _tr("nombre_modelo_reporte", v)
            tratamiento = (
                "Weighted Least Squares (WLS, 1/v²)"
                if v.chk_ponderacion.isChecked()
                else "Ordinary Least Squares (OLS)"
            )
            et_str = v.input_et.text().strip() or str(getattr(v, "Et_val", ""))

            # 2. EnzymeML / STRENDA (.xml)
            if "xml" in filtro_sel.lower() or ruta.lower().endswith(".xml"):
                mod_main = sys.modules.get(v.__class__.__module__)
                cls_dlg = getattr(mod_main, "DialogoMetadatosSTRENDA", None)
                meta = {"enzima": "Enzyme", "temp": "298 K", "ph": "7.4", "buffer": "Buffer"}
                if cls_dlg is not None:
                    dlg = cls_dlg(v)
                    if not dlg.exec():
                        return
                    meta = dlg.obtener_datos()

                root = ET.Element("EnzymeML", version="1.0", generatedBy="KineticCU v2.0 (Python)")
                cond_xml = ET.SubElement(root, "ExperimentalConditions")
                ET.SubElement(cond_xml, "Enzyme", identity=meta["enzima"], totalActiveConcentration=et_str)
                ET.SubElement(cond_xml, "Temperature", value=meta["temp"])
                ET.SubElement(cond_xml, "pH", value=meta["ph"])
                ET.SubElement(cond_xml, "Buffer", value=meta["buffer"])

                stat_xml = ET.SubElement(root, "StatisticalTreatment")
                ET.SubElement(stat_xml, "Model", name=nombre_modelo)
                ET.SubElement(stat_xml, "Algorithm", name=tratamiento)
                ET.SubElement(stat_xml, "ConfidenceIntervalMethod", value="Exact Student-t 95% (df = n - 2)")

                params_xml = ET.SubElement(root, "KineticParameters")
                for c in v.resultados_cineticos:
                    if c.get("failed", False):
                        continue
                    c_elem = ET.SubElement(params_xml, "Condition", name=c["name"])

                    def _add_param_xml(nom_p, val_p, ci_p):
                        if not _es_finito(val_p):
                            return
                        atrs = {"name": nom_p, "value": f"{val_p:.6g}"}
                        if ci_p is not None and _es_finito(ci_p[0]) and _es_finito(ci_p[1]):
                            atrs["lowerCI95"] = f"{ci_p[0]:.6g}"
                            atrs["upperCI95"] = f"{ci_p[1]:.6g}"
                        ET.SubElement(c_elem, "Parameter", **atrs)

                    _add_param_xml("Ki_app", c.get("K_val"), c.get("K_ci_95"))
                    _add_param_xml("v0", c.get("Vmax"), c.get("Vmax_ci_95"))
                    if self.config_ki_intrinseca.get("activa", False):
                        _add_param_xml("Ki_intrinsic", c.get("Ki_intrinseca"), c.get("Ki_intrinseca_ci_95"))
                    _add_param_xml("IC50_Morrison", c.get("IC50_morrison"), c.get("IC50_ci_95"))
                    if _es_finito(c.get("razon_et_ki")):
                        ET.SubElement(c_elem, "Parameter", name="Et_over_Ki_app", value=f"{c['razon_et_ki']:.4g}")
                    if _es_finito(c.get("R2")):
                        ET.SubElement(c_elem, "GoodnessOfFit", metric="R2", value=f"{c['R2']:.6f}")
                    if _es_finito(c.get("RMSE")):
                        ET.SubElement(c_elem, "GoodnessOfFit", metric="RMSE", value=f"{c['RMSE']:.6g}")
                    if _es_finito(c.get("Shapiro_p")):
                        ET.SubElement(c_elem, "GoodnessOfFit", metric="Shapiro_p", value=f"{c['Shapiro_p']:.4f}")

                raw_xml = ET.SubElement(root, "ExperimentalData")
                for c in v.resultados_cineticos:
                    ds_elem = ET.SubElement(raw_xml, "DataSet", condition=c["name"])
                    for x_v, y_v in zip(c["S"], c["v"]):
                        ET.SubElement(ds_elem, "DataPoint", I_total=f"{x_v:.6g}", v=f"{y_v:.6g}")

                ET.indent(root, space="    ", level=0)
                if not ruta.lower().endswith(".xml"):
                    ruta += ".xml"
                ET.ElementTree(root).write(ruta, encoding="utf-8", xml_declaration=True)
                self._marcar_proyecto_limpio()
                QMessageBox.information(v, "STRENDA Export", _tr("exp_exito_xml", v, ruta=ruta))
                return

            # 3. Excel (.xlsx) y CSV (.csv)
            cols_res = [
                v.tabla_resultados.horizontalHeaderItem(i).text()
                for i in range(v.tabla_resultados.columnCount())
            ]
            datos_res = [
                [
                    v.tabla_resultados.item(r, c).text() if v.tabla_resultados.item(r, c) else ""
                    for c in range(v.tabla_resultados.columnCount())
                ]
                for r in range(v.tabla_resultados.rowCount())
            ]
            df_resultados = pd.DataFrame(datos_res, columns=cols_res)

            cols_raw = [
                v.tabla_datos.horizontalHeaderItem(i).text()
                for i in range(v.tabla_datos.columnCount())
            ]
            datos_raw = []
            for r in range(v.tabla_datos.rowCount()):
                fila_d = []
                for c in range(v.tabla_datos.columnCount()):
                    it = v.tabla_datos.item(r, c)
                    try:
                        fila_d.append(float(it.text().replace(",", ".")) if it and it.text().strip() else None)
                    except ValueError:
                        fila_d.append(None)
                datos_raw.append(fila_d)
            df_raw = pd.DataFrame(datos_raw, columns=cols_raw).dropna(how="all")

            filas_meta = [
                ("Biological Model", nombre_modelo),
                ("Statistical Treatment", tratamiento),
                ("Total Active Enzyme [E]t", et_str),
            ]
            if self.config_ki_intrinseca.get("activa", False):
                cfg_k = self.config_ki_intrinseca
                filas_meta.append((
                    "Intrinsic Ki Conversion",
                    f"{cfg_k['mecanismo']} ([S]={cfg_k['S']:g}, Km={cfg_k['Km']:g})",
                ))
            df_metadatos = pd.DataFrame(filas_meta, columns=["STRENDA METADATA", "DESCRIPTION"])

            if "xlsx" in filtro_sel.lower() or ruta.lower().endswith(".xlsx"):
                if not ruta.lower().endswith(".xlsx"):
                    ruta += ".xlsx"
                with pd.ExcelWriter(ruta, engine="openpyxl") as writer:
                    df_metadatos.to_excel(writer, sheet_name="Morrison_Results", index=False, startrow=0)
                    df_resultados.to_excel(
                        writer, sheet_name="Morrison_Results", index=False, startrow=len(filas_meta) + 2
                    )
                    df_raw.to_excel(writer, sheet_name="Raw_Data", index=False)
                self._marcar_proyecto_limpio()
                QMessageBox.information(v, "KineticCU", _tr("exp_exito_xlsx", v, ruta=ruta))
            else:
                if not ruta.lower().endswith(".csv"):
                    ruta += ".csv"
                with open(ruta, "w", encoding="utf-8-sig") as f:
                    f.write("--- STRENDA METADATA ---\n")
                df_metadatos.to_csv(ruta, mode="a", index=False)
                with open(ruta, "a", encoding="utf-8-sig") as f:
                    f.write("\n--- MORRISON TIGHT-BINDING PARAMETERS ---\n")
                df_resultados.to_csv(ruta, mode="a", index=False)
                with open(ruta, "a", encoding="utf-8-sig") as f:
                    f.write("\n--- EXPERIMENTAL RAW DATA ---\n")
                df_raw.to_csv(ruta, mode="a", index=False)
                self._marcar_proyecto_limpio()
                QMessageBox.information(v, "KineticCU", _tr("exp_exito_csv", v, ruta=ruta))

        except PermissionError:
            QMessageBox.warning(v, "KineticCU", _tr("exp_archivo_abierto", v))
        except Exception as e:
            QMessageBox.critical(v, "KineticCU", str(e))

    def _marcar_proyecto_limpio(self):
        self.ventana._proyecto_modificado = False
        gp = getattr(self.ventana, "gestor_proyectos", None)
        if gp is not None and hasattr(gp, "marcar_modificado"):
            gp.marcar_modificado(False)

    def _parchear_worker_pdf(self):
        """
        Parchea WorkerPDF.run para que cuando tipo_modelo == 3 genere el reporte PDF
        de 2 páginas de Morrison a 300 DPI sin errores de índice ni pérdida de [I]t = 0.
        """
        mod_main = sys.modules.get(self.ventana.__class__.__module__)
        cls_pdf = getattr(mod_main, "WorkerPDF", None) if mod_main else None
        if cls_pdf is None or getattr(cls_pdf, "_morrison_patched", False):
            return

        orig_run = cls_pdf.run
        gestor_ref = self

        def _run_pdf_con_morrison(worker_self):
            if worker_self.data.get("tipo_modelo") != GestorMorrisonKCU.INDICE_MORRISON:
                return orig_run(worker_self)
            try:
                gestor_ref._generar_pdf_morrison(worker_self.data)
                worker_self.exito.emit(worker_self.data["ruta"])
            except Exception as e:
                worker_self.error.emit(str(e))

        cls_pdf.run = _run_pdf_con_morrison
        cls_pdf._morrison_patched = True

    def _generar_pdf_morrison(self, data: dict):
        import textwrap

        es_en = _detectar_idioma(self.ventana) == "en"
        with PdfPages(data["ruta"]) as pdf:
            # --- PÁGINA 1: DATOS CRUDOS + GRÁFICA DE MORRISON ---
            fig1 = Figure(figsize=(8.27, 11.69), dpi=300)
            fig1.text(
                0.5,
                0.95,
                "KineticCU v2.0 — Morrison Tight-Binding Report"
                if es_en else "KineticCU v2.0 — Reporte Tight-Binding de Morrison",
                ha="center",
                fontsize=15,
                fontweight="bold",
            )
            fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            fig1.text(0.5, 0.92, f"{'Generated on' if es_en else 'Generado el'}: {fecha}", ha="center", fontsize=9.5, color="gray")

            datos_raw = [f for f in data["datos_raw"] if any(c.strip() for c in f)]
            ax_tab = fig1.add_axes([0.10, 0.55, 0.80, 0.32])
            ax_tab.axis("off")
            ax_tab.set_title(
                "Experimental Titration Data ([I]t vs v)" if es_en else "Datos Experimentales de Titulación ([I]t vs v)",
                fontweight="bold",
            )
            if datos_raw:
                tabla = ax_tab.table(
                    cellText=datos_raw,
                    colLabels=data["cols_raw"],
                    loc="center",
                    cellLoc="center",
                )
                tabla.auto_set_font_size(False)
                tabla.set_fontsize(8)
                tabla.scale(1, 1.3)

            fig1.text(
                0.12,
                0.50,
                f"{'Active Enzyme Concentration' if es_en else 'Concentración de Enzima Activa'} [E]t = {data['et_texto']}",
                fontsize=10,
                style="italic",
                color="darkred",
            )

            ax_pdf = fig1.add_axes([0.15, 0.14, 0.72, 0.31])
            rb = data.get("rb_checked", "mm")
            et_pdf = 1.0
            for c in data["resultados_cineticos"]:
                if not c.get("failed", False) and _es_finito(c.get("Et_usado")):
                    et_pdf = float(c["Et_usado"])
                    break

            for idx, cond in enumerate(data["resultados_cineticos"]):
                if cond.get("failed", False):
                    continue
                col = data["colores"][idx % len(data["colores"])]
                mk = data["marcadores"][idx % len(data["marcadores"])]
                mask = (cond["S"] >= 0.0) & (cond["v"] > 0.0)
                I_f = cond["S"][mask]
                v_f = cond["v"][mask]
                if len(I_f) == 0:
                    continue

                et_c = float(cond.get("Et_usado", et_pdf))
                if rb == "residuos":
                    v_pred = evaluar_morrison(I_f, et_c, float(cond["Vmax"]), float(cond["K_val"]))
                    res_v = v_f - v_pred
                    ax_pdf.plot(I_f, res_v, mk, color=col, markersize=6, label=cond["name"])

                    orden = np.argsort(I_f, kind="stable")
                    ax_pdf.plot(
                        I_f[orden], res_v[orden],
                        "-", color=col, alpha=0.35
                    )
                else:
                    I_teo = np.linspace(0.0, max(float(np.max(I_f)) * 1.15, et_c * 1.2), 200)
                    v_teo = evaluar_morrison(I_teo, et_c, float(cond["Vmax"]), float(cond["K_val"]))
                    ax_pdf.plot(I_f, v_f, mk, color=col, markersize=6, label=cond["name"])
                    ax_pdf.plot(I_teo, v_teo, "-", color=col, linewidth=1.6)

            if rb == "residuos":
                ax_pdf.axhline(0.0, color="black", linestyle="--", linewidth=0.9)
                ax_pdf.set_title("Morrison Residuals Plot" if es_en else "Residuos de Morrison", fontweight="bold")
                ax_pdf.set_xlabel("[I]t")
                ax_pdf.set_ylabel("Residual" if es_en else "Residuo")
            else:
                ax_pdf.axvline(et_pdf, color="#D97706", linestyle="--", linewidth=1.1, label=f"[E]t = {et_pdf:g}")
                ax_pdf.set_xlim(left=0.0)
                ax_pdf.set_ylim(bottom=0.0)
                ax_pdf.set_title(
                    "Morrison Tight-Binding Curve" if es_en else "Curva Cuadrática de Morrison",
                    fontweight="bold",
                )
                ax_pdf.set_xlabel("[I]t")
                ax_pdf.set_ylabel("vᵢ")

            ax_pdf.spines["right"].set_color("none")
            ax_pdf.spines["top"].set_color("none")
            ax_pdf.grid(True, linestyle="--", alpha=0.45)
            ax_pdf.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=3, fontsize=8, frameon=False)
            pdf.savefig(fig1)

            # --- PÁGINA 2: TABLA DE PARÁMETROS DE MORRISON + INTERPRETACIÓN ---
            fig2 = Figure(figsize=(8.27, 11.69), dpi=300)
            peso_str = (
                "Weighted Least Squares (WLS, 1/v²)"
                if data["ponderacion"] else "Ordinary Least Squares (OLS)"
            )
            fig2.text(
                0.05,
                0.92,
                "1. Morrison Tight-Binding Kinetic Parameters (Exact Student-t 95% CI)"
                if es_en else "1. Parámetros Cinéticos Tight-Binding de Morrison (IC 95 % t-Student)",
                fontweight="bold",
                fontsize=12,
            )
            fig2.text(
                0.05,
                0.89,
                f"{'Model' if es_en else 'Modelo'}: {_tr('nombre_modelo_reporte', self.ventana)}   |   [E]t = {data['et_texto']}",
                fontsize=10,
            )
            fig2.text(
                0.05,
                0.87,
                f"{'Statistical Treatment' if es_en else 'Tratamiento Estadístico'}: {peso_str}",
                fontsize=10,
            )

            ax_res = fig2.add_axes([0.02, 0.62, 0.96, 0.22])
            ax_res.axis("off")
            if data["datos_res"]:
                filas_res = [
                    [textwrap.fill(str(fila[0]), width=16)] + list(fila[1:])
                    if fila else []
                    for fila in data["datos_res"]
                ]

                tabla_r = ax_res.table(
                    cellText=filas_res,
                    colLabels=data["cols_res"],
                    loc="center",
                    cellLoc="center",
                )
                tabla_r.auto_set_font_size(False)
                tabla_r.set_fontsize(7.2)
                tabla_r.scale(1, 2.4)

            lineas_bioq = []
            for c in data["resultados_cineticos"]:
                if c.get("failed", False):
                    continue
                rat = c.get("razon_et_ki", np.nan)
                if rat < 0.01:
                    reg = "Classical non-depleting regime ([E]t << Ki_app)" if es_en else "Régimen clásico sin agotamiento ([E]t << Ki_app)"
                elif rat <= 100.0:
                    reg = "True Tight-Binding regime (optimal for Morrison)" if es_en else "Régimen Tight-Binding genuino (óptimo para Morrison)"
                else:
                    reg = "Near-stoichiometric limit ([E]t/Ki_app > 100)" if es_en else "Límite casi estequiométrico ([E]t/Ki_app > 100)"
                lineas_bioq.append(
                    f"► {c['name']}: Ki_app = {c['K_val']:.4g} | IC50 = {c['IC50_morrison']:.4g} | [E]t/Ki_app = {rat:.3g} → {reg}"
                )

            fig2.text(
                0.05,
                0.55,
                "2. Biochemical Depletion Regime Summary" if es_en else "2. Interpretación del Régimen de Agotamiento Enzimático",
                fontweight="bold",
                fontsize=12,
            )
            fig2.text(
                0.05,
                0.51,
                "\n\n".join(
                    textwrap.fill(
                        linea, width=76, subsequent_indent="   "
                    )
                    for linea in lineas_bioq
                ) if lineas_bioq else "—",
                va="top",
                fontsize=9.5,
                family="monospace",
            )
            pdf.savefig(fig2)
            plt.close(fig1)
            plt.close(fig2)

    # -----------------------------------------------------------------
    # 6. DATASET INTEGRADO DE 1 CLIC Y PERSISTENCIA .KCU
    # -----------------------------------------------------------------
    def cargar_ejemplo_morrison(self, confirmar: bool = True) -> bool:
        v = self.ventana
        td = v.tabla_datos
        hay_datos = any(
            td.item(r, c) and td.item(r, c).text().strip()
            for r in range(td.rowCount())
            for c in range(td.columnCount())
        )
        if confirmar and hay_datos:
            resp = QMessageBox.question(
                v,
                _tr("dlg_confirm_ej_tit", v),
                _tr("dlg_confirm_ej_txt", v),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if resp != QMessageBox.StandardButton.Yes:
                return False

        if hasattr(v, "guardar_estado_deshacer"):
            v.guardar_estado_deshacer()

        es_en = _detectar_idioma(v) == "en"
        cols = DATOS_EJEMPLO_MORRISON["columnas_en"] if es_en else DATOS_EJEMPLO_MORRISON["columnas"]
        filas = DATOS_EJEMPLO_MORRISON["filas"]

        # Si gestor_incertidumbre estaba en modo réplicas, desactivarlo limpiamente para la demo
        gi = getattr(v, "gestor_incertidumbre", None)
        if gi is not None and getattr(gi, "modo_replicas_activo", False):
            act_rep = getattr(gi, "act_modo_replicas", None)
            if act_rep is not None and act_rep.isChecked():
                act_rep.setChecked(False)

        td.blockSignals(True)
        td.clear()
        td.setColumnCount(len(cols))
        td.setRowCount(len(filas))
        td.setHorizontalHeaderLabels(list(cols))
        for r, fila in enumerate(filas):
            for c, val in enumerate(fila):
                td.setItem(r, c, QTableWidgetItem(val))
        td.blockSignals(False)

        v.input_et.setText(DATOS_EJEMPLO_MORRISON["et_texto"])
        self._asegurar_item_combo_morrison()
        v.combo_modelos.blockSignals(True)
        v.combo_modelos.setCurrentIndex(self.INDICE_MORRISON)
        v.combo_modelos.blockSignals(False)

        self._actualizar_indicadores_modo_morrison()

        gp = getattr(v, "gestor_proyectos", None)
        if gp is not None:
            gp.ruta_proyecto_actual = None
            gp.marcar_modificado(True)
        else:
            v._proyecto_modificado = True

        v.validar_estado_boton_calcular()
        if v.btn_calcular.isEnabled():
            v.ejecutar_calculo()

        sb = getattr(v, "statusbar", None)
        if sb is not None:
            sb.showMessage(_tr("msg_ejemplo_cargado", v), 5500)
        return True

    def _integrar_persistencia_proyectos(self):
        orig_nuevo_v = getattr(self.ventana, "nuevo_proyecto", None)
        if callable(orig_nuevo_v):
            def _nuevo_ventana_env(*a, **kw):
                r = orig_nuevo_v(*a, **kw)
                if r is True:
                    self._asegurar_item_combo_morrison()
                    self.ventana.combo_modelos.setEnabled(True)
                    self._actualizar_indicadores_modo_morrison()
                return r

            self.ventana.nuevo_proyecto = _nuevo_ventana_env

        gp = getattr(self.ventana, "gestor_proyectos", None)
        act_nv = getattr(self.ventana, "action_nuevo", None)
        if act_nv is not None:
            try:
                act_nv.triggered.disconnect()
            except Exception:
                pass

            if gp is not None:
                act_nv.triggered.connect(
                    lambda _checked=False: gp.accion_nuevo_proyecto()
                )
            elif callable(orig_nuevo_v):
                act_nv.triggered.connect(
                    lambda _checked=False: self.ventana.nuevo_proyecto()
                )

        if gp is None:
            orig_imp_v = getattr(self.ventana, "importar_proyecto_kcu", None)
            if callable(orig_imp_v):
                def _imp_ventana_env(*a, **kw):
                    self._asegurar_item_combo_morrison()
                    return orig_imp_v(*a, **kw)
                self.ventana.importar_proyecto_kcu = _imp_ventana_env
            return

        orig_build = gp.construir_diccionario_kcu

        def _build_con_morrison(*a, **kw):
            payload = orig_build(*a, **kw)
            cfg = payload.setdefault("configuracion", {})
            cfg["morrison_ki_config"] = dict(self.config_ki_intrinseca)
            return payload

        gp.construir_diccionario_kcu = _build_con_morrison

        orig_abrir = gp.abrir_proyecto_desde_ruta

        def _preparar_carga_morrison(cfg):
            self._asegurar_item_combo_morrison()

            cfg_pre = cfg.get("morrison_ki_config")
            if isinstance(cfg_pre, dict):
                self.config_ki_intrinseca.update(cfg_pre)
            else:
                self.config_ki_intrinseca["activa"] = False

        gp._preparar_carga_morrison = _preparar_carga_morrison

        def _abrir_con_morrison(ruta: str, *a, **kw):
            config_anterior = dict(self.config_ki_intrinseca)

            try:
                ok = orig_abrir(ruta, *a, **kw)
            except Exception:
                self.config_ki_intrinseca.clear()
                self.config_ki_intrinseca.update(config_anterior)
                raise

            if ok:
                self._actualizar_indicadores_modo_morrison()
            else:
                self.config_ki_intrinseca.clear()
                self.config_ki_intrinseca.update(config_anterior)

            return ok

        gp.abrir_proyecto_desde_ruta = _abrir_con_morrison

        orig_nuevo = gp.accion_nuevo_proyecto

        def _nuevo_con_morrison(*a, **kw):
            r = orig_nuevo(*a, **kw)
            if r is True:
                self._asegurar_item_combo_morrison()
                self.ventana.combo_modelos.setEnabled(True)
                self._actualizar_indicadores_modo_morrison()
            return r

        gp.accion_nuevo_proyecto = _nuevo_con_morrison

    # -----------------------------------------------------------------
    # 7. SINCRONIZACIÓN AUTOMÁTICA DE IDIOMA (ES/EN) Y TEMAS VISUALES
    # -----------------------------------------------------------------
    def _retraducir_textos_morrison(self, restaurar_idx: int = None):
        v = self.ventana
        self._asegurar_item_combo_morrison(restaurar_idx=restaurar_idx)
        self.act_cfg_ki.setText(_tr("act_cfg_ki", v))
        self.act_ejemplo_morrison.setText(_tr("act_ejemplo_morrison", v))
        if self._btn_cfg_ki is not None:
            self._btn_cfg_ki.setText(_tr("btn_cfg_ki", v))
        self._actualizar_indicadores_modo_morrison()

        if self.es_resultado_morrison_activo() and getattr(v, "resultados_cineticos", []):
            self._poblar_tabla_resultados_morrison()
            v.actualizar_grafica()

    def _conectar_observadores_idioma_tema(self):
        v = self.ventana
        try:
            from idiomas import GestorIdioma
            for attr in ("registrar_observador", "suscribir", "agregar_listener"):
                fn = getattr(GestorIdioma, attr, None)
                if callable(fn):
                    fn(lambda *_a: self._retraducir_textos_morrison())
                    break
        except Exception:
            pass

        for nombre_m in ("cambiar_idioma", "retraducir_ui", "actualizar_textos_idioma"):
            metodo_orig = getattr(v, nombre_m, None)
            if callable(metodo_orig):
                def _crear_env_lang(fn_orig):
                    def _env(*a, **kw):
                        idx_prev = v.combo_modelos.currentIndex()
                        res = fn_orig(*a, **kw)
                        self._retraducir_textos_morrison(restaurar_idx=idx_prev)
                        return res
                    return _env
                setattr(v, nombre_m, _crear_env_lang(metodo_orig))

        for nombre_t in ("aplicar_tema", "cambiar_tema"):
            metodo_t = getattr(v, nombre_t, None)
            if callable(metodo_t):
                def _crear_env_tema(fn_orig):
                    def _env(*a, **kw):
                        v.input_et.setStyleSheet("")
                        res = fn_orig(*a, **kw)
                        self._estilo_et_base = v.input_et.styleSheet()
                        self._actualizar_indicadores_modo_morrison()
                        if self.es_resultado_morrison_activo() and getattr(v, "resultados_cineticos", []):
                            self._poblar_tabla_resultados_morrison()
                        return res
                    return _env
                setattr(v, nombre_t, _crear_env_tema(metodo_t))

        for nombre_act in ("actionEnglish", "actionEspa_ol"):
            act = getattr(v, nombre_act, None)
            if act is not None:
                act.triggered.connect(lambda *_a: QTimer.singleShot(25, self._retraducir_textos_morrison))

    def eventFilter(self, obj, event):
        if obj is self.ventana and event.type() == QEvent.Type.LanguageChange:
            idx_prev = self.ventana.combo_modelos.currentIndex()
            QTimer.singleShot(20, lambda idx=idx_prev: self._retraducir_textos_morrison(restaurar_idx=idx))
        return super().eventFilter(obj, event)