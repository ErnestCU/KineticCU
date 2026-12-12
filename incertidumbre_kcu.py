import re
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib.colors as mcolors
from matplotlib.backends.backend_pdf import PdfPages

from PyQt6.QtCore import Qt, QObject, QEvent, QSettings, QTimer
from PyQt6.QtGui import QAction, QColor, QKeySequence, QShortcut, QCursor
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel, QMenu,
    QMessageBox, QPushButton, QSizePolicy, QTableWidget, QTableWidgetItem,
    QVBoxLayout,
)

# =====================================================================
# DICCIONARIO BILINGÜE AUTOCONTENIDO: clave -> (Español, English)
# =====================================================================
TEXTOS_INC = {
    "chk_ic95": ("IC 95%", "95% CI"),
    "tip_ic95": (
        "Muestra la banda sombreada del intervalo de confianza al 95% alrededor de cada "
        "curva ajustada mediante propagación de covarianza completa y t de Student (Ctrl+B).",
        "Displays the shaded 95% confidence band around each fitted curve using full "
        "covariance matrix propagation and Student's t distribution (Ctrl+B).",
    ),
    "chk_error": ("Barras:", "Error:"),
    "tip_error": (
        "Agrupa automáticamente las concentraciones [S] repetidas y grafica el valor "
        "medio con sus barras de dispersión experimental (Ctrl+E).",
        "Automatically groups repeated [S] concentrations and plots the mean with "
        "experimental dispersion error bars (Ctrl+E).",
    ),
    "modo_sd": ("Media ± DE", "Mean ± SD"),
    "modo_sem": ("Media ± EEM", "Mean ± SEM"),
    "modo_ci95": ("Media ± IC 95%", "Mean ± 95% CI"),
    "modo_superplot": ("Superplot (Crudos + DE)", "Superplot (Raw + SD)"),
    "tip_modo": (
        "Estadístico representado por las barras de error:\n"
        "• Media ± DE: Desviación estándar muestral (dispersión de los datos)\n"
        "• Media ± EEM: Error estándar de la media (DE / √n)\n"
        "• Media ± IC 95%: Intervalo de confianza al 95% de la media\n"
        "• Superplot: Puntos individuales semitransparentes + Media ± DE",
        "Statistic represented by replicate error bars:\n"
        "• Mean ± SD: Sample Standard Deviation (data scatter)\n"
        "• Mean ± SEM: Standard Error of the Mean (SD / √n)\n"
        "• Mean ± 95% CI: 95% Confidence Interval of the mean\n"
        "• Superplot: Translucent raw replicate dots + Mean ± SD",
    ),
    "badge_sin_calc": ("Sin ajuste", "No active fit"),
    "badge_sin_rep": ("n=1 (sin réplicas)", "n=1 (no replicates)"),
    "badge_con_rep": ("✓ Réplicas (n={n})", "✓ Replicates (n={n})"),
    "tip_badge_sin_rep": (
        "Cada concentración [S] aparece una sola vez (n = 1).\n"
        "Para graficar barras de error:\n"
        "• Ingrese varias filas con la misma concentración [S], o\n"
        "• Use 'Σ Réplicas ▾ → Agrupar columnas de réplicas…'",
        "Each [S] concentration appears once (n = 1).\n"
        "To plot replicate error bars:\n"
        "• Enter multiple rows sharing the same [S] concentration, or\n"
        "• Use 'Σ Replicates ▾ → Stack replicate columns into rows…'",
    ),
    "tip_badge_con_rep": (
        "Réplicas experimentales detectadas en {g} nivel(es) de [S] (hasta n = {n}).\n"
        "El ajuste NLLS conserva todos los puntos individuales para preservar los grados de libertad.",
        "Experimental replicates detected across {g} [S] level(s) (up to n = {n}).\n"
        "NLLS regression fits all individual points to preserve exact degrees of freedom.",
    ),
    "btn_replicas": ("Σ Réplicas ▾", "Σ Replicates ▾"),
    "tip_btn_replicas": (
        "Resumen estadístico de réplicas, consolidación de columnas y ejemplo por triplicado.",
        "Replicate statistical summary, side-by-side column stacking, and triplicate example.",
    ),
    "menu_tabla_rep": (
        "📊 Ver resumen estadístico de réplicas (Media, DE, EEM, %CV)…",
        "📊 View Replicate Statistics Summary (Mean, SD, SEM, %CV)…",
    ),
    "menu_agrupar_cols": (
        "🗂 Agrupar columnas de réplicas en filas apiladas…",
        "🗂 Stack Replicate Columns into Rows…",
    ),
    "menu_ejemplo_trip": (
        "🧪 Cargar ejemplo con triplicados (Hexoquinasa, n = 3)",
        "🧪 Load Triplicate Example (Hexokinase, n = 3)",
    ),
    "menu_toggle_ic95": ("Mostrar bandas de confianza IC 95%", "Show 95% Confidence Bands"),
    "menu_toggle_err": ("Mostrar barras de error por réplicas", "Show Replicate Error Bars"),
    "dlg_est_titulo": (
        "Resumen Estadístico por Réplicas Experimentales",
        "Experimental Replicate Statistical Summary",
    ),
    "dlg_est_filtro": ("Condición:", "Condition:"),
    "dlg_est_todas": ("Todas las condiciones", "All conditions"),
    "dlg_est_cols": (
        ["Condición", "[S]", "n", "Media v0", "DE (SD)", "EEM (SEM)", "%CV", "IC 95% (Media)", "Mín – Máx"],
        ["Condition", "[S]", "n", "Mean v0", "SD", "SEM", "%CV", "95% CI (Mean)", "Min – Max"],
    ),
    "dlg_est_resumen": (
        "Puntos válidos: N = {N}  |  Niveles únicos de [S]: {G}  |  Con réplicas (n ≥ 2): {R}  |  %CV medio: {cv}",
        "Valid points: N = {N}  |  Unique [S] levels: {G}  |  With replicates (n ≥ 2): {R}  |  Mean %CV: {cv}",
    ),
    "dlg_est_nota_cv": (
        "Nota: Las filas resaltadas presentan %CV > 15% (posible dispersión experimental elevada).",
        "Note: Highlighted rows exhibit %CV > 15% (elevated replicate scatter).",
    ),
    "btn_copiar_tabla": ("📋 Copiar tabla (Ctrl+C)", "📋 Copy Table (Ctrl+C)"),
    "btn_exportar_tabla": ("💾 Exportar Excel / CSV…", "💾 Export Excel / CSV…"),
    "btn_cerrar": ("Cerrar", "Close"),
    "msg_copiado": (
        "Tabla copiada al portapapeles (formato compatible con Excel).",
        "Table copied to clipboard (Excel-compatible tab-separated format).",
    ),
    "msg_sin_datos_est": (
        "No hay datos válidos (> 0) en la tabla para calcular estadísticas.",
        "No valid positive data points (> 0) available to summarize.",
    ),
    "msg_export_ok": (
        "Resumen estadístico exportado correctamente en:\n{ruta}",
        "Replicate statistical summary exported to:\n{ruta}",
    ),
    "msg_export_err": ("No se pudo guardar el archivo:\n{err}", "Could not save file:\n{err}"),
    "dlg_agr_titulo": (
        "Agrupar Columnas de Réplicas en Filas Apiladas",
        "Stack Replicate Columns into Rows",
    ),
    "dlg_agr_intro": (
        "Si importó o pegó desde Excel réplicas en columnas paralelas (ej. <i>Control_1, Control_2, Control_3</i>), "
        "asígneles el mismo <b>Nombre de Condición Consolidada</b>. KineticCU las apilará en filas "
        "con la misma concentración [S] (reversible con <b>Ctrl+Z</b>).",
        "If you pasted or imported side-by-side replicate columns from Excel (e.g. <i>Control_1, Control_2, Control_3</i>), "
        "assign them the same <b>Consolidated Condition Name</b>. KineticCU will stack them into rows "
        "sharing the same [S] concentration (reversible via <b>Ctrl+Z</b>).",
    ),
    "dlg_agr_cols": (
        ["Columna Original", "Condición Consolidada (editable)", "Puntos válidos"],
        ["Original Column", "Consolidated Condition (editable)", "Valid Points"],
    ),
    "dlg_agr_preview": (
        "Vista previa: {c_orig} columna(s) de velocidad → <b>{c_dest} condición(es)</b> con <b>{filas} filas apiladas</b>.",
        "Preview: {c_orig} velocity column(s) → <b>{c_dest} condition(s)</b> across <b>{filas} stacked rows</b>.",
    ),
    "dlg_agr_btn_auto": ("✨ Auto-detectar prefijos", "✨ Auto-detect Prefixes"),
    "dlg_agr_btn_aplicar": ("Apilar y calcular", "Stack & Calculate"),
    "msg_agr_min_cols": (
        "Se necesitan al menos 2 columnas de velocidad para agrupar réplicas.",
        "At least 2 velocity columns are required to stack replicates.",
    ),
    "msg_agr_sin_grupos": (
        "Todas las columnas tienen nombres de destino distintos.\n"
        "Escriba el mismo nombre de condición en las columnas que sean réplicas entre sí.",
        "Every column currently has a distinct target condition name.\n"
        "Give the same target name to columns representing replicates of the same condition.",
    ),
    "msg_agr_sin_datos": (
        "No se encontraron pares válidos ([S] > 0 y v > 0) para apilar.",
        "No valid positive pairs ([S] > 0 and v > 0) found to stack.",
    ),
    "msg_agr_exito": (
        "Se consolidaron {c_orig} columnas en {c_dest} condición(es) ({filas} filas apiladas).\n"
        "Puede revertir esta acción en cualquier momento con Ctrl+Z.",
        "Consolidated {c_orig} columns into {c_dest} condition(s) ({filas} stacked rows).\n"
        "You can undo this operation anytime with Ctrl+Z.",
    ),
    "confirm_ejemplo_tit": ("Cargar Ejemplo con Triplicados (n = 3)", "Load Triplicate Example (n = 3)"),
    "confirm_ejemplo_txt": (
        "¿Desea cargar el ensayo por triplicado de Hexoquinasa + 2-Desoxi-D-glucosa (24 filas, n = 3)?\n"
        "Los datos actuales serán reemplazados (reversible con Ctrl+Z).",
        "Load the triplicate Hexokinase + 2-Deoxy-D-glucose dataset (24 rows, n = 3)?\n"
        "Current table data will be replaced (reversible via Ctrl+Z).",
    ),
}


def _detectar_idioma(ventana=None) -> str:
    """Obtiene el idioma activo ('es' o 'en') sincronizado con GestorIdioma o la UI."""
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
    """Traduce una clave según el idioma activo con formateo opcional."""
    idx = 1 if _detectar_idioma(ventana) == "en" else 0
    par = TEXTOS_INC.get(clave)
    val = par[idx] if par is not None else clave
    if kwargs and isinstance(val, str):
        try:
            return val.format(**kwargs)
        except Exception:
            return val
    return val


def _detectar_paleta_ui(ventana=None) -> dict:
    """Resuelve los colores del tema activo (Oscuro, Claro Suave, Sepia Cálido)."""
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
            "id": "oscuro", "bg_bar": "#1E2430", "bg_dialog": "#181D27",
            "bg_alt": "#232A38", "border": "#333D52", "fg": "#E6ECF5",
            "fg_muted": "#9AA6BC", "btn_bg": "#263246", "btn_hover": "#31425C",
            "badge_ok_bg": "#173B34", "badge_ok_fg": "#6EE7B7",
            "badge_neutral_bg": "#262E3D", "badge_neutral_fg": "#9AA6BC",
            "warn_row_bg": "#4A2C2A", "warn_row_fg": "#FFD4CF",
        }
    if "sepia" in clave:
        return {
            "id": "sepia_calido", "bg_bar": "#EFE6D5", "bg_dialog": "#F6F0E4",
            "bg_alt": "#EAE0CC", "border": "#CFC0A6", "fg": "#3B3126",
            "fg_muted": "#6E5F4E", "btn_bg": "#E5D8C1", "btn_hover": "#D9C8AB",
            "badge_ok_bg": "#DCEAD9", "badge_ok_fg": "#24592B",
            "badge_neutral_bg": "#E4D8C4", "badge_neutral_fg": "#6A5B49",
            "warn_row_bg": "#F7D9C4", "warn_row_fg": "#6E2614",
        }
    return {
        "id": "claro_suave", "bg_bar": "#EEF2F7", "bg_dialog": "#F5F7FA",
        "bg_alt": "#FFFFFF", "border": "#CBD5E1", "fg": "#1E293B",
        "fg_muted": "#526075", "btn_bg": "#E2E8F0", "btn_hover": "#CBD5E1",
        "badge_ok_bg": "#DCFCE7", "badge_ok_fg": "#166534",
        "badge_neutral_bg": "#E2E8F0", "badge_neutral_fg": "#475569",
        "warn_row_bg": "#FEE2E2", "warn_row_fg": "#7F1D1D",
    }


def _estilo_dialogo_kcu(p: dict) -> str:
    """Hoja de estilos QSS compartida para los diálogos de réplicas."""
    return f"""
        QDialog {{ background-color: {p['bg_dialog']}; color: {p['fg']}; }}
        QLabel {{ color: {p['fg']}; font-size: 9.5pt; }}
        QTableWidget {{
            background-color: {p['bg_alt']}; alternate-background-color: {p['bg_bar']};
            color: {p['fg']}; gridline-color: {p['border']};
            border: 1px solid {p['border']}; border-radius: 5px;
        }}
        QHeaderView::section {{
            background-color: {p['bg_bar']}; color: {p['fg']}; font-weight: bold;
            padding: 5px; border: 1px solid {p['border']};
        }}
        QPushButton, QComboBox {{
            background-color: {p['btn_bg']}; color: {p['fg']};
            border: 1px solid {p['border']}; border-radius: 5px;
            padding: 5px 11px; font-weight: 500;
        }}
        QPushButton:hover, QComboBox:hover {{ background-color: {p['btn_hover']}; }}
    """


# =====================================================================
# MOTOR MATEMÁTICO DE INCERTIDUMBRE Y AGRUPACIÓN DE RÉPLICAS
# =====================================================================
class MotorIncertidumbreCinetica:
    """Cálculo vectorizado de bandas IC 95% (Método Delta) y estadística de réplicas."""

    _cache_cov = {}

    @staticmethod
    def evaluar_modelo_y_jacobiano(S: np.ndarray, cond: dict, tipo_modelo: int) -> tuple:
        """Evalúa v_hat(S) y la matriz Jacobiana analítica J(S) = dv/dtheta."""
        S_arr = np.asarray(S, dtype=float)
        eps = np.finfo(float).eps
        vmax = float(cond.get("Vmax", np.nan))
        k_val = float(cond.get("K_val", np.nan))

        if tipo_modelo == 3:
            from morrison_kcu import evaluar_morrison, jacobiano_morrison

            et = float(cond.get("Et_usado", np.nan))
            if not np.isfinite(et) or et <= 0:
                raise ValueError(
                    "[E]t válida es necesaria para evaluar Morrison."
                )

            return (
                evaluar_morrison(S_arr, et, vmax, k_val),
                jacobiano_morrison(S_arr, et, vmax, k_val),
            )

        if tipo_modelo == 0:
            denom = k_val + S_arr + eps
            v_hat = (vmax * S_arr) / denom
            J = np.column_stack((S_arr / denom, -(vmax * S_arr) / (denom * denom)))
            return v_hat, J

        if tipo_modelo == 1:
            n_val = float(cond.get("Param3_val", 1.0))
            v_hat = np.zeros_like(S_arr, dtype=float)
            J = np.zeros((len(S_arr), 3), dtype=float)
            pos = S_arr > 0
            if np.any(pos):
                s_p = S_arr[pos]
                k_safe = max(k_val, 1e-12)
                sn = np.power(s_p, n_val)
                kn = k_safe ** n_val
                denom = kn + sn + eps
                v_hat[pos] = (vmax * sn) / denom
                J[pos, 0] = sn / denom
                J[pos, 1] = -(vmax * sn * n_val * (k_safe ** (n_val - 1.0))) / (denom * denom)
                J[pos, 2] = (vmax * sn * kn * (np.log(s_p) - np.log(k_safe))) / (denom * denom)
            return v_hat, J

        kis = max(float(cond.get("Param3_val", 1.0)), 1e-12)
        denom = k_val + S_arr + (S_arr * S_arr) / kis + eps
        v_hat = (vmax * S_arr) / denom
        J = np.column_stack((
            S_arr / denom,
            -(vmax * S_arr) / (denom * denom),
            (vmax * (S_arr ** 3)) / ((kis * kis) * (denom * denom)),
        ))
        return v_hat, J

    @classmethod
    def calcular_covarianza(cls, cond: dict, tipo_modelo: int, usar_ponderacion: bool) -> tuple:
        """Calcula Sigma = s² * (Jw^T Jw)^+ con caché en memoria. Retorna (covar, dof, t_crit)."""
        if cond.get("failed", False):
            return None, 0, np.nan

        S_raw = np.asarray(cond.get("S", []), dtype=float)
        v_raw = np.asarray(cond.get("v", []), dtype=float)
        x_valido = (S_raw >= 0) if tipo_modelo == 3 else (S_raw > 0)
        mask = np.isfinite(S_raw) & np.isfinite(v_raw) & x_valido & (v_raw > 0)
        S_ok, v_ok = S_raw[mask], v_raw[mask]

        p = 2 if tipo_modelo == 0 else 3
        dof = len(S_ok) - p
        if dof < 1:
            return None, dof, np.nan

        clave = (
            int(tipo_modelo), bool(usar_ponderacion),
            round(float(cond.get("Vmax", 0.0)), 8),
            round(float(cond.get("K_val", 0.0)), 8),
            round(float(cond.get("Param3_val", 0.0)), 8),
            S_ok.tobytes(), v_ok.tobytes(),
        )
        if clave in cls._cache_cov:
            return cls._cache_cov[clave]

        v_hat, J = cls.evaluar_modelo_y_jacobiano(S_ok, cond, tipo_modelo)
        if not (np.all(np.isfinite(v_hat)) and np.all(np.isfinite(J))):
            return None, dof, np.nan

        w = (1.0 / np.clip(v_ok, 1e-8, None)) if usar_ponderacion else np.ones_like(v_ok)
        res_w = w * (v_ok - v_hat)
        s2 = float(np.sum(res_w * res_w)) / float(dof)
        Jw = J * w[:, None]

        try:
            covar = s2 * np.linalg.pinv(Jw.T @ Jw, rcond=1e-10)
        except Exception:
            return None, dof, np.nan

        if not np.all(np.isfinite(covar)):
            return None, dof, np.nan

        res_tupla = (covar, dof, float(stats.t.ppf(0.975, dof)))
        if len(cls._cache_cov) >= 64:
            cls._cache_cov.clear()
        cls._cache_cov[clave] = res_tupla
        return res_tupla

    @classmethod
    def calcular_banda_ic95(
        cls, cond: dict, tipo_modelo: int, usar_ponderacion: bool, S_grid: np.ndarray
    ) -> dict:
        """Evalúa la curva ajustada y su intervalo de confianza al 95% sobre S_grid."""
        v_fit, J_grid = cls.evaluar_modelo_y_jacobiano(S_grid, cond, tipo_modelo)
        covar, dof, t_crit = cls.calcular_covarianza(cond, tipo_modelo, usar_ponderacion)
        if covar is None or not np.isfinite(t_crit):
            return {
                "valido": False, "S_grid": S_grid, "v_fit": v_fit,
                "v_low": v_fit, "v_high": v_fit,
                "half_width": np.zeros_like(v_fit), "dof": dof,
            }

        var_pred = np.einsum("ij,jk,ik->i", J_grid, covar, J_grid)
        half_w = t_crit * np.sqrt(np.maximum(0.0, var_pred))

        v_raw = np.asarray(cond.get("v", []), dtype=float)
        v_pos = v_raw[np.isfinite(v_raw) & (v_raw > 0)]
        escala_ref = max(
            float(np.max(v_pos)) if len(v_pos) > 0 else 1.0,
            float(np.max(v_fit)) if len(v_fit) > 0 else 1.0,
        )
        half_w = np.minimum(half_w, escala_ref * 1.5)

        return {
            "valido": True, "S_grid": S_grid, "v_fit": v_fit,
            "v_low": np.maximum(0.0, v_fit - half_w),
            "v_high": v_fit + half_w,
            "half_width": half_w, "dof": dof,
        }

    @staticmethod
    def agrupar_indices_sustrato(S_ok: np.ndarray, rtol: float = 1e-5, atol: float = 1e-12) -> list:
        """Agrupa índices con igual concentración [S] (tolerante a redondeo flotante)."""
        if len(S_ok) == 0:
            return []
        orden = np.argsort(S_ok, kind="mergesort")
        grupos, actual, s_ref = [], [int(orden[0])], float(S_ok[orden[0]])
        for idx in orden[1:]:
            s_val = float(S_ok[idx])
            if abs(s_val - s_ref) <= max(atol, rtol * abs(s_ref)):
                actual.append(int(idx))
            else:
                grupos.append(np.array(actual, dtype=int))
                actual, s_ref = [int(idx)], s_val
        grupos.append(np.array(actual, dtype=int))
        return grupos

    @staticmethod
    def _dispersion_muestral(valores: np.ndarray, modo_error: str) -> float:
        """Calcula DE, EEM o IC 95% para un grupo de réplicas (n >= 2)."""
        n = len(valores)
        if n < 2:
            return 0.0
        sd = float(np.std(valores, ddof=1))
        if modo_error == "sem":
            return sd / np.sqrt(n)
        if modo_error == "ci95":
            return float(stats.t.ppf(0.975, n - 1)) * (sd / np.sqrt(n))
        return sd

    @classmethod
    def estadisticas_replicas_vista(
        cls, cond: dict, tipo_modelo: int, vista: str = "mm", modo_error: str = "sd"
    ) -> dict:
        """Calcula medias y barras de error en el espacio de la gráfica activa."""
        S_raw = np.asarray(cond.get("S", []), dtype=float)
        v_raw = np.asarray(cond.get("v", []), dtype=float)

        x_valido = (S_raw >= 0) if tipo_modelo == 3 else (S_raw > 0)
        mask = np.isfinite(S_raw) & np.isfinite(v_raw) & x_valido & (v_raw > 0)

        S_ok, v_ok = S_raw[mask], v_raw[mask]
        if len(S_ok) == 0:
            return {"valido": False, "tiene_replicas": False}

        if vista == "residuos":
            v_teo, _ = cls.evaluar_modelo_y_jacobiano(S_ok, cond, tipo_modelo)
            x_ind, y_ind = S_ok, v_ok - v_teo
        elif vista == "lb":
            x_ind, y_ind = 1.0 / S_ok, 1.0 / v_ok
        elif vista == "eh":
            x_ind, y_ind = v_ok / S_ok, v_ok
        elif vista == "hw":
            x_ind, y_ind = S_ok, S_ok / v_ok
        else:
            x_ind, y_ind = S_ok, v_ok

        grupos = cls.agrupar_indices_sustrato(S_ok)
        conteos = np.array([len(g) for g in grupos], dtype=int)
        tiene_rep = bool(np.any(conteos >= 2))

        x_mean = np.zeros(len(grupos), dtype=float)
        y_mean = np.zeros(len(grupos), dtype=float)
        x_err = np.zeros(len(grupos), dtype=float)
        y_err = np.zeros(len(grupos), dtype=float)

        for k, idxs in enumerate(grupos):
            xk, yk = x_ind[idxs], y_ind[idxs]
            x_mean[k], y_mean[k] = float(np.mean(xk)), float(np.mean(yk))
            if len(idxs) >= 2:
                y_err[k] = cls._dispersion_muestral(yk, modo_error)
                if vista == "eh":
                    x_err[k] = cls._dispersion_muestral(xk, modo_error)

        orden_x = np.argsort(x_mean)
        return {
            "valido": True, "tiene_replicas": tiene_rep,
            "n_max_rep": int(np.max(conteos)),
            "n_grupos_rep": int(np.sum(conteos >= 2)),
            "x_mean": x_mean[orden_x], "y_mean": y_mean[orden_x],
            "x_err": x_err[orden_x], "y_err": y_err[orden_x],
            "mask_rep": (conteos >= 2)[orden_x],
            "x_raw": x_ind, "y_raw": y_ind,
        }

    @classmethod
    def tabla_resumen_replicas(cls, datos_condiciones: list) -> list:
        """Construye filas estadísticas detalladas por condición y nivel de [S]."""
        filas = []
        for cond in datos_condiciones:
            nombre = str(cond.get("name", ""))
            S_raw = np.asarray(cond.get("S", []), dtype=float)
            v_raw = np.asarray(cond.get("v", []), dtype=float)
            x_valido = (
                (S_raw >= 0)
                if cond.get("_incluir_x_cero", False)
                else (S_raw > 0)
            )
            mask = np.isfinite(S_raw) & np.isfinite(v_raw) & x_valido & (v_raw > 0)
            S_ok, v_ok = S_raw[mask], v_raw[mask]
            if len(S_ok) == 0:
                continue

            for idxs in cls.agrupar_indices_sustrato(S_ok):
                s_vals, v_vals = S_ok[idxs], v_ok[idxs]
                n = len(v_vals)
                s_med, v_med = float(np.mean(s_vals)), float(np.mean(v_vals))
                v_min, v_max = float(np.min(v_vals)), float(np.max(v_vals))
                if n >= 2:
                    sd = float(np.std(v_vals, ddof=1))
                    sem = sd / np.sqrt(n)
                    cv_pct = (sd / v_med * 100.0) if v_med > 0 else 0.0
                    half = float(stats.t.ppf(0.975, n - 1)) * sem
                    ic_low, ic_high = v_med - half, v_med + half
                else:
                    sd = sem = cv_pct = ic_low = ic_high = np.nan

                filas.append({
                    "condicion": nombre, "S": s_med, "n": n, "media": v_med,
                    "sd": sd, "sem": sem, "cv_pct": cv_pct,
                    "ic_low": ic_low, "ic_high": ic_high,
                    "v_min": v_min, "v_max": v_max,
                })
        return filas

def _renderizar_incertidumbre_morrison(
    ax,
    resultados_cineticos,
    vista,
    mostrar_ic95,
    mostrar_barras_error,
    modo_error,
):
    """Añade barras y banda de residuos sin reemplazar la curva de Morrison."""
    if ax is None or not resultados_cineticos or vista not in ("mm", "residuos"):
        return

    from morrison_kcu import jacobiano_morrison

    lineas = list(ax.lines)
    extremos_y = []

    for cond in resultados_cineticos:
        if cond.get("failed", False):
            continue

        nombre = cond.get("name", "")
        linea_pts = next(
            (ln for ln in lineas if ln.get_label() == nombre),
            None,
        )
        if linea_pts is None:
            continue

        idx = lineas.index(linea_pts)
        siguiente = lineas[idx + 1] if idx + 1 < len(lineas) else None

        linea_conectada = (
            siguiente
            if siguiente is not None
            and str(siguiente.get_label()).startswith("_")
            else None
        )

        color = linea_pts.get_color()

        # La curva directa ya dibuja su propia banda.
        # Aquí solo añadimos la banda alrededor de cero en residuos.
        if vista == "residuos" and mostrar_ic95:
            try:
                cov = np.asarray(
                    cond.get("_morrison_covar"),
                    dtype=float,
                )
                t_crit = float(cond.get("t_crit_95", np.nan))
                et = float(cond.get("Et_usado", np.nan))
                vmax = float(cond.get("Vmax", np.nan))
                ki = float(cond.get("K_val", np.nan))

                x = np.asarray(cond.get("S", []), dtype=float)
                y = np.asarray(cond.get("v", []), dtype=float)

                mask = (
                    np.isfinite(x)
                    & np.isfinite(y)
                    & (x >= 0)
                    & (y > 0)
                )
                x = x[mask]

                valido = (
                    cov.shape == (2, 2)
                    and np.all(np.isfinite(cov))
                    and np.allclose(cov, cov.T)
                    and np.min(np.linalg.eigvalsh(cov)) >= -1e-12
                    and np.isfinite(t_crit)
                    and t_crit > 0
                    and np.isfinite(et)
                    and et > 0
                    and np.isfinite(vmax)
                    and np.isfinite(ki)
                    and ki > 0
                    and len(x) > 0
                )

                if valido:
                    grid = np.linspace(
                        float(np.min(x)),
                        float(np.max(x)),
                        200,
                    )

                    jac = jacobiano_morrison(grid, et, vmax, ki)

                    varianza = np.einsum(
                        "ij,jk,ik->i",
                        jac,
                        cov,
                        jac,
                    )
                    margen = t_crit * np.sqrt(
                        np.maximum(varianza, 0.0)
                    )

                    ax.fill_between(
                        grid,
                        -margen,
                        margen,
                        color=color,
                        alpha=0.15,
                        linewidth=0,
                        label="_nolegend_",
                    )

                    extremos_y.extend((
                        -float(np.max(margen)),
                        float(np.max(margen)),
                    ))

            except (TypeError, ValueError, np.linalg.LinAlgError):
                pass

        if not mostrar_barras_error:
            continue

        est = MotorIncertidumbreCinetica.estadisticas_replicas_vista(
            cond,
            3,
            vista=vista,
            modo_error=modo_error,
        )

        if not est.get("valido") or not est.get("tiene_replicas"):
            continue

        if modo_error == "superplot":
            ax.plot(
                est["x_raw"],
                est["y_raw"],
                linea_pts.get_marker(),
                color=color,
                linestyle="None",
                markersize=max(
                    3.5,
                    float(linea_pts.get_markersize() or 6.0) * 0.68,
                ),
                alpha=0.28,
                label="_nolegend_",
            )

        linea_pts.set_data(est["x_mean"], est["y_mean"])

        if vista == "residuos" and linea_conectada is not None:
            linea_conectada.set_data(est["x_mean"], est["y_mean"])

        mask = est["mask_rep"]

        if np.any(mask):
            xr = est["x_mean"][mask]
            yr = est["y_mean"][mask]
            error = est["y_err"][mask]

            ax.errorbar(
                xr,
                yr,
                yerr=error,
                fmt="none",
                ecolor=color,
                capsize=3.5,
                label="_nolegend_",
            )

            extremos_y.extend((
                float(np.min(yr - error)),
                float(np.max(yr + error)),
            ))

    # Ampliar los límites solo si las barras o la banda quedarían recortadas.
    if extremos_y:
        abajo, arriba = ax.get_ylim()
        relleno = 0.05 * max(arriba - abajo, 1e-9)

        minimo = min(extremos_y)
        maximo = max(extremos_y)

        if minimo < abajo:
            abajo = minimo - relleno
        if maximo > arriba:
            arriba = maximo + relleno

        ax.set_ylim(abajo, arriba)

# =====================================================================
# RENDERIZADOR NO DESTRUCTIVO SOBRE CUALQUIER AXES DE MATPLOTLIB
# =====================================================================
def renderizar_incertidumbre_en_axes(
    ax, resultados_cineticos: list, tipo_modelo: int, usar_ponderacion: bool,
    vista: str, mostrar_ic95: bool, mostrar_barras_error: bool,
    modo_error: str, modo_grafico: str = "color",
):
    """
    Añade bandas sombreadas IC 95% y barras de error por réplicas a un Axes
    existente (pantalla, exportación blanca 300 DPI, portapapeles o PDF).
    """
    # Morrison usa un tratamiento propio y no pasa al renderizador
    # de los modelos de sustrato.
    if tipo_modelo == 3:
        _renderizar_incertidumbre_morrison(
            ax,
            resultados_cineticos,
            vista,
            mostrar_ic95,
            mostrar_barras_error,
            modo_error,
        )
        return
    if ax is None or not resultados_cineticos:
        return
    curvas_activas = [c for c in resultados_cineticos if not c.get("failed", False)]
    if not curvas_activas:
        return

    lineas_axes = list(ax.lines)
    es_bw = str(modo_grafico).lower() == "bw"
    try:
        r_bg, g_bg, b_bg, _ = mcolors.to_rgba(ax.get_facecolor())
        fondo_oscuro = (0.299 * r_bg + 0.587 * g_bg + 0.114 * b_bg) < 0.35
    except Exception:
        fondo_oscuro = False

    if es_bw:
        alpha_banda, alpha_borde, estilo_borde = 0.15, 0.55, ":"
    elif fondo_oscuro:
        alpha_banda, alpha_borde, estilo_borde = 0.24, 0.48, "--"
    else:
        alpha_banda, alpha_borde, estilo_borde = 0.18, 0.36, "--"

    y_upper_extra, y_lower_extra, x_upper_extra = [], [], []

    for cond in curvas_activas:
        nombre = cond.get("name", "")
        linea_pts, idx_pts = None, -1
        for i, ln in enumerate(lineas_axes):
            if ln.get_label() == nombre:
                linea_pts, idx_pts = ln, i
                break
        if linea_pts is None:
            continue

        color = linea_pts.get_color()
        marcador = linea_pts.get_marker()
        ms = float(linea_pts.get_markersize() or 6.0)

        linea_teo = None
        if idx_pts + 1 < len(lineas_axes):
            cand = lineas_axes[idx_pts + 1]
            if str(cand.get_label()).startswith("_"):
                linea_teo = cand
        lw = float(linea_teo.get_linewidth() if linea_teo is not None else 2.0)

        S_raw = np.asarray(cond.get("S", []), dtype=float)
        v_raw = np.asarray(cond.get("v", []), dtype=float)
        mask_pos = np.isfinite(S_raw) & np.isfinite(v_raw) & (S_raw > 0) & (v_raw > 0)
        if not np.any(mask_pos):
            continue
        S_pos = S_raw[mask_pos]

        # 1. Bandas sombreadas IC 95% (vista directa v0 vs [S] y Residuos)
        if mostrar_ic95 and vista in ("mm", "residuos"):
            if vista == "mm":
                S_grid = np.linspace(0.0, float(np.max(S_pos)) * 1.2, 240)
                banda = MotorIncertidumbreCinetica.calcular_banda_ic95(
                    cond, tipo_modelo, usar_ponderacion, S_grid
                )
                if linea_teo is not None and len(banda["v_fit"]) == len(S_grid):
                    linea_teo.set_data(S_grid, banda["v_fit"])
                if banda["valido"]:
                    ax.fill_between(
                        S_grid, banda["v_low"], banda["v_high"], color=color,
                        alpha=alpha_banda, linewidth=0.0, zorder=1.5, label="_nolegend_",
                    )
                    lw_b = max(0.65, lw * 0.42)
                    ax.plot(
                        S_grid, banda["v_low"], estilo_borde, color=color,
                        linewidth=lw_b, alpha=alpha_borde, zorder=1.6, label="_nolegend_",
                    )
                    ax.plot(
                        S_grid, banda["v_high"], estilo_borde, color=color,
                        linewidth=lw_b, alpha=alpha_borde, zorder=1.6, label="_nolegend_",
                    )
                    y_upper_extra.append(float(np.max(banda["v_high"])))
            else:
                S_grid = np.linspace(
                    max(1e-9, float(np.min(S_pos)) * 0.96), float(np.max(S_pos)) * 1.04, 200
                )
                banda = MotorIncertidumbreCinetica.calcular_banda_ic95(
                    cond, tipo_modelo, usar_ponderacion, S_grid
                )
                if banda["valido"]:
                    hw = banda["half_width"]
                    ax.fill_between(
                        S_grid, -hw, hw, color=color, alpha=alpha_banda * 0.72,
                        linewidth=0.0, zorder=1.2, label="_nolegend_",
                    )
                    y_upper_extra.append(float(np.max(hw)))
                    y_lower_extra.append(float(-np.max(hw)))

        # 2. Agrupación automática de réplicas y barras de error
        est = MotorIncertidumbreCinetica.estadisticas_replicas_vista(
            cond, tipo_modelo, vista=vista, modo_error=modo_error
        )
        if not est.get("valido", False):
            continue

        if vista == "residuos" and linea_teo is not None:
            if mostrar_barras_error and est["tiene_replicas"]:
                linea_teo.set_data(est["x_mean"], est["y_mean"])
            else:
                ord_r = np.argsort(est["x_raw"])
                linea_teo.set_data(est["x_raw"][ord_r], est["y_raw"][ord_r])

        if mostrar_barras_error and est["tiene_replicas"]:
            if modo_error == "superplot":
                ax.plot(
                    est["x_raw"], est["y_raw"], marcador, color=color,
                    markersize=max(3.5, ms * 0.68), alpha=0.28,
                    linestyle="None", zorder=2.2, label="_nolegend_",
                )

            linea_pts.set_data(est["x_mean"], est["y_mean"])
            linea_pts.set_zorder(3.6)

            mask_rep = est["mask_rep"]
            if np.any(mask_rep):
                xr, yr = est["x_mean"][mask_rep], est["y_mean"][mask_rep]
                yer = est["y_err"][mask_rep]
                xer = est["x_err"][mask_rep] if vista == "eh" else None
                cap_sz = max(2.8, min(5.0, ms * 0.58))
                elw = max(0.95, lw * 0.62)
                ax.errorbar(
                    xr, yr, yerr=yer, xerr=xer, fmt="none", ecolor=color,
                    elinewidth=elw, capsize=cap_sz, capthick=elw,
                    alpha=0.88, zorder=3.4, label="_nolegend_",
                )
                y_upper_extra.append(float(np.max(yr + yer)))
                y_lower_extra.append(float(np.min(yr - yer)))
                if xer is not None and len(xer) > 0:
                    x_upper_extra.append(float(np.max(xr + xer)))

    # 3. Ajuste seguro de límites para evitar recortes visuales
    try:
        cur_xmin, cur_xmax = ax.get_xlim()
        cur_ymin, cur_ymax = ax.get_ylim()
        nuevo_ymax = cur_ymax
        if y_upper_extra:
            req_top = max(y_upper_extra)
            margen = 0.06 * max(abs(req_top), abs(cur_ymax), 1e-9)
            if req_top + margen > cur_ymax:
                nuevo_ymax = req_top + margen

        nuevo_ymin = cur_ymin
        if vista == "residuos":
            if y_lower_extra:
                req_bot = min(y_lower_extra)
                margen_b = 0.08 * max(abs(nuevo_ymax - cur_ymin), 1e-9)
                if req_bot - margen_b < cur_ymin:
                    nuevo_ymin = req_bot - margen_b
        elif cur_ymin >= -1e-9 and y_lower_extra:
            nuevo_ymin = min(0.0, cur_ymin)

        if nuevo_ymax > nuevo_ymin:
            ax.set_ylim(nuevo_ymin, nuevo_ymax)
        if x_upper_extra:
            req_xmax = max(x_upper_extra) * 1.05
            if req_xmax > cur_xmax:
                ax.set_xlim(cur_xmin, req_xmax)
    except Exception:
        pass


# =====================================================================
# DIÁLOGO 1: RESUMEN ESTADÍSTICO POR RÉPLICAS (MEDIA, DE, EEM, %CV)
# =====================================================================
class DialogoEstadisticasReplicas(QDialog):
    """Tabla interactiva con Media, DE, EEM, %CV e IC 95% por nivel de [S]."""

    def __init__(self, ventana, filas_est: list):
        super().__init__(ventana)
        self.ventana = ventana
        self.filas_todas = filas_est
        self.setWindowTitle(_tr("dlg_est_titulo", ventana))
        self.resize(840, 500)
        self._paleta = _detectar_paleta_ui(ventana)
        self._construir_ui()
        self.setStyleSheet(_estilo_dialogo_kcu(self._paleta))
        self.lbl_nota.setStyleSheet(f"color: {self._paleta['fg_muted']}; font-size: 8.8pt;")
        self._poblar_tabla()

    def _construir_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)

        fila_top = QHBoxLayout()
        fila_top.addWidget(QLabel(_tr("dlg_est_filtro", self.ventana)))
        self.combo_cond = QComboBox()
        self.combo_cond.addItem(_tr("dlg_est_todas", self.ventana), "__ALL__")
        for nombre in dict.fromkeys(f["condicion"] for f in self.filas_todas):
            self.combo_cond.addItem(nombre, nombre)
        self.combo_cond.currentIndexChanged.connect(self._poblar_tabla)
        fila_top.addWidget(self.combo_cond)
        fila_top.addSpacing(12)

        self.lbl_resumen = QLabel("")
        self.lbl_resumen.setWordWrap(True)
        fila_top.addWidget(self.lbl_resumen, 1)
        layout.addLayout(fila_top)

        self.tabla = QTableWidget()
        self.tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.verticalHeader().setVisible(False)
        cols = _tr("dlg_est_cols", self.ventana)
        self.tabla.setColumnCount(len(cols))
        self.tabla.setHorizontalHeaderLabels(cols)
        hdr = self.tabla.horizontalHeader()
        hdr.setStretchLastSection(False)
        hdr.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabla.customContextMenuRequested.connect(self._menu_contextual)
        layout.addWidget(self.tabla, 1)

        self.lbl_nota = QLabel(_tr("dlg_est_nota_cv", self.ventana))
        self.lbl_nota.setWordWrap(True)
        layout.addWidget(self.lbl_nota)

        fila_btn = QHBoxLayout()
        btn_copiar = QPushButton(_tr("btn_copiar_tabla", self.ventana))
        btn_exportar = QPushButton(_tr("btn_exportar_tabla", self.ventana))
        btn_cerrar = QPushButton(_tr("btn_cerrar", self.ventana))
        btn_copiar.clicked.connect(self.copiar_portapapeles)
        btn_exportar.clicked.connect(self.exportar_archivo)
        btn_cerrar.clicked.connect(self.accept)
        fila_btn.addWidget(btn_copiar)
        fila_btn.addWidget(btn_exportar)
        fila_btn.addStretch(1)
        fila_btn.addWidget(btn_cerrar)
        layout.addLayout(fila_btn)

        QShortcut(QKeySequence.StandardKey.Copy, self).activated.connect(self.copiar_portapapeles)

    def _poblar_tabla(self):
        clave = self.combo_cond.currentData()
        filas = (
            self.filas_todas if clave == "__ALL__"
            else [f for f in self.filas_todas if f["condicion"] == clave]
        )
        n_total = sum(f["n"] for f in filas)
        r_total = sum(1 for f in filas if f["n"] >= 2)
        cvs = [f["cv_pct"] for f in filas if np.isfinite(f["cv_pct"])]
        cv_str = f"{np.mean(cvs):.2f}%" if cvs else "—"
        self.lbl_resumen.setText(
            _tr("dlg_est_resumen", self.ventana, N=n_total, G=len(filas), R=r_total, cv=cv_str)
        )

        self.tabla.setRowCount(len(filas))
        bg_warn = QColor(self._paleta["warn_row_bg"])
        fg_warn = QColor(self._paleta["warn_row_fg"])
        hay_alerta = False

        for r, f in enumerate(filas):
            es_rep = f["n"] >= 2
            alerta = es_rep and np.isfinite(f["cv_pct"]) and f["cv_pct"] > 15.0
            hay_alerta = hay_alerta or alerta
            ic_txt = (
                f"[{f['ic_low']:.4g}, {f['ic_high']:.4g}]"
                if es_rep and np.isfinite(f["ic_low"]) else "—"
            )
            rango_txt = f"{f['v_min']:.4g} – {f['v_max']:.4g}" if es_rep else f"{f['v_min']:.4g}"
            celdas = [
                f["condicion"], f"{f['S']:.4g}", str(f["n"]), f"{f['media']:.4g}",
                f"{f['sd']:.4g}" if es_rep else "—",
                f"{f['sem']:.4g}" if es_rep else "—",
                f"{f['cv_pct']:.2f}%" if es_rep else "—",
                ic_txt, rango_txt,
            ]
            for c, txt in enumerate(celdas):
                it = QTableWidgetItem(txt)
                it.setTextAlignment(
                    (Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                    if c == 0 else Qt.AlignmentFlag.AlignCenter
                )
                if alerta:
                    it.setBackground(bg_warn)
                    it.setForeground(fg_warn)
                self.tabla.setItem(r, c, it)

        self.lbl_nota.setVisible(hay_alerta)

    def _construir_dataframe(self) -> pd.DataFrame:
        cols = [self.tabla.horizontalHeaderItem(c).text() for c in range(self.tabla.columnCount())]
        datos = [
            [self.tabla.item(r, c).text() if self.tabla.item(r, c) else "" for c in range(self.tabla.columnCount())]
            for r in range(self.tabla.rowCount())
        ]
        return pd.DataFrame(datos, columns=cols)

    def copiar_portapapeles(self):
        QApplication.clipboard().setText(self._construir_dataframe().to_csv(sep="\t", index=False))
        QMessageBox.information(self, self.windowTitle(), _tr("msg_copiado", self.ventana))

    def exportar_archivo(self):
        filtros = "Excel Workbook (*.xlsx);;Comma Separated Values (*.csv)"
        ruta, sel = QFileDialog.getSaveFileName(
            self, _tr("btn_exportar_tabla", self.ventana), "Replicate_Statistics.xlsx", filtros
        )
        if not ruta:
            return
        try:
            df = self._construir_dataframe()
            if "xlsx" in sel or ruta.lower().endswith(".xlsx"):
                df.to_excel(ruta, index=False, sheet_name="Replicate_Stats")
            else:
                df.to_csv(ruta, index=False, encoding="utf-8-sig")
            QMessageBox.information(self, self.windowTitle(), _tr("msg_export_ok", self.ventana, ruta=ruta))
        except Exception as e:
            QMessageBox.critical(self, self.windowTitle(), _tr("msg_export_err", self.ventana, err=str(e)))

    def _menu_contextual(self, _pos):
        menu = QMenu(self)
        act_c = menu.addAction(_tr("btn_copiar_tabla", self.ventana))
        act_e = menu.addAction(_tr("btn_exportar_tabla", self.ventana))
        elegido = menu.exec(QCursor.pos())
        if elegido == act_c:
            self.copiar_portapapeles()
        elif elegido == act_e:
            self.exportar_archivo()


# =====================================================================
# DIÁLOGO 2: CONSOLIDAR COLUMNAS DE RÉPLICAS EN FILAS APILADAS
# =====================================================================
def _inferir_raiz_replica(nombre_col: str) -> str:
    """Extrae la raíz común de columnas como 'v(Control Rep 1)', 'Control_2', 'Inh Réplica 3'."""
    s = nombre_col.strip()
    env = re.match(r"^v\s*\((.+)\)$", s, flags=re.IGNORECASE)
    interno = env.group(1).strip() if env else s
    patrones = [
        r"[\s_\-]+(?:r[eé]p(?:lica(?:te)?)?|r|dup|trip)\s*#?\s*\d+\s*$",
        r"\s*\(\s*(?:r[eé]p(?:lica(?:te)?)?\s*)?#?\d+\s*\)\s*$",
        r"[\s_\-]+#\d+\s*$",
        r"[_\-]\d+\s*$",
    ]
    limpio = interno
    for pat in patrones:
        nuevo = re.sub(pat, "", limpio, flags=re.IGNORECASE).strip()
        if nuevo and nuevo != limpio:
            limpio = nuevo
            break
    return f"v({limpio})" if env else limpio


class DialogoAgruparColumnasReplicas(QDialog):
    """Convierte columnas paralelas de réplicas en filas apiladas por [S]."""

    def __init__(self, ventana):
        super().__init__(ventana)
        self.ventana = ventana
        self.aplicado = False
        self.setWindowTitle(_tr("dlg_agr_titulo", ventana))
        self.resize(650, 430)
        self._construir_ui()
        self.setStyleSheet(_estilo_dialogo_kcu(_detectar_paleta_ui(ventana)))
        self._autodetectar_prefijos()

    def _construir_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)

        lbl_intro = QLabel(_tr("dlg_agr_intro", self.ventana))
        lbl_intro.setWordWrap(True)
        layout.addWidget(lbl_intro)

        self.tabla = QTableWidget()
        self.tabla.verticalHeader().setVisible(False)
        cols = _tr("dlg_agr_cols", self.ventana)
        self.tabla.setColumnCount(3)
        self.tabla.setHorizontalHeaderLabels(cols)
        hdr = self.tabla.horizontalHeader()
        hdr.setStretchLastSection(False)
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)

        td = self.ventana.tabla_datos
        n_cols_v = max(0, td.columnCount() - 1)
        self.tabla.setRowCount(n_cols_v)

        for idx_f in range(n_cols_v):
            col_td = idx_f + 1
            h_it = td.horizontalHeaderItem(col_td)
            nom_orig = h_it.text() if h_it else f"v({col_td})"
            validos = 0
            for r in range(td.rowCount()):
                it_s, it_v = td.item(r, 0), td.item(r, col_td)
                if it_s and it_v and it_s.text().strip() and it_v.text().strip():
                    try:
                        if float(it_s.text().replace(",", ".")) > 0 and float(it_v.text().replace(",", ".")) > 0:
                            validos += 1
                    except ValueError:
                        pass

            it_orig = QTableWidgetItem(nom_orig)
            it_orig.setFlags(it_orig.flags() & ~Qt.ItemFlag.ItemIsEditable)
            it_dest = QTableWidgetItem(nom_orig)
            it_pts = QTableWidgetItem(str(validos))
            it_pts.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            it_pts.setFlags(it_pts.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tabla.setItem(idx_f, 0, it_orig)
            self.tabla.setItem(idx_f, 1, it_dest)
            self.tabla.setItem(idx_f, 2, it_pts)

        self.tabla.itemChanged.connect(self._actualizar_preview)
        layout.addWidget(self.tabla, 1)

        self.lbl_preview = QLabel("")
        self.lbl_preview.setWordWrap(True)
        layout.addWidget(self.lbl_preview)

        fila_btn = QHBoxLayout()
        btn_auto = QPushButton(_tr("dlg_agr_btn_auto", self.ventana))
        btn_auto.clicked.connect(self._autodetectar_prefijos)
        fila_btn.addWidget(btn_auto)
        fila_btn.addStretch(1)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btn_ok = botones.button(QDialogButtonBox.StandardButton.Ok)
        if btn_ok is not None:
            btn_ok.setText(_tr("dlg_agr_btn_aplicar", self.ventana))
        botones.accepted.connect(self._aplicar_agrupacion)
        botones.rejected.connect(self.reject)
        fila_btn.addWidget(botones)
        layout.addLayout(fila_btn)

    def _autodetectar_prefijos(self):
        self.tabla.blockSignals(True)
        for r in range(self.tabla.rowCount()):
            self.tabla.item(r, 1).setText(_inferir_raiz_replica(self.tabla.item(r, 0).text()))
        self.tabla.blockSignals(False)
        self._actualizar_preview()

    def _recolectar_grupos(self) -> dict:
        grupos = {}
        for r in range(self.tabla.rowCount()):
            it_d = self.tabla.item(r, 1)
            dest = (it_d.text().strip() if it_d else "") or self.tabla.item(r, 0).text()
            grupos.setdefault(dest, []).append(r + 1)
        return grupos

    def _construir_matriz_apilada(self, grupos: dict) -> list:
        td = self.ventana.tabla_datos
        nombres_dest = list(grupos.keys())
        max_rep = max(len(cols) for cols in grupos.values())
        filas_salida = []

        for r in range(td.rowCount()):
            it_s = td.item(r, 0)
            txt_s = it_s.text().strip() if it_s else ""
            if not txt_s:
                continue
            try:
                if float(txt_s.replace(",", ".")) <= 0:
                    continue
            except ValueError:
                continue

            for k_rep in range(max_rep):
                fila_nueva, hay_dato = [txt_s], False
                for dest in nombres_dest:
                    cols_orig = grupos[dest]
                    if k_rep < len(cols_orig):
                        it_v = td.item(r, cols_orig[k_rep])
                        txt_v = it_v.text().strip() if it_v else ""
                        hay_dato = hay_dato or bool(txt_v)
                        fila_nueva.append(txt_v)
                    else:
                        fila_nueva.append("")
                if hay_dato:
                    filas_salida.append(fila_nueva)
        return filas_salida

    def _actualizar_preview(self):
        grupos = self._recolectar_grupos()
        filas = self._construir_matriz_apilada(grupos) if grupos else []
        self.lbl_preview.setText(
            _tr(
                "dlg_agr_preview", self.ventana,
                c_orig=self.tabla.rowCount(), c_dest=len(grupos), filas=len(filas),
            )
        )

    def _aplicar_agrupacion(self):
        grupos = self._recolectar_grupos()
        c_orig = self.tabla.rowCount()
        if len(grupos) >= c_orig:
            QMessageBox.warning(self, self.windowTitle(), _tr("msg_agr_sin_grupos", self.ventana))
            return

        filas_apiladas = self._construir_matriz_apilada(grupos)
        if not filas_apiladas:
            QMessageBox.warning(self, self.windowTitle(), _tr("msg_agr_sin_datos", self.ventana))
            return

        if hasattr(self.ventana, "guardar_estado_deshacer"):
            self.ventana.guardar_estado_deshacer()

        td = self.ventana.tabla_datos
        h0 = td.horizontalHeaderItem(0)
        nuevos_headers = [h0.text() if h0 else "c(S)"] + list(grupos.keys())

        td.blockSignals(True)
        td.clear()
        td.setColumnCount(len(nuevos_headers))
        td.setRowCount(len(filas_apiladas))
        td.setHorizontalHeaderLabels(nuevos_headers)
        for r, fila in enumerate(filas_apiladas):
            for c, val in enumerate(fila):
                td.setItem(r, c, QTableWidgetItem(val))
        td.blockSignals(False)

        self.ventana._proyecto_modificado = True
        if hasattr(self.ventana, "validar_estado_boton_calcular"):
            self.ventana.validar_estado_boton_calcular()

        self.aplicado = True
        QMessageBox.information(
            self, self.windowTitle(),
            _tr("msg_agr_exito", self.ventana, c_orig=c_orig, c_dest=len(grupos), filas=len(filas_apiladas)),
        )
        self.accept()


# =====================================================================
# BARRA COMPACTA INTERACTIVA DE INCERTIDUMBRE Y RÉPLICAS
# =====================================================================
class BarraIncertidumbreGrafica(QFrame):
    """Barra horizontal integrada bajo el lienzo de Matplotlib."""

    def __init__(self, gestor, parent=None):
        super().__init__(parent)
        self.gestor = gestor
        self.setObjectName("BarraIncertidumbreKCU")
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 3, 8, 3)
        layout.setSpacing(6)

        self.chk_ic95 = QCheckBox()
        self.chk_ic95.setChecked(gestor.mostrar_ic95)

        self.chk_error = QCheckBox()
        self.chk_error.setChecked(gestor.mostrar_barras_error)

        self.combo_modo = QComboBox()
        for clave_m in ("sd", "sem", "ci95", "superplot"):
            self.combo_modo.addItem("", clave_m)
        idx_m = self.combo_modo.findData(gestor.modo_error)
        if idx_m >= 0:
            self.combo_modo.setCurrentIndex(idx_m)

        self.lbl_badge = QLabel("")
        self.lbl_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_replicas = QPushButton()
        self.btn_replicas.setCursor(Qt.CursorShape.PointingHandCursor)

        layout.addWidget(self.chk_ic95)
        layout.addWidget(self.chk_error)
        layout.addWidget(self.combo_modo)
        layout.addWidget(self.lbl_badge)
        layout.addStretch(1)
        layout.addWidget(self.btn_replicas)

        self.chk_ic95.toggled.connect(self.gestor.on_cambio_ic95)
        self.chk_error.toggled.connect(self.gestor.on_cambio_barras_error)
        self.combo_modo.currentIndexChanged.connect(self.gestor.on_cambio_modo_error)
        self.btn_replicas.clicked.connect(self.gestor.mostrar_menu_replicas)

        self.retraducir()
        self.aplicar_tema()

    def retraducir(self):
        v = self.gestor.ventana
        self.chk_ic95.setText(_tr("chk_ic95", v))
        self.chk_ic95.setToolTip(_tr("tip_ic95", v))
        self.chk_error.setText(_tr("chk_error", v))
        self.chk_error.setToolTip(_tr("tip_error", v))

        self.combo_modo.blockSignals(True)
        for i, k in enumerate(("modo_sd", "modo_sem", "modo_ci95", "modo_superplot")):
            self.combo_modo.setItemText(i, _tr(k, v))
        self.combo_modo.blockSignals(False)
        self.combo_modo.setToolTip(_tr("tip_modo", v))

        self.btn_replicas.setText(_tr("btn_replicas", v))
        self.btn_replicas.setToolTip(_tr("tip_btn_replicas", v))
        self.actualizar_badge()

    def actualizar_badge(self):
        v = self.gestor.ventana
        p = _detectar_paleta_ui(v)
        resultados = getattr(v, "resultados_cineticos", []) or []
        activas = [c for c in resultados if not c.get("failed", False)]

        if not activas:
            self.lbl_badge.setText(_tr("badge_sin_calc", v))
            self.lbl_badge.setToolTip(_tr("tip_badge_sin_rep", v))
            bg, fg = p["badge_neutral_bg"], p["badge_neutral_fg"]
        else:
            n_max_global, grupos_rep_total = 1, 0
            for cond in activas:
                est = MotorIncertidumbreCinetica.estadisticas_replicas_vista(
                    cond, getattr(v, "tipo_modelo", 0), vista="mm"
                )
                if est.get("tiene_replicas", False):
                    n_max_global = max(n_max_global, est.get("n_max_rep", 1))
                    grupos_rep_total += est.get("n_grupos_rep", 0)

            if n_max_global >= 2:
                self.lbl_badge.setText(_tr("badge_con_rep", v, n=n_max_global))
                self.lbl_badge.setToolTip(_tr("tip_badge_con_rep", v, g=grupos_rep_total, n=n_max_global))
                bg, fg = p["badge_ok_bg"], p["badge_ok_fg"]
            else:
                self.lbl_badge.setText(_tr("badge_sin_rep", v))
                self.lbl_badge.setToolTip(_tr("tip_badge_sin_rep", v))
                bg, fg = p["badge_neutral_bg"], p["badge_neutral_fg"]

        self.lbl_badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border-radius: 8px; "
            f"padding: 2px 7px; font-size: 8.4pt; font-weight: 600;"
        )

    def aplicar_tema(self):
        p = _detectar_paleta_ui(self.gestor.ventana)
        self.setStyleSheet(f"""
            QFrame#BarraIncertidumbreKCU {{
                background-color: {p['bg_bar']}; border: 1px solid {p['border']}; border-radius: 6px;
            }}
            QFrame#BarraIncertidumbreKCU QCheckBox {{
                color: {p['fg']}; font-size: 8.9pt; font-weight: 600; spacing: 4px;
            }}
            QFrame#BarraIncertidumbreKCU QComboBox {{
                background-color: {p['bg_alt']}; color: {p['fg']};
                border: 1px solid {p['border']}; border-radius: 4px;
                padding: 2px 6px; font-size: 8.7pt;
            }}
            QFrame#BarraIncertidumbreKCU QPushButton {{
                background-color: {p['btn_bg']}; color: {p['fg']};
                border: 1px solid {p['border']}; border-radius: 5px;
                padding: 3px 8px; font-size: 8.7pt; font-weight: 600;
            }}
            QFrame#BarraIncertidumbreKCU QPushButton:hover {{ background-color: {p['btn_hover']}; }}
        """)
        self.actualizar_badge()

    def establecer_controles_activos(self, estado: bool):
        self.chk_ic95.setEnabled(estado)
        self.chk_error.setEnabled(estado)
        self.combo_modo.setEnabled(estado and self.chk_error.isChecked())
        self.btn_replicas.setEnabled(True)
        self.actualizar_badge()


# =====================================================================
# GESTOR PRINCIPAL INTEGRADO A KINETICCU_APP
# =====================================================================
class GestorIncertidumbreKCU(QObject):
    """
    Controlador acoplable en 1 línea al final de KineticCU_App.__init__:
        self.gestor_incertidumbre = GestorIncertidumbreKCU(self)
    """

    def __init__(self, ventana):
        super().__init__(ventana)
        self.ventana = ventana
        self._settings = QSettings("KineticCU", "IncertidumbreKCU")

        self.mostrar_ic95 = self._leer_bool("mostrar_ic95", True)
        self.mostrar_barras_error = self._leer_bool("mostrar_barras_error", True)
        modo_guardado = str(self._settings.value("modo_error", "sd"))
        self.modo_error = modo_guardado if modo_guardado in ("sd", "sem", "ci95", "superplot") else "sd"

        self.barra = BarraIncertidumbreGrafica(self, ventana.widget_grafico)
        lay_graf = ventana.widget_grafico.layout()
        if lay_graf is not None:
            if getattr(ventana, "canvas", None) is not None:
                lay_graf.setStretchFactor(ventana.canvas, 1)
            lay_graf.addWidget(self.barra, 0)

        self._instalar_acciones_menu()
        self._envolver_metodos_ventana()
        ventana.installEventFilter(self)
        self._conectar_observadores_idioma_tema()

        self.barra.establecer_controles_activos(bool(getattr(ventana, "resultados_cineticos", [])))

    def _leer_bool(self, clave: str, por_defecto: bool) -> bool:
        val = self._settings.value(clave, por_defecto)
        return val if isinstance(val, bool) else str(val).lower() in ("1", "true", "yes", "si")

    def _guardar_preferencias(self):
        self._settings.setValue("mostrar_ic95", self.mostrar_ic95)
        self._settings.setValue("mostrar_barras_error", self.mostrar_barras_error)
        self._settings.setValue("modo_error", self.modo_error)

    def _vista_activa(self) -> str:
        v = self.ventana
        for attr, clave in (("rb_lb", "lb"), ("rb_eh", "eh"), ("rb_hw", "hw"), ("rb_residuos", "residuos")):
            rb = getattr(v, attr, None)
            if rb is not None and rb.isChecked():
                return clave
        return "mm"

    def _instalar_acciones_menu(self):
        v = self.ventana
        self.act_ic95 = QAction(self)
        self.act_ic95.setCheckable(True)
        self.act_ic95.setChecked(self.mostrar_ic95)
        self.act_ic95.setShortcut(QKeySequence("Ctrl+B"))
        self.act_ic95.toggled.connect(self.barra.chk_ic95.setChecked)

        self.act_err = QAction(self)
        self.act_err.setCheckable(True)
        self.act_err.setChecked(self.mostrar_barras_error)
        self.act_err.setShortcut(QKeySequence("Ctrl+E"))
        self.act_err.toggled.connect(self.barra.chk_error.setChecked)

        self.act_tabla_rep = QAction(self)
        self.act_tabla_rep.setShortcut(QKeySequence("Ctrl+Shift+R"))
        self.act_tabla_rep.triggered.connect(self.abrir_dialogo_estadisticas)

        self.act_agrupar_rep = QAction(self)
        self.act_agrupar_rep.triggered.connect(self.abrir_dialogo_agrupar_columnas)

        self.act_ejemplo_trip = QAction(self)
        self.act_ejemplo_trip.triggered.connect(self.cargar_ejemplo_triplicados)

        menu_edicion = getattr(v, "menuEdit", None)
        if menu_edicion is not None:
            menu_edicion.addSeparator()
            for act in (
                self.act_ic95, self.act_err, self.act_tabla_rep,
                self.act_agrupar_rep, self.act_ejemplo_trip,
            ):
                menu_edicion.addAction(act)

        self._retraducir_acciones()

    def _retraducir_acciones(self):
        v = self.ventana
        self.act_ic95.setText(_tr("menu_toggle_ic95", v))
        self.act_err.setText(_tr("menu_toggle_err", v))
        self.act_tabla_rep.setText(_tr("menu_tabla_rep", v))
        self.act_agrupar_rep.setText(_tr("menu_agrupar_cols", v))
        self.act_ejemplo_trip.setText(_tr("menu_ejemplo_trip", v))

    def _envolver_metodos_ventana(self):
        v = self.ventana
        orig_actualizar = v.actualizar_grafica

        def _actualizar_con_incertidumbre(*args, **kwargs):
            real_draw = v.canvas.draw
            v.canvas.draw = lambda *a, **kw: None
            try:
                res = orig_actualizar(*args, **kwargs)
                renderizar_incertidumbre_en_axes(
                    ax=getattr(v, "ax", None),
                    resultados_cineticos=getattr(v, "resultados_cineticos", []),
                    tipo_modelo=getattr(v, "tipo_modelo", v.combo_modelos.currentIndex()),
                    usar_ponderacion=v.chk_ponderacion.isChecked(),
                    vista=self._vista_activa(),
                    mostrar_ic95=self.mostrar_ic95,
                    mostrar_barras_error=self.mostrar_barras_error,
                    modo_error=self.modo_error,
                    modo_grafico=getattr(v, "modo_grafico", "color"),
                )
                self.barra.actualizar_badge()
            finally:
                v.canvas.draw = real_draw
            real_draw()
            return res

        v.actualizar_grafica = _actualizar_con_incertidumbre

        if hasattr(v, "alternar_estado_controles"):
            orig_alt = v.alternar_estado_controles

            def _alt_envuelto(estado: bool, *args, **kwargs):
                r = orig_alt(estado, *args, **kwargs)
                self.barra.establecer_controles_activos(bool(estado))
                return r

            v.alternar_estado_controles = _alt_envuelto

        if hasattr(v, "nuevo_proyecto"):
            orig_nuevo = v.nuevo_proyecto

            def _nuevo_envuelto(*args, **kwargs):
                r = orig_nuevo(*args, **kwargs)
                self.barra.actualizar_badge()
                return r

            v.nuevo_proyecto = _nuevo_envuelto

        if hasattr(v, "exportar_reporte_pdf"):
            orig_pdf = v.exportar_reporte_pdf

            def _pdf_envuelto(*args, **kwargs):
                snap = {
                    "resultados": list(getattr(v, "resultados_cineticos", [])),
                    "tipo_modelo": getattr(v, "tipo_modelo", v.combo_modelos.currentIndex()),
                    "ponderacion": v.chk_ponderacion.isChecked(),
                    "vista": self._vista_activa(),
                    "ic95": self.mostrar_ic95,
                    "err": self.mostrar_barras_error,
                    "modo_err": self.modo_error,
                    "modo_graf": getattr(v, "modo_grafico", "color"),
                }
                self._instalar_gancho_pdf_temporal(snap)
                return orig_pdf(*args, **kwargs)

            v.exportar_reporte_pdf = _pdf_envuelto

    @staticmethod
    def _instalar_gancho_pdf_temporal(snap: dict):
        """Enriquece la gráfica de la Página 1 del PDF de forma segura entre hilos."""
        PdfPages._kcu_snap_activo = snap
        if getattr(PdfPages, "_kcu_hook_instalado", False):
            return

        orig_savefig = PdfPages.savefig
        PdfPages._kcu_hook_instalado = True

        def _savefig_con_incertidumbre(pdf_self, figure=None, *args, **kwargs):
            datos_s = getattr(PdfPages, "_kcu_snap_activo", None)
            if datos_s is not None and figure is not None:
                try:
                    for ax_cand in figure.axes:
                        if ax_cand.lines:
                            renderizar_incertidumbre_en_axes(
                                ax=ax_cand,
                                resultados_cineticos=datos_s["resultados"],
                                tipo_modelo=datos_s["tipo_modelo"],
                                usar_ponderacion=datos_s["ponderacion"],
                                vista=datos_s["vista"],
                                mostrar_ic95=datos_s["ic95"],
                                mostrar_barras_error=datos_s["err"],
                                modo_error=datos_s["modo_err"],
                                modo_grafico=datos_s["modo_graf"],
                            )
                except Exception:
                    pass
            return orig_savefig(pdf_self, figure, *args, **kwargs)

        PdfPages.savefig = _savefig_con_incertidumbre

    def _conectar_observadores_idioma_tema(self):
        v = self.ventana
        try:
            from idiomas import GestorIdioma
            for attr in ("registrar_observador", "suscribir", "agregar_listener"):
                fn = getattr(GestorIdioma, attr, None)
                if callable(fn):
                    fn(lambda *_a: self.sincronizar_idioma_y_tema())
                    break
        except Exception:
            pass

        for nombre_m in (
            "cambiar_idioma", "retraducir_ui", "actualizar_textos_idioma",
            "aplicar_tema", "cambiar_tema", "aplicar_tema_visual",
        ):
            metodo_orig = getattr(v, nombre_m, None)
            if callable(metodo_orig):
                def _crear_wrapper(fn_orig):
                    def _envuelto(*a, **kw):
                        res = fn_orig(*a, **kw)
                        self.sincronizar_idioma_y_tema()
                        return res
                    return _envuelto
                setattr(v, nombre_m, _crear_wrapper(metodo_orig))

        for nombre_act in ("actionEnglish", "actionEspa_ol"):
            act = getattr(v, nombre_act, None)
            if act is not None:
                act.triggered.connect(lambda *_a: QTimer.singleShot(25, self.sincronizar_idioma_y_tema))

    def eventFilter(self, obj, event):
        if obj is self.ventana and event.type() in (
            QEvent.Type.StyleChange, QEvent.Type.PaletteChange, QEvent.Type.LanguageChange,
        ):
            QTimer.singleShot(15, self.sincronizar_idioma_y_tema)
        return super().eventFilter(obj, event)

    def sincronizar_idioma_y_tema(self):
        self.barra.retraducir()
        self.barra.aplicar_tema()
        self._retraducir_acciones()

    def on_cambio_ic95(self, activo: bool):
        self.mostrar_ic95 = bool(activo)
        self.act_ic95.blockSignals(True)
        self.act_ic95.setChecked(self.mostrar_ic95)
        self.act_ic95.blockSignals(False)
        self._guardar_preferencias()
        if getattr(self.ventana, "resultados_cineticos", []):
            self.ventana.actualizar_grafica()

    def on_cambio_barras_error(self, activo: bool):
        self.mostrar_barras_error = bool(activo)
        self.barra.combo_modo.setEnabled(self.barra.chk_error.isEnabled() and self.mostrar_barras_error)
        self.act_err.blockSignals(True)
        self.act_err.setChecked(self.mostrar_barras_error)
        self.act_err.blockSignals(False)
        self._guardar_preferencias()
        if getattr(self.ventana, "resultados_cineticos", []):
            self.ventana.actualizar_grafica()

    def on_cambio_modo_error(self, _idx: int):
        modo = self.barra.combo_modo.currentData()
        if modo in ("sd", "sem", "ci95", "superplot"):
            self.modo_error = modo
            self._guardar_preferencias()
            if self.mostrar_barras_error and getattr(self.ventana, "resultados_cineticos", []):
                self.ventana.actualizar_grafica()

    def mostrar_menu_replicas(self):
        v = self.ventana
        menu = QMenu(v)
        a_est = menu.addAction(_tr("menu_tabla_rep", v))
        a_agr = menu.addAction(_tr("menu_agrupar_cols", v))
        menu.addSeparator()
        a_ej = menu.addAction(_tr("menu_ejemplo_trip", v))

        pos = self.barra.btn_replicas.mapToGlobal(self.barra.btn_replicas.rect().bottomLeft())
        elegido = menu.exec(pos)
        if elegido == a_est:
            self.abrir_dialogo_estadisticas()
        elif elegido == a_agr:
            self.abrir_dialogo_agrupar_columnas()
        elif elegido == a_ej:
            self.cargar_ejemplo_triplicados()

    def abrir_dialogo_estadisticas(self):
        v = self.ventana
        datos = getattr(v, "resultados_cineticos", [])
        if not datos and hasattr(v, "extraer_datos_multivariables"):
            datos = v.extraer_datos_multivariables()

        filas_est = MotorIncertidumbreCinetica.tabla_resumen_replicas(datos or [])
        if not filas_est:
            QMessageBox.information(v, _tr("dlg_est_titulo", v), _tr("msg_sin_datos_est", v))
            return
        DialogoEstadisticasReplicas(v, filas_est).exec()

    def abrir_dialogo_agrupar_columnas(self):
        v = self.ventana
        if v.tabla_datos.columnCount() < 3:
            QMessageBox.information(v, _tr("dlg_agr_titulo", v), _tr("msg_agr_min_cols", v))
            return
        dlg = DialogoAgruparColumnasReplicas(v)
        if dlg.exec() and dlg.aplicado and v.btn_calcular.isEnabled():
            v.ejecutar_calculo()

    def cargar_ejemplo_triplicados(self):
        """Ensayo por triplicado (n=3): Hexoquinasa + 2-Desoxi-D-glucosa (inhibición competitiva)."""
        v = self.ventana
        td = v.tabla_datos
        tiene_algo = any(
            td.item(r, c) and td.item(r, c).text().strip()
            for r in range(td.rowCount()) for c in range(td.columnCount())
        )
        if tiene_algo:
            try:
                from idiomas import pregunta_si_no
                aceptar = pregunta_si_no(
                    v, _tr("confirm_ejemplo_tit", v), _tr("confirm_ejemplo_txt", v)
                )
            except Exception:
                resp = QMessageBox.question(
                    v, _tr("confirm_ejemplo_tit", v), _tr("confirm_ejemplo_txt", v),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                aceptar = resp == QMessageBox.StandardButton.Yes
            if not aceptar:
                return

        if hasattr(v, "guardar_estado_deshacer"):
            v.guardar_estado_deshacer()

        # Vmax = 125, Km = 0.45 mM, Ki(2-DG) = 0.40 mM (8 niveles [S] x 3 réplicas = 24 filas)
        filas_demo = [
            ("0.08", "18.91", "9.16", "4.94"), ("0.08", "19.71", "9.71", "4.35"), ("0.08", "17.84", "10.22", "5.39"),
            ("0.15", "29.53", "16.25", "9.31"), ("0.15", "31.52", "17.6", "8.39"), ("0.15", "32.59", "16.9", "8.89"),
            ("0.3", "47.79", "31.07", "17.26"), ("0.3", "49.92", "28.15", "16.6"), ("0.3", "52.16", "30.04", "15.74"),
            ("0.6", "68.18", "50.23", "29.42"), ("0.6", "74.75", "46.48", "27.92"), ("0.6", "71.94", "48.09", "30.71"),
            ("1.2", "91.0", "66.6", "45.25"), ("1.2", "94.14", "69.67", "47.61"), ("1.2", "87.24", "72.59", "49.21"),
            ("2.5", "109.85", "85.28", "66.51"), ("2.5", "101.88", "94.62", "73.34"), ("2.5", "105.99", "90.9", "69.69"),
            ("5.0", "110.3", "100.04", "85.5"), ("5.0", "120.86", "105.81", "90.7"), ("5.0", "115.08", "109.41", "94.65"),
            ("10.0", "126.06", "115.15", "104.85"), ("10.0", "115.43", "118.16", "110.13"), ("10.0", "120.25", "108.05", "98.42"),
        ]
        headers = ["c(S) [mM]", "v(Control)", "v(2-DG 0.45 mM)", "v(2-DG 1.35 mM)"]

        td.blockSignals(True)
        td.clear()
        td.setColumnCount(len(headers))
        td.setRowCount(len(filas_demo))
        td.setHorizontalHeaderLabels(headers)
        for r, fila in enumerate(filas_demo):
            for c, val in enumerate(fila):
                td.setItem(r, c, QTableWidgetItem(val))
        td.blockSignals(False)

        v.combo_modelos.blockSignals(True)
        v.combo_modelos.setCurrentIndex(0)
        v.combo_modelos.blockSignals(False)
        v.input_et.setText("0.015")
        v.rb_mm.setChecked(True)

        self.barra.chk_ic95.setChecked(True)
        self.barra.chk_error.setChecked(True)

        v._proyecto_modificado = True
        v.validar_estado_boton_calcular()
        if v.btn_calcular.isEnabled():
            v.ejecutar_calculo()