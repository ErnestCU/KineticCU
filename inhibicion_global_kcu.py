import io
import os
import re
import math
import numpy as np
import pandas as pd
from scipy import stats
from lmfit import Model

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.ticker as ticker

from PyQt6.QtCore import Qt, QObject, QEvent, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QFont, QImage, QKeySequence
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog,
    QFrame, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMessageBox,
    QProgressBar, QPushButton, QSplitter, QTabWidget, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

# =====================================================================
# DATASET DEMO MULTI-CONCENTRACIÓN (5 NIVELES DE [I]: 0, 5, 12, 25, 50)
# Inhibidor mixto-competitivo realista: Vmax=100, Km=6.0, Kic=8.0, Kiu=32.0 (α=4)
# =====================================================================
DATOS_EJEMPLO_MULTI_I = {
    "columnas": [
        "c(S)",
        "v([I] = 0)",
        "v([I] = 5)",
        "v([I] = 12)",
        "v([I] = 25)",
        "v([I] = 50)",
    ],
    "filas": [
        ["1.0", "14.27", "9.16", "6.10", "3.79", "2.17"],
        ["2.0", "24.78", "16.61", "11.25", "7.05", "4.12"],
        ["4.0", "40.06", "28.02", "19.59", "12.56", "7.41"],
        ["8.0", "56.79", "42.17", "31.01", "20.52", "12.49"],
        ["15.0", "71.66", "54.88", "42.03", "29.23", "18.40"],
        ["30.0", "83.21", "67.66", "53.41", "38.55", "24.76"],
        ["60.0", "91.22", "75.14", "60.57", "45.42", "30.25"],
    ],
}

# =====================================================================
# DICCIONARIO BILINGÜE AUTOCONTENIDO: clave -> (Español, English)
# =====================================================================
TEXTOS_IG = {
    "act_menu_global": (
        "🧪 Ajuste Global Multi-[I], IC₅₀, Dixon y Cornish-Bowden…",
        "🧪 Global Multi-[I] Fit, IC₅₀, Dixon & Cornish-Bowden…",
    ),
    "act_ejemplo_multi": (
        "🧪 Ejemplo Multi-Concentración [I] (Dixon / Cornish-Bowden)",
        "🧪 Multi-Concentration [I] Example (Dixon / Cornish-Bowden)",
    ),
    "msg_ejemplo_cargado": (
        "✓ Ejemplo multi-concentración cargado ([I] = 0, 5, 12, 25, 50). Abra «Diagnóstico de Inhibición» (Ctrl+G).",
        "✓ Multi-concentration example loaded ([I] = 0, 5, 12, 25, 50). Open 'Inhibition Diagnostics' (Ctrl+G).",
    ),
    "dlg_confirm_ej_tit": ("Cargar ejemplo Multi-[I]", "Load Multi-[I] Example"),
    "dlg_confirm_ej_txt": (
        "Se reemplazarán los datos actuales por una serie de 5 concentraciones de inhibidor "
        "([I] = 0, 5, 12, 25 y 50) ideal para ajuste global, IC₅₀, Dixon y Cornish-Bowden.\n¿Continuar?",
        "Current table data will be replaced with a 5-concentration inhibitor series "
        "([I] = 0, 5, 12, 25, 50) ideal for global fitting, IC₅₀, Dixon, and Cornish-Bowden.\nContinue?",
    ),
    "err_pocas_cols_tit": ("Datos insuficientes", "Insufficient Data"),
    "err_pocas_cols_txt": (
        "Se requieren al menos 2 curvas válidas (Control + al menos 1 condición con inhibidor) "
        "con ≥ 3 puntos positivos cada una.\n\n¿Desea cargar ahora el ejemplo integrado de 5 concentraciones [I]?",
        "At least 2 valid curves (Control + at least 1 inhibitor condition) with ≥ 3 positive points "
        "each are required.\n\nWould you like to load the built-in 5-concentration [I] example now?",
    ),
    "dlg_titulo": (
        "Ajuste Global Multi-Concentración, IC₅₀ y Diagnóstico Gráfico — KineticCU",
        "Multi-Concentration Global Fit, IC₅₀ & Graphical Diagnostics — KineticCU",
    ),
    "grp_series": (
        "1. Series experimentales y concentraciones de inhibidor [I]",
        "1. Experimental Series & Inhibitor Concentrations [I]",
    ),
    "cols_series": (
        ["Usar", "Columna / Condición", "[I]", "Puntos"],
        ["Use", "Column / Condition", "[I]", "Points"],
    ),
    "lbl_modo_analisis": ("Modo:", "Mode:"),
    "modo_global_multi": (
        "Ajuste Global Simultáneo Multi-[I] (mismo inhibidor a varias [I])",
        "Simultaneous Multi-[I] Global Fit (same inhibitor across [I] series)",
    ),
    "modo_pares": (
        "Comparación por Pares vs Control (inhibidores distintos)",
        "Pairwise Comparison vs Control (distinct inhibitors)",
    ),
    "chk_wls": ("Ponderación WLS (1/v²)", "WLS Weighting (1/v²)"),
    "btn_ejecutar": ("▶ Ejecutar Ajuste Global", "▶ Run Global Fit"),
    "btn_calculando": ("Calculando…", "Calculating…"),
    "btn_cargar_demo": ("🧪 Cargar serie demo", "🧪 Load Demo Series"),
    "grp_ranking": (
        "2. Selección de Mecanismo por AICc y Parámetros Globales (IC 95% t-Student)",
        "2. AICc Mechanism Selection & Global Parameters (Exact Student-t 95% CI)",
    ),
    "cols_modelos": (
        [
            "Mecanismo", "Peso Akaike", "AICc", "ΔAICc", "R² Global",
            "Vmax [IC 95%]", "Km [IC 95%]", "Kic [IC 95%]", "Kiu [IC 95%]", "α (Kiu/Kic)",
        ],
        [
            "Mechanism", "Akaike Weight", "AICc", "ΔAICc", "Global R²",
            "Vmax [95% CI]", "Km [95% CI]", "Kic [95% CI]", "Kiu [95% CI]", "α (Kiu/Kic)",
        ],
    ),
    "mecanismos": {
        "Competitive": ("Competitiva", "Competitive"),
        "Non-Competitive": ("No Competitiva (Pura)", "Non-Competitive (Pure)"),
        "Uncompetitive": ("Acompetitiva", "Uncompetitive"),
        "Mixed": ("Mixta (General)", "Mixed (General)"),
    },
    "banner_ganador": (
        "🏆 Mecanismo más probable: <b>{mec}</b> — Probabilidad de Akaike: <b>{peso:.1f}%</b> "
        "| R² Global = <b>{r2:.4f}</b> (N = {n} puntos, gl = {gl}) | {constantes}",
        "🏆 Most probable mechanism: <b>{mec}</b> — Akaike Probability: <b>{peso:.1f}%</b> "
        "| Global R² = <b>{r2:.4f}</b> (N = {n} points, df = {gl}) | {constantes}",
    ),
    # Panel IC50 Cheng-Prusoff
    "grp_ic50": (
        "3. Calculadora Exacta de IC₅₀ (Ecuaciones de Cheng–Prusoff)",
        "3. Exact IC₅₀ Calculator (Cheng–Prusoff Equations)",
    ),
    "lbl_s_ic50": ("Evaluar IC₅₀ a [S] =", "Evaluate IC₅₀ at [S] ="),
    "btn_s_igual_km": ("Usar [S] = Km", "Set [S] = Km"),
    "lbl_modelo_ic50": ("Mecanismo:", "Mechanism:"),
    "res_ic50_html": (
        "<b>IC₅₀([S] = {s_val}) = {ic50}</b> &nbsp;│&nbsp; {ecuacion}",
        "<b>IC₅₀([S] = {s_val}) = {ic50}</b> &nbsp;│&nbsp; {ecuacion}",
    ),
    "ic50_no_disp": ("No definido", "Undefined"),
    # Pestañas gráficas
    "tab_mm": ("📈 Global v vs [S]", "📈 Global v vs [S]"),
    "tab_dixon": ("📐 Dixon (1/v vs [I])", "📐 Dixon (1/v vs [I])"),
    "tab_cb": ("📐 Cornish-Bowden ([S]/v vs [I])", "📐 Cornish-Bowden ([S]/v vs [I])"),
    "tab_ic50": ("💊 Dosis-Respuesta IC₅₀", "💊 Dose-Response IC₅₀"),
    "tab_pares": ("📋 Resumen por Pares", "📋 Pairwise Summary"),
    # Títulos y ejes de gráficas
    "tit_mm": (
        "Ajuste Global Simultáneo — Modelo {mec} (R² = {r2:.4f})",
        "Simultaneous Global Fit — {mec} Model (R² = {r2:.4f})",
    ),
    "ax_s": ("Concentración de sustrato [S]{u}", "Substrate Concentration [S]{u}"),
    "ax_v": ("Velocidad inicial v₀{u}", "Initial Velocity v₀{u}"),
    "ax_i": ("Concentración de inhibidor [I]{u}", "Inhibitor Concentration [I]{u}"),
    "tit_dixon": (
        "Gráfico Diagnóstico de Dixon (1/v vs [I]) — {mec}",
        "Dixon Diagnostic Plot (1/v vs [I]) — {mec}",
    ),
    "sub_dixon_int": (
        "Intersección extrapolada: [I] = −Kic = −{kic:.4g}",
        "Extrapolated intersection: [I] = −Kic = −{kic:.4g}",
    ),
    "sub_dixon_par": (
        "Rectas paralelas (Kic → ∞, característico de inhibición acompetitiva)",
        "Parallel lines (Kic → ∞, diagnostic of uncompetitive inhibition)",
    ),
    "tit_cb": (
        "Gráfico de Cornish-Bowden ([S]/v vs [I]) — {mec}",
        "Cornish-Bowden Plot ([S]/v vs [I]) — {mec}",
    ),
    "sub_cb_int": (
        "Intersección extrapolada: [I] = −Kiu = −{kiu:.4g}",
        "Extrapolated intersection: [I] = −Kiu = −{kiu:.4g}",
    ),
    "sub_cb_par": (
        "Rectas paralelas (Kiu → ∞, característico de inhibición competitiva pura)",
        "Parallel lines (Kiu → ∞, diagnostic of pure competitive inhibition)",
    ),
    "tit_dr": (
        "Curvas Dosis-Respuesta (% Actividad Residual vs [I]) — {mec}",
        "Dose-Response Curves (% Remaining Activity vs [I]) — {mec}",
    ),
    "ax_pct_v": ("Actividad residual (% de v₀ sin inhibidor)", "Remaining Activity (% of uninhibited v₀)"),
    # Botones de exportación inferiores
    "btn_copiar_graf": ("📋 Copiar gráfica (300 DPI)", "📋 Copy Plot (300 DPI)"),
    "btn_guardar_graf": ("🖼 Guardar imagen…", "🖼 Export Plot…"),
    "btn_copiar_rep": ("📄 Copiar tabla/reporte", "📄 Copy Report"),
    "btn_exportar_xlsx": ("📊 Exportar Excel / CSV…", "📊 Export Excel / CSV…"),
    "btn_cerrar": ("Cerrar", "Close"),
    "msg_copiado_graf": (
        "✓ Gráfica copiada al portapapeles a 300 DPI.",
        "✓ Plot copied to clipboard at 300 DPI.",
    ),
    "msg_copiado_rep": (
        "✓ Resumen global copiado al portapapeles.",
        "✓ Global summary copied to clipboard.",
    ),
    "err_validacion_i": (
        "Seleccione al menos 2 columnas activas e incluya al menos una concentración [I] > 0 "
        "(y preferiblemente un Control con [I] = 0).",
        "Select at least 2 active columns and include at least one [I] > 0 concentration "
        "(plus a Control at [I] = 0).",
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
    par = TEXTOS_IG.get(clave)
    val = par[idx] if par is not None else clave
    if kwargs and isinstance(val, str):
        try:
            return val.format(**kwargs)
        except Exception:
            return val
    return val


def _traducir_mec(clave_mec: str, ventana=None) -> str:
    idx = 1 if _detectar_idioma(ventana) == "en" else 0
    par = TEXTOS_IG["mecanismos"].get(clave_mec)
    return par[idx] if par else clave_mec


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
            "fg_muted": "#9AA6BC", "btn_bg": "#263246", "btn_hover": "#32435E",
            "btn_primary": "#2563EB", "btn_primary_fg": "#FFFFFF",
            "banner_bg": "#15322B", "banner_fg": "#6EE7B7",
            "win_row": "#1A3B32", "fig_bg": "#1E2430", "ax_bg": "#232A38",
            "grid": "#384358",
        }
    if "sepia" in clave:
        return {
            "id": "sepia_calido", "bg_dialog": "#F6F0E4", "bg_alt": "#FAF6EE",
            "bg_bar": "#EFE6D5", "border": "#CFC0A6", "fg": "#3B3126",
            "fg_muted": "#6E5F4E", "btn_bg": "#E5D8C1", "btn_hover": "#D9C8AB",
            "btn_primary": "#8C5A2B", "btn_primary_fg": "#FFFFFF",
            "banner_bg": "#DFECDC", "banner_fg": "#204E26",
            "win_row": "#E2EEDF", "fig_bg": "#FAF6EE", "ax_bg": "#FDFBF7",
            "grid": "#D5C7AE",
        }
    return {
        "id": "claro_suave", "bg_dialog": "#F5F7FA", "bg_alt": "#FFFFFF",
        "bg_bar": "#EEF2F7", "border": "#CBD5E1", "fg": "#1E293B",
        "fg_muted": "#526075", "btn_bg": "#E2E8F0", "btn_hover": "#CBD5E1",
        "btn_primary": "#2563EB", "btn_primary_fg": "#FFFFFF",
        "banner_bg": "#DCFCE7", "banner_fg": "#166534",
        "win_row": "#ECFDF5", "fig_bg": "#FFFFFF", "ax_bg": "#FFFFFF",
        "grid": "#CBD5E1",
    }


def _es_finito(x) -> bool:
    if x is None:
        return False
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


# =====================================================================
# PARSER INTELIGENTE DE CONCENTRACIÓN [I] DESDE ENCABEZADOS DE COLUMNA
# =====================================================================
def extraer_concentracion_i_desde_nombre(nombre: str, indice_col: int) -> float:
    """
    Infiera automáticamente [I] desde nombres como:
      - 'v(Control)', 'Sin inhibidor', ' DMSO ', '[I]=0' -> 0.0
      - 'v([I] = 12.5)', 'Inh 25 µM', '5.0 nM', 'Drug (10)' -> valor numérico
      - 'v(Inhibitor 1)' (índice genérico de columna) -> serie sugerida escalonada
    """
    txt = str(nombre or "").strip()
    low = txt.lower()

    if any(p in low for p in ("control", "ctrl", "sin inh", "no inh", "vehicle", "vehículo", "blank", "blanco")):
        return 0.0

    # Caso explícito [I] = X o I = X
    m_eq = re.search(r"(?:\[i\]|\bi)\s*=\s*([0-9]+(?:[.,][0-9]+)?)", low)
    if m_eq:
        return float(m_eq.group(1).replace(",", "."))

    # Caso número seguido de unidad de concentración (5 µM, 12.5 nM, 0.5 mM, 10 uM)
    m_u = re.search(
        r"([0-9]+(?:[.,][0-9]+)?)\s*(?:µm|μm|um|nm|mm|pm|mol/l|mg/ml|µg/ml|ug/ml)\b",
        low,
    )
    if m_u:
        return float(m_u.group(1).replace(",", "."))

    # Ignorar nombres autogenerados por el botón 'Add Inhibitor': 'v(Inhibitor 1)', 'v(Inhibidor 2)'
    if re.match(r"^v?\s*\(?\s*(?:inhibitor|inhibidor|condici[oó]n|condition)\s+\d+\s*\)?$", low):
        if indice_col == 1:
            return 0.0
        escala_sugerida = [0.0, 5.0, 10.0, 25.0, 50.0, 100.0, 200.0]
        return escala_sugerida[indice_col - 1] if (indice_col - 1) < len(escala_sugerida) else float(5.0 * (2 ** (indice_col - 2)))

    # Si hay un número dentro de paréntesis ej. "Fármaco (15)" o número suelto
    nums = re.findall(r"(?<![a-zA-Z0-9_])([0-9]+(?:[.,][0-9]+)?)", txt)
    if nums:
        return float(nums[-1].replace(",", "."))

    return 0.0 if indice_col == 1 else float(5.0 * indice_col)


# =====================================================================
# MOTOR MATEMÁTICO DE AJUSTE GLOBAL MULTI-CONCENTRACIÓN + CHENG-PRUSOFF
# =====================================================================
def evaluar_superficie_inhibicion(
    S: np.ndarray, I: np.ndarray, modelo_nombre: str, vmax: float, km: float, kic: float, kiu: float
) -> np.ndarray:
    """Evalúa v(S, I) para cualquiera de los 4 mecanismos globales de inhibición reversible."""
    eps = np.finfo(float).eps
    if modelo_nombre == "Competitive":
        return (vmax * S) / (km * (1.0 + I / (kic + eps)) + S + eps)
    if modelo_nombre == "Non-Competitive":
        factor = 1.0 + I / (kic + eps)
        return (vmax * S) / ((km + S) * factor + eps)
    if modelo_nombre == "Uncompetitive":
        return (vmax * S) / (km + S * (1.0 + I / (kiu + eps)) + eps)
    # Mixed
    return (vmax * S) / (
        km * (1.0 + I / (kic + eps)) + S * (1.0 + I / (kiu + eps)) + eps
    )


def calcular_ic50_cheng_prusoff(
    S_val: float, modelo_nombre: str, km: float, kic: float, kiu: float
) -> tuple:
    """
    Calcula IC50 exacto a la concentración de sustrato S_val mediante las relaciones
    analíticas de Cheng-Prusoff y devuelve (valor_IC50, texto_ecuacion).
    """
    if S_val <= 0 or not _es_finito(km) or km <= 0:
        return (np.nan, "")

    if modelo_nombre == "Competitive":
        if not _es_finito(kic) or kic <= 0:
            return (np.nan, "")
        val = kic * (1.0 + S_val / km)
        eq = "IC₅₀ = Kic · (1 + [S] / Km)"
        return (val, eq)

    if modelo_nombre == "Non-Competitive":
        if not _es_finito(kic) or kic <= 0:
            return (np.nan, "")
        eq = "IC₅₀ = Ki  (independiente de [S])"
        return (kic, eq)

    if modelo_nombre == "Uncompetitive":
        if not _es_finito(kiu) or kiu <= 0:
            return (np.nan, "")
        val = kiu * (1.0 + km / S_val)
        eq = "IC₅₀ = Kiu · (1 + Km / [S])"
        return (val, eq)

    # Mixed
    if not (_es_finito(kic) and _es_finito(kiu) and kic > 0 and kiu > 0):
        return (np.nan, "")
    denom = (km / kic) + (S_val / kiu)
    val = ((S_val + km) / denom) if denom > 0 else np.nan
    eq = "IC₅₀ = ([S] + Km) / (Km/Kic + [S]/Kiu)"
    return (val, eq)


def ajustar_familia_global_multi_i(
    S_global: np.ndarray,
    v_global: np.ndarray,
    I_global: np.ndarray,
    usar_ponderacion: bool = False,
) -> list:
    """
    Ajusta simultáneamente toda la matriz 2D ([S], [I], v) a los 4 mecanismos globales
    devolviendo parámetros, IC 95 % exactos por t-Student, R² global, RMSE, AICc y Pesos Akaike.
    """
    S_arr = np.asarray(S_global, dtype=float)
    v_arr = np.asarray(v_global, dtype=float)
    I_arr = np.asarray(I_global, dtype=float)

    mascara = (S_arr > 0) & (v_arr > 0) & (I_arr >= 0) & np.isfinite(S_arr) & np.isfinite(v_arr) & np.isfinite(I_arr)
    S_fit = S_arr[mascara]
    v_fit = v_arr[mascara]
    I_fit = I_arr[mascara]

    n = int(len(v_fit))
    if n < 6:
        raise ValueError("At least 6 valid global data points (S > 0, v > 0, I >= 0) are required.")
    if not np.any(I_fit > 0):
        raise ValueError("At least one series must have inhibitor concentration [I] > 0.")

    # Estimadores iniciales robustos a partir de la curva de menor [I]
    i_min = float(np.min(I_fit))
    mask_base = np.isclose(I_fit, i_min)
    v_base = v_fit[mask_base]
    S_base = S_fit[mask_base]
    vmax_est = float(np.max(v_base)) * 1.15 if len(v_base) > 0 else float(np.max(v_fit)) * 1.15
    km_est = float(np.median(S_base)) if len(S_base) > 0 else float(np.median(S_fit))
    i_pos = I_fit[I_fit > 0]
    ki_est = float(np.median(i_pos)) if len(i_pos) > 0 else 1.0

    pesos_lmfit = (1.0 / np.clip(v_fit, 1e-8, None)) if usar_ponderacion else None
    LIM = 1e-10
    eps = np.finfo(float).eps

    def _fn_comp(S, I, Vmax, Km, Kic):
        return (Vmax * S) / (Km * (1.0 + I / (Kic + eps)) + S + eps)

    def _fn_nocomp(S, I, Vmax, Km, Ki):
        return (Vmax * S) / ((Km + S) * (1.0 + I / (Ki + eps)) + eps)

    def _fn_uncomp(S, I, Vmax, Km, Kiu):
        return (Vmax * S) / (Km + S * (1.0 + I / (Kiu + eps)) + eps)

    def _fn_mixed(S, I, Vmax, Km, Kic, Kiu):
        return (Vmax * S) / (Km * (1.0 + I / (Kic + eps)) + S * (1.0 + I / (Kiu + eps)) + eps)

    definiciones = [
        ("Competitive", Model(_fn_comp, independent_vars=["S", "I"]), 3),
        ("Non-Competitive", Model(_fn_nocomp, independent_vars=["S", "I"]), 3),
        ("Uncompetitive", Model(_fn_uncomp, independent_vars=["S", "I"]), 3),
        ("Mixed", Model(_fn_mixed, independent_vars=["S", "I"]), 4),
    ]

    # Precalcular denominadores de R² (OLS y WLS 1/v² estilo GraphPad Prism)
    ss_tot_ols = float(np.sum((v_fit - np.mean(v_fit)) ** 2))
    if usar_ponderacion:
        w2 = 1.0 / (np.clip(v_fit, 1e-8, None) ** 2)
        v_bar_w = float(np.sum(w2 * v_fit) / np.sum(w2))
        ss_tot_w = float(np.sum(w2 * ((v_fit - v_bar_w) ** 2)))
    else:
        w2 = None
        ss_tot_w = 0.0

    lista_modelos = []

    for nombre, mod, k in definiciones:
        if nombre == "Competitive":
            params = mod.make_params(Vmax=vmax_est, Km=km_est, Kic=ki_est)
            params["Kic"].min = LIM
        elif nombre == "Non-Competitive":
            params = mod.make_params(Vmax=vmax_est, Km=km_est, Ki=ki_est)
            params["Ki"].min = LIM
        elif nombre == "Uncompetitive":
            params = mod.make_params(Vmax=vmax_est, Km=km_est, Kiu=ki_est)
            params["Kiu"].min = LIM
        else:
            params = mod.make_params(Vmax=vmax_est, Km=km_est, Kic=ki_est, Kiu=ki_est * 2.0)
            params["Kic"].min = LIM
            params["Kiu"].min = LIM

        params["Vmax"].min = LIM
        params["Km"].min = LIM

        try:
            res = mod.fit(v_fit, params, S=S_fit, I=I_fit, weights=pesos_lmfit)
            gl = n - k
            t_crit = float(stats.t.ppf(0.975, gl)) if gl >= 1 else np.nan
            aicc = (
                float(res.aic) + (2.0 * k * (k + 1.0)) / (n - k - 1.0)
                if (n - k - 1) > 0 else float("inf")
            )

            def _extraer_p(p_obj):
                val_p = float(p_obj.value)
                err_p = float(p_obj.stderr) if (p_obj.stderr is not None and _es_finito(p_obj.stderr)) else 0.0
                if err_p > 0.0 and _es_finito(t_crit):
                    ci_p = (val_p - t_crit * err_p, val_p + t_crit * err_p)
                else:
                    ci_p = None
                return val_p, err_p, ci_p

            vmax_v, vmax_e, vmax_ci = _extraer_p(res.params["Vmax"])
            km_v, km_e, km_ci = _extraer_p(res.params["Km"])

            kic_v, kic_e, kic_ci = (np.nan, 0.0, None)
            kiu_v, kiu_e, kiu_ci = (np.nan, 0.0, None)
            alpha_val = np.nan

            if nombre == "Competitive":
                kic_v, kic_e, kic_ci = _extraer_p(res.params["Kic"])
            elif nombre == "Non-Competitive":
                kic_v, kic_e, kic_ci = _extraer_p(res.params["Ki"])
                kiu_v, kiu_e, kiu_ci = (kic_v, kic_e, kic_ci)
                alpha_val = 1.0
            elif nombre == "Uncompetitive":
                kiu_v, kiu_e, kiu_ci = _extraer_p(res.params["Kiu"])
            else:
                kic_v, kic_e, kic_ci = _extraer_p(res.params["Kic"])
                kiu_v, kiu_e, kiu_ci = _extraer_p(res.params["Kiu"])
                if kic_v > 0:
                    alpha_val = kiu_v / kic_v

            v_pred = evaluar_superficie_inhibicion(S_fit, I_fit, nombre, vmax_v, km_v, kic_v, kiu_v)
            res_raw = v_fit - v_pred
            ss_res_ols = float(np.sum(res_raw ** 2))
            rmse_ols = math.sqrt(ss_res_ols / n)

            if usar_ponderacion and w2 is not None and ss_tot_w > 0:
                ss_res_w = float(np.sum(w2 * (res_raw ** 2)))
                r2_glob = 1.0 - (ss_res_w / ss_tot_w)
            else:
                r2_glob = (1.0 - (ss_res_ols / ss_tot_ols)) if ss_tot_ols > 0 else np.nan

            if nombre == "Competitive":
                ki_resumen = f"Kic = {kic_v:.4g}"
            elif nombre == "Non-Competitive":
                ki_resumen = f"Ki = {kic_v:.4g} (α = 1)"
            elif nombre == "Uncompetitive":
                ki_resumen = f"Kiu = {kiu_v:.4g}"
            else:
                ki_resumen = f"Kic = {kic_v:.4g}, Kiu = {kiu_v:.4g} (α = {alpha_val:.3g})"

            lista_modelos.append({
                "Modelo": nombre,
                "k": k,
                "n": n,
                "gl": gl,
                "t_crit_95": t_crit,
                "AICc": aicc,
                "R2": r2_glob,
                "RMSE": rmse_ols,
                "Vmax": vmax_v, "Vmax_err": vmax_e, "Vmax_ci": vmax_ci,
                "Km": km_v, "Km_err": km_e, "Km_ci": km_ci,
                "Kic": kic_v, "Kic_err": kic_e, "Kic_ci": kic_ci,
                "Kiu": kiu_v, "Kiu_err": kiu_e, "Kiu_ci": kiu_ci,
                "alpha": alpha_val,
                "Ki_str": ki_resumen,
            })
        except Exception:
            continue

    if not lista_modelos:
        raise RuntimeError("Global nonlinear optimization did not converge for any model.")

    min_aicc = min(m["AICc"] for m in lista_modelos)
    verosim = [
        math.exp(-0.5 * (m["AICc"] - min_aicc)) if _es_finito(m["AICc"]) else 0.0
        for m in lista_modelos
    ]
    suma_v = sum(verosim) or 1.0
    for m, lk in zip(lista_modelos, verosim):
        m["Delta_AICc"] = (m["AICc"] - min_aicc) if _es_finito(m["AICc"]) else np.nan
        m["Akaike_Weight"] = (lk / suma_v) * 100.0

    lista_modelos.sort(key=lambda x: x["AICc"])
    return lista_modelos


def _fmt_param_ci(val: float, ci_tuple) -> str:
    if not _es_finito(val):
        return "—"
    if ci_tuple is None or not (_es_finito(ci_tuple[0]) and _es_finito(ci_tuple[1])):
        return f"{val:.4g} [N/A]"
    return f"{val:.4g} [{ci_tuple[0]:.4g}, {ci_tuple[1]:.4g}]"


# =====================================================================
# WORKER ASÍNCRONO PARA NO BLOQUEAR LA INTERFAZ DURANTE EL AJUSTE 2D
# =====================================================================
class WorkerInhibicionGlobal(QThread):
    exito = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, series_activas: list, usar_wls: bool, modo_pares: bool):
        super().__init__()
        self.series = series_activas
        self.usar_wls = usar_wls
        self.modo_pares = modo_pares

    def run(self):
        try:
            S_all = np.concatenate([s["S"] for s in self.series])
            v_all = np.concatenate([s["v"] for s in self.series])
            I_all = np.concatenate([np.full(len(s["S"]), s["I"], dtype=float) for s in self.series])

            ranking_global = ajustar_familia_global_multi_i(
                S_all, v_all, I_all, self.usar_wls
            )

            # Si también hay un control ([I]=0) y varias condiciones con [I]>0, calcular resumen por pares
            pares_res = []
            controles = [s for s in self.series if math.isclose(s["I"], 0.0, abs_tol=1e-12)]
            inhibidos = [s for s in self.series if s["I"] > 0.0]
            if controles and inhibidos:
                S_c = np.concatenate([c["S"] for c in controles])
                v_c = np.concatenate([c["v"] for c in controles])
                I_c = np.zeros(len(S_c), dtype=float)
                for inh in inhibidos:
                    try:
                        Sp = np.concatenate([S_c, inh["S"]])
                        vp = np.concatenate([v_c, inh["v"]])
                        Ip = np.concatenate([I_c, np.full(len(inh["S"]), inh["I"], dtype=float)])
                        rk_p = ajustar_familia_global_multi_i(Sp, vp, Ip, self.usar_wls)
                        top = rk_p[0]
                        pares_res.append({
                            "name": inh["name"],
                            "I": inh["I"],
                            "ganador": top["Modelo"],
                            "peso": top["Akaike_Weight"],
                            "R2": top["R2"],
                            "Ki_str": top["Ki_str"],
                            "Vmax": top["Vmax"],
                            "Km": top["Km"],
                        })
                    except Exception as ep:
                        pares_res.append({
                            "name": inh["name"], "I": inh["I"],
                            "ganador": "Error", "peso": 0.0, "R2": np.nan,
                            "Ki_str": str(ep), "Vmax": np.nan, "Km": np.nan,
                        })

            self.exito.emit({
                "series": self.series,
                "ranking": ranking_global,
                "pares": pares_res,
                "usar_wls": self.usar_wls,
            })
        except Exception as e:
            self.error.emit(str(e))


# =====================================================================
# VENTANA PRINCIPAL DE AJUSTE GLOBAL, IC50, DIXON Y CORNISH-BOWDEN
# =====================================================================
class DialogoInhibicionGlobalKCU(QDialog):
    """Estudio interactivo completo para el Paso B.3."""

    def __init__(self, gestor):
        super().__init__(gestor.ventana)
        self.gestor = gestor
        self.ventana = gestor.ventana
        self._paleta = _detectar_paleta_ui(self.ventana)
        self._series_crudas = self.gestor.extraer_series_tabla()
        self._resultado_actual = None
        self._modelo_idx_seleccionado = 0
        self._hilo = None

        self.setWindowTitle(_tr("dlg_titulo", self.ventana))
        self.resize(1120, 740)
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowMinimizeButtonHint
        )
        self._aplicar_estilos()
        self._construir_ui()
        self._poblar_tabla_series()

        # Ejecutar automáticamente al abrir si ya hay al menos un [I]=0 y un [I]>0 válidos
        QTimer.singleShot(80, self._auto_ejecutar_si_listo)

    def _obtener_simbolo_unidad(self, tipo: str) -> str:
        gu = getattr(self.ventana, "gestor_unidades", None)
        if gu is not None and hasattr(gu, "motor"):
            return gu.motor.simbolo(tipo, _detectar_idioma(self.ventana))
        return ""

    def _aplicar_estilos(self):
        p = self._paleta
        self.setStyleSheet(f"""
            QDialog {{ background-color: {p['bg_dialog']}; color: {p['fg']}; }}
            QGroupBox {{
                font-weight: bold; color: {p['fg']};
                border: 1px solid {p['border']}; border-radius: 6px;
                margin-top: 8px; padding-top: 10px;
            }}
            QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 5px; }}
            QLabel {{ color: {p['fg']}; font-size: 9.2pt; }}
            QTableWidget {{
                background-color: {p['bg_alt']}; alternate-background-color: {p['bg_bar']};
                color: {p['fg']}; gridline-color: {p['border']};
                border: 1px solid {p['border']}; border-radius: 5px; font-size: 8.9pt;
            }}
            QHeaderView::section {{
                background-color: {p['bg_bar']}; color: {p['fg']}; font-weight: bold;
                padding: 4px; border: 1px solid {p['border']}; font-size: 8.7pt;
            }}
            QComboBox, QDoubleSpinBox, QTextEdit {{
                background-color: {p['bg_alt']}; color: {p['fg']};
                border: 1px solid {p['border']}; border-radius: 4px;
                padding: 3px 6px; font-size: 9pt;
            }}
            QPushButton {{
                background-color: {p['btn_bg']}; color: {p['fg']};
                border: 1px solid {p['border']}; border-radius: 5px;
                padding: 5px 11px; font-weight: 500; font-size: 9pt;
            }}
            QPushButton:hover {{ background-color: {p['btn_hover']}; }}
            QTabWidget::pane {{
                border: 1px solid {p['border']}; border-radius: 5px;
                background-color: {p['bg_alt']};
            }}
            QTabBar::tab {{
                background-color: {p['bg_bar']}; color: {p['fg']};
                border: 1px solid {p['border']}; border-bottom: none;
                border-top-left-radius: 5px; border-top-right-radius: 5px;
                padding: 6px 12px; margin-right: 2px; font-weight: 600; font-size: 8.8pt;
            }}
            QTabBar::tab:selected {{
                background-color: {p['bg_alt']}; color: {p['btn_primary']};
            }}
        """)

    def _construir_ui(self):
        v = self.ventana
        p = self._paleta
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(12, 10, 12, 10)
        raiz.setSpacing(8)

        splitter = QSplitter(Qt.Orientation.Horizontal, self)

        # ---------------- PANEL IZQUIERDO: SERIES [I] + MODELOS + IC50 ----------------
        panel_izq = QWidget()
        lay_izq = QVBoxLayout(panel_izq)
        lay_izq.setContentsMargins(0, 0, 6, 0)
        lay_izq.setSpacing(8)

        # Grupo 1: Series y concentraciones [I]
        grp_s = QGroupBox(_tr("grp_series", v))
        lay_s = QVBoxLayout(grp_s)
        lay_s.setSpacing(6)

        fila_modo = QHBoxLayout()
        fila_modo.addWidget(QLabel(_tr("lbl_modo_analisis", v)))
        self.combo_modo = QComboBox()
        self.combo_modo.addItem(_tr("modo_global_multi", v), "global")
        self.combo_modo.addItem(_tr("modo_pares", v), "pares")
        self.combo_modo.currentIndexChanged.connect(self._al_cambiar_modo_vista)
        fila_modo.addWidget(self.combo_modo, 1)
        lay_s.addLayout(fila_modo)

        self.tabla_series = QTableWidget()
        self.tabla_series.setAlternatingRowColors(True)
        self.tabla_series.verticalHeader().setVisible(False)
        cols_s = list(_tr("cols_series", v))
        u_i = self._obtener_simbolo_unidad("i")
        if u_i:
            cols_s[2] = f"[I] ({u_i})"
        self.tabla_series.setColumnCount(4)
        self.tabla_series.setHorizontalHeaderLabels(cols_s)
        hdr_s = self.tabla_series.horizontalHeader()
        hdr_s.setStretchLastSection(False)
        hdr_s.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr_s.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hdr_s.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hdr_s.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tabla_series.setMaximumHeight(165)
        lay_s.addWidget(self.tabla_series)

        fila_acc = QHBoxLayout()
        self.chk_wls = QCheckBox(_tr("chk_wls", v))
        self.chk_wls.setChecked(bool(v.chk_ponderacion.isChecked()))
        self.btn_demo = QPushButton(_tr("btn_cargar_demo", v))
        self.btn_demo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_demo.clicked.connect(self._cargar_demo_desde_dialogo)

        self.btn_ejecutar = QPushButton(_tr("btn_ejecutar", v))
        self.btn_ejecutar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ejecutar.setStyleSheet(
            f"QPushButton {{ background-color: {p['btn_primary']}; color: {p['btn_primary_fg']}; "
            f"font-weight: bold; padding: 6px 14px; border-radius: 5px; }}"
        )
        self.btn_ejecutar.clicked.connect(self.ejecutar_ajuste_global)

        fila_acc.addWidget(self.chk_wls)
        fila_acc.addStretch(1)
        fila_acc.addWidget(self.btn_demo)
        fila_acc.addWidget(self.btn_ejecutar)
        lay_s.addLayout(fila_acc)
        lay_izq.addWidget(grp_s)

        # Grupo 2: Tabla comparativa AICc y parámetros globales
        grp_rk = QGroupBox(_tr("grp_ranking", v))
        lay_rk = QVBoxLayout(grp_rk)
        lay_rk.setSpacing(6)

        self.lbl_banner = QLabel()
        self.lbl_banner.setWordWrap(True)
        self.lbl_banner.setStyleSheet(
            f"background-color: {p['banner_bg']}; color: {p['banner_fg']}; "
            f"border: 1px solid {p['border']}; border-radius: 5px; padding: 7px; font-size: 9pt;"
        )
        lay_rk.addWidget(self.lbl_banner)

        self.tabla_modelos = QTableWidget()
        self.tabla_modelos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla_modelos.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabla_modelos.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tabla_modelos.setAlternatingRowColors(True)
        self.tabla_modelos.verticalHeader().setVisible(False)
        cols_m = _tr("cols_modelos", v)
        self.tabla_modelos.setColumnCount(len(cols_m))
        self.tabla_modelos.setHorizontalHeaderLabels(cols_m)
        hdr_m = self.tabla_modelos.horizontalHeader()
        hdr_m.setStretchLastSection(False)
        for c in range(len(cols_m)):
            hdr_m.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.tabla_modelos.itemSelectionChanged.connect(self._al_seleccionar_modelo_tabla)
        lay_rk.addWidget(self.tabla_modelos, 1)
        lay_izq.addWidget(grp_rk, 1)

        # Grupo 3: Calculadora exacta de IC50 (Cheng-Prusoff)
        grp_ic = QGroupBox(_tr("grp_ic50", v))
        lay_ic = QVBoxLayout(grp_ic)
        lay_ic.setSpacing(6)

        fila_ic_ctrl = QHBoxLayout()
        fila_ic_ctrl.addWidget(QLabel(_tr("lbl_s_ic50", v)))
        self.spin_s_ic50 = QDoubleSpinBox()
        self.spin_s_ic50.setDecimals(4)
        self.spin_s_ic50.setRange(0.0001, 1e9)
        self.spin_s_ic50.setValue(5.0)
        self.spin_s_ic50.valueChanged.connect(self._actualizar_calculo_ic50_y_graficas)
        fila_ic_ctrl.addWidget(self.spin_s_ic50)

        self.btn_s_km = QPushButton(_tr("btn_s_igual_km", v))
        self.btn_s_km.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_s_km.clicked.connect(self._fijar_s_igual_km)
        fila_ic_ctrl.addWidget(self.btn_s_km)

        fila_ic_ctrl.addSpacing(8)
        fila_ic_ctrl.addWidget(QLabel(_tr("lbl_modelo_ic50", v)))
        self.combo_modelo_vista = QComboBox()
        self.combo_modelo_vista.currentIndexChanged.connect(self._al_cambiar_combo_modelo_vista)
        fila_ic_ctrl.addWidget(self.combo_modelo_vista, 1)
        lay_ic.addLayout(fila_ic_ctrl)

        self.lbl_res_ic50 = QLabel("—")
        self.lbl_res_ic50.setWordWrap(True)
        self.lbl_res_ic50.setStyleSheet(
            f"background-color: {p['bg_bar']}; color: {p['fg']}; "
            f"border: 1px solid {p['border']}; border-radius: 5px; padding: 6px 8px; font-size: 9.2pt;"
        )
        lay_ic.addWidget(self.lbl_res_ic50)
        lay_izq.addWidget(grp_ic)

        # ---------------- PANEL DERECHO: PESTAÑAS GRÁFICAS (MM, DIXON, CB, IC50) ----------------
        panel_der = QWidget()
        lay_der = QVBoxLayout(panel_der)
        lay_der.setContentsMargins(6, 0, 0, 0)
        lay_der.setSpacing(8)

        self.tabs_graficas = QTabWidget()

        self.fig_mm, self.canvas_mm = self._crear_lienzo_mpl()
        self.fig_dixon, self.canvas_dixon = self._crear_lienzo_mpl()
        self.fig_cb, self.canvas_cb = self._crear_lienzo_mpl()
        self.fig_dr, self.canvas_dr = self._crear_lienzo_mpl()

        self.txt_pares = QTextEdit()
        self.txt_pares.setReadOnly(True)
        self.txt_pares.setFont(QFont("Consolas", 9))

        self.tabs_graficas.addTab(self.canvas_mm, _tr("tab_mm", v))
        self.tabs_graficas.addTab(self.canvas_dixon, _tr("tab_dixon", v))
        self.tabs_graficas.addTab(self.canvas_cb, _tr("tab_cb", v))
        self.tabs_graficas.addTab(self.canvas_dr, _tr("tab_ic50", v))
        self.tabs_graficas.addTab(self.txt_pares, _tr("tab_pares", v))

        lay_der.addWidget(self.tabs_graficas, 1)

        splitter.addWidget(panel_izq)
        splitter.addWidget(panel_der)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 6)
        splitter.setSizes([510, 590])
        raiz.addWidget(splitter, 1)

        # ---------------- BARRA INFERIOR DE EXPORTACIÓN ----------------
        fila_bot = QHBoxLayout()
        self.btn_copiar_g = QPushButton(_tr("btn_copiar_graf", v))
        self.btn_guardar_g = QPushButton(_tr("btn_guardar_graf", v))
        self.btn_copiar_r = QPushButton(_tr("btn_copiar_rep", v))
        self.btn_exp_xlsx = QPushButton(_tr("btn_exportar_xlsx", v))
        btn_cerrar = QPushButton(_tr("btn_cerrar", v))

        for b in (self.btn_copiar_g, self.btn_guardar_g, self.btn_copiar_r, self.btn_exp_xlsx, btn_cerrar):
            b.setCursor(Qt.CursorShape.PointingHandCursor)

        self.btn_copiar_g.clicked.connect(self.copiar_grafica_activa_300dpi)
        self.btn_guardar_g.clicked.connect(self.exportar_grafica_activa)
        self.btn_copiar_r.clicked.connect(self.copiar_reporte_portapapeles)
        self.btn_exp_xlsx.clicked.connect(self.exportar_excel_o_csv_global)
        btn_cerrar.clicked.connect(self.accept)

        fila_bot.addWidget(self.btn_copiar_g)
        fila_bot.addWidget(self.btn_guardar_g)
        fila_bot.addWidget(self.btn_copiar_r)
        fila_bot.addWidget(self.btn_exp_xlsx)
        fila_bot.addStretch(1)
        fila_bot.addWidget(btn_cerrar)
        raiz.addLayout(fila_bot)

    def _crear_lienzo_mpl(self):
        fig = Figure(figsize=(5.6, 4.4), dpi=100)
        fig.patch.set_facecolor(self._paleta["fig_bg"])
        canvas = FigureCanvas(fig)
        return fig, canvas

    # -----------------------------------------------------------------
    # POBLADO Y LECTURA DE SERIES [I]
    # -----------------------------------------------------------------
    def _poblar_tabla_series(self):
        self.tabla_series.setRowCount(len(self._series_crudas))
        mapa_guardado = self.gestor.concentraciones_guardadas

        for r, s in enumerate(self._series_crudas):
            chk = QCheckBox()
            chk.setChecked(True)
            w_chk = QWidget()
            l_chk = QHBoxLayout(w_chk)
            l_chk.setContentsMargins(0, 0, 0, 0)
            l_chk.setAlignment(Qt.AlignmentFlag.AlignCenter)
            l_chk.addWidget(chk)
            self.tabla_series.setCellWidget(r, 0, w_chk)

            it_nom = QTableWidgetItem(s["name"])
            it_nom.setFlags(it_nom.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tabla_series.setItem(r, 1, it_nom)

            spin_i = QDoubleSpinBox()
            spin_i.setDecimals(4)
            spin_i.setRange(0.0, 1e9)
            val_i = mapa_guardado.get(s["name"], s["I_sugerido"])
            spin_i.setValue(float(val_i))
            self.tabla_series.setCellWidget(r, 2, spin_i)

            it_pts = QTableWidgetItem(str(len(s["S"])))
            it_pts.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            it_pts.setFlags(it_pts.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tabla_series.setItem(r, 3, it_pts)

    def _leer_series_configuradas(self) -> list:
        activas = []
        nuevas_conc = {}
        for r, s in enumerate(self._series_crudas):
            w_chk = self.tabla_series.cellWidget(r, 0)
            chk = w_chk.findChild(QCheckBox) if w_chk else None
            spin_i = self.tabla_series.cellWidget(r, 2)
            val_i = float(spin_i.value()) if spin_i is not None else 0.0
            nuevas_conc[s["name"]] = val_i
            if chk is None or chk.isChecked():
                copia = dict(s)
                copia["I"] = val_i
                activas.append(copia)

        if nuevas_conc != self.gestor.concentraciones_guardadas:
            self.gestor.concentraciones_guardadas.update(nuevas_conc)
            gp = getattr(self.ventana, "gestor_proyectos", None)
            if gp is not None and hasattr(gp, "marcar_modificado"):
                gp.marcar_modificado(True)
        return activas

    def _auto_ejecutar_si_listo(self):
        activas = self._leer_series_configuradas()
        if len(activas) >= 2 and any(s["I"] > 0 for s in activas):
            self.ejecutar_ajuste_global()

    def _cargar_demo_desde_dialogo(self):
        if self.gestor.cargar_ejemplo_multi_i(confirmar=True):
            self._series_crudas = self.gestor.extraer_series_tabla()
            self._poblar_tabla_series()
            self.ejecutar_ajuste_global()

    # -----------------------------------------------------------------
    # EJECUCIÓN DEL AJUSTE GLOBAL Y ACTUALIZACIÓN DE TABLAS/GRÁFICAS
    # -----------------------------------------------------------------
    def ejecutar_ajuste_global(self):
        activas = self._leer_series_configuradas()
        if len(activas) < 2 or not any(s["I"] > 0 for s in activas):
            QMessageBox.warning(
                self,
                _tr("err_pocas_cols_tit", self.ventana),
                _tr("err_validacion_i", self.ventana),
            )
            return

        self.btn_ejecutar.setEnabled(False)
        self.btn_ejecutar.setText(_tr("btn_calculando", self.ventana))
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

        modo_pares = self.combo_modo.currentData() == "pares"
        self._hilo = WorkerInhibicionGlobal(activas, self.chk_wls.isChecked(), modo_pares)
        self._hilo.exito.connect(self._procesar_exito_global)
        self._hilo.error.connect(self._procesar_error_global)
        self._hilo.start()

    def _procesar_error_global(self, msg: str):
        QApplication.restoreOverrideCursor()
        self.btn_ejecutar.setEnabled(True)
        self.btn_ejecutar.setText(_tr("btn_ejecutar", self.ventana))
        QMessageBox.critical(self, "KineticCU", msg)

    def _procesar_exito_global(self, paquete: dict):
        QApplication.restoreOverrideCursor()
        self.btn_ejecutar.setEnabled(True)
        self.btn_ejecutar.setText(_tr("btn_ejecutar", self.ventana))

        self._resultado_actual = paquete
        ranking = paquete["ranking"]
        ganador = ranking[0]

        # Fijar [S] inicial para IC50 igual al Km global del modelo ganador
        self.spin_s_ic50.blockSignals(True)
        if _es_finito(ganador["Km"]) and ganador["Km"] > 0:
            self.spin_s_ic50.setValue(float(ganador["Km"]))
        self.spin_s_ic50.blockSignals(False)

        # Poblar combo de modelos para inspección interactiva
        self.combo_modelo_vista.blockSignals(True)
        self.combo_modelo_vista.clear()
        for idx, m in enumerate(ranking):
            nom_loc = _traducir_mec(m["Modelo"], self.ventana)
            self.combo_modelo_vista.addItem(
                f"{idx + 1}. {nom_loc} ({m['Akaike_Weight']:.1f}%)", idx
            )
        self.combo_modelo_vista.setCurrentIndex(0)
        self.combo_modelo_vista.blockSignals(False)
        self._modelo_idx_seleccionado = 0

        # Actualizar banner superior
        self.lbl_banner.setText(
            _tr(
                "banner_ganador",
                self.ventana,
                mec=_traducir_mec(ganador["Modelo"], self.ventana),
                peso=ganador["Akaike_Weight"],
                r2=ganador["R2"],
                n=ganador["n"],
                gl=ganador["gl"],
                constantes=ganador["Ki_str"],
            )
        )

        # Poblar tabla de modelos con barras visuales de probabilidad Akaike (%)
        self._poblar_tabla_modelos(ranking)
        self._poblar_resumen_pares(paquete.get("pares", []))

        if self.combo_modo.currentData() == "pares":
            self.tabs_graficas.setCurrentWidget(self.txt_pares)

        self._actualizar_calculo_ic50_y_graficas()

    def _poblar_tabla_modelos(self, ranking: list):
        p = self._paleta
        self.tabla_modelos.blockSignals(True)
        self.tabla_modelos.setRowCount(len(ranking))
        bg_ganador = QColor(p["win_row"])

        for r, m in enumerate(ranking):
            nom_mec = _traducir_mec(m["Modelo"], self.ventana)
            if r == 0:
                nom_mec = f"🏆 {nom_mec}"

            it_mec = QTableWidgetItem(nom_mec)
            if r == 0:
                f_b = it_mec.font()
                f_b.setBold(True)
                it_mec.setFont(f_b)
            self.tabla_modelos.setItem(r, 0, it_mec)

            # Barra visual de Peso de Akaike (%)
            prog = QProgressBar()
            prog.setRange(0, 1000)
            prog.setValue(int(round(m["Akaike_Weight"] * 10)))
            prog.setFormat(f"{m['Akaike_Weight']:.1f}%")
            prog.setAlignment(Qt.AlignmentFlag.AlignCenter)
            prog.setFixedHeight(18)
            color_barra = "#10B981" if r == 0 else ("#3B82F6" if m["Akaike_Weight"] >= 15 else "#94A3B8")
            prog.setStyleSheet(
                f"QProgressBar {{ border: 1px solid {p['border']}; border-radius: 4px; "
                f"background: {p['bg_bar']}; color: {p['fg']}; font-weight: bold; font-size: 8pt; }}"
                f"QProgressBar::chunk {{ background-color: {color_barra}; border-radius: 3px; }}"
            )
            self.tabla_modelos.setCellWidget(r, 1, prog)

            textos = [
                f"{m['AICc']:.2f}" if _es_finito(m["AICc"]) else "∞",
                f"{m['Delta_AICc']:.2f}" if _es_finito(m["Delta_AICc"]) else "—",
                f"{m['R2']:.4f}" if _es_finito(m["R2"]) else "—",
                _fmt_param_ci(m["Vmax"], m["Vmax_ci"]),
                _fmt_param_ci(m["Km"], m["Km_ci"]),
                _fmt_param_ci(m["Kic"], m["Kic_ci"]),
                _fmt_param_ci(m["Kiu"], m["Kiu_ci"]),
                f"{m['alpha']:.3g}" if _es_finito(m["alpha"]) else "—",
            ]
            for idx_t, val_str in enumerate(textos, start=2):
                it = QTableWidgetItem(val_str)
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if r == 0:
                    it.setBackground(bg_ganador)
                self.tabla_modelos.setItem(r, idx_t, it)
            if r == 0:
                it_mec.setBackground(bg_ganador)

        self.tabla_modelos.selectRow(0)
        self.tabla_modelos.blockSignals(False)

    def _poblar_resumen_pares(self, pares: list):
        v = self.ventana
        es_en = _detectar_idioma(v) == "en"
        lineas = []
        if es_en:
            lineas.append("PAIRWISE INHIBITION COMPARISON (EACH SERIES vs CONTROL [I]=0)")
        else:
            lineas.append("COMPARACIÓN POR PARES INDIVIDUALES (CADA SERIE vs CONTROL [I]=0)")
        lineas.append("=" * 68)
        if not pares:
            lineas.append(
                "Include a Control series ([I] = 0) and at least one [I] > 0 series."
                if es_en else
                "Incluya una serie Control ([I] = 0) y al menos una serie con [I] > 0."
            )
        for pr in pares:
            mec_t = _traducir_mec(pr["ganador"], v)
            lineas.append(f"\n► {pr['name']}   ([I] = {pr['I']:g})")
            lineas.append(
                f"   • {'Best Mechanism' if es_en else 'Mecanismo más probable'}: "
                f"{mec_t} ({pr['peso']:.1f}%)   |   R² = {pr['R2']:.4f}"
            )
            lineas.append(
                f"   • {pr['Ki_str']}   |   Vmax = {pr['Vmax']:.4g}, Km = {pr['Km']:.4g}"
            )
        self.txt_pares.setPlainText("\n".join(lineas))

    def _al_seleccionar_modelo_tabla(self):
        sel = self.tabla_modelos.selectionModel().selectedRows()
        if not sel or not self._resultado_actual:
            return
        idx = sel[0].row()
        if 0 <= idx < len(self._resultado_actual["ranking"]):
            self._modelo_idx_seleccionado = idx
            self.combo_modelo_vista.blockSignals(True)
            self.combo_modelo_vista.setCurrentIndex(idx)
            self.combo_modelo_vista.blockSignals(False)
            self._actualizar_calculo_ic50_y_graficas()

    def _al_cambiar_combo_modelo_vista(self, idx: int):
        if not self._resultado_actual or idx < 0:
            return
        self._modelo_idx_seleccionado = idx
        self.tabla_modelos.blockSignals(True)
        self.tabla_modelos.selectRow(idx)
        self.tabla_modelos.blockSignals(False)
        self._actualizar_calculo_ic50_y_graficas()

    def _al_cambiar_modo_vista(self):
        if self.combo_modo.currentData() == "pares":
            self.tabs_graficas.setCurrentWidget(self.txt_pares)
        else:
            self.tabs_graficas.setCurrentIndex(0)

    def _fijar_s_igual_km(self):
        if not self._resultado_actual:
            return
        m = self._resultado_actual["ranking"][self._modelo_idx_seleccionado]
        if _es_finito(m["Km"]) and m["Km"] > 0:
            self.spin_s_ic50.setValue(float(m["Km"]))

    def _actualizar_calculo_ic50_y_graficas(self):
        if not self._resultado_actual:
            return
        ranking = self._resultado_actual["ranking"]
        m = ranking[self._modelo_idx_seleccionado]
        s_eval = float(self.spin_s_ic50.value())
        ic50_val, eq_str = calcular_ic50_cheng_prusoff(
            s_eval, m["Modelo"], m["Km"], m["Kic"], m["Kiu"]
        )
        u_i = self._obtener_simbolo_unidad("i")
        u_s = self._obtener_simbolo_unidad("s")
        suf_i = f" {u_i}" if u_i else ""
        suf_s = f" {u_s}" if u_s else ""

        ic50_txt = (
            f"{ic50_val:.4g}{suf_i}"
            if _es_finito(ic50_val) else _tr("ic50_no_disp", self.ventana)
        )
        self.lbl_res_ic50.setText(
            _tr(
                "res_ic50_html",
                self.ventana,
                s_val=f"{s_eval:g}{suf_s}",
                ic50=ic50_txt,
                ecuacion=eq_str,
            )
        )
        self._redibujar_todas_las_graficas(blanco_publicacion=False)

    # -----------------------------------------------------------------
    # RENDERIZADO DE LAS 4 GRÁFICAS CIENTÍFICAS (MM, DIXON, CB, IC50)
    # -----------------------------------------------------------------
    def _paleta_grafica(self, blanco_publicacion: bool) -> dict:
        if blanco_publicacion:
            return {
                "fig": "#FFFFFF", "ax": "#FFFFFF", "fg": "#111827",
                "muted": "#4B5563", "grid": "#D1D5DB", "zero": "#374151",
                "star": "#DC2626",
            }
        p = self._paleta
        return {
            "fig": p["fig_bg"], "ax": p["ax_bg"], "fg": p["fg"],
            "muted": p["fg_muted"], "grid": p["grid"], "zero": p["fg"],
            "star": "#EF4444" if p["id"] != "oscuro" else "#F87171",
        }

    @staticmethod
    def _estilizar_ejes_base(ax, pg: dict):
        ax.set_facecolor(pg["ax"])
        ax.tick_params(colors=pg["fg"], labelsize=8.5)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
        for lado in ("left", "bottom"):
            ax.spines[lado].set_color(pg["fg"])
        ax.grid(True, linestyle="--", alpha=0.45, color=pg["grid"])

    def _agrupar_niveles_s(self, series: list) -> list:
        """Agrupa los valores experimentales de [S] comunes a través de las distintas [I]."""
        todos_s = sorted({round(float(x), 8) for s in series for x in s["S"] if x > 0})
        if len(todos_s) <= 8:
            return todos_s
        indices = np.linspace(0, len(todos_s) - 1, 7, dtype=int)
        return [todos_s[i] for i in indices]

    def _redibujar_todas_las_graficas(self, blanco_publicacion: bool = False):
        if not self._resultado_actual:
            return
        series = self._resultado_actual["series"]
        m = self._resultado_actual["ranking"][self._modelo_idx_seleccionado]
        pg = self._paleta_grafica(blanco_publicacion)

        u_s = self._obtener_simbolo_unidad("s")
        u_v = self._obtener_simbolo_unidad("v")
        u_i = self._obtener_simbolo_unidad("i")
        suf_s = f" ({u_s})" if u_s else ""
        suf_v = f" ({u_v})" if u_v else ""
        suf_i = f" ({u_i})" if u_i else ""

        colores = ["#2563EB", "#DC2626", "#059669", "#D97706", "#7C3AED", "#0891B2", "#DB2777", "#4B5563"]
        marcadores = ["o", "s", "^", "D", "v", "P", "X", "*"]
        mec_txt = _traducir_mec(m["Modelo"], self.ventana)

        # ---------------- 1. GLOBAL MICHAELIS-MENTEN (v vs [S]) ----------------
        self.fig_mm.clf()
        self.fig_mm.patch.set_facecolor(pg["fig"])
        ax1 = self.fig_mm.add_subplot(111)
        self._estilizar_ejes_base(ax1, pg)

        max_s = max(float(np.max(s["S"])) for s in series)
        s_grid = np.linspace(0.0, max_s * 1.12, 160)

        for idx, s in enumerate(series):
            col = colores[idx % len(colores)]
            mk = marcadores[idx % len(marcadores)]
            etq = f"{s['name']} ([I]={s['I']:g})" if f"{s['I']:g}" not in s["name"] else s["name"]
            ax1.plot(s["S"], s["v"], mk, color=col, markersize=6, label=etq)
            i_vec = np.full_like(s_grid, s["I"], dtype=float)
            v_teo = evaluar_superficie_inhibicion(
                s_grid, i_vec, m["Modelo"], m["Vmax"], m["Km"], m["Kic"], m["Kiu"]
            )
            ax1.plot(s_grid, v_teo, "-", color=col, linewidth=1.9)

        ax1.set_title(
            _tr("tit_mm", self.ventana, mec=mec_txt, r2=m["R2"]),
            fontsize=10, fontweight="bold", color=pg["fg"], pad=10,
        )
        ax1.set_xlabel(_tr("ax_s", self.ventana, u=suf_s), fontsize=9.2, color=pg["fg"])
        ax1.set_ylabel(_tr("ax_v", self.ventana, u=suf_v), fontsize=9.2, color=pg["fg"])
        ax1.set_xlim(left=0.0)
        ax1.set_ylim(bottom=0.0)
        ax1.legend(fontsize=7.8, loc="best", frameon=True)
        self.fig_mm.subplots_adjust(left=0.14, right=0.96, top=0.88, bottom=0.15)
        self.canvas_mm.draw()

        # ---------------- 2. GRÁFICO DE DIXON (1/v vs [I]) ----------------
        self.fig_dixon.clf()
        self.fig_dixon.patch.set_facecolor(pg["fig"])
        ax2 = self.fig_dixon.add_subplot(111)
        self._estilizar_ejes_base(ax2, pg)

        niveles_s = self._agrupar_niveles_s(series)
        max_i = max(max(s["I"] for s in series), 1e-6)
        tiene_int_dixon = (
            m["Modelo"] in ("Competitive", "Non-Competitive", "Mixed")
            and _es_finito(m["Kic"])
            and 0.0 < m["Kic"] <= (6.0 * max_i)
        )
        x_izq_d = (-1.35 * m["Kic"]) if tiene_int_dixon else (-0.30 * max_i)
        x_der_d = max_i * 1.15
        x_dixon = np.linspace(x_izq_d, x_der_d, 120)

        for idx_s, s_fijo in enumerate(niveles_s):
            col = colores[idx_s % len(colores)]
            mk = marcadores[idx_s % len(marcadores)]
            # Recolectar puntos experimentales (I, 1/v) para este nivel [S]
            pts_i, pts_inv_v = [], []
            for s in series:
                mask_s = np.isclose(s["S"], s_fijo, rtol=1e-3, atol=1e-7)
                for v_exp in s["v"][mask_s]:
                    if v_exp > 0:
                        pts_i.append(s["I"])
                        pts_inv_v.append(1.0 / v_exp)
            if pts_i:
                ax2.plot(pts_i, pts_inv_v, mk, color=col, markersize=5.8, label=f"[S] = {s_fijo:g}")

            # Recta global exacta de Dixon: 1/v(S_fijo, I)
            ord_0 = (1.0 / m["Vmax"]) * (1.0 + m["Km"] / s_fijo)
            pend_kic = (m["Km"] / (m["Vmax"] * s_fijo * m["Kic"])) if _es_finito(m["Kic"]) else 0.0
            pend_kiu = (1.0 / (m["Vmax"] * m["Kiu"])) if _es_finito(m["Kiu"]) else 0.0
            y_recta = ord_0 + (pend_kic + pend_kiu) * x_dixon
            ax2.plot(x_dixon, y_recta, "-", color=col, linewidth=1.6, alpha=0.88)

        ax2.axvline(0.0, color=pg["zero"], linestyle="-", linewidth=0.9, alpha=0.7)
        ax2.axhline(0.0, color=pg["zero"], linestyle="-", linewidth=0.9, alpha=0.7)

        if tiene_int_dixon:
            x_star = -m["Kic"]
            if m["Modelo"] == "Competitive":
                y_star = 1.0 / m["Vmax"]
            elif m["Modelo"] == "Non-Competitive":
                y_star = 0.0
            else:
                y_star = (1.0 / m["Vmax"]) * (1.0 - (m["Kic"] / m["Kiu"]))
            ax2.plot([x_star], [y_star], "*", color=pg["star"], markersize=12, zorder=8, label=f"−Kic = −{m['Kic']:.3g}")
            ax2.plot([x_star, x_star], [0.0, y_star], ":", color=pg["star"], linewidth=1.4)
            sub_d = _tr("sub_dixon_int", self.ventana, kic=m["Kic"])
        else:
            sub_d = _tr("sub_dixon_par", self.ventana)

        ax2.set_title(
            f"{_tr('tit_dixon', self.ventana, mec=mec_txt)}\n{sub_d}",
            fontsize=9.3, fontweight="bold", color=pg["fg"], pad=8,
        )
        ax2.set_xlabel(_tr("ax_i", self.ventana, u=suf_i), fontsize=9.2, color=pg["fg"])
        ax2.set_ylabel("1 / v₀", fontsize=9.2, color=pg["fg"])
        ax2.legend(fontsize=7.5, loc="best", ncol=2, frameon=True)
        self.fig_dixon.subplots_adjust(left=0.15, right=0.96, top=0.84, bottom=0.15)
        self.canvas_dixon.draw()

        # ---------------- 3. GRÁFICO DE CORNISH-BOWDEN ([S]/v vs [I]) ----------------
        self.fig_cb.clf()
        self.fig_cb.patch.set_facecolor(pg["fig"])
        ax3 = self.fig_cb.add_subplot(111)
        self._estilizar_ejes_base(ax3, pg)

        tiene_int_cb = (
            m["Modelo"] in ("Uncompetitive", "Non-Competitive", "Mixed")
            and _es_finito(m["Kiu"])
            and 0.0 < m["Kiu"] <= (6.0 * max_i)
        )
        x_izq_cb = (-1.35 * m["Kiu"]) if tiene_int_cb else (-0.30 * max_i)
        x_der_cb = max_i * 1.15
        x_cb = np.linspace(x_izq_cb, x_der_cb, 120)

        for idx_s, s_fijo in enumerate(niveles_s):
            col = colores[idx_s % len(colores)]
            mk = marcadores[idx_s % len(marcadores)]
            pts_i, pts_sv = [], []
            for s in series:
                mask_s = np.isclose(s["S"], s_fijo, rtol=1e-3, atol=1e-7)
                for v_exp in s["v"][mask_s]:
                    if v_exp > 0:
                        pts_i.append(s["I"])
                        pts_sv.append(s_fijo / v_exp)
            if pts_i:
                ax3.plot(pts_i, pts_sv, mk, color=col, markersize=5.8, label=f"[S] = {s_fijo:g}")

            ord_cb = (m["Km"] + s_fijo) / m["Vmax"]
            pend_c = (m["Km"] / (m["Vmax"] * m["Kic"])) if _es_finito(m["Kic"]) else 0.0
            pend_u = (s_fijo / (m["Vmax"] * m["Kiu"])) if _es_finito(m["Kiu"]) else 0.0
            y_cb = ord_cb + (pend_c + pend_u) * x_cb
            ax3.plot(x_cb, y_cb, "-", color=col, linewidth=1.6, alpha=0.88)

        ax3.axvline(0.0, color=pg["zero"], linestyle="-", linewidth=0.9, alpha=0.7)
        ax3.axhline(0.0, color=pg["zero"], linestyle="-", linewidth=0.9, alpha=0.7)

        if tiene_int_cb:
            x_star_cb = -m["Kiu"]
            if m["Modelo"] == "Uncompetitive":
                y_star_cb = m["Km"] / m["Vmax"]
            elif m["Modelo"] == "Non-Competitive":
                y_star_cb = 0.0
            else:
                y_star_cb = (m["Km"] / m["Vmax"]) * (1.0 - (m["Kiu"] / m["Kic"]))
            ax3.plot([x_star_cb], [y_star_cb], "*", color=pg["star"], markersize=12, zorder=8, label=f"−Kiu = −{m['Kiu']:.3g}")
            ax3.plot([x_star_cb, x_star_cb], [0.0, y_star_cb], ":", color=pg["star"], linewidth=1.4)
            sub_cb = _tr("sub_cb_int", self.ventana, kiu=m["Kiu"])
        else:
            sub_cb = _tr("sub_cb_par", self.ventana)

        ax3.set_title(
            f"{_tr('tit_cb', self.ventana, mec=mec_txt)}\n{sub_cb}",
            fontsize=9.3, fontweight="bold", color=pg["fg"], pad=8,
        )
        ax3.set_xlabel(_tr("ax_i", self.ventana, u=suf_i), fontsize=9.2, color=pg["fg"])
        ax3.set_ylabel("[S] / v₀", fontsize=9.2, color=pg["fg"])
        ax3.legend(fontsize=7.5, loc="best", ncol=2, frameon=True)
        self.fig_cb.subplots_adjust(left=0.15, right=0.96, top=0.84, bottom=0.15)
        self.canvas_cb.draw()

        # ---------------- 4. CURVA DOSIS-RESPUESTA (% ACTIVIDAD vs [I]) & IC50 ----------------
        self.fig_dr.clf()
        self.fig_dr.patch.set_facecolor(pg["fig"])
        ax4 = self.fig_dr.add_subplot(111)
        self._estilizar_ejes_base(ax4, pg)

        s_eval = float(self.spin_s_ic50.value())
        ic50_sel, _ = calcular_ic50_cheng_prusoff(
            s_eval, m["Modelo"], m["Km"], m["Kic"], m["Kiu"]
        )
        tope_i = max(max_i * 1.25, (ic50_sel * 1.4) if _es_finito(ic50_sel) else max_i * 1.25)
        i_grid = np.linspace(0.0, tope_i, 180)

        # Trazar hasta 4 niveles representativos de [S] experimentales + la curva a [S] elegido
        niveles_dr = niveles_s[:3] if len(niveles_s) <= 3 else [niveles_s[0], niveles_s[len(niveles_s) // 2], niveles_s[-1]]
        for idx_d, s_f in enumerate(niveles_dr):
            col = colores[(idx_d + 2) % len(colores)]
            v0_teo = float(
                evaluar_superficie_inhibicion(
                    np.array([s_f]), np.array([0.0]), m["Modelo"], m["Vmax"], m["Km"], m["Kic"], m["Kiu"]
                )[0]
            )
            if v0_teo > 0:
                v_curva = evaluar_superficie_inhibicion(
                    np.full_like(i_grid, s_f), i_grid, m["Modelo"], m["Vmax"], m["Km"], m["Kic"], m["Kiu"]
                )
                ax4.plot(i_grid, (v_curva / v0_teo) * 100.0, "--", color=col, linewidth=1.3, alpha=0.75, label=f"[S] = {s_f:g}")
                # Puntos experimentales normalizados a v0_teo
                pts_ix, pts_pct = [], []
                for s in series:
                    mk_s = np.isclose(s["S"], s_f, rtol=1e-3, atol=1e-7)
                    for ve in s["v"][mk_s]:
                        pts_ix.append(s["I"])
                        pts_pct.append((ve / v0_teo) * 100.0)
                if pts_ix:
                    ax4.plot(pts_ix, pts_pct, "o", color=col, markersize=5, alpha=0.8)

        # Curva destacada para la [S] evaluada en el selector de IC50
        v0_sel = float(
            evaluar_superficie_inhibicion(
                np.array([s_eval]), np.array([0.0]), m["Modelo"], m["Vmax"], m["Km"], m["Kic"], m["Kiu"]
            )[0]
        )
        if v0_sel > 0:
            v_sel = evaluar_superficie_inhibicion(
                np.full_like(i_grid, s_eval), i_grid, m["Modelo"], m["Vmax"], m["Km"], m["Kic"], m["Kiu"]
            )
            ax4.plot(
                i_grid, (v_sel / v0_sel) * 100.0, "-", color="#2563EB", linewidth=2.4,
                label=f"[S] = {s_eval:g} (IC₅₀ = {ic50_sel:.3g})" if _es_finito(ic50_sel) else f"[S] = {s_eval:g}",
            )

        ax4.axhline(50.0, color=pg["star"], linestyle=":", linewidth=1.3)
        if _es_finito(ic50_sel) and ic50_sel <= tope_i:
            ax4.axvline(ic50_sel, color=pg["star"], linestyle=":", linewidth=1.3)
            ax4.plot([ic50_sel], [50.0], "D", color=pg["star"], markersize=7, zorder=8)

        ax4.set_title(
            _tr("tit_dr", self.ventana, mec=mec_txt),
            fontsize=9.8, fontweight="bold", color=pg["fg"], pad=10,
        )
        ax4.set_xlabel(_tr("ax_i", self.ventana, u=suf_i), fontsize=9.2, color=pg["fg"])
        ax4.set_ylabel(_tr("ax_pct_v", self.ventana), fontsize=9.2, color=pg["fg"])
        ax4.set_xlim(0.0, tope_i)
        ax4.set_ylim(0.0, 112.0)
        ax4.legend(fontsize=7.8, loc="best", frameon=True)
        self.fig_dr.subplots_adjust(left=0.14, right=0.96, top=0.88, bottom=0.15)
        self.canvas_dr.draw()

    # -----------------------------------------------------------------
    # EXPORTACIONES: PORTAPAPELES 300 DPI, IMAGEN Y EXCEL/CSV GLOBAL
    # -----------------------------------------------------------------
    def _figura_activa(self):
        idx = self.tabs_graficas.currentIndex()
        mapa = {0: self.fig_mm, 1: self.fig_dixon, 2: self.fig_cb, 3: self.fig_dr}
        return mapa.get(idx, self.fig_mm)

    def copiar_grafica_activa_300dpi(self):
        if not self._resultado_actual:
            return
        buf = io.BytesIO()
        try:
            self._redibujar_todas_las_graficas(blanco_publicacion=True)
            fig = self._figura_activa()
            fig.savefig(buf, format="png", dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
        finally:
            self._redibujar_todas_las_graficas(blanco_publicacion=False)

        img = QImage.fromData(buf.getvalue(), "PNG")
        if not img.isNull():
            QApplication.clipboard().setImage(img)
            sb = getattr(self.ventana, "statusbar", None)
            if sb is not None:
                sb.showMessage(_tr("msg_copiado_graf", self.ventana), 4000)

    def exportar_grafica_activa(self):
        if not self._resultado_actual:
            return
        filtros = "PNG 300 DPI (*.png);;TIFF 300 DPI (*.tiff *.tif);;PDF Vector (*.pdf);;SVG Vector (*.svg)"
        ruta, _ = QFileDialog.getSaveFileName(self, "KineticCU", "Global_Inhibition_Plot.png", filtros)
        if not ruta:
            return
        try:
            self._redibujar_todas_las_graficas(blanco_publicacion=True)
            self._figura_activa().savefig(ruta, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
        finally:
            self._redibujar_todas_las_graficas(blanco_publicacion=False)

    def _construir_dataframe_ranking(self) -> pd.DataFrame:
        cols = _tr("cols_modelos", self.ventana)
        filas = []
        s_eval = float(self.spin_s_ic50.value())
        for m in self._resultado_actual["ranking"]:
            ic50_v, _ = calcular_ic50_cheng_prusoff(
                s_eval, m["Modelo"], m["Km"], m["Kic"], m["Kiu"]
            )
            filas.append([
                _traducir_mec(m["Modelo"], self.ventana),
                f"{m['Akaike_Weight']:.2f}%",
                round(m["AICc"], 3) if _es_finito(m["AICc"]) else None,
                round(m["Delta_AICc"], 3) if _es_finito(m["Delta_AICc"]) else None,
                round(m["R2"], 4) if _es_finito(m["R2"]) else None,
                _fmt_param_ci(m["Vmax"], m["Vmax_ci"]),
                _fmt_param_ci(m["Km"], m["Km_ci"]),
                _fmt_param_ci(m["Kic"], m["Kic_ci"]),
                _fmt_param_ci(m["Kiu"], m["Kiu_ci"]),
                round(m["alpha"], 4) if _es_finito(m["alpha"]) else None,
                round(ic50_v, 4) if _es_finito(ic50_v) else None,
            ])
        return pd.DataFrame(filas, columns=list(cols) + [f"IC50 ([S]={s_eval:g})"])

    def copiar_reporte_portapapeles(self):
        if not self._resultado_actual:
            return
        df = self._construir_dataframe_ranking()
        QApplication.clipboard().setText(df.to_csv(sep="\t", index=False))
        sb = getattr(self.ventana, "statusbar", None)
        if sb is not None:
            sb.showMessage(_tr("msg_copiado_rep", self.ventana), 4000)

    def exportar_excel_o_csv_global(self):
        if not self._resultado_actual:
            return
        filtros = "Excel (*.xlsx);;CSV (*.csv)"
        ruta, f_sel = QFileDialog.getSaveFileName(
            self, "KineticCU", "Global_Inhibition_Analysis.xlsx", filtros
        )
        if not ruta:
            return
        df_rk = self._construir_dataframe_ranking()
        df_series = pd.DataFrame([
            {"Condition": s["name"], "[I]": s["I"], "Points": len(s["S"])}
            for s in self._resultado_actual["series"]
        ])
        if ruta.lower().endswith(".csv") or "csv" in f_sel.lower():
            df_rk.to_csv(ruta, index=False, encoding="utf-8-sig")
        else:
            if not ruta.lower().endswith(".xlsx"):
                ruta += ".xlsx"
            with pd.ExcelWriter(ruta, engine="openpyxl") as writer:
                df_rk.to_excel(writer, sheet_name="Global_Models_AICc", index=False)
                df_series.to_excel(writer, sheet_name="Inhibitor_Series", index=False)


# =====================================================================
# CONTROLADOR PRINCIPAL ACOPLABLE EN 1 LÍNEA (GestorInhibicionGlobalKCU)
# =====================================================================
class GestorInhibicionGlobalKCU(QObject):
    """
    Se conecta al final de KineticCU_App.__init__:
        self.gestor_inhibicion_global = GestorInhibicionGlobalKCU(self)
    """

    def __init__(self, ventana):
        super().__init__(ventana)
        self.ventana = ventana
        self.concentraciones_guardadas = {}

        self._instalar_acciones_y_boton_diagnostico()
        self._integrar_persistencia_kcu()
        self._conectar_observadores_idioma_tema()
        ventana.installEventFilter(self)

    def _instalar_acciones_y_boton_diagnostico(self):
        v = self.ventana

        # Acción con atajo Ctrl+G en el menú Editar
        self.act_abrir_global = QAction(self)
        self.act_abrir_global.setShortcut(QKeySequence("Ctrl+G"))
        self.act_abrir_global.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        self.act_abrir_global.triggered.connect(self.abrir_estudio_inhibicion_global)

        menu_edit = getattr(v, "menuEdit", None)
        if menu_edit is not None:
            menu_edit.addAction(self.act_abrir_global)
        else:
            v.addAction(self.act_abrir_global)

        # Acción de 1 clic en menú Archivo para cargar el dataset Multi-[I] (5 concentraciones)
        self.act_ejemplo_multi = QAction(self)
        self.act_ejemplo_multi.triggered.connect(lambda: self.cargar_ejemplo_multi_i(confirmar=True))
        menu_archivo = getattr(v, "menuArchivo", None)
        if menu_archivo is not None:
            ref_guardar = getattr(v, "action_guardar", None)
            if ref_guardar is not None:
                menu_archivo.insertAction(ref_guardar, self.act_ejemplo_multi)
            else:
                menu_archivo.addAction(self.act_ejemplo_multi)

        # Redirigir el botón principal "Diagnóstico de Inhibición" (btn_diagnostico) al estudio completo
        btn_diag = getattr(v, "btn_diagnostico", None)
        if btn_diag is not None:
            try:
                btn_diag.clicked.disconnect()
            except TypeError:
                pass
            btn_diag.clicked.connect(self.abrir_estudio_inhibicion_global)
        v.ejecutar_diagnostico_global = self.abrir_estudio_inhibicion_global

        self._retraducir_acciones()

    def _retraducir_acciones(self):
        v = self.ventana
        self.act_abrir_global.setText(_tr("act_menu_global", v))
        self.act_ejemplo_multi.setText(_tr("act_ejemplo_multi", v))

    def extraer_series_tabla(self) -> list:
        """Extrae todas las curvas válidas de tabla_datos junto con su [I] auto-inferida."""
        td = self.ventana.tabla_datos
        filas = td.rowCount()
        cols = td.columnCount()
        series = []

        for c in range(1, cols):
            h_it = td.horizontalHeaderItem(c)
            nom = h_it.text().strip() if h_it else f"Col {c}"
            s_vals, v_vals = [], []
            for r in range(filas):
                it_s = td.item(r, 0)
                it_v = td.item(r, c)
                if it_s and it_v and it_s.text().strip() and it_v.text().strip():
                    try:
                        sv = float(it_s.text().replace(",", "."))
                        vv = float(it_v.text().replace(",", "."))
                        if sv > 0 and vv > 0:
                            s_vals.append(sv)
                            v_vals.append(vv)
                    except ValueError:
                        continue
            if len(s_vals) >= 3:
                series.append({
                    "col": c,
                    "name": nom,
                    "S": np.array(s_vals, dtype=float),
                    "v": np.array(v_vals, dtype=float),
                    "I_sugerido": extraer_concentracion_i_desde_nombre(nom, c),
                })
        return series

    def cargar_ejemplo_multi_i(self, confirmar: bool = True) -> bool:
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

        cols = DATOS_EJEMPLO_MULTI_I["columnas"]
        filas = DATOS_EJEMPLO_MULTI_I["filas"]

        td.blockSignals(True)
        td.clear()
        td.setColumnCount(len(cols))
        td.setRowCount(len(filas))
        td.setHorizontalHeaderLabels(list(cols))
        for r, fila in enumerate(filas):
            for c, val in enumerate(fila):
                td.setItem(r, c, QTableWidgetItem(val))
        td.blockSignals(False)

        self.concentraciones_guardadas = {
            "v([I] = 0)": 0.0,
            "v([I] = 5)": 5.0,
            "v([I] = 12)": 12.0,
            "v([I] = 25)": 25.0,
            "v([I] = 50)": 50.0,
        }

        v.combo_modelos.setCurrentIndex(0)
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

    def abrir_estudio_inhibicion_global(self):
        v = self.ventana
        series = self.extraer_series_tabla()
        if len(series) < 2:
            resp = QMessageBox.question(
                v,
                _tr("err_pocas_cols_tit", v),
                _tr("err_pocas_cols_txt", v),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if resp == QMessageBox.StandardButton.Yes:
                if self.cargar_ejemplo_multi_i(confirmar=False):
                    series = self.extraer_series_tabla()
                else:
                    return
            else:
                return

        dlg = DialogoInhibicionGlobalKCU(self)
        dlg.exec()

    def _integrar_persistencia_kcu(self):
        gp = getattr(self.ventana, "gestor_proyectos", None)
        if gp is None:
            return

        orig_build = gp.construir_diccionario_kcu

        def _build_con_conc_i(*a, **kw):
            payload = orig_build(*a, **kw)
            if self.concentraciones_guardadas:
                cfg = payload.setdefault("configuracion", {})
                cfg["concentraciones_inhibidor"] = dict(self.concentraciones_guardadas)
            return payload

        gp.construir_diccionario_kcu = _build_con_conc_i

        orig_abrir = gp.abrir_proyecto_desde_ruta

        def _abrir_con_conc_i(ruta: str, *a, **kw):
            ok = orig_abrir(ruta, *a, **kw)
            if ok:
                try:
                    import json
                    with open(ruta, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    mapa_i = (d.get("configuracion") or {}).get("concentraciones_inhibidor")
                    if isinstance(mapa_i, dict):
                        self.concentraciones_guardadas = {
                            str(k): float(val) for k, val in mapa_i.items()
                        }
                    else:
                        self.concentraciones_guardadas = {}
                except Exception:
                    self.concentraciones_guardadas = {}
            return ok

        gp.abrir_proyecto_desde_ruta = _abrir_con_conc_i

        orig_nuevo = gp.accion_nuevo_proyecto

        def _nuevo_limpiar_conc_i(*a, **kw):
            r = orig_nuevo(*a, **kw)
            if gp.ruta_proyecto_actual is None and not getattr(self.ventana, "_proyecto_modificado", False):
                self.concentraciones_guardadas = {}
            return r

        gp.accion_nuevo_proyecto = _nuevo_limpiar_conc_i

    def _conectar_observadores_idioma_tema(self):
        v = self.ventana
        try:
            from idiomas import GestorIdioma
            for attr in ("registrar_observador", "suscribir", "agregar_listener"):
                fn = getattr(GestorIdioma, attr, None)
                if callable(fn):
                    fn(lambda *_a: self._retraducir_acciones())
                    break
        except Exception:
            pass

        for nombre_m in ("cambiar_idioma", "retraducir_ui", "actualizar_textos_idioma"):
            metodo_orig = getattr(v, nombre_m, None)
            if callable(metodo_orig):
                def _crear_w(fn_orig):
                    def _env(*a, **kw):
                        res = fn_orig(*a, **kw)
                        self._retraducir_acciones()
                        return res
                    return _env
                setattr(v, nombre_m, _crear_w(metodo_orig))

        for nombre_act in ("actionEnglish", "actionEspa_ol"):
            act = getattr(v, nombre_act, None)
            if act is not None:
                act.triggered.connect(lambda *_a: QTimer.singleShot(25, self._retraducir_acciones))

    def eventFilter(self, obj, event):
        if obj is self.ventana and event.type() == QEvent.Type.LanguageChange:
            QTimer.singleShot(20, self._retraducir_acciones)
        return super().eventFilter(obj, event)