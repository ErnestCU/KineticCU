"""
Módulo de Precisión Estadística Exacta (GraphPad Prism Parity) para KineticCU v2.0:
  - Intervalos de confianza al 95 % con distribución t de Student exacta:
        scipy.stats.t.ppf(0.975, gl),  con gl = n - p
    sustituyendo la aproximación asintótica normal (±1.96 × EE) en tabla_resultados,
    exportaciones Excel/CSV, reportes PDF y archivos EnzymeML / STRENDA (.xml).
  - Cálculo exacto del coeficiente de determinación R² (tanto OLS como ponderado WLS 1/v²),
    R² ajustado y desviación estándar de los residuos Sy.x.
  - Atajo global Ctrl+Shift+C para copiar la gráfica activa a 300 DPI (fondo blanco de
    publicación) directamente al portapapeles de Windows/macOS/Linux.
"""

import io
import os
import math
import xml.etree.ElementTree as ET
import numpy as np
from scipy import stats

from PyQt6.QtCore import Qt, QObject, QEvent, QTimer
from PyQt6.QtGui import QAction, QColor, QImage, QKeySequence
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QHeaderView, QTableWidgetItem,
)

# =====================================================================
# DICCIONARIO BILINGÜE AUTOCONTENIDO: clave -> (Español, English)
# =====================================================================
TEXTOS_EST = {
    "hdr_r2": ("R²", "R²"),
    "na_corto": ("N/A", "N/A"),
    "fila_fallida": ("Falló / Puntos insuficientes", "Failed / Insufficient points"),
    "tip_param_t": (
        "Estimación por regresión no lineal (criterio GraphPad Prism):\n"
        "• Valor ajustado ± EE: {val} ± {err}\n"
        "• Grados de libertad: gl = n − p = {gl}  (n = {n}, p = {p})\n"
        "• Multiplicador t de Student (95%): t(0.975, {gl}) = {t_val}\n"
        "• IC 95% exacto: [{lo}, {hi}]",
        "Nonlinear regression estimate (GraphPad Prism standard):\n"
        "• Best-fit value ± SE: {val} ± {err}\n"
        "• Degrees of freedom: df = n − p = {gl}  (n = {n}, p = {p})\n"
        "• Student's t multiplier (95%): t(0.975, {gl}) = {t_val}\n"
        "• Exact 95% CI: [{lo}, {hi}]",
    ),
    "tip_param_sin_gl": (
        "• Valor ajustado: {val}\n"
        "• IC 95% no disponible (gl = n − p = {gl}; se requiere n > p y EE > 0).",
        "• Best-fit value: {val}\n"
        "• 95% CI unavailable (df = n − p = {gl}; requires n > p and SE > 0).",
    ),
    "tip_r2": (
        "Bondad de ajuste (criterio GraphPad Prism):\n"
        "• R² ({modo_w}): {r2}\n"
        "• R² ajustado: {r2_adj}\n"
        "{linea_ols_extra}"
        "• Sy.x (desv. est. residual): {syx}\n"
        "• Grados de libertad: gl = {gl}  (n = {n}, p = {p})",
        "Goodness of fit (GraphPad Prism standard):\n"
        "• R² ({modo_w}): {r2}\n"
        "• Adjusted R²: {r2_adj}\n"
        "{linea_ols_extra}"
        "• Sy.x (residual std. dev.): {syx}\n"
        "• Degrees of freedom: df = {gl}  (n = {n}, p = {p})",
    ),
    "modo_ols": ("OLS no ponderado", "Unweighted OLS"),
    "modo_wls": ("WLS ponderado 1/v²", "Weighted WLS 1/v²"),
    "linea_r2_ols": (
        "• R² no ponderado (referencia): {r2_ols}\n",
        "• Unweighted R² (reference): {r2_ols}\n",
    ),
    "act_copiar_graf": (
        "📋 Copiar gráfica al portapapeles (300 DPI)",
        "📋 Copy Plot to Clipboard (300 DPI)",
    ),
    "status_copiado_ok": (
        "✓ Gráfica copiada al portapapeles a 300 DPI (lista para pegar en Word / PowerPoint).",
        "✓ Plot copied to clipboard at 300 DPI (ready to paste into Word / PowerPoint).",
    ),
    "status_copiado_vacio": (
        "No hay ninguna gráfica calculada activa para copiar.",
        "No active calculated plot available to copy.",
    ),
}


def _detectar_idioma(ventana=None) -> str:
    """Detecta el idioma activo ('es' o 'en') sincronizado con GestorIdioma o la UI."""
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


def _tr(clave: str, ventana=None, **kwargs) -> str:
    idx = 1 if _detectar_idioma(ventana) == "en" else 0
    par = TEXTOS_EST.get(clave)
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


# =====================================================================
# MOTOR MATEMÁTICO PURO: t DE STUDENT EXACTA + R² (OLS Y WLS 1/v²)
# =====================================================================
def evaluar_modelo_individual(S: np.ndarray, cond: dict, tipo_modelo: int) -> np.ndarray:
    """Evalúa v_calc(S) para la curva ajustada en `cond` según `tipo_modelo`."""
    eps = np.finfo(float).eps
    fn_custom = cond.get("_v_pred_fn")
    if callable(fn_custom):
        return fn_custom(S, cond)

    vmax = float(cond.get("Vmax", np.nan))
    k_val = float(cond.get("K_val", np.nan))

    if tipo_modelo == 0:
        return (vmax * S) / (k_val + S + eps)
    if tipo_modelo == 1:
        n_h = float(cond.get("Param3_val", 1.0))
        return (vmax * (S ** n_h)) / ((k_val ** n_h) + (S ** n_h) + eps)
    if tipo_modelo == 2:
        ki_s = float(cond.get("Param3_val", np.nan))
        return (vmax * S) / (k_val + S + (S ** 2) / (ki_s + eps))
    return (vmax * S) / (k_val + S + eps)


def numero_parametros_modelo(cond: dict, tipo_modelo: int) -> int:
    """Determina p (parámetros ajustados) para gl = n - p."""
    if "n_params" in cond and isinstance(cond["n_params"], int) and cond["n_params"] >= 1:
        return cond["n_params"]
    if tipo_modelo in (1, 2) or ("Param3_val" in cond and cond.get("Param3_name")):
        return 3
    return 2


def calcular_estadisticos_prism(
    cond: dict, tipo_modelo: int, usar_ponderacion: bool = False
) -> dict:
    """
    Calcula y almacena en `cond`:
      - gl = n - p
      - t_crit_95 = scipy.stats.t.ppf(0.975, gl)
      - Intervalos de confianza al 95 % exactos: Vmax_ci95, K_ci95, Param3_ci95
      - R² exacto (OLS o WLS 1/v² idéntico a GraphPad Prism), R²_adj, R²_ols y Sy.x
    """
    if cond.get("failed", False):
        cond.update({
            "n_puntos": 0,
            "n_params": numero_parametros_modelo(cond, tipo_modelo),
            "gl": 0,
            "t_crit_95": np.nan,
            "R2": np.nan,
            "R2_adj": np.nan,
            "R2_ols": np.nan,
            "Syx": np.nan,
            "Vmax_ci95": None,
            "K_ci95": None,
            "Param3_ci95": None,
        })
        return cond

    S_arr = np.asarray(cond.get("S", []), dtype=float)
    v_arr = np.asarray(cond.get("v", []), dtype=float)
    # Permitir S >= 0 si algún modelo futuro (p. ej. Morrison frente a [I]) incluye 0;
    # para los modelos clásicos de velocidad vs [S] coincide con (S > 0) & (v > 0).
    usa_cero_x = bool(cond.get("_incluir_x_cero", False))
    mascara = ((S_arr >= 0) if usa_cero_x else (S_arr > 0)) & (v_arr > 0)
    S_fit = S_arr[mascara]
    v_fit = v_arr[mascara]

    n = int(len(S_fit))
    p = numero_parametros_modelo(cond, tipo_modelo)
    gl = n - p
    t_crit = float(stats.t.ppf(0.975, gl)) if gl >= 1 else np.nan

    def _par_ic95(val, err):
        if not (_es_finito(val) and _es_finito(err) and _es_finito(t_crit)):
            return None
        val_f, err_f = float(val), float(err)
        if err_f <= 0.0:
            return None
        margen = t_crit * err_f
        return (val_f - margen, val_f + margen)

    vmax_ci = _par_ic95(cond.get("Vmax"), cond.get("Vmax_err"))
    k_ci = _par_ic95(cond.get("K_val"), cond.get("K_err"))
    p3_ci = (
        _par_ic95(cond.get("Param3_val"), cond.get("Param3_err"))
        if ("Param3_val" in cond) else None
    )

    r2 = np.nan
    r2_ols = np.nan
    r2_adj = np.nan
    syx = np.nan

    if n >= 2 and _es_finito(cond.get("Vmax")) and _es_finito(cond.get("K_val")):
        try:
            v_hat = evaluar_modelo_individual(S_fit, cond, tipo_modelo)
            res_ols = v_fit - v_hat
            ss_res_ols = float(np.sum(res_ols ** 2))
            ss_tot_ols = float(np.sum((v_fit - np.mean(v_fit)) ** 2))
            if ss_tot_ols > 0.0:
                r2_ols = 1.0 - (ss_res_ols / ss_tot_ols)

            if usar_ponderacion:
                # Ponderación relativa 1/v² idéntica a KineticEngine (weights = 1/v en lmfit)
                # y a GraphPad Prism ("Weight by 1/Y²"):
                w2 = 1.0 / (np.clip(v_fit, 1e-8, None) ** 2)
                v_media_w = float(np.sum(w2 * v_fit) / np.sum(w2))
                ss_res_w = float(np.sum(w2 * (res_ols ** 2)))
                ss_tot_w = float(np.sum(w2 * ((v_fit - v_media_w) ** 2)))
                r2 = (1.0 - (ss_res_w / ss_tot_w)) if ss_tot_w > 0.0 else np.nan
                if gl >= 1:
                    syx = math.sqrt(ss_res_w / gl)
            else:
                r2 = r2_ols
                if gl >= 1:
                    syx = math.sqrt(ss_res_ols / gl)

            if gl >= 1 and n > 1 and _es_finito(r2):
                r2_adj = 1.0 - (1.0 - r2) * ((n - 1.0) / gl)
        except Exception:
            pass

    cond.update({
        "n_puntos": n,
        "n_params": p,
        "gl": gl,
        "t_crit_95": t_crit,
        "R2": r2,
        "R2_adj": r2_adj,
        "R2_ols": r2_ols,
        "Syx": syx,
        "Vmax_ci95": vmax_ci,
        "K_ci95": k_ci,
        "Param3_ci95": p3_ci,
    })
    return cond


def formatear_parametro_con_ic95(val, ci_tuple, texto_na: str = "N/A"):
    """Formatea `valor [inf, sup]` con 4 cifras significativas igual que la tabla cinética."""
    if not _es_finito(val):
        return None
    val_f = float(val)
    if ci_tuple is None:
        return f"{val_f:.4g} [{texto_na}]"
    lo, hi = ci_tuple
    if not (_es_finito(lo) and _es_finito(hi)):
        return f"{val_f:.4g} [{texto_na}]"
    return f"{val_f:.4g} [{lo:.4g}, {hi:.4g}]"


# =====================================================================
# CONTROLADOR ACOPLABLE EN 1 LÍNEA (GestorEstadisticaKCU)
# =====================================================================
class GestorEstadisticaKCU(QObject):
    """
    Se conecta al final de KineticCU_App.__init__:
        self.gestor_estadistica = GestorEstadisticaKCU(self)
    """

    def __init__(self, ventana):
        super().__init__(ventana)
        self.ventana = ventana

        self._instalar_atajo_copiar_grafica()
        self._envolver_calculo_y_tabla_resultados()
        self._envolver_exportacion_xml_strenda()
        self._conectar_observadores_idioma_tema()

        ventana.installEventFilter(self)

        # Si ya había resultados cargados antes de inicializar el gestor, actualizarlos
        if getattr(ventana, "resultados_cineticos", None):
            self.enriquecer_lista_resultados(ventana.resultados_cineticos)
            ventana.llenar_tabla_resultados()

    # -----------------------------------------------------------------
    # 1. CÁLCULO EXACTO DE IC 95% (t-STUDENT) + COLUMNA R² EN TABLA
    # -----------------------------------------------------------------
    def enriquecer_lista_resultados(self, lista_resultados):
        if not lista_resultados:
            return
        v = self.ventana
        tipo_mod = int(getattr(v, "tipo_modelo", v.combo_modelos.currentIndex()))
        usar_wls = bool(v.chk_ponderacion.isChecked())
        for cond in lista_resultados:
            calcular_estadisticos_prism(cond, tipo_mod, usar_wls)

    def _envolver_calculo_y_tabla_resultados(self):
        v = self.ventana

        orig_proc_exito = v.procesar_exito_calculo

        def _proc_exito_prism(resultados, *a, **kw):
            self.enriquecer_lista_resultados(resultados)
            return orig_proc_exito(resultados, *a, **kw)

        v.procesar_exito_calculo = _proc_exito_prism

        orig_llenar_tabla = v.llenar_tabla_resultados

        def _llenar_tabla_prism(*a, **kw):
            res = orig_llenar_tabla(*a, **kw)
            self._aplicar_ic_t_student_y_columna_r2()
            return res

        v.llenar_tabla_resultados = _llenar_tabla_prism

    def _encontrar_columnas_tabla(self, tr_wid) -> dict:
        """Localiza dinámicamente las columnas de parámetros, R² y RMSE por su encabezado."""
        mapa = {
            "k": -1,
            "vmax": -1,
            "p3": -1,
            "r2": -1,
            "rmse": -1,
        }
        for c in range(tr_wid.columnCount()):
            it = tr_wid.horizontalHeaderItem(c)
            if it is None:
                continue
            txt = it.text().strip().lower()
            if txt in ("r²", "r2", "r^2"):
                mapa["r2"] = c
            elif txt.startswith("rmse"):
                mapa["rmse"] = c
            elif txt.startswith("vmax"):
                mapa["vmax"] = c
            elif not txt.startswith("kcat") and txt.startswith(("km", "k_half", "k0.5", "k₀.₅")):
                mapa["k"] = c
            elif txt.startswith(("hill", "ki_s", "kis", "param3")):
                mapa["p3"] = c
        return mapa

    def _tooltip_parametro(self, val, err, ci_tuple, cond: dict) -> str:
        v = self.ventana
        if not _es_finito(val):
            return ""
        gl = cond.get("gl", 0)
        n = cond.get("n_puntos", 0)
        p = cond.get("n_params", 2)
        t_val = cond.get("t_crit_95", np.nan)
        if ci_tuple is not None and _es_finito(err) and _es_finito(t_val) and gl >= 1:
            return _tr(
                "tip_param_t", v,
                val=f"{float(val):.5g}",
                err=f"{float(err):.4g}",
                gl=gl, n=n, p=p,
                t_val=f"{float(t_val):.4f}",
                lo=f"{ci_tuple[0]:.4g}",
                hi=f"{ci_tuple[1]:.4g}",
            )
        return _tr("tip_param_sin_gl", v, val=f"{float(val):.5g}", gl=gl)

    def _tooltip_r2(self, cond: dict, usar_wls: bool) -> str:
        v = self.ventana
        r2 = cond.get("R2", np.nan)
        if not _es_finito(r2):
            return ""
        r2_adj = cond.get("R2_adj", np.nan)
        r2_ols = cond.get("R2_ols", np.nan)
        syx = cond.get("Syx", np.nan)
        gl = cond.get("gl", 0)
        n = cond.get("n_puntos", 0)
        p = cond.get("n_params", 2)

        modo_txt = _tr("modo_wls" if usar_wls else "modo_ols", v)
        extra_ols = ""
        if usar_wls and _es_finito(r2_ols):
            extra_ols = _tr("linea_r2_ols", v, r2_ols=f"{float(r2_ols):.4f}")

        return _tr(
            "tip_r2", v,
            modo_w=modo_txt,
            r2=f"{float(r2):.4f}",
            r2_adj=f"{float(r2_adj):.4f}" if _es_finito(r2_adj) else _tr("na_corto", v),
            linea_ols_extra=extra_ols,
            syx=f"{float(syx):.4g}" if _es_finito(syx) else _tr("na_corto", v),
            gl=gl, n=n, p=p,
        )

    def _aplicar_ic_t_student_y_columna_r2(self):
        v = self.ventana
        resultados = getattr(v, "resultados_cineticos", None)
        tr_wid = getattr(v, "tabla_resultados", None)
        if not resultados or tr_wid is None or tr_wid.columnCount() == 0:
            return

        # Asegurar que todos los diccionarios tengan las métricas exactas calculadas
        if any("t_crit_95" not in c for c in resultados):
            self.enriquecer_lista_resultados(resultados)

        usar_wls = bool(v.chk_ponderacion.isChecked())
        txt_na = _tr("na_corto", v)
        cols = self._encontrar_columnas_tabla(tr_wid)

        # Insertar la columna "R²" justo antes de "RMSE" si aún no existe
        if cols["r2"] < 0:
            pos_r2 = cols["rmse"] if cols["rmse"] >= 0 else max(1, tr_wid.columnCount() - 1)
            tr_wid.insertColumn(pos_r2)
            tr_wid.setHorizontalHeaderItem(pos_r2, QTableWidgetItem(_tr("hdr_r2", v)))
            cols = self._encontrar_columnas_tabla(tr_wid)

        es_oscuro = "oscuro" in str(getattr(v, "tema_actual", "")).lower()
        bg_alerta = QColor("#5A2328") if es_oscuro else QColor(255, 200, 200)
        bg_nan = QColor("#4A2024") if es_oscuro else QColor("#FFEBEE")

        for fila, cond in enumerate(resultados):
            if fila >= tr_wid.rowCount():
                break

            if cond.get("failed", False):
                if cols["r2"] >= 0:
                    it_ref = tr_wid.item(fila, 1)
                    txt_f = it_ref.text() if it_ref is not None else _tr("fila_fallida", v)
                    it_fail = QTableWidgetItem(txt_f)
                    it_fail.setBackground(bg_alerta)
                    tr_wid.setItem(fila, cols["r2"], it_fail)
                continue

            # 1. Actualizar Km / K_half con IC 95% exacto de t-Student
            if cols["k"] >= 0:
                k_str = formatear_parametro_con_ic95(
                    cond.get("K_val"), cond.get("K_ci95"), txt_na
                )
                it_k = tr_wid.item(fila, cols["k"])
                if it_k is None:
                    it_k = QTableWidgetItem()
                    tr_wid.setItem(fila, cols["k"], it_k)
                if k_str is None:
                    it_k.setText("—")
                    it_k.setBackground(bg_nan)
                else:
                    it_k.setText(k_str)
                    it_k.setToolTip(
                        self._tooltip_parametro(
                            cond.get("K_val"), cond.get("K_err"), cond.get("K_ci95"), cond
                        )
                    )

            # 2. Actualizar Vmax con IC 95% exacto de t-Student
            if cols["vmax"] >= 0:
                vmax_str = formatear_parametro_con_ic95(
                    cond.get("Vmax"), cond.get("Vmax_ci95"), txt_na
                )
                it_vm = tr_wid.item(fila, cols["vmax"])
                if it_vm is None:
                    it_vm = QTableWidgetItem()
                    tr_wid.setItem(fila, cols["vmax"], it_vm)
                if vmax_str is None:
                    it_vm.setText("—")
                    it_vm.setBackground(bg_nan)
                else:
                    it_vm.setText(vmax_str)
                    it_vm.setToolTip(
                        self._tooltip_parametro(
                            cond.get("Vmax"), cond.get("Vmax_err"), cond.get("Vmax_ci95"), cond
                        )
                    )

            # 3. Actualizar Parámetro 3 (Hill n / Ki_s) si está presente en el modelo activo
            if cols["p3"] >= 0 and "Param3_val" in cond:
                p3_str = formatear_parametro_con_ic95(
                    cond.get("Param3_val"), cond.get("Param3_ci95"), txt_na
                )
                it_p3 = tr_wid.item(fila, cols["p3"])
                if it_p3 is None:
                    it_p3 = QTableWidgetItem()
                    tr_wid.setItem(fila, cols["p3"], it_p3)
                if p3_str is None:
                    it_p3.setText("—")
                    it_p3.setBackground(bg_nan)
                else:
                    it_p3.setText(p3_str)
                    it_p3.setToolTip(
                        self._tooltip_parametro(
                            cond.get("Param3_val"),
                            cond.get("Param3_err"),
                            cond.get("Param3_ci95"),
                            cond,
                        )
                    )

            # 4. Poblar celda de R² (4 decimales como GraphPad Prism)
            if cols["r2"] >= 0:
                r2_val = cond.get("R2", np.nan)
                if _es_finito(r2_val):
                    it_r2 = QTableWidgetItem(f"{float(r2_val):.4f}")
                    it_r2.setToolTip(self._tooltip_r2(cond, usar_wls))
                else:
                    it_r2 = QTableWidgetItem("—")
                    it_r2.setBackground(bg_nan)
                tr_wid.setItem(fila, cols["r2"], it_r2)

        # Mantener todas las columnas distribuidas proporcionalmente (Stretch sin absorber ancho)
        hdr = tr_wid.horizontalHeader()
        if hdr is not None:
            hdr.setStretchLastSection(False)
            hdr.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    # -----------------------------------------------------------------
    # 2. CORRECCIÓN DE lowerCI / upperCI Y R² EN ENZYMEML / STRENDA XML
    # -----------------------------------------------------------------
    def _actualizar_xml_strenda_prism(self, ruta_xml: str):
        if not ruta_xml or not os.path.isfile(ruta_xml):
            return
        resultados = getattr(self.ventana, "resultados_cineticos", None)
        if not resultados:
            return

        try:
            por_nombre = {str(c.get("name", "")): c for c in resultados}
            tree = ET.parse(ruta_xml)
            root = tree.getroot()

            stat_el = root.find("StatisticalTreatment")
            if stat_el is not None and stat_el.find("ConfidenceIntervals") is None:
                ET.SubElement(
                    stat_el,
                    "ConfidenceIntervals",
                    level="95%",
                    distribution="Student-t (scipy.stats.t.ppf(0.975, n - p))",
                )

            for cond_el in root.findall(".//KineticParameters/Condition"):
                nom = cond_el.get("name", "")
                cond = por_nombre.get(nom)
                if cond is None or cond.get("failed", False):
                    continue

                if "t_crit_95" not in cond:
                    self.enriquecer_lista_resultados([cond])

                # Actualizar lowerCI y upperCI con t de Student exacta
                for p_el in cond_el.findall("Parameter"):
                    p_name = p_el.get("name", "")
                    ci_par = None
                    if p_name in ("Km", "K_half"):
                        ci_par = cond.get("K_ci95")
                    elif p_name == "Vmax":
                        ci_par = cond.get("Vmax_ci95")
                    elif p_name == cond.get("Param3_name"):
                        ci_par = cond.get("Param3_ci95")
                    else:
                        continue

                    if ci_par is not None:
                        p_el.set("lowerCI", f"{ci_par[0]:.4f}")
                        p_el.set("upperCI", f"{ci_par[1]:.4f}")
                    else:
                        p_el.set("lowerCI", "N/A")
                        p_el.set("upperCI", "N/A")

                # Añadir R² y grados de libertad gl a GoodnessOfFit si no estaban
                metricas_existentes = {
                    g.get("metric") for g in cond_el.findall("GoodnessOfFit")
                }
                r2_val = cond.get("R2", np.nan)
                gl_val = cond.get("gl", 0)

                gof_list = list(cond_el.findall("GoodnessOfFit"))
                idx_insert = list(cond_el).index(gof_list[0]) if gof_list else len(cond_el)

                if "R2" not in metricas_existentes and _es_finito(r2_val):
                    el_r2 = ET.Element(
                        "GoodnessOfFit", metric="R2", value=f"{float(r2_val):.4f}"
                    )
                    cond_el.insert(idx_insert, el_r2)
                    idx_insert += 1

                if "df" not in metricas_existentes and gl_val >= 0:
                    el_df = ET.Element("GoodnessOfFit", metric="df", value=str(gl_val))
                    cond_el.insert(idx_insert, el_df)

            ET.indent(root, space="    ", level=0)
            tree.write(ruta_xml, encoding="utf-8", xml_declaration=True)
        except Exception:
            pass

    def _envolver_exportacion_xml_strenda(self):
        v = self.ventana
        gp = getattr(v, "gestor_proyectos", None)

        def _crear_wrapper_exp(fn_exp):
            def _exp_con_prism(*a, **kw):
                orig_save = QFileDialog.getSaveFileName
                captura = {"ruta": ""}

                def _spy_save(*sa, **skw):
                    ruta_s, filtro_s = orig_save(*sa, **skw)
                    captura["ruta"] = ruta_s or ""
                    return ruta_s, filtro_s

                QFileDialog.getSaveFileName = _spy_save
                try:
                    res = fn_exp(*a, **kw)
                finally:
                    QFileDialog.getSaveFileName = orig_save

                ruta_f = captura["ruta"]
                if ruta_f and ruta_f.lower().endswith(".xml"):
                    self._actualizar_xml_strenda_prism(ruta_f)
                return res
            return _exp_con_prism

        if gp is not None and hasattr(gp, "_orig_exportar_proyecto"):
            gp._orig_exportar_proyecto = _crear_wrapper_exp(gp._orig_exportar_proyecto)
        elif hasattr(v, "exportar_proyecto_kcu"):
            v.exportar_proyecto_kcu = _crear_wrapper_exp(v.exportar_proyecto_kcu)

    # -----------------------------------------------------------------
    # 3. ATAJO GLOBAL Ctrl+Shift+C: COPIAR GRÁFICA A 300 DPI (BLANCO)
    # -----------------------------------------------------------------
    def _instalar_atajo_copiar_grafica(self):
        v = self.ventana
        # Evitar conflicto si la ventana ya registró un QAction con Ctrl+Shift+C
        for act_existente in v.findChildren(QAction):
            sc = act_existente.shortcut().toString().replace(" ", "").lower()
            if sc == "ctrl+shift+c":
                self.act_copiar_grafica = None
                return

        self.act_copiar_grafica = QAction(self)
        self.act_copiar_grafica.setShortcut(QKeySequence("Ctrl+Shift+C"))
        self.act_copiar_grafica.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        self.act_copiar_grafica.triggered.connect(self.copiar_grafica_portapapeles_300dpi)

        menu_edit = getattr(v, "menuEdit", None)
        if menu_edit is not None:
            menu_edit.addAction(self.act_copiar_grafica)
        else:
            v.addAction(self.act_copiar_grafica)

        self._retraducir_accion_copiar()

    def _retraducir_accion_copiar(self):
        if getattr(self, "act_copiar_grafica", None) is not None:
            self.act_copiar_grafica.setText(_tr("act_copiar_graf", self.ventana))

    def copiar_grafica_portapapeles_300dpi(self):
        """Copia la gráfica activa al portapapeles a 300 DPI con estética blanca de publicación."""
        v = self.ventana
        # Si app_principal ya define su método dedicado de copiado en blanco a 300 DPI, reutilizarlo
        for nombre_fn in (
            "copiar_grafica_portapapeles",
            "_copiar_grafica_portapapeles",
            "copiar_grafico_portapapeles",
        ):
            fn = getattr(v, nombre_fn, None)
            if callable(fn):
                fn()
                sb = getattr(v, "statusbar", None)
                if sb is not None:
                    sb.showMessage(_tr("status_copiado_ok", v), 4500)
                return

        resultados = getattr(v, "resultados_cineticos", None)
        fig = getattr(v, "figura", None)
        if not resultados or fig is None:
            sb = getattr(v, "statusbar", None)
            if sb is not None:
                sb.showMessage(_tr("status_copiado_vacio", v), 4000)
            return

        tema_previo = getattr(v, "tema_actual", None)
        buf = io.BytesIO()
        try:
            # Renderizar temporalmente sobre fondo blanco puro de publicación si había tema oscuro/sepia
            if tema_previo and "claro" not in str(tema_previo).lower():
                v.tema_actual = "claro_suave"
                v.actualizar_grafica()
                fig.patch.set_facecolor("#FFFFFF")
                if getattr(v, "ax", None) is not None:
                    v.ax.set_facecolor("#FFFFFF")

            fig.savefig(
                buf, format="png", dpi=300, bbox_inches="tight", facecolor="#FFFFFF"
            )
        finally:
            if tema_previo is not None and v.tema_actual != tema_previo:
                v.tema_actual = tema_previo
                v.actualizar_grafica()

        img = QImage.fromData(buf.getvalue(), "PNG")
        if not img.isNull():
            QApplication.clipboard().setImage(img)
            sb = getattr(v, "statusbar", None)
            if sb is not None:
                sb.showMessage(_tr("status_copiado_ok", v), 4500)

    # -----------------------------------------------------------------
    # SINCRONIZACIÓN AUTOMÁTICA CON IDIOMA (ES/EN) Y TEMA VISUAL
    # -----------------------------------------------------------------
    def _conectar_observadores_idioma_tema(self):
        v = self.ventana
        try:
            from idiomas import GestorIdioma
            for attr in ("registrar_observador", "suscribir", "agregar_listener"):
                fn = getattr(GestorIdioma, attr, None)
                if callable(fn):
                    fn(lambda *_a: self.sincronizar_ui())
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
                        self.sincronizar_ui()
                        return res
                    return _envuelto
                setattr(v, nombre_m, _crear_wrapper(metodo_orig))

        for nombre_act in ("actionEnglish", "actionEspa_ol"):
            act = getattr(v, nombre_act, None)
            if act is not None:
                act.triggered.connect(lambda *_a: QTimer.singleShot(25, self.sincronizar_ui))

    def sincronizar_ui(self):
        self._retraducir_accion_copiar()
        if getattr(self.ventana, "resultados_cineticos", None):
            self._aplicar_ic_t_student_y_columna_r2()

    def eventFilter(self, obj, event):
        if obj is self.ventana and event.type() in (
            QEvent.Type.StyleChange,
            QEvent.Type.PaletteChange,
            QEvent.Type.LanguageChange,
        ):
            QTimer.singleShot(20, self.sincronizar_ui)
        return super().eventFilter(obj, event)