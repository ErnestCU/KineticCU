# -*- coding: utf-8 -*-
"""
Componentes auxiliares bilingües para KineticCU v2.0:
- Barra de coordenadas de Matplotlib (ToolbarPersonalizada)
- Cuadros de diálogo (STRENDA, Concentraciones, Configuración Gráfica, Guía Rápida)
- Validador numérico de celdas (ValidadorCeldaCinetica)
- Hilos secundarios QThread (WorkerCalculo, WorkerDiagnostico, WorkerPDF)
- Utilidades de exportación (XML STRENDA, Excel/CSV, formato IC 95% y ejes)
"""

import datetime
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.figure import Figure
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar

from PyQt6.QtCore import QRegularExpression, QThread, pyqtSignal
from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtWidgets import (
    QMessageBox,
    QVBoxLayout,
    QComboBox,
    QDialog,
    QFormLayout,
    QLineEdit,
    QTextEdit,
    QDialogButtonBox,
    QStyledItemDelegate,
)

from idiomas import t, traducir_mecanismo, traducir_botones_dialogo


class ToolbarPersonalizada(NavigationToolbar):
    """Barra de Matplotlib sin botones; mantiene únicamente el lector de coordenadas (x, y)."""
    toolitems = []


class DialogoMetadatosSTRENDA(QDialog):
    """Ventana de diálogo profesional para recopilar metadatos STRENDA."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t("strenda_title"))
        self.resize(460, 200)

        layout = QFormLayout(self)

        self.input_enzima = QLineEdit(t("strenda_def_enz"))
        self.input_temp = QLineEdit("298 K (25 °C)")
        self.input_ph = QLineEdit("7.4")
        self.input_buffer = QLineEdit("50 mM Tris-HCl, 100 mM KCl")

        layout.addRow(t("strenda_enzyme"), self.input_enzima)
        layout.addRow(t("strenda_temp"), self.input_temp)
        layout.addRow(t("strenda_ph"), self.input_ph)
        layout.addRow(t("strenda_buffer"), self.input_buffer)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        traducir_botones_dialogo(botones)
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addRow(botones)

    def obtener_datos(self) -> dict:
        return {
            "enzima": self.input_enzima.text(),
            "temp": self.input_temp.text(),
            "ph": self.input_ph.text(),
            "buffer": self.input_buffer.text(),
        }


class DialogoConcentracionesInhibidores(QDialog):
    """Diálogo centralizado para recopilar concentraciones de múltiples inhibidores."""

    def __init__(self, nombres_inhibidores, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t("inh_dlg_title"))
        self.resize(400, 85 + (45 * len(nombres_inhibidores)))

        layout = QFormLayout(self)
        self.inputs = {}

        layout.addRow(t("inh_dlg_header"), None)

        for nombre in nombres_inhibidores:
            editor = QLineEdit("1.0")
            regex = QRegularExpression(r"^[0-9]*[.,]?[0-9]*([eE][-+]?[0-9]+)?$")
            editor.setValidator(QRegularExpressionValidator(regex, editor))
            layout.addRow(t("inh_dlg_row", name=nombre), editor)
            self.inputs[nombre] = editor

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        traducir_botones_dialogo(botones)
        botones.accepted.connect(self.validar_y_aceptar)
        botones.rejected.connect(self.reject)
        layout.addRow(botones)

    def validar_y_aceptar(self):
        for nombre, editor in self.inputs.items():
            texto = editor.text().strip().replace(",", ".")
            try:
                valor = float(texto)
                if valor <= 0:
                    raise ValueError
            except ValueError:
                QMessageBox.warning(
                    self, t("inh_err_title"), t("inh_err_msg", name=nombre)
                )
                editor.setFocus()
                return
        self.accept()

    def obtener_valores(self) -> dict:
        return {
            nombre: float(editor.text().strip().replace(",", "."))
            for nombre, editor in self.inputs.items()
        }


class DialogoConfiguracionGrafica(QDialog):
    """Ventana para configurar la estética del gráfico (Calidad de Publicación)."""

    def __init__(self, modo_actual, grosor_actual, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t("cfg_title"))
        self.resize(340, 130)

        layout = QFormLayout(self)

        self.combo_color = QComboBox()
        self.combo_color.addItems([t("cfg_opt_color"), t("cfg_opt_bw")])
        if modo_actual == "bw":
            self.combo_color.setCurrentIndex(1)

        self.combo_grosor = QComboBox()
        self.combo_grosor.addItems(["1.0", "1.5", "2.0", "2.5", "3.0"])
        self.combo_grosor.setCurrentText(str(grosor_actual))

        layout.addRow(t("cfg_color_mode"), self.combo_color)
        layout.addRow(t("cfg_thickness"), self.combo_grosor)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        traducir_botones_dialogo(botones)
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addRow(botones)

    def obtener_configuracion(self) -> dict:
        return {
            "modo": "bw" if self.combo_color.currentIndex() == 1 else "color",
            "grosor": float(self.combo_grosor.currentText()),
        }


class DialogoGuiaOperacion(QDialog):
    """Ventana no modal y bilingüe para mostrar el manual de operación."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.resize(680, 560)

        layout = QVBoxLayout(self)

        self.caja_texto = QTextEdit()
        self.caja_texto.setReadOnly(True)
        self.caja_texto.setStyleSheet("background-color: white; font-size: 11pt;")
        layout.addWidget(self.caja_texto)

        self.botones = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        self.botones.accepted.connect(self.accept)
        self.botones.setCenterButtons(True)
        layout.addWidget(self.botones)

        self.retraducir()

    def retraducir(self):
        self.setWindowTitle(t("guide_win_title"))
        self.caja_texto.setHtml(t("guide_html"))
        traducir_botones_dialogo(self.botones)


class ValidadorCeldaCinetica(QStyledItemDelegate):
    """Delegado que permite notación científica y auto-formatea enteros a decimal (.0)."""

    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        regex = QRegularExpression(r"^[0-9]*[.,]?[0-9]*([eE][-+]?[0-9]+)?$")
        editor.setValidator(QRegularExpressionValidator(regex, editor))
        return editor

    def setModelData(self, editor, model, index):
        texto = editor.text().strip().replace(",", ".")
        if texto:
            try:
                numero = float(texto)
                if numero.is_integer() and "e" not in texto.lower():
                    texto_formateado = f"{numero:.1f}"
                else:
                    texto_formateado = str(numero)
                model.setData(index, texto_formateado)
            except ValueError:
                model.setData(index, "")
        else:
            model.setData(index, "")


class WorkerCalculo(QThread):
    """Hilo secundario para ajustar las curvas individuales sin congelar la UI."""

    exito = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, motor_cinetico, datos, tipo_modelo, usar_ponderacion, Et_val):
        super().__init__()
        self.motor_cinetico = motor_cinetico
        self.datos = datos
        self.tipo_modelo = tipo_modelo
        self.usar_ponderacion = usar_ponderacion
        self.Et_val = Et_val

    def run(self):
        try:
            resultados_temporales = []
            for condicion in self.datos:
                try:
                    res_math = self.motor_cinetico.ajustar_curva(
                        condicion["S"],
                        condicion["v"],
                        self.tipo_modelo,
                        self.usar_ponderacion,
                    )
                    condicion.update(res_math)
                    condicion["failed"] = False
                    condicion["status"] = "Success"

                    if self.Et_val is not None:
                        kcat = condicion["Vmax"] / self.Et_val
                        condicion["kcat"] = kcat
                        condicion["eficiencia"] = kcat / condicion["K_val"]
                except Exception as e:
                    condicion["failed"] = True
                    condicion["status"] = f"Failed: {str(e)}"
                    condicion["RMSE"] = np.nan
                    condicion["Shapiro_p"] = np.nan
                    condicion["Vmax"] = np.nan
                    condicion["Vmax_err"] = 0.0
                    condicion["K_name"] = "Km" if self.tipo_modelo != 1 else "K_half"
                    condicion["K_val"] = np.nan
                    condicion["K_err"] = 0.0
                    if self.tipo_modelo == 1:
                        condicion["Param3_name"] = "Hill (n)"
                        condicion["Param3_val"] = np.nan
                        condicion["Param3_err"] = 0.0
                    elif self.tipo_modelo == 2:
                        condicion["Param3_name"] = "Ki_s"
                        condicion["Param3_val"] = np.nan
                        condicion["Param3_err"] = 0.0

                    if self.Et_val is not None:
                        condicion["kcat"] = np.nan
                        condicion["eficiencia"] = np.nan

                resultados_temporales.append(condicion)

            self.exito.emit(resultados_temporales)
        except Exception as e:
            self.error.emit(str(e))


class WorkerDiagnostico(QThread):
    """Hilo secundario para ejecutar el Diagnóstico Global AICc en el idioma activo."""

    exito = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, motor_cinetico, paquetes_datos, usar_ponderacion):
        super().__init__()
        self.motor_cinetico = motor_cinetico
        self.paquetes_datos = paquetes_datos
        self.usar_ponderacion = usar_ponderacion

    def run(self):
        try:
            mensaje_final = t("diag_header") + "\n" + ("=" * 60) + "\n\n"

            for paquete in self.paquetes_datos:
                nombre_inh = paquete["name"]
                S_pair = paquete["S_pair"]
                v_pair = paquete["v_pair"]
                I_pair = paquete["I_pair"]

                try:
                    resultados_aic = self.motor_cinetico.diagnostico_global_inhibicion(
                        S_pair, v_pair, I_pair, self.usar_ponderacion
                    )
                    mejor = resultados_aic[0]
                    mech_str = traducir_mecanismo(mejor["Modelo"]).upper()

                    mensaje_final += t("diag_analyzed", name=nombre_inh) + "\n"
                    mensaje_final += t("diag_most_prob", mech=mech_str, prob=mejor["Akaike_Weight"]) + "\n"
                    mensaje_final += t("diag_ki", ki=mejor["Ki_str"]) + "\n"
                    mensaje_final += t("diag_globals", vmax=mejor["Vmax"], km=mejor["Km"]) + "\n"

                    estr_peso = "WLS (1/v²)" if self.usar_ponderacion else "OLS"
                    aic_str = " | ".join(
                        f"{traducir_mecanismo(r['Modelo'])}: {r['Akaike_Weight']:.1f}%"
                        for r in resultados_aic
                    )
                    mensaje_final += t("diag_stats", peso=estr_peso, aic=aic_str) + "\n\n"
                except Exception as e_math:
                    mensaje_final += t("diag_math_err", name=nombre_inh, err=str(e_math)) + "\n\n"

            self.exito.emit(mensaje_final)
        except Exception as e:
            self.error.emit(str(e))


class WorkerPDF(QThread):
    """Hilo secundario para generar el Reporte PDF de 2 páginas en el idioma activo."""

    exito = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, motor_cinetico, pdf_data):
        super().__init__()
        self.motor_cinetico = motor_cinetico
        self.data = pdf_data

    def run(self):
        try:
            diag_text = ""
            if self.data["paquetes_diag"]:
                for paquete in self.data["paquetes_diag"]:
                    try:
                        res_aic = self.motor_cinetico.diagnostico_global_inhibicion(
                            paquete["S_pair"],
                            paquete["v_pair"],
                            paquete["I_pair"],
                            self.data["ponderacion"],
                        )
                        mejor = res_aic[0]
                        mech_str = traducir_mecanismo(mejor["Modelo"]).upper()
                        diag_text += t(
                            "pdf_diag_item",
                            name=paquete["name"],
                            val=paquete["val"],
                            mech=mech_str,
                            prob=mejor["Akaike_Weight"],
                            ki=mejor["Ki_str"],
                            vmax=mejor["Vmax"],
                            km=mejor["Km"],
                        )
                    except Exception as e_math:
                        diag_text += t("pdf_diag_err", name=paquete["name"], err=str(e_math))

            with PdfPages(self.data["ruta"]) as pdf:
                fig1 = Figure(figsize=(8.27, 11.69), dpi=300)
                fig1.text(0.5, 0.95, t("pdf_main_title"), ha="center", fontsize=16, fontweight="bold")
                fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                fig1.text(0.5, 0.92, t("pdf_generated_on", date=fecha), ha="center", fontsize=10, color="gray")

                datos_raw = [f for f in self.data["datos_raw"] if any(c.strip() for c in f)]
                ax_tab = fig1.add_axes([0.10, 0.55, 0.8, 0.32])
                ax_tab.axis("off")
                ax_tab.set_title(t("pdf_raw_title"), fontweight="bold")
                if datos_raw:
                    tabla = ax_tab.table(
                        cellText=datos_raw,
                        colLabels=self.data["cols_raw"],
                        loc="center",
                        cellLoc="center",
                    )
                    tabla.auto_set_font_size(False)
                    tabla.set_fontsize(8)
                    tabla.scale(1, 1.3)

                fig1.text(
                    0.15, 0.50, t("pdf_et_line", et=self.data["et_texto"]),
                    fontsize=10, style="italic", color="darkred",
                )

                ax_pdf = fig1.add_axes([0.15, 0.15, 0.7, 0.30])
                rb = self.data["rb_checked"]

                if rb == "residuos":
                    ax_pdf.xaxis.set_major_formatter(ticker.ScalarFormatter())
                    ax_pdf.yaxis.set_major_formatter(ticker.ScalarFormatter())
                else:
                    ax_pdf.xaxis.set_major_formatter(
                        ticker.FuncFormatter(lambda x, pos: "0" if np.isclose(x, 0) else f"{x:g}")
                    )
                    ax_pdf.yaxis.set_major_formatter(
                        ticker.FuncFormatter(lambda y, pos: "" if np.isclose(y, 0) else f"{y:g}")
                    )

                for idx, cond in enumerate(self.data["resultados_cineticos"]):
                    if cond.get("failed", False):
                        continue

                    color = self.data["colores"][idx % len(self.data["colores"])]
                    marcador = self.data["marcadores"][idx % len(self.data["marcadores"])]

                    mascara_calc = (cond["S"] > 0) & (cond["v"] > 0)
                    S_filtrado = cond["S"][mascara_calc]
                    v_filtrado = cond["v"][mascara_calc]
                    if len(S_filtrado) == 0:
                        continue

                    S_teo = np.linspace(0, np.max(S_filtrado) * 1.2, 100)
                    if self.data["tipo_modelo"] == 0:
                        v_teo = (cond["Vmax"] * S_teo) / (cond["K_val"] + S_teo + np.finfo(float).eps)
                    elif self.data["tipo_modelo"] == 1:
                        v_teo = (cond["Vmax"] * (S_teo ** cond["Param3_val"])) / (
                            (cond["K_val"] ** cond["Param3_val"]) + (S_teo ** cond["Param3_val"]) + np.finfo(float).eps
                        )
                    elif self.data["tipo_modelo"] == 2:
                        v_teo = (cond["Vmax"] * S_teo) / (
                            cond["K_val"] + S_teo + (S_teo ** 2) / (cond["Param3_val"] + np.finfo(float).eps) + np.finfo(float).eps
                        )

                    if rb == "mm":
                        titulos_mm = [t("plot_title_mm"), t("plot_title_hill"), t("plot_title_subinh")]
                        ax_pdf.set_title(titulos_mm[self.data["tipo_modelo"]], fontweight="bold")
                        ax_pdf.set_xlabel("[S]")
                        ax_pdf.set_ylabel("v0")
                        ax_pdf.plot(S_filtrado, v_filtrado, marcador, color=color, markersize=6, label=cond["name"])
                        ax_pdf.plot(S_teo, v_teo, "-", color=color, linewidth=1.5)
                    elif rb == "lb":
                        ax_pdf.set_title(t("plot_title_lb"), fontweight="bold")
                        ax_pdf.set_xlabel("1 / [S]")
                        ax_pdf.set_ylabel("1 / v0")
                        inv_S_vals = []
                        for c in self.data["resultados_cineticos"]:
                            if not c.get("failed", False):
                                s_val = c["S"][(c["S"] > 0) & (c["v"] > 0)]
                                if len(s_val) > 0:
                                    inv_S_vals.extend(1.0 / s_val)
                        max_inv_S = np.max(inv_S_vals) if inv_S_vals else 1.0
                        ax_pdf.plot(1 / S_filtrado, 1 / v_filtrado, marcador, color=color, markersize=6, label=cond["name"])
                        x_lin = np.linspace(-1 / cond["K_val"], max_inv_S * 1.1, 100)
                        ax_pdf.plot(x_lin, (cond["K_val"] / cond["Vmax"]) * x_lin + (1 / cond["Vmax"]), "-", color=color, linewidth=1.5)
                    elif rb == "eh":
                        ax_pdf.set_title(t("plot_title_eh"), fontweight="bold")
                        ax_pdf.set_xlabel("v0 / [S]")
                        ax_pdf.set_ylabel("v0")
                        ax_pdf.plot(v_filtrado / S_filtrado, v_filtrado, marcador, color=color, markersize=6, label=cond["name"])
                        x_lin = np.linspace(0, cond["Vmax"] / cond["K_val"], 100)
                        ax_pdf.plot(x_lin, -cond["K_val"] * x_lin + cond["Vmax"], "-", color=color, linewidth=1.5)
                    elif rb == "hw":
                        ax_pdf.set_title(t("plot_title_hw"), fontweight="bold")
                        ax_pdf.set_xlabel("[S]")
                        ax_pdf.set_ylabel("[S] / v0")
                        max_S = max(np.max(c["S"]) for c in self.data["resultados_cineticos"] if not c.get("failed", False))
                        ax_pdf.plot(S_filtrado, S_filtrado / v_filtrado, marcador, color=color, markersize=6, label=cond["name"])
                        x_lin = np.linspace(-cond["K_val"], max_S * 1.1, 100)
                        ax_pdf.plot(x_lin, (1 / cond["Vmax"]) * x_lin + (cond["K_val"] / cond["Vmax"]), "-", color=color, linewidth=1.5)
                    elif rb == "residuos":
                        ax_pdf.set_title(t("plot_title_res"), fontweight="bold")
                        ax_pdf.set_xlabel("[S]")
                        ax_pdf.set_ylabel(t("pdf_res_ylabel"))
                        if self.data["tipo_modelo"] == 0:
                            v_teo_exp = (cond["Vmax"] * S_filtrado) / (cond["K_val"] + S_filtrado + np.finfo(float).eps)
                        elif self.data["tipo_modelo"] == 1:
                            v_teo_exp = (cond["Vmax"] * (S_filtrado ** cond["Param3_val"])) / (
                                (cond["K_val"] ** cond["Param3_val"]) + (S_filtrado ** cond["Param3_val"]) + np.finfo(float).eps
                            )
                        elif self.data["tipo_modelo"] == 2:
                            v_teo_exp = (cond["Vmax"] * S_filtrado) / (
                                cond["K_val"] + S_filtrado + (S_filtrado ** 2) / (cond["Param3_val"] + np.finfo(float).eps) + np.finfo(float).eps
                            )
                        residuos = v_filtrado - v_teo_exp
                        ax_pdf.plot(S_filtrado, residuos, marcador, color=color, markersize=6, label=cond["name"])
                        ax_pdf.plot(S_filtrado, residuos, "-", color=color, alpha=0.3)
                        if idx == 0:
                            ax_pdf.axhline(0, color="black", linestyle="--")

                if rb == "residuos":
                    ax_pdf.spines["left"].set_position("zero")
                    ax_pdf.spines["bottom"].set_position(("outward", 0))
                else:
                    ax_pdf.spines["left"].set_position("zero")
                    ax_pdf.spines["bottom"].set_position("zero")
                ax_pdf.spines["right"].set_color("none")
                ax_pdf.spines["top"].set_color("none")

                handles_pdf, _ = ax_pdf.get_legend_handles_labels()
                if handles_pdf:
                    ax_pdf.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=3, fontsize=8, frameon=False)

                pdf.savefig(fig1)

                fig2 = Figure(figsize=(8.27, 11.69), dpi=300)
                modelos_nombres = [t("mod_name_0"), t("mod_name_1"), t("mod_name_2")]
                peso_str = t("treat_wls") if self.data["ponderacion"] else t("treat_ols")

                fig2.text(0.05, 0.92, t("pdf_sec1"), fontweight="bold", fontsize=12)
                fig2.text(0.05, 0.89, t("pdf_model_used", model=modelos_nombres[self.data["tipo_modelo"]]), fontsize=10)
                fig2.text(0.05, 0.87, t("pdf_stat_treat", treat=peso_str), fontsize=10)

                ax_res = fig2.add_axes([0.02, 0.65, 0.96, 0.20])
                ax_res.axis("off")
                if self.data["datos_res"]:
                    tabla_r = ax_res.table(
                        cellText=self.data["datos_res"],
                        colLabels=self.data["cols_res"],
                        loc="center",
                        cellLoc="center",
                    )
                    tabla_r.auto_set_font_size(False)
                    tabla_r.set_fontsize(7.5)
                    tabla_r.scale(1, 2.5)

                if diag_text:
                    fig2.text(0.05, 0.58, t("pdf_sec2_full"), fontweight="bold", fontsize=12)
                    fig2.text(0.05, 0.55, diag_text, va="top", fontsize=10, family="monospace")
                else:
                    fig2.text(0.05, 0.58, t("pdf_sec2_short"), fontweight="bold", fontsize=12)
                    fig2.text(0.05, 0.55, t("pdf_no_diag"), va="top", fontsize=10)

                pdf.savefig(fig2)
                plt.close(fig1)
                plt.close(fig2)

            self.exito.emit(self.data["ruta"])
        except Exception as e:
            self.error.emit(str(e))


def escribir_xml_strenda(
    ruta: str,
    meta: dict,
    nombre_modelo: str,
    tratamiento: str,
    resultados: list,
    tipo_modelo: int,
    has_et: bool,
):
    """Genera y guarda el archivo estándar STRENDA / EnzymeML (.xml)."""
    root = ET.Element("EnzymeML", version="1.0", generatedBy="KineticCU v2.0 (Python)")
    cond_xml = ET.SubElement(root, "ExperimentalConditions")
    ET.SubElement(cond_xml, "Enzyme", identity=meta["enzima"])
    ET.SubElement(cond_xml, "Temperature", value=meta["temp"])
    ET.SubElement(cond_xml, "pH", value=meta["ph"])
    ET.SubElement(cond_xml, "Buffer", value=meta["buffer"])

    stat_xml = ET.SubElement(root, "StatisticalTreatment")
    ET.SubElement(stat_xml, "Model", name=nombre_modelo)
    ET.SubElement(stat_xml, "Algorithm", name=tratamiento)

    params_xml = ET.SubElement(root, "KineticParameters")
    for c in resultados:
        if c.get("failed", False):
            continue
        c_elem = ET.SubElement(params_xml, "Condition", name=c["name"])
        ET.SubElement(
            c_elem, "Parameter", name=c["K_name"],
            value=f"{c['K_val']:.4f}",
            lowerCI=f"{c['K_val'] - 1.96 * c['K_err']:.4f}",
            upperCI=f"{c['K_val'] + 1.96 * c['K_err']:.4f}",
        )
        ET.SubElement(
            c_elem, "Parameter", name="Vmax",
            value=f"{c['Vmax']:.4f}",
            lowerCI=f"{c['Vmax'] - 1.96 * c['Vmax_err']:.4f}",
            upperCI=f"{c['Vmax'] + 1.96 * c['Vmax_err']:.4f}",
        )
        if tipo_modelo in (1, 2):
            ET.SubElement(
                c_elem, "Parameter", name=c["Param3_name"],
                value=f"{c['Param3_val']:.4f}",
                lowerCI=f"{c['Param3_val'] - 1.96 * c['Param3_err']:.4f}",
                upperCI=f"{c['Param3_val'] + 1.96 * c['Param3_err']:.4f}",
            )
        if has_et:
            ET.SubElement(c_elem, "Parameter", name="kcat", value=f"{c['kcat']:.4f}")
            ET.SubElement(c_elem, "Parameter", name="kcat/Km", value=f"{c['eficiencia']:.4f}")
        ET.SubElement(c_elem, "GoodnessOfFit", metric="RMSE", value=f"{c['RMSE']:.4f}")
        if not np.isnan(c.get("Shapiro_p", np.nan)):
            ET.SubElement(c_elem, "GoodnessOfFit", metric="Shapiro_p", value=f"{c['Shapiro_p']:.4f}")

    raw_xml = ET.SubElement(root, "ExperimentalData")
    for c in resultados:
        ds_elem = ET.SubElement(raw_xml, "DataSet", condition=c["name"])
        for s_val, v_val in zip(c["S"], c["v"]):
            ET.SubElement(ds_elem, "DataPoint", S=f"{s_val:.4f}", v=f"{v_val:.4f}")

    ET.indent(root, space="    ", level=0)
    ET.ElementTree(root).write(ruta, encoding="utf-8", xml_declaration=True)


def escribir_reporte_tabular(
    ruta: str,
    es_xlsx: bool,
    df_metadatos: pd.DataFrame,
    df_resultados: pd.DataFrame,
    df_raw: pd.DataFrame,
    df_diag,
):
    """Escribe el reporte multipágina (.xlsx) o seccionado (.csv) con codificación UTF-8-SIG."""
    if es_xlsx:
        with pd.ExcelWriter(ruta, engine="openpyxl") as writer:
            df_metadatos.to_excel(writer, sheet_name="Kinetic_Results", index=False, startrow=0)
            df_resultados.to_excel(writer, sheet_name="Kinetic_Results", index=False, startrow=5)
            df_raw.to_excel(writer, sheet_name="Raw_Data", index=False)
            if df_diag is not None:
                df_diag.to_excel(writer, sheet_name="Inhibition_Diagnostics", index=False)
    else:
        with open(ruta, "w", encoding="utf-8-sig") as f:
            f.write(t("csv_sec_meta") + "\n")
        df_metadatos.to_csv(ruta, mode="a", index=False)
        with open(ruta, "a", encoding="utf-8-sig") as f:
            f.write("\n" + t("csv_sec_res") + "\n")
        df_resultados.to_csv(ruta, mode="a", index=False)
        with open(ruta, "a", encoding="utf-8-sig") as f:
            f.write("\n" + t("csv_sec_raw") + "\n")
        df_raw.to_csv(ruta, mode="a", index=False)
        if df_diag is not None:
            with open(ruta, "a", encoding="utf-8-sig") as f:
                f.write("\n" + t("csv_sec_diag") + "\n")
            df_diag.to_csv(ruta, mode="a", index=False)


def formatear_ic95(val, err) -> str | None:
    """Formatea 'valor [IC_inf, IC_sup]' al 95% o None si el valor es inválido."""
    if val is None or np.isnan(val):
        return None
    if err is None or err == 0.0 or np.isnan(err):
        return f"{val:.4g} [N/A]"
    return f"{val:.4g} [{val - 1.96 * err:.4g}, {val + 1.96 * err:.4g}]"


def configurar_ejes_origen(ax, ocultar_cero_y: bool = True, origen_y_cero: bool = True):
    """Aplica formato de ejes científicos limpios cruzando en el origen."""
    ax.xaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, pos: "0" if np.isclose(x, 0) else f"{x:g}")
    )
    if ocultar_cero_y:
        ax.yaxis.set_major_formatter(
            ticker.FuncFormatter(lambda y, pos: "" if np.isclose(y, 0) else f"{y:g}")
        )
    ax.spines["left"].set_position("zero")
    ax.spines["bottom"].set_position("zero" if origen_y_cero else ("outward", 0))
    ax.spines["right"].set_color("none")
    ax.spines["top"].set_color("none")
