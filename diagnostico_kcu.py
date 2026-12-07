import io
import re
import time
import textwrap
import numpy as np
import pandas as pd

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QRectF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QImage, QCursor, QShortcut, QKeySequence,
)
from PyQt6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QSplitter,
    QTextBrowser, QRadioButton, QButtonGroup, QFileDialog, QMessageBox,
    QApplication, QFrame, QSizePolicy, QMenu,
)

try:
    from componentes_kcu import ToolbarPersonalizada, configurar_ejes_origen
except Exception:
    ToolbarPersonalizada = None
    configurar_ejes_origen = None


NOMBRES_MECANISMOS = {
    "Competitive": ("Inhibición Competitiva", "Competitive Inhibition"),
    "Non-Competitive": ("Inhibición No Competitiva", "Non-Competitive Inhibition"),
    "Uncompetitive": ("Inhibición Acompetitiva", "Uncompetitive Inhibition"),
    "Mixed": ("Inhibición Mixta", "Mixed Inhibition"),
}

NOMBRES_CORTOS = {
    "Competitive": ("Competitiva", "Competitive"),
    "Non-Competitive": ("No Competitiva", "Non-Competitive"),
    "Uncompetitive": ("Acompetitiva", "Uncompetitive"),
    "Mixed": ("Mixta", "Mixed"),
}

DESCRIPCIONES_MECANISMOS = {
    "Competitive": (
        "El inhibidor compite directamente con el sustrato por el sitio activo libre "
        "(<i>E</i> + <i>I</i> ⇌ <i>EI</i>). Incrementa <b><i>K</i><sub>m</sub> aparente</b> "
        "en el factor (1 + [I]/<i>K</i><sub>i</sub>) sin alterar <b><i>V</i><sub>max</sub></b>. "
        "En Lineweaver-Burk, las rectas convergen exactamente sobre el eje vertical (0, 1/<i>V</i><sub>max</sub>).",
        "The inhibitor competes directly with substrate for the free active site "
        "(<i>E</i> + <i>I</i> ⇌ <i>EI</i>). Increases <b>apparent <i>K</i><sub>m</sub></b> "
        "by (1 + [I]/<i>K</i><sub>i</sub>) while leaving <b><i>V</i><sub>max</sub></b> unchanged. "
        "In Lineweaver-Burk space, all lines intersect on the vertical axis at (0, 1/<i>V</i><sub>max</sub>).",
    ),
    "Non-Competitive": (
        "Caso puro donde el inhibidor se une con igual afinidad a <i>E</i> y al complejo <i>ES</i> "
        "(<i>K</i><sub>ic</sub> = <i>K</i><sub>iu</sub> = <i>K</i><sub>i</sub>). Reduce "
        "<b><i>V</i><sub>max</sub> aparente</b> sin modificar <b><i>K</i><sub>m</sub></b>. "
        "En Lineweaver-Burk, las rectas intersectan sobre el eje horizontal (−1/<i>K</i><sub>m</sub>, 0).",
        "Pure mechanism where the inhibitor binds equally to free <i>E</i> and the <i>ES</i> complex "
        "(<i>K</i><sub>ic</sub> = <i>K</i><sub>iu</sub> = <i>K</i><sub>i</sub>). Decreases "
        "<b>apparent <i>V</i><sub>max</sub></b> without changing <b><i>K</i><sub>m</sub></b>. "
        "In Lineweaver-Burk space, lines converge on the horizontal axis at (−1/<i>K</i><sub>m</sub>, 0).",
    ),
    "Uncompetitive": (
        "El inhibidor reconoce exclusivamente el complejo enzima-sustrato "
        "(<i>ES</i> + <i>I</i> ⇌ <i>ESI</i>). Disminuye <b><i>V</i><sub>max</sub></b> y "
        "<b><i>K</i><sub>m</sub></b> en la misma proporción (1 + [I]/<i>K</i><sub>i</sub>), "
        "produciendo rectas estrictamente <b>paralelas</b> en Lineweaver-Burk.",
        "The inhibitor binds exclusively to the enzyme-substrate complex "
        "(<i>ES</i> + <i>I</i> ⇌ <i>ESI</i>). Lowers both <b><i>V</i><sub>max</sub></b> and "
        "<b><i>K</i><sub>m</sub></b> by the same factor (1 + [I]/<i>K</i><sub>i</sub>), "
        "yielding strictly <b>parallel</b> Lineweaver-Burk lines.",
    ),
    "Mixed": (
        "El inhibidor se une tanto a <i>E</i> libre (<i>K</i><sub>ic</sub>) como al complejo <i>ES</i> "
        "(<i>K</i><sub>iu</sub>) con afinidades distintas (factor α = <i>K</i><sub>iu</sub>/<i>K</i><sub>ic</sub> = "
        "<b>{alpha}</b>). En Lineweaver-Burk, el haz de rectas intersecta "
        "fuera de los ejes coordenados (cuadrante II si α &gt; 1, cuadrante III si α &lt; 1).",
        "The inhibitor binds both free <i>E</i> (<i>K</i><sub>ic</sub>) and <i>ES</i> "
        "(<i>K</i><sub>iu</sub>) with distinct affinities (selectivity α = <i>K</i><sub>iu</sub>/<i>K</i><sub>ic</sub> = "
        "<b>{alpha}</b>). Lineweaver-Burk lines intersect "
        "off-axis (Quadrant II when α &gt; 1, Quadrant III when α &lt; 1).",
    ),
}


def nombre_mecanismo_local(clave: str, es_es: bool, corto: bool = False) -> str:
    par = (NOMBRES_CORTOS if corto else NOMBRES_MECANISMOS).get(clave, (clave, clave))
    return par[0] if es_es else par[1]


def _fmt_num(val: float, digitos: int = 4) -> str:
    if val is None or not np.isfinite(val):
        return "—"
    av = abs(val)
    if av == 0:
        return "0"
    return f"{val:.{digitos}g}" if 1e-3 <= av < 1e5 else f"{val:.2e}"


def _extraer_raiz_quimica(nombre_col: str) -> str:
    """Obtiene la raíz química de un encabezado eliminando 'v(...)' y concentraciones con unidad."""
    s = nombre_col.strip()
    m = re.match(r"^[vV]\s*\((.*)\)$", s)
    if m:
        s = m.group(1).strip()
    s_sin_conc = re.sub(
        r"[-–:,]?\s*\d+(?:[.,]\d+)?\s*(?:[uµnmp]?M|mM|g/L|mg/mL)\b.*$",
        "", s, flags=re.IGNORECASE,
    ).strip()
    return s_sin_conc.lower() if (s_sin_conc and s_sin_conc.lower() != s.lower()) else ""


def evaluar_modelo_global(modelo_key: str, S: np.ndarray, I_val: float, info_mod: dict) -> np.ndarray:
    """Evalúa v0(S, I) usando los parámetros globales ajustados del mecanismo."""
    S_arr = np.asarray(S, dtype=float)
    I_arr = np.full_like(S_arr, float(I_val), dtype=float)
    eps = np.finfo(float).eps
    vmax, km = float(info_mod["Vmax"]), float(info_mod["Km"])

    if modelo_key == "Competitive":
        ki = max(float(info_mod.get("Ki_val", 1.0)), eps)
        return (vmax * S_arr) / (km * (1.0 + I_arr / ki) + S_arr + eps)
    if modelo_key == "Non-Competitive":
        ki = max(float(info_mod.get("Ki_val", 1.0)), eps)
        return ((vmax / (1.0 + I_arr / ki)) * S_arr) / (km + S_arr + eps)
    if modelo_key == "Uncompetitive":
        ki = max(float(info_mod.get("Ki_val", 1.0)), eps)
        return (vmax * S_arr) / (km + S_arr * (1.0 + I_arr / ki) + eps)

    kic = max(float(info_mod.get("Kic_val", 1.0)), eps)
    kiu = max(float(info_mod.get("Kiu_val", 1.0)), eps)
    return (vmax * S_arr) / (km * (1.0 + I_arr / kic) + S_arr * (1.0 + I_arr / kiu) + eps)


class WorkerDiagnosticoAvanzado(QThread):
    """Hilo secundario que calcula los ajustes globales AICc individuales y conjuntos."""

    exito = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, motor_cinetico, info_control: dict, lista_inhibidores: list, usar_ponderacion: bool):
        super().__init__()
        self.motor_cinetico = motor_cinetico
        self.info_control = info_control
        self.lista_inhibidores = lista_inhibidores
        self.usar_ponderacion = bool(usar_ponderacion)

    def _ajustar_conjunto(self, id_conj: str, es_conjunto_global: bool, curvas: list) -> dict:
        S_all = np.concatenate([c["S"] for c in curvas])
        v_all = np.concatenate([c["v"] for c in curvas])
        I_all = np.concatenate([np.full(len(c["S"]), float(c["I_val"]), dtype=float) for c in curvas])

        mascara = (S_all > 0) & (v_all > 0) & (I_all >= 0)
        S_limpio, v_limpia, I_limpio = S_all[mascara], v_all[mascara], I_all[mascara]
        n = len(v_limpia)

        res_oficial = self.motor_cinetico.diagnostico_global_inhibicion(
            S_all, v_all, I_all, self.usar_ponderacion
        )
        if not res_oficial:
            raise ValueError("No candidate inhibition model converged for this dataset.")

        v_ctrl = v_limpia[I_limpio == 0]
        S_ctrl = S_limpio[I_limpio == 0]
        vmax_est = float(np.max(v_ctrl)) if len(v_ctrl) > 0 else float(np.max(v_limpia))
        km_est = float(np.median(S_ctrl)) if len(S_ctrl) > 0 else float(np.median(S_limpio))
        pos_I = I_limpio[I_limpio > 0]
        ki_est = float(np.median(pos_I)) if len(pos_I) > 0 else 1.0
        max_I = float(np.max(pos_I)) if len(pos_I) > 0 else 1.0
        umbral_inf = max(1e6, 5e3 * max_I)

        pesos_lmfit = 1.0 / np.clip(v_limpia, 1e-8, None) if self.usar_ponderacion else None
        ss_tot = float(np.sum((v_limpia - np.mean(v_limpia)) ** 2))
        lim_seg = 1e-10

        mapa_extra = {}
        definiciones = [
            ("Competitive", self.motor_cinetico.mod_comp, 3),
            ("Non-Competitive", self.motor_cinetico.mod_nocomp, 3),
            ("Uncompetitive", self.motor_cinetico.mod_acomp, 3),
            ("Mixed", self.motor_cinetico.mod_mixta, 4),
        ]

        for nombre_mod, mod_lmfit, k_par in definiciones:
            try:
                if nombre_mod == "Mixed":
                    params = mod_lmfit.make_params(Vmax=vmax_est, Km=km_est, Ki_c=ki_est, Ki_u=ki_est)
                    params["Ki_c"].min = lim_seg
                    params["Ki_u"].min = lim_seg
                else:
                    params = mod_lmfit.make_params(Vmax=vmax_est, Km=km_est, Ki=ki_est)
                    params["Ki"].min = lim_seg
                params["Vmax"].min = lim_seg
                params["Km"].min = lim_seg

                fit_res = mod_lmfit.fit(v_limpia, params, S=S_limpio, I=I_limpio, weights=pesos_lmfit)
                ss_res = float(np.sum((v_limpia - fit_res.best_fit) ** 2))
                rmse = float(np.sqrt(ss_res / max(1, n)))
                r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else np.nan

                d = {
                    "k": k_par,
                    "n_pts": n,
                    "RMSE": rmse,
                    "R2": r2,
                    "Vmax_err": float(fit_res.params["Vmax"].stderr or 0.0),
                    "Km_err": float(fit_res.params["Km"].stderr or 0.0),
                }
                if nombre_mod == "Mixed":
                    kic_v = float(fit_res.params["Ki_c"].value)
                    kic_e = float(fit_res.params["Ki_c"].stderr or 0.0)
                    kiu_v = float(fit_res.params["Ki_u"].value)
                    kiu_e = float(fit_res.params["Ki_u"].stderr or 0.0)
                    s_kic = "Kic→∞" if kic_v > umbral_inf else f"Kic={_fmt_num(kic_v, 4)}"
                    s_kiu = "Kiu→∞" if kiu_v > umbral_inf else f"Kiu={_fmt_num(kiu_v, 4)}"
                    d.update({
                        "Kic_val": kic_v, "Kic_err": kic_e,
                        "Kiu_val": kiu_v, "Kiu_err": kiu_e,
                        "alpha": kiu_v / max(kic_v, 1e-15),
                        "Ki_compacto": f"{s_kic}, {s_kiu}",
                    })
                else:
                    ki_v = float(fit_res.params["Ki"].value)
                    ki_e = float(fit_res.params["Ki"].stderr or 0.0)
                    if ki_v > umbral_inf:
                        ki_cmp = "Ki → ∞"
                    elif 0 < ki_e < 10.0 * ki_v:
                        ki_cmp = f"{_fmt_num(ki_v, 4)} ± {_fmt_num(ki_e, 3)}"
                    else:
                        ki_cmp = _fmt_num(ki_v, 4)
                    d.update({"Ki_val": ki_v, "Ki_err": ki_e, "Ki_compacto": ki_cmp})
                mapa_extra[nombre_mod] = d
            except Exception:
                pass

        min_aicc = min(float(r["AICc"]) for r in res_oficial)
        max_w = max(float(r["Akaike_Weight"]) for r in res_oficial)

        modelos_enriquecidos = []
        for r in res_oficial:
            nom = r["Modelo"]
            ex = mapa_extra.get(nom, {})
            aicc_val = float(r["AICc"])
            w_val = float(r["Akaike_Weight"])
            modelos_enriquecidos.append({
                "Modelo": nom,
                "k": ex.get("k", 4 if nom == "Mixed" else 3),
                "n_pts": ex.get("n_pts", n),
                "AICc": aicc_val,
                "Delta_AICc": aicc_val - min_aicc,
                "Akaike_Weight": w_val,
                "Evidence_Ratio": max_w / max(w_val, 1e-9),
                "RMSE": ex.get("RMSE", np.nan),
                "R2": ex.get("R2", np.nan),
                "Vmax": float(r["Vmax"]),
                "Vmax_err": ex.get("Vmax_err", 0.0),
                "Km": float(r["Km"]),
                "Km_err": ex.get("Km_err", 0.0),
                "Ki_str": r["Ki_str"],
                "Ki_compacto": ex.get("Ki_compacto", r["Ki_str"]),
                "Ki_val": ex.get("Ki_val", ki_est),
                "Ki_err": ex.get("Ki_err", 0.0),
                "Kic_val": ex.get("Kic_val", ki_est),
                "Kic_err": ex.get("Kic_err", 0.0),
                "Kiu_val": ex.get("Kiu_val", ki_est),
                "Kiu_err": ex.get("Kiu_err", 0.0),
                "alpha": ex.get("alpha", 1.0),
            })

        return {
            "id": id_conj, "es_conjunto_global": es_conjunto_global,
            "ok": True, "curvas": curvas, "n_total": n, "modelos": modelos_enriquecidos,
        }

    def run(self):
        try:
            curva_ctrl = {
                "name": self.info_control["name"], "I_val": 0.0,
                "S": np.asarray(self.info_control["S"], dtype=float),
                "v": np.asarray(self.info_control["v"], dtype=float),
            }
            conjuntos = []
            for idx, inh in enumerate(self.lista_inhibidores):
                curva_i = {
                    "name": inh["name"], "I_val": float(inh["I_val"]),
                    "S": np.asarray(inh["S"], dtype=float),
                    "v": np.asarray(inh["v"], dtype=float),
                }
                try:
                    res_par = self._ajustar_conjunto(f"par_{idx}", False, [curva_ctrl, curva_i])
                    res_par["inh_name"] = inh["name"]
                    res_par["I_val"] = float(inh["I_val"])
                except Exception as e_par:
                    res_par = {
                        "id": f"par_{idx}", "es_conjunto_global": False,
                        "inh_name": inh["name"], "I_val": float(inh["I_val"]),
                        "ok": False, "error": str(e_par), "curvas": [curva_ctrl, curva_i], "modelos": [],
                    }
                conjuntos.append(res_par)

            indice_inicial = 0
            if len(self.lista_inhibidores) >= 2:
                todas_curvas = [curva_ctrl] + [
                    {
                        "name": inh["name"], "I_val": float(inh["I_val"]),
                        "S": np.asarray(inh["S"], dtype=float),
                        "v": np.asarray(inh["v"], dtype=float),
                    }
                    for inh in self.lista_inhibidores
                ]
                try:
                    res_multi = self._ajustar_conjunto("global_multi", True, todas_curvas)
                    conjuntos.append(res_multi)
                    raices = [_extraer_raiz_quimica(inh["name"]) for inh in self.lista_inhibidores]
                    concs = [float(inh["I_val"]) for inh in self.lista_inhibidores]
                    if all(raices) and len(set(raices)) == 1 and len(set(concs)) == len(concs):
                        indice_inicial = len(conjuntos) - 1
                except Exception:
                    pass

            if not any(c.get("ok", False) for c in conjuntos):
                self.error.emit("; ".join(c.get("error", "Error") for c in conjuntos))
                return

            self.exito.emit({
                "usar_ponderacion": self.usar_ponderacion,
                "control_name": curva_ctrl["name"],
                "conjuntos": conjuntos,
                "indice_inicial": indice_inicial,
            })
        except Exception as e:
            self.error.emit(str(e))


class WidgetBarrasAkaike(QWidget):
    """Gráfico horizontal interactivo de Pesos de Akaike (wi %) renderizado con QPainter."""

    filaSeleccionada = pyqtSignal(int)

    def __init__(self, paleta: dict, es_es: bool = True, es_oscuro: bool = False, parent=None):
        super().__init__(parent)
        self._pal = paleta
        self._es_es = es_es
        self._es_oscuro = es_oscuro
        self._modelos = []
        self._idx_sel = 0
        self._idx_hover = -1
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(148)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def actualizar_datos(self, modelos: list, idx_sel: int = 0):
        self._modelos = list(modelos or [])
        self._idx_sel = max(0, min(idx_sel, len(self._modelos) - 1)) if self._modelos else 0
        self.setFixedHeight(max(136, 18 + len(self._modelos) * 32))
        self.update()

    def establecer_seleccion(self, idx: int):
        if 0 <= idx < len(self._modelos) and idx != self._idx_sel:
            self._idx_sel = idx
            self.update()

    def _fila_en_pos(self, y: float) -> int:
        if not self._modelos:
            return -1
        alto_fila = (self.height() - 18.0) / max(1, len(self._modelos))
        idx = int((y - 9.0) // max(1.0, alto_fila))
        return idx if 0 <= idx < len(self._modelos) else -1

    def mouseMoveEvent(self, event):
        nuevo = self._fila_en_pos(event.position().y())
        if nuevo != self._idx_hover:
            self._idx_hover = nuevo
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._idx_hover = -1
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            idx = self._fila_en_pos(event.position().y())
            if 0 <= idx < len(self._modelos):
                self._idx_sel = idx
                self.update()
                self.filaSeleccionada.emit(idx)
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        W, H = float(self.width()), float(self.height())
        pal = self._pal

        painter.setPen(QPen(QColor(pal["border"]), 1.0))
        painter.setBrush(QBrush(QColor(pal["panel_bg"])))
        painter.drawRoundedRect(QRectF(0.5, 0.5, W - 1.0, H - 1.0), 7.0, 7.0)

        if not self._modelos:
            painter.end()
            return

        n = len(self._modelos)
        margen_v = 8.0
        alto_fila = (H - 2.0 * margen_v) / n
        w_lbl = min(195.0, max(120.0, W * 0.35))
        w_der = 114.0
        x_bar = w_lbl + 12.0
        w_bar = max(40.0, W - x_bar - w_der - 10.0)

        fuente_base = QFont(self.font())
        fuente_base.setPointSizeF(8.8)

        for i, m in enumerate(self._modelos):
            y0 = margen_v + i * alto_fila
            rect_fila = QRectF(4.0, y0 + 1.0, W - 8.0, alto_fila - 2.0)
            es_sel = i == self._idx_sel

            if es_sel:
                c_sel = QColor(pal["accent"])
                c_sel.setAlpha(36)
                painter.setPen(QPen(QColor(pal["accent"]), 1.1))
                painter.setBrush(QBrush(c_sel))
                painter.drawRoundedRect(rect_fila, 5.0, 5.0)
            elif i == self._idx_hover:
                c_hov = QColor(pal["btn_hover"])
                c_hov.setAlpha(125)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(c_hov))
                painter.drawRoundedRect(rect_fila, 5.0, 5.0)

            pref = "🏆 " if i == 0 else f"{i + 1}. "
            nom_corto = nombre_mecanismo_local(m["Modelo"], self._es_es, corto=True)
            f_txt = QFont(fuente_base)
            f_txt.setBold(i == 0 or es_sel)
            painter.setFont(f_txt)
            painter.setPen(QColor(pal["text"] if (i == 0 or es_sel) else pal["text_muted"]))

            txt_izq = painter.fontMetrics().elidedText(
                pref + nom_corto, Qt.TextElideMode.ElideRight, int(w_lbl - 10)
            )
            painter.drawText(
                QRectF(12.0, y0, w_lbl - 8.0, alto_fila),
                int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                txt_izq,
            )

            alto_barra = min(14.0, alto_fila * 0.46)
            y_bar = y0 + (alto_fila - alto_barra) / 2.0
            painter.setPen(QPen(QColor(pal["border"]), 0.8))
            painter.setBrush(QBrush(QColor(pal["alt_bg"])))
            painter.drawRoundedRect(QRectF(x_bar, y_bar, w_bar, alto_barra), 5.0, 5.0)

            w_pct = max(0.0, min(100.0, float(m["Akaike_Weight"])))
            if w_pct > 0.2:
                ancho_fill = min(w_bar, max(5.0, w_bar * (w_pct / 100.0)))
                if i == 0:
                    color_barra = QColor("#10B981" if self._es_oscuro else "#059669")
                elif w_pct >= 12.0:
                    color_barra = QColor(pal["accent"])
                else:
                    color_barra = QColor(pal["sp_pill"])
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(color_barra))
                painter.drawRoundedRect(QRectF(x_bar, y_bar, ancho_fill, alto_barra), 5.0, 5.0)

            f_val = QFont(fuente_base)
            f_val.setPointSizeF(8.3)
            f_val.setBold(i == 0)
            painter.setFont(f_val)
            painter.setPen(QColor(pal["text"] if i == 0 else pal["text_muted"]))
            painter.drawText(
                QRectF(x_bar + w_bar + 6.0, y0, w_der - 8.0, alto_fila),
                int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight),
                f"{w_pct:5.1f}%  (Δ{m['Delta_AICc']:.1f})",
            )

        painter.end()


class DialogoDiagnosticoAICc(QDialog):
    """Panel científico interactivo para explorar el Diagnóstico Global de Inhibición por AICc."""

    MARCADORES = ["o", "s", "^", "D", "v", "P", "X", "*"]

    def __init__(self, datos_diag: dict, es_es: bool, paleta: dict, paleta_blanca: dict, es_oscuro: bool = False, parent=None):
        super().__init__(parent)
        self._datos = datos_diag
        self._es_es = bool(es_es)
        self._pal = paleta
        self._pal_blanca = paleta_blanca
        self._es_oscuro = bool(es_oscuro)
        self._conjuntos = [c for c in datos_diag.get("conjuntos", []) if c.get("ok", False)]
        self._idx_conjunto = 0
        self._idx_modelo = 0
        self._exportando_img = False
        self._titulo_graf_raw = ""
        self._subtitulo_graf_raw = ""
        self._artista_sub = None
        self._ultimo_menu_ts = 0.0

        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self.setWindowTitle(
            "Diagnóstico Global de Mecanismos de Inhibición (AICc)"
            if self._es_es else "Global Inhibition Mechanism Diagnostics (AICc)"
        )
        self.resize(1080, 690)
        self.setMinimumSize(780, 520)

        self._construir_interfaz()
        self._configurar_menus_y_atajos()

        idx_ini = int(datos_diag.get("indice_inicial", 0))
        conjuntos_orig = datos_diag.get("conjuntos", [])
        if 0 <= idx_ini < len(conjuntos_orig) and conjuntos_orig[idx_ini].get("ok", False):
            id_obj = conjuntos_orig[idx_ini]["id"]
            for j, c in enumerate(self._conjuntos):
                if c["id"] == id_obj:
                    self._idx_conjunto = j
                    break

        self.combo_conjuntos.blockSignals(True)
        self.combo_conjuntos.setCurrentIndex(self._idx_conjunto)
        self.combo_conjuntos.blockSignals(False)
        self._cargar_conjunto_activo(self._idx_conjunto)

    def showEvent(self, event):
        super().showEvent(event)
        try:
            from app_principal import aplicar_barra_titulo_windows
            aplicar_barra_titulo_windows(self, self._es_oscuro)
        except Exception:
            pass

    def _construir_interfaz(self):
        pal = self._pal
        layout_raiz = QVBoxLayout(self)
        layout_raiz.setContentsMargins(16, 14, 16, 14)
        layout_raiz.setSpacing(10)

        fila_top = QHBoxLayout()
        fila_top.setSpacing(10)
        lbl_sel = QLabel("Conjunto analizado:" if self._es_es else "Analyzed dataset:", self)
        lbl_sel.setStyleSheet("font-weight: bold;")
        fila_top.addWidget(lbl_sel)

        self.combo_conjuntos = QComboBox(self)
        self.combo_conjuntos.setMinimumWidth(420)
        self.combo_conjuntos.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        for idx, conj in enumerate(self._conjuntos):
            mejor = conj["modelos"][0]
            nom_gan = nombre_mecanismo_local(mejor["Modelo"], self._es_es, corto=False)
            w_gan = mejor["Akaike_Weight"]
            if conj.get("es_conjunto_global", False):
                n_inh = len(conj["curvas"]) - 1
                etq = (
                    f"🌐 Ajuste Global Conjunto (Control + {n_inh} curvas [I])  ➔  {nom_gan} ({w_gan:.1f}%)"
                    if self._es_es
                    else f"🌐 Combined Global Fit (Control + {n_inh} [I] curves)  ➔  {nom_gan} ({w_gan:.1f}%)"
                )
            else:
                etq = f"{idx + 1}. {conj['inh_name']}  ([I] = {_fmt_num(conj['I_val'])})  ➔  {nom_gan} ({w_gan:.1f}%)"
            self.combo_conjuntos.addItem(etq)
        fila_top.addWidget(self.combo_conjuntos, 1)

        metodo_str = "WLS (1/v²)" if self._datos.get("usar_ponderacion", False) else "OLS"
        lbl_metodo = QLabel(f"{'Ponderación' if self._es_es else 'Weighting'}: {metodo_str}", self)
        lbl_metodo.setStyleSheet(
            f"background-color: {pal['alt_bg']}; color: {pal['text_muted']}; "
            f"border: 1px solid {pal['border']}; border-radius: 5px; padding: 4px 10px; font-weight: 600;"
        )
        fila_top.addWidget(lbl_metodo)
        layout_raiz.addLayout(fila_top)

        self.frame_veredicto = QFrame(self)
        self.frame_veredicto.setStyleSheet(
            f"QFrame {{ background-color: {pal['header_bg']}; border: 1px solid {pal['border']}; "
            f"border-left: 5px solid {pal['accent']}; border-radius: 6px; }}"
        )
        l_ver = QVBoxLayout(self.frame_veredicto)
        l_ver.setContentsMargins(12, 8, 12, 8)
        l_ver.setSpacing(2)
        self.lbl_veredicto_titulo = QLabel(self.frame_veredicto)
        self.lbl_veredicto_titulo.setWordWrap(True)
        self.lbl_veredicto_titulo.setStyleSheet("border: none; font-size: 11pt; font-weight: bold;")
        self.lbl_veredicto_sub = QLabel(self.frame_veredicto)
        self.lbl_veredicto_sub.setWordWrap(True)
        self.lbl_veredicto_sub.setStyleSheet(f"border: none; font-size: 9.2pt; color: {pal['text_muted']};")
        l_ver.addWidget(self.lbl_veredicto_titulo)
        l_ver.addWidget(self.lbl_veredicto_sub)
        layout_raiz.addWidget(self.frame_veredicto)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.setChildrenCollapsible(False)

        panel_izq = QWidget(self.splitter)
        l_izq = QVBoxLayout(panel_izq)
        l_izq.setContentsMargins(0, 0, 6, 0)
        l_izq.setSpacing(8)

        lbl_barras = QLabel(
            "Probabilidad de Akaike por Mecanismo (clic para inspeccionar ajuste):"
            if self._es_es else "Akaike Probability by Mechanism (click to inspect global fit):",
            panel_izq,
        )
        lbl_barras.setStyleSheet("font-weight: 600; font-size: 9.5pt;")
        l_izq.addWidget(lbl_barras)

        self.widget_barras = WidgetBarrasAkaike(pal, es_es=self._es_es, es_oscuro=self._es_oscuro, parent=panel_izq)
        l_izq.addWidget(self.widget_barras)

        self.tabla_aicc = QTableWidget(0, 7, panel_izq)
        headers_tab = (
            ["Mecanismo", "k", "AICc", "ΔAICc", "Peso wᵢ (%)", "RMSE", "Constante(s) Ki"]
            if self._es_es else ["Mechanism", "k", "AICc", "ΔAICc", "Weight wᵢ (%)", "RMSE", "Ki Constant(s)"]
        )
        self.tabla_aicc.setHorizontalHeaderLabels(headers_tab)
        self.tabla_aicc.verticalHeader().setVisible(False)
        self.tabla_aicc.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla_aicc.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla_aicc.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabla_aicc.setAlternatingRowColors(True)
        self.tabla_aicc.setMinimumHeight(148)
        hh = self.tabla_aicc.horizontalHeader()
        hh.setStretchLastSection(False)
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col_rc in (1, 2, 3, 4, 5):
            hh.setSectionResizeMode(col_rc, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        l_izq.addWidget(self.tabla_aicc, 1)

        self.visor_interpretacion = QTextBrowser(panel_izq)
        self.visor_interpretacion.setOpenExternalLinks(False)
        self.visor_interpretacion.setMinimumHeight(130)
        self.visor_interpretacion.setStyleSheet(
            f"QTextBrowser {{ background-color: {pal['panel_bg']}; color: {pal['text']}; "
            f"border: 1px solid {pal['border']}; border-radius: 6px; padding: 8px; font-size: 9.4pt; }}"
        )
        l_izq.addWidget(self.visor_interpretacion, 1)

        panel_der = QWidget(self.splitter)
        l_der = QVBoxLayout(panel_der)
        l_der.setContentsMargins(6, 0, 0, 0)
        l_der.setSpacing(6)

        fila_modos = QHBoxLayout()
        fila_modos.setSpacing(10)
        self.rb_directo = QRadioButton("v₀ vs [S] (Global)", panel_der)
        self.rb_lb_diag = QRadioButton("Lineweaver-Burk", panel_der)
        self.rb_res_diag = QRadioButton("Residuos Globales" if self._es_es else "Global Residuals", panel_der)
        self.rb_directo.setChecked(True)
        self.grupo_vista = QButtonGroup(self)
        for rb in (self.rb_directo, self.rb_lb_diag, self.rb_res_diag):
            self.grupo_vista.addButton(rb)
            fila_modos.addWidget(rb)
        fila_modos.addStretch()
        l_der.addLayout(fila_modos)

        self.figura = Figure(figsize=(5.0, 4.0), dpi=100)
        self.canvas = FigureCanvas(self.figura)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.ax = self.figura.add_subplot(111)
        self.canvas.mpl_connect("resize_event", self._ajustar_layout_grafica)

        if ToolbarPersonalizada is not None:
            self.toolbar = ToolbarPersonalizada(self.canvas, panel_der)
            self.toolbar.setMinimumHeight(20)
            l_der.addWidget(self.toolbar)

        l_der.addWidget(self.canvas, 1)

        panel_izq.setMinimumWidth(360)
        panel_der.setMinimumWidth(330)
        self.splitter.addWidget(panel_izq)
        self.splitter.addWidget(panel_der)
        self.splitter.setStretchFactor(0, 50)
        self.splitter.setStretchFactor(1, 50)
        self.splitter.setSizes([530, 520])
        layout_raiz.addWidget(self.splitter, 1)

        fila_bot = QHBoxLayout()
        fila_bot.setSpacing(8)
        self.lbl_estado = QLabel("", self)
        self.lbl_estado.setStyleSheet(f"color: {pal['text_muted']}; font-size: 9pt;")
        fila_bot.addWidget(self.lbl_estado, 1)

        btn_copiar = QPushButton("Copiar Resumen y Tabla" if self._es_es else "Copy Summary & Table", self)
        btn_copiar.clicked.connect(self._copiar_resumen_portapapeles)
        btn_exp_tab = QPushButton("Exportar Tabla (Excel / CSV)" if self._es_es else "Export Table (Excel / CSV)", self)
        btn_exp_tab.clicked.connect(self._exportar_tabla_archivo)
        btn_exp_img = QPushButton("Guardar Gráfica (300 DPI)" if self._es_es else "Save Plot (300 DPI)", self)
        btn_exp_img.clicked.connect(self._exportar_grafica_diagnostico)
        btn_cerrar = QPushButton("Cerrar" if self._es_es else "Close", self)
        btn_cerrar.setObjectName("btn_calcular")
        btn_cerrar.setDefault(True)
        btn_cerrar.clicked.connect(self.accept)

        for b in (btn_copiar, btn_exp_tab, btn_exp_img, btn_cerrar):
            fila_bot.addWidget(b)
        layout_raiz.addLayout(fila_bot)

        self.combo_conjuntos.currentIndexChanged.connect(self._cargar_conjunto_activo)
        self.widget_barras.filaSeleccionada.connect(self._seleccionar_modelo_indice)
        self.tabla_aicc.currentCellChanged.connect(lambda fila, _c, _fp, _cp: self._seleccionar_modelo_indice(fila))
        self.grupo_vista.buttonClicked.connect(lambda _b: self._dibujar_grafica_diagnostico())

    def _configurar_menus_y_atajos(self):
        for w in (self.tabla_aicc, self.tabla_aicc.viewport(), self.tabla_aicc.horizontalHeader()):
            w.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            w.customContextMenuRequested.connect(self._menu_contextual_tabla)
        self.canvas.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.canvas.customContextMenuRequested.connect(self._menu_contextual_grafica)

        QShortcut(QKeySequence.StandardKey.Copy, self.tabla_aicc, activated=self._copiar_resumen_portapapeles)
        QShortcut(QKeySequence("Ctrl+1"), self, activated=lambda: self._cambiar_vista_rb(self.rb_directo))
        QShortcut(QKeySequence("Ctrl+2"), self, activated=lambda: self._cambiar_vista_rb(self.rb_lb_diag))
        QShortcut(QKeySequence("Ctrl+3"), self, activated=lambda: self._cambiar_vista_rb(self.rb_res_diag))

    def _cambiar_vista_rb(self, rb: QRadioButton):
        rb.setChecked(True)
        self._dibujar_grafica_diagnostico()

    def _menu_contextual_tabla(self, _pos):
        ahora = time.monotonic()
        if ahora - self._ultimo_menu_ts < 0.08:
            return
        self._ultimo_menu_ts = ahora

        pos_global = QCursor.pos()
        fila = self.tabla_aicc.rowAt(self.tabla_aicc.viewport().mapFromGlobal(pos_global).y())
        if 0 <= fila < self.tabla_aicc.rowCount():
            self._seleccionar_modelo_indice(fila)

        menu = QMenu(self)
        menu.addAction("Copiar fila seleccionada" if self._es_es else "Copy selected row", self._copiar_fila_actual)
        menu.addAction(
            "Copiar resumen y tabla AICc\tCtrl+C" if self._es_es else "Copy summary & AICc table\tCtrl+C",
            self._copiar_resumen_portapapeles,
        )
        menu.addSeparator()
        menu.addAction("Exportar tabla (Excel / CSV)..." if self._es_es else "Export table (Excel / CSV)...", self._exportar_tabla_archivo)
        menu.exec(pos_global)

    def _copiar_fila_actual(self):
        r = self.tabla_aicc.currentRow()
        if r < 0:
            return
        cols = [self.tabla_aicc.horizontalHeaderItem(c).text() for c in range(self.tabla_aicc.columnCount())]
        vals = [self.tabla_aicc.item(r, c).text() if self.tabla_aicc.item(r, c) else "" for c in range(self.tabla_aicc.columnCount())]
        QApplication.clipboard().setText("\t".join(cols) + "\n" + "\t".join(vals) + "\n")
        self.lbl_estado.setText("✔ Fila copiada al portapapeles." if self._es_es else "✔ Row copied to clipboard.")

    def _menu_contextual_grafica(self, pos):
        menu = QMenu(self)
        menu.addAction(
            "Copiar gráfica al portapapeles (300 DPI, fondo blanco)" if self._es_es else "Copy plot to clipboard (300 DPI, white background)",
            self._copiar_grafica_portapapeles,
        )
        menu.addAction("Guardar gráfica (300 DPI)..." if self._es_es else "Save plot (300 DPI)...", self._exportar_grafica_diagnostico)
        menu.addSeparator()
        sub = menu.addMenu("Vista de diagnóstico" if self._es_es else "Diagnostic view")
        for rb in (self.rb_directo, self.rb_lb_diag, self.rb_res_diag):
            a = sub.addAction(rb.text())
            a.setCheckable(True)
            a.setChecked(rb.isChecked())
            a.triggered.connect(lambda _chk=False, r=rb: self._cambiar_vista_rb(r))
        if hasattr(self, "toolbar") and self.toolbar is not None:
            menu.addSeparator()
            menu.addAction("Restablecer zoom original" if self._es_es else "Reset original zoom", self.toolbar.home)
        menu.exec(self.canvas.mapToGlobal(pos))

    def _copiar_grafica_portapapeles(self):
        buf = io.BytesIO()
        w_prev, h_prev = self.figura.get_size_inches()
        self._exportando_img = True
        try:
            self.figura.set_size_inches(6.4, 4.7, forward=False)
            self._dibujar_grafica_diagnostico()
            self.figura.savefig(buf, format="png", dpi=300, bbox_inches="tight", facecolor="white")
        finally:
            self._exportando_img = False
            self.figura.set_size_inches(w_prev, h_prev, forward=False)
            self._dibujar_grafica_diagnostico()
        img = QImage.fromData(buf.getvalue(), "PNG")
        if not img.isNull():
            QApplication.clipboard().setImage(img)
            self.lbl_estado.setText("✔ Gráfica copiada al portapapeles (300 DPI)." if self._es_es else "✔ Plot copied to clipboard (300 DPI).")

    def _clasificar_evidencia_aicc(self, modelos: list) -> str:
        if len(modelos) < 2:
            return "Único modelo convergente" if self._es_es else "Single converged model"
        d2 = float(modelos[1]["AICc"] - modelos[0]["AICc"])
        if d2 >= 10.0:
            return f"Evidencia estadística decisiva frente al 2.º modelo (ΔAICc = +{d2:.2f})" if self._es_es else f"Decisive statistical support over runner-up (ΔAICc = +{d2:.2f})"
        if d2 >= 4.0:
            return f"Evidencia fuerte frente al 2.º modelo (ΔAICc = +{d2:.2f})" if self._es_es else f"Strong statistical support over runner-up (ΔAICc = +{d2:.2f})"
        if d2 >= 2.0:
            return f"Evidencia sustancial / positiva frente al 2.º modelo (ΔAICc = +{d2:.2f})" if self._es_es else f"Substantial positive support over runner-up (ΔAICc = +{d2:.2f})"
        seg = nombre_mecanismo_local(modelos[1]["Modelo"], self._es_es, corto=True)
        return (
            f"Soporte compartido con {seg} (ΔAICc = +{d2:.2f} < 2; se sugiere ampliar rango de [S] e [I])"
            if self._es_es else f"Shared support with {seg} (ΔAICc = +{d2:.2f} < 2; consider wider [S] and [I] range)"
        )

    def _cargar_conjunto_activo(self, idx: int):
        if not (0 <= idx < len(self._conjuntos)):
            return
        self._idx_conjunto = idx
        conj = self._conjuntos[idx]
        modelos = conj["modelos"]
        gan = modelos[0]
        nom_gan = nombre_mecanismo_local(gan["Modelo"], self._es_es, corto=False)
        ev_txt = self._clasificar_evidencia_aicc(modelos)

        if self._es_es:
            self.lbl_veredicto_titulo.setText(f"🏆 Mecanismo más probable: {nom_gan.upper()}  —  Peso de Akaike: {gan['Akaike_Weight']:.1f}%")
            self.lbl_veredicto_sub.setText(f"{ev_txt}   |   Vmax global = {_fmt_num(gan['Vmax'])}   |   Km global = {_fmt_num(gan['Km'])}   |   {gan['Ki_compacto']}   |   N = {conj['n_total']} puntos")
        else:
            self.lbl_veredicto_titulo.setText(f"🏆 Most Probable Mechanism: {nom_gan.upper()}  —  Akaike Weight: {gan['Akaike_Weight']:.1f}%")
            self.lbl_veredicto_sub.setText(f"{ev_txt}   |   Global Vmax = {_fmt_num(gan['Vmax'])}   |   Global Km = {_fmt_num(gan['Km'])}   |   {gan['Ki_compacto']}   |   N = {conj['n_total']} points")

        self.tabla_aicc.blockSignals(True)
        self.tabla_aicc.setRowCount(len(modelos))
        for r_idx, m in enumerate(modelos):
            nom_loc = nombre_mecanismo_local(m["Modelo"], self._es_es, corto=True)
            celdas = [
                f"★ {nom_loc}" if r_idx == 0 else nom_loc,
                str(m["k"]),
                f"{m['AICc']:.2f}",
                f"+{m['Delta_AICc']:.2f}" if r_idx > 0 else "0.00",
                f"{m['Akaike_Weight']:.1f}%",
                _fmt_num(m["RMSE"], 4),
                m["Ki_compacto"],
            ]
            tip = (
                f"{nombre_mecanismo_local(m['Modelo'], self._es_es)}\n"
                f"Vmax = {_fmt_num(m['Vmax'])} ± {_fmt_num(m['Vmax_err'], 3)}\n"
                f"Km = {_fmt_num(m['Km'])} ± {_fmt_num(m['Km_err'], 3)}\n"
                f"Ki: {m['Ki_str']}"
            )
            for c_idx, texto_c in enumerate(celdas):
                it = QTableWidgetItem(texto_c)
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c_idx in (1, 2, 3, 4, 5) else (Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft))
                if r_idx == 0:
                    f_b = it.font()
                    f_b.setBold(True)
                    it.setFont(f_b)
                it.setToolTip(tip)
                self.tabla_aicc.setItem(r_idx, c_idx, it)
        self.tabla_aicc.selectRow(0)
        self.tabla_aicc.blockSignals(False)

        self._idx_modelo = 0
        self.widget_barras.actualizar_datos(modelos, 0)
        self._actualizar_ficha_mecanistica()
        self._dibujar_grafica_diagnostico()

    def _seleccionar_modelo_indice(self, idx: int):
        modelos = self._conjuntos[self._idx_conjunto]["modelos"]
        if not (0 <= idx < len(modelos)):
            return
        self._idx_modelo = idx
        self.widget_barras.establecer_seleccion(idx)
        if self.tabla_aicc.currentRow() != idx:
            self.tabla_aicc.blockSignals(True)
            self.tabla_aicc.selectRow(idx)
            self.tabla_aicc.blockSignals(False)
        self._actualizar_ficha_mecanistica()
        self._dibujar_grafica_diagnostico()

    def _actualizar_ficha_mecanistica(self):
        m = self._conjuntos[self._idx_conjunto]["modelos"][self._idx_modelo]
        clave = m["Modelo"]
        nom_largo = nombre_mecanismo_local(clave, self._es_es, corto=False)
        es_ganador = self._idx_modelo == 0
        col_ok = "#34D399" if self._es_oscuro else "#047857"
        par_desc = DESCRIPCIONES_MECANISMOS.get(clave, ("", ""))
        texto_desc = (par_desc[0] if self._es_es else par_desc[1]).format(alpha=_fmt_num(m.get("alpha", 1.0), 3))

        if self._es_es:
            insignia = (
                f"<span style='color:{col_ok}; font-weight:bold;'>★ MODELO ÓPTIMO AICc</span>"
                if es_ganador else
                f"<span style='color:{self._pal['accent']}; font-weight:bold;'>🔍 Inspeccionando candidato #{self._idx_modelo + 1} "
                f"(ΔAICc = +{m['Delta_AICc']:.2f}, {m['Evidence_Ratio']:.1f}× menos verosímil que el óptimo)</span>"
            )
            lbl_const = "Constante(s)"
        else:
            insignia = (
                f"<span style='color:{col_ok}; font-weight:bold;'>★ OPTIMAL AICc MODEL</span>"
                if es_ganador else
                f"<span style='color:{self._pal['accent']}; font-weight:bold;'>🔍 Inspecting candidate #{self._idx_modelo + 1} "
                f"(ΔAICc = +{m['Delta_AICc']:.2f}, {m['Evidence_Ratio']:.1f}× less likely than winner)</span>"
            )
            lbl_const = "Constant(s)"

        self.visor_interpretacion.setHtml(
            f"<div style='line-height:1.38;'>"
            f"<p style='margin:0 0 5px 0;'>{insignia} — <b>{nom_largo}</b></p>"
            f"<p style='margin:0 0 6px 0; color:{self._pal['text_muted']}; font-size:9pt;'>"
            f"<b><i>V</i><sub>max</sub>:</b> {_fmt_num(m['Vmax'])} ± {_fmt_num(m['Vmax_err'], 3)} &nbsp;|&nbsp; "
            f"<b><i>K</i><sub>m</sub>:</b> {_fmt_num(m['Km'])} ± {_fmt_num(m['Km_err'], 3)} &nbsp;|&nbsp; "
            f"<b>{lbl_const}:</b> {m['Ki_compacto']} &nbsp;|&nbsp; "
            f"<b><i>R</i>²:</b> {_fmt_num(m['R2'], 4)}</p>"
            f"<p style='margin:0;'>{texto_desc}</p></div>"
        )

    def _obtener_paleta_mpl(self) -> dict:
        return self._pal_blanca if self._exportando_img else self._pal

    def _dibujar_grafica_diagnostico(self):
        if not self._conjuntos:
            return
        conj = self._conjuntos[self._idx_conjunto]
        m = conj["modelos"][self._idx_modelo]
        clave = m["Modelo"]
        curvas = conj["curvas"]
        pal = self._obtener_paleta_mpl()
        colores = list(pal["curvas_color"])

        self.figura.clf()
        self.figura.patch.set_facecolor(pal["mpl_fig"])
        self.ax = self.figura.add_subplot(111)
        self.ax.set_facecolor(pal["mpl_ax"])
        self._artista_sub = None

        nom_mod = nombre_mecanismo_local(clave, self._es_es, corto=False)
        pref_mod = "Modelo" if self._es_es else "Model"
        self._subtitulo_graf_raw = f"{pref_mod}: {nom_mod}  •  wᵢ = {m['Akaike_Weight']:.1f}%  •  {m['Ki_compacto']}"
        max_S = max(float(np.max(c["S"])) for c in curvas if len(c["S"]) > 0)

        if self.rb_directo.isChecked():
            self._titulo_graf_raw = "Ajuste Global simultáneo v₀ vs [S]" if self._es_es else "Simultaneous Global Fit v₀ vs [S]"
            self.ax.set_xlabel("[S]")
            self.ax.set_ylabel("v₀")
            S_teo = np.linspace(0.0, max_S * 1.15, 140)
            for idx_c, c in enumerate(curvas):
                col = colores[idx_c % len(colores)]
                mk = self.MARCADORES[idx_c % len(self.MARCADORES)]
                self.ax.plot(c["S"], c["v"], mk, color=col, markersize=6, label=f"{c['name']} ([I]={_fmt_num(c['I_val'])})")
                self.ax.plot(S_teo, evaluar_modelo_global(clave, S_teo, c["I_val"], m), "-", color=col, linewidth=2.0)
            if configurar_ejes_origen is not None:
                configurar_ejes_origen(self.ax)

        elif self.rb_lb_diag.isChecked():
            self._titulo_graf_raw = "Diagnóstico Global Lineweaver-Burk" if self._es_es else "Global Lineweaver-Burk Diagnostics"
            self.ax.set_xlabel("1 / [S]")
            self.ax.set_ylabel("1 / v₀")
            vmax, km = max(float(m["Vmax"]), 1e-12), max(float(m["Km"]), 1e-12)
            inv_S_all = [1.0 / c["S"][(c["S"] > 0) & (c["v"] > 0)] for c in curvas if np.any((c["S"] > 0) & (c["v"] > 0))]
            max_inv_S = float(np.max(np.concatenate(inv_S_all))) if inv_S_all else 1.0

            lineas_lb, x_cuts = [], []
            for c in curvas:
                I_v = float(c["I_val"])
                if clave == "Competitive":
                    ki = max(float(m["Ki_val"]), 1e-12)
                    pend, inter = (km * (1.0 + I_v / ki)) / vmax, 1.0 / vmax
                elif clave == "Non-Competitive":
                    ki = max(float(m["Ki_val"]), 1e-12)
                    pend, inter = (km * (1.0 + I_v / ki)) / vmax, (1.0 + I_v / ki) / vmax
                elif clave == "Uncompetitive":
                    ki = max(float(m["Ki_val"]), 1e-12)
                    pend, inter = km / vmax, (1.0 + I_v / ki) / vmax
                else:
                    kic, kiu = max(float(m["Kic_val"]), 1e-12), max(float(m["Kiu_val"]), 1e-12)
                    pend, inter = (km * (1.0 + I_v / kic)) / vmax, (1.0 + I_v / kiu) / vmax
                xc = -inter / max(pend, 1e-15)
                x_cuts.append(xc)
                lineas_lb.append((pend, inter, xc))

            pto_int = None
            if clave == "Competitive":
                pto_int = (0.0, 1.0 / vmax)
            elif clave == "Non-Competitive":
                pto_int = (-1.0 / km, 0.0)
            elif clave == "Mixed":
                kic, kiu = max(float(m["Kic_val"]), 1e-12), max(float(m["Kiu_val"]), 1e-12)
                x_i, y_i = -kic / (km * kiu), (1.0 - kic / kiu) / vmax
                if abs(x_i) <= 2.2 * max_inv_S:
                    pto_int = (x_i, y_i)

            min_x_base = min(x_cuts) if x_cuts else -0.1 * max_inv_S
            if pto_int is not None:
                min_x_base = min(min_x_base, pto_int[0] * 1.12)

            for idx_c, (c, (pend, inter, xc)) in enumerate(zip(curvas, lineas_lb)):
                col = colores[idx_c % len(colores)]
                mk = self.MARCADORES[idx_c % len(self.MARCADORES)]
                mask = (c["S"] > 0) & (c["v"] > 0)
                if np.any(mask):
                    self.ax.plot(1.0 / c["S"][mask], 1.0 / c["v"][mask], mk, color=col, markersize=6, label=f"{c['name']} ([I]={_fmt_num(c['I_val'])})")
                x_ini = min(xc, pto_int[0] if pto_int is not None else xc)
                x_lin = np.linspace(max(min_x_base, x_ini), max_inv_S * 1.10, 100)
                self.ax.plot(x_lin, pend * x_lin + inter, "-", color=col, linewidth=1.9)

            if pto_int is not None:
                self.ax.plot(
                    [pto_int[0]], [pto_int[1]], marker="*", markersize=11, color="#F59E0B",
                    markeredgecolor=pal["mpl_text"], markeredgewidth=0.7, linestyle="None", zorder=6,
                    label="Intersección global" if self._es_es else "Global intersection",
                )
            if configurar_ejes_origen is not None:
                configurar_ejes_origen(self.ax, ocultar_cero_y=True, origen_y_cero=(pto_int is None or pto_int[1] >= 0.0))

        else:
            self._titulo_graf_raw = "Residuos del Ajuste Global (v_exp − v_global)" if self._es_es else "Global Fit Residuals (v_exp − v_global)"
            self.ax.set_xlabel("[S]")
            self.ax.set_ylabel("Residuo (v₀)" if self._es_es else "Residual (v₀)")
            self.ax.axhline(0.0, color=pal["mpl_ejes"], linestyle="--", linewidth=1.1)
            for idx_c, c in enumerate(curvas):
                col = colores[idx_c % len(colores)]
                mk = self.MARCADORES[idx_c % len(self.MARCADORES)]
                mask = (c["S"] > 0) & (c["v"] > 0)
                if not np.any(mask):
                    continue
                s_ok, v_ok = c["S"][mask], c["v"][mask]
                ord_idx = np.argsort(s_ok)
                s_ok, v_ok = s_ok[ord_idx], v_ok[ord_idx]
                res = v_ok - evaluar_modelo_global(clave, s_ok, c["I_val"], m)
                self.ax.plot(s_ok, res, mk, color=col, markersize=6, label=f"{c['name']} ([I]={_fmt_num(c['I_val'])})")
                self.ax.plot(s_ok, res, "-", color=col, alpha=0.35, linewidth=1.6)
            if configurar_ejes_origen is not None:
                configurar_ejes_origen(self.ax, ocultar_cero_y=False, origen_y_cero=False)

        self._artista_sub = self.ax.annotate(
            self._subtitulo_graf_raw, xy=(0.5, 1.0), xycoords="axes fraction",
            xytext=(0, 4.0), textcoords="offset points", ha="center", va="bottom",
            color=pal["mpl_muted"], fontsize=8.3, linespacing=1.18, annotation_clip=False,
        )

        for lado in ("left", "bottom"):
            if self.ax.spines[lado].get_edgecolor() != (0.0, 0.0, 0.0, 0.0):
                self.ax.spines[lado].set_color(pal["mpl_ejes"])
        self.ax.spines["top"].set_color("none")
        self.ax.spines["right"].set_color("none")
        self.ax.tick_params(axis="both", colors=pal["mpl_text"], which="both")
        self.ax.xaxis.label.set_color(pal["mpl_text"])
        self.ax.yaxis.label.set_color(pal["mpl_text"])
        self.ax.grid(True, linestyle="--", color=pal["mpl_grid"], alpha=0.55)

        self._ajustar_layout_grafica()
        self.canvas.draw_idle()

    def _ajustar_layout_grafica(self, event=None):
        if not hasattr(self, "figura") or not hasattr(self, "ax"):
            return
        w_in_raw, h_in_raw = self.figura.get_size_inches()
        w_in, h_in = max(float(w_in_raw), 1.8), max(float(h_in_raw), 1.6)

        pal = self._obtener_paleta_mpl()
        escala = max(0.64, min(1.0, min(w_in / 4.6, h_in / 3.4)))
        f_tit, f_sub = max(8.0, 10.8 * escala), max(6.5, 8.4 * escala)
        f_lbl, f_tck, f_leg = max(7.4, 9.8 * escala), max(6.6, 8.8 * escala), max(6.4, 7.9 * escala)

        es_res = self.rb_res_diag.isChecked()
        left_pt = (44.0 if es_res else 35.0) * (0.65 + 0.35 * escala) + 6.0
        right_pt = 12.0 + 5.0 * escala
        left_f = min(0.24, max(0.08, (left_pt / 72.0) / w_in))
        right_f = 1.0 - min(0.08, max(0.03, (right_pt / 72.0) / w_in))
        x_center = 0.5 if self._exportando_img else (0.5 - left_f) / max(0.20, right_f - left_f)
        hdr_w_in = max(1.6, (w_in * (right_f - left_f)) if self._exportando_img else (w_in * 0.90))

        if self._artista_sub is not None and self._subtitulo_graf_raw:
            max_ch_sub = max(20, int(hdr_w_in / (f_sub * 0.60 / 72.0)))
            txt_sub = textwrap.fill(self._subtitulo_graf_raw, width=max_ch_sub)
            gap_sub_pt = 4.0
            h_sub_pt = (txt_sub.count("\n") + 1) * (f_sub * 1.24)
            self._artista_sub.xy = (x_center, 1.0)
            self._artista_sub.set_position((0, gap_sub_pt))
            self._artista_sub.set_text(txt_sub)
            self._artista_sub.set_fontsize(f_sub)
            self._artista_sub.set_color(pal["mpl_muted"])
        else:
            gap_sub_pt, h_sub_pt = 0.0, 0.0

        max_ch_tit = max(18, int(hdr_w_in / (f_tit * 0.64 / 72.0)))
        txt_tit = textwrap.fill(self._titulo_graf_raw, width=max_ch_tit) if self._titulo_graf_raw else ""
        n_lin_tit = (txt_tit.count("\n") + 1) if txt_tit else 1
        desc_tit_pt = (n_lin_tit - 1) * (f_tit * 1.25) + 0.28 * f_tit
        pad_tit_pt = gap_sub_pt + h_sub_pt + 4.5 + desc_tit_pt
        self.ax.set_title(txt_tit, fontsize=f_tit, fontweight="bold", color=pal["mpl_text"], x=x_center, pad=pad_tit_pt)

        top_frac = min(0.44, max(0.09, ((pad_tit_pt + 0.90 * f_tit + 5.5) / 72.0) / h_in))
        pad_lbl = 2.0 + 2.2 * escala
        self.ax.xaxis.label.set_fontsize(f_lbl)
        self.ax.yaxis.label.set_fontsize(f_lbl)
        self.ax.xaxis.labelpad = pad_lbl
        self.ax.yaxis.labelpad = pad_lbl + (2.0 if es_res else 0.0)
        self.ax.tick_params(axis="both", labelsize=f_tck, pad=2.0 + 1.4 * escala)

        handles, labels = self.ax.get_legend_handles_labels()
        n_curvas = len(handles)
        gap_x_leg_pt = f_tck * 1.42 + f_lbl * 1.38 + pad_lbl + 6.0

        if n_curvas > 0:
            compacto = w_in < 4.2
            h_len, h_pad = (1.25, 0.40) if compacto else (1.75, 0.60)
            c_spc, b_pad, l_spc = (0.85, 0.30, 0.28) if compacto else (1.30, 0.38, 0.40)
            leg_w_in = max(1.6, (w_in * (right_f - left_f)) if self._exportando_img else (w_in * 0.91))
            max_lbl_1c = max(16, int((leg_w_in - 0.35) / (f_leg * 0.62 / 72.0)))
            labels_ok = [(lb[: max_lbl_1c - 1] + "…") if len(lb) > max_lbl_1c else lb for lb in labels]
            max_len = max((len(lb) for lb in labels_ok), default=8)
            ancho_col = (f_leg / 72.0) * (max_len * 0.63 + h_len + h_pad + 0.4)
            esp_col = (f_leg / 72.0) * c_spc
            borde_in = (f_leg / 72.0) * (2.0 * b_pad + 0.5)
            ncol = 2 if (n_curvas >= 2 and (2 * ancho_col + esp_col + borde_in) <= leg_w_in) else 1
            n_filas = (n_curvas + ncol - 1) // ncol
            h_leg_pt = n_filas * f_leg * (1.08 + l_spc) + f_leg * (2.0 * b_pad) + 3.5
            bot_needed_pt = gap_x_leg_pt + h_leg_pt + 5.0
        else:
            bot_needed_pt = gap_x_leg_pt

        bot_frac = min(0.45, max(0.11, (bot_needed_pt / 72.0) / h_in))
        top_f = 1.0 - top_frac
        bot_f = min(bot_frac, max(0.11, top_f - 0.26))
        self.figura.subplots_adjust(left=left_f, right=right_f, bottom=bot_f, top=top_f)

        if n_curvas > 0:
            axes_h_in = max(h_in * (top_f - bot_f), 0.35)
            self.ax.legend(
                handles, labels_ok, loc="upper center",
                bbox_to_anchor=(x_center, -(gap_x_leg_pt / 72.0) / axes_h_in),
                fancybox=True, shadow=False, ncol=ncol, fontsize=f_leg,
                handlelength=h_len, handletextpad=h_pad, columnspacing=c_spc,
                borderpad=b_pad, labelspacing=l_spc,
                facecolor=pal["mpl_leg"], edgecolor=pal["border"], labelcolor=pal["mpl_text"],
            )

    def _construir_dataframe_exportacion(self) -> pd.DataFrame:
        filas = []
        for conj in self._conjuntos:
            etq_conj = (
                ("Ajuste Global Conjunto" if self._es_es else "Combined Global Fit")
                if conj.get("es_conjunto_global", False)
                else f"{conj['inh_name']} ([I]={_fmt_num(conj['I_val'])})"
            )
            for rk, m in enumerate(conj["modelos"], 1):
                filas.append({
                    ("Conjunto" if self._es_es else "Dataset"): etq_conj,
                    ("Rango" if self._es_es else "Rank"): rk,
                    ("Mecanismo" if self._es_es else "Mechanism"): nombre_mecanismo_local(m["Modelo"], self._es_es),
                    "k": m["k"],
                    "N": m["n_pts"],
                    "AICc": round(m["AICc"], 4),
                    "Delta_AICc": round(m["Delta_AICc"], 4),
                    ("Peso_Akaike_%" if self._es_es else "Akaike_Weight_%"): round(m["Akaike_Weight"], 2),
                    "RMSE": round(m["RMSE"], 5) if np.isfinite(m["RMSE"]) else np.nan,
                    "R2": round(m["R2"], 5) if np.isfinite(m["R2"]) else np.nan,
                    "Vmax_global": round(m["Vmax"], 5),
                    "Km_global": round(m["Km"], 5),
                    "Ki": m["Ki_str"],
                })
        return pd.DataFrame(filas)

    def _copiar_resumen_portapapeles(self):
        conj = self._conjuntos[self._idx_conjunto]
        gan = conj["modelos"][0]
        nom_gan = nombre_mecanismo_local(gan["Modelo"], self._es_es)
        encabezado = (
            f"=== Diagnóstico Global de Inhibición (AICc) — KineticCU v2.0 ===\n"
            f"Conjunto: {self.combo_conjuntos.currentText()}\n"
            f"Mecanismo ganador: {nom_gan} ({gan['Akaike_Weight']:.1f}%)\n"
            f"Vmax global = {_fmt_num(gan['Vmax'])} | Km global = {_fmt_num(gan['Km'])} | {gan['Ki_str']}\n\n"
            if self._es_es else
            f"=== Global Inhibition Diagnostics (AICc) — KineticCU v2.0 ===\n"
            f"Dataset: {self.combo_conjuntos.currentText()}\n"
            f"Winning mechanism: {nom_gan} ({gan['Akaike_Weight']:.1f}%)\n"
            f"Global Vmax = {_fmt_num(gan['Vmax'])} | Global Km = {_fmt_num(gan['Km'])} | {gan['Ki_str']}\n\n"
        )
        cols = [self.tabla_aicc.horizontalHeaderItem(c).text() for c in range(self.tabla_aicc.columnCount())]
        lineas = ["\t".join(cols)]
        for r in range(self.tabla_aicc.rowCount()):
            lineas.append("\t".join(self.tabla_aicc.item(r, c).text() if self.tabla_aicc.item(r, c) else "" for c in range(self.tabla_aicc.columnCount())))
        QApplication.clipboard().setText(encabezado + "\n".join(lineas) + "\n")
        self.lbl_estado.setText("✔ Resumen y tabla AICc copiados al portapapeles." if self._es_es else "✔ Summary and AICc table copied to clipboard.")

    def _exportar_tabla_archivo(self):
        titulo = "Exportar Diagnóstico AICc" if self._es_es else "Export AICc Diagnostics"
        ruta, filtro_sel = QFileDialog.getSaveFileName(self, titulo, "Diagnostico_AICc_KineticCU", "Excel (*.xlsx);;CSV (*.csv)")
        if not ruta:
            return
        try:
            df = self._construir_dataframe_exportacion()
            if ruta.lower().endswith(".csv") or "CSV" in filtro_sel:
                if not ruta.lower().endswith(".csv"):
                    ruta += ".csv"
                df.to_csv(ruta, index=False, encoding="utf-8-sig")
            else:
                if not ruta.lower().endswith(".xlsx"):
                    ruta += ".xlsx"
                df.to_excel(ruta, index=False)
            self.lbl_estado.setText(f"✔ Exportado: {ruta}" if self._es_es else f"✔ Exported: {ruta}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _exportar_grafica_diagnostico(self):
        titulo = "Guardar Gráfica Global (300 DPI)" if self._es_es else "Save Global Plot (300 DPI)"
        ruta, _ = QFileDialog.getSaveFileName(self, titulo, "Ajuste_Global_AICc", "PNG (*.png);;PDF (*.pdf);;SVG (*.svg);;TIFF (*.tiff)")
        if not ruta:
            return
        try:
            w_prev, h_prev = self.figura.get_size_inches()
            self._exportando_img = True
            try:
                self.figura.set_size_inches(6.4, 4.7, forward=False)
                self._dibujar_grafica_diagnostico()
                self.figura.savefig(ruta, dpi=300, bbox_inches="tight", facecolor="white")
            finally:
                self._exportando_img = False
                self.figura.set_size_inches(w_prev, h_prev, forward=False)
                self._dibujar_grafica_diagnostico()
            self.lbl_estado.setText(f"✔ Gráfica exportada (300 DPI): {ruta}" if self._es_es else f"✔ Plot exported (300 DPI): {ruta}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))