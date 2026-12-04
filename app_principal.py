import sys
import json
import numpy as np
import pandas as pd
import xml.etree.ElementTree as ET
import datetime
import re
import matplotlib.ticker as ticker
import matplotlib.pyplot as plt
import os

from PyQt6.QtGui import QIcon
from PyQt6.QtGui import QRegularExpressionValidator, QKeySequence, QColor
from PyQt6.QtCore import Qt, QRegularExpression
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QStyledItemDelegate
from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtCore import QRegularExpression

from matplotlib.backends.backend_pdf import PdfPages

from PyQt6.QtWidgets import (QApplication, QMainWindow, QMessageBox, 
                             QTableWidgetItem, QFileDialog, QVBoxLayout, QHBoxLayout, QWidget, QSizePolicy,
                             QButtonGroup, QInputDialog, QComboBox, # <-- Añadir QComboBox
                             QDialog, QFormLayout, QLineEdit, QTextEdit, QDialogButtonBox)
from PyQt6.QtGui import QKeySequence

from PyQt6 import uic  # <--- ¡ESTA ES LA LÍNEA QUE FALTABA!

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

from cinetica_matematica import KineticEngine
from PyQt6.QtCore import Qt

def resource_path(relative_path):
    """Obtiene la ruta correcta tanto en desarrollo como empaquetado."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# ---------------------------------------------------------
# 1. TU CLASE TOOLBAR (Ya la tenías)
# ---------------------------------------------------------
class ToolbarPersonalizada(NavigationToolbar):
    """Barra de Matplotlib sin botones. Mantiene solo el lector de coordenadas (x,y)."""
    toolitems = []  # Lista vacía = Cero botones


# =========================================================
# 2. ¡PEGA LA NUEVA CLASE AQUÍ EXACTAMENTE!
# =========================================================
class DialogoMetadatosSTRENDA(QDialog):
    """Ventana de diálogo profesional para recopilar metadatos STRENDA."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("STRENDA Guidelines - Experiment Metadata")
        self.resize(450, 200)

        layout = QFormLayout(self)

        # Cajas de texto con valores por defecto (placeholders)
        self.input_enzima = QLineEdit("e.g., Hexokinase (UniProt: P04806)")
        self.input_temp = QLineEdit("298 K (25 °C)")
        self.input_ph = QLineEdit("7.4")
        self.input_buffer = QLineEdit("50 mM Tris-HCl, 100 mM KCl")

        layout.addRow("Enzyme Identity:", self.input_enzima)
        layout.addRow("Temperature:", self.input_temp)
        layout.addRow("pH Value:", self.input_ph)
        layout.addRow("Buffer Composition:", self.input_buffer)

        # Botones de Aceptar / Cancelar
        botones = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addRow(botones)

    # ========================================================
    # ESTE ES EL MÉTODO QUE FALTABA PARA EXPORTAR A XML/STRENDA
    # ========================================================
    def obtener_datos(self) -> dict:
        return {
            "enzima": self.input_enzima.text(),
            "temp": self.input_temp.text(),
            "ph": self.input_ph.text(),
            "buffer": self.input_buffer.text()
        }


class DialogoConcentracionesInhibidores(QDialog):
    """Diálogo centralizado para recopilar concentraciones de múltiples inhibidores en un solo paso."""

    def __init__(self, nombres_inhibidores, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Inhibitor Concentrations")
        self.resize(380, 80 + (45 * len(nombres_inhibidores)))

        layout = QFormLayout(self)
        self.inputs = {}

        # Etiqueta explicativa
        layout.addRow("Specify the concentrations for detected inhibitors:", None)

        for nombre in nombres_inhibidores:
            editor = QLineEdit("1.0")
            # Validador de punto flotante y notación científica
            regex = QRegularExpression(r"^[0-9]*[.,]?[0-9]*([eE][-+]?[0-9]+)?$")
            validador = QRegularExpressionValidator(regex, editor)
            editor.setValidator(validador)

            layout.addRow(f"Concentration for '{nombre}':", editor)
            self.inputs[nombre] = editor

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botones.accepted.connect(self.validar_y_aceptar)
        botones.rejected.connect(self.reject)
        layout.addRow(botones)

    def validar_y_aceptar(self):
        for nombre, editor in self.inputs.items():
            texto = editor.text().strip().replace(",", ".")
            try:
                valor = float(texto)
                if valor <= 0:
                    raise ValueError("Must be positive")
            except ValueError:
                QMessageBox.warning(
                    self,
                    "Data Entry Error",
                    f"Please enter a valid positive numerical value for the concentration of '{nombre}'.",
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
        self.setWindowTitle("Plot Settings (Publication Quality)")
        self.resize(300, 120)
        
        layout = QFormLayout(self)
        
        # 1. Selector de Color vs Blanco y Negro
        self.combo_color = QComboBox()
        self.combo_color.addItems(["Color (Presentations)", "Black and White (Publications)"])
        if modo_actual == 'bw':
            self.combo_color.setCurrentIndex(1)
            
        # 2. Selector de Grosor de Línea
        self.combo_grosor = QComboBox()
        self.combo_grosor.addItems(["1.0", "1.5", "2.0", "2.5", "3.0"])
        self.combo_grosor.setCurrentText(str(grosor_actual))
        
        layout.addRow("Color Mode:", self.combo_color)
        layout.addRow("Line Thickness:", self.combo_grosor)
        
        botones = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addRow(botones)
        
    def obtener_configuracion(self) -> dict:
        return {
            "modo": 'bw' if self.combo_color.currentIndex() == 1 else 'color',
            "grosor": float(self.combo_grosor.currentText())
        }

# =========================================================

class DialogoGuiaOperacion(QDialog):
    """Ventana redimensionable para mostrar el manual de usuario (Quick Start Guide)."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Enzymatic Kinetic Module: Operating Procedure")
        self.resize(650, 550) # Mismo tamaño que tenías en MATLAB
        
        layout = QVBoxLayout(self)
        
        # Caja de texto enriquecido (Rich Text)
        caja_texto = QTextEdit()
        caja_texto.setReadOnly(True) # Para que el usuario no pueda borrar el manual
        caja_texto.setStyleSheet("background-color: white; font-size: 11pt;")
        
        # El manual de usuario actualizado a la versión final
        guia = """
        <h3>--- QUICK START GUIDE (KineticCU v2.0) ---</h3>

        <b>1. DATA ENTRY & VALIDATION:</b><br>
        - <i>Manual Entry:</i> Enter substrate concentrations [S] in the first column and initial velocities (v) in the remaining columns (one per condition/inhibitor).<br>
        - <i>Paste from Excel (Ctrl+V):</i> Copy a block from any spreadsheet and paste it directly into the table.
          The software automatically detects and applies column headers if your copied block includes a header row
          (any row where at least one cell contains non-numeric text). Numeric data rows are pasted below.
          The decimal separator is auto-normalized: both European format (1.234,56) and Anglo-Saxon format
          (1,234.56) are handled transparently — no manual conversion needed.<br>
        - <i>Import File:</i> Go to File → "Import Data from Excel/CSV..." to load full datasets with strict
          integrity validation (letters, emojis, and negative numbers are rejected automatically).<br><br>

        <b>2. KEYBOARD SHORTCUTS:</b><br>
        - <b>Ctrl+Z</b> — Undo last change (up to 30 steps). Restores both cell data <i>and</i> column headers atomically.<br>
        - <b>Ctrl+Y</b> — Redo (re-applies an undone change).<br>
        - <b>F5</b> — Run calculation (equivalent to clicking the Calculate button).<br>
        - <b>Ctrl+1</b> to <b>Ctrl+5</b> — Switch graph view: 1=Michaelis-Menten, 2=Lineweaver-Burk,
          3=Eadie-Hofstee, 4=Hanes-Woolf, 5=Residuals Plot.<br>
        - <b>Delete</b> — Clear selected cell(s).<br>
        - <b>Backspace</b> — On a single cell: removes the last character. On a multi-cell selection:
          clears the entire selected block (same behavior as Delete).<br>
        - <b>Ctrl+C / Ctrl+V</b> — Copy and paste cell ranges (tab-separated, Excel-compatible).<br><br>

        <b>3. CUSTOMIZATION (Units & Names):</b><br>
        - <b>Double-click</b> on any column header (e.g., 'v(Inhibitor 1)') to rename it and embed your units
          (e.g., 'Aspirin [µM/min]'). KineticCU is unit-agnostic; plots and all exported reports inherit these labels.<br>
        - Enter the Total Enzyme Concentration <b>[E]t</b> in the dedicated field (optional). When provided,
          this unlocks two additional columns in the Results Table: <b>kcat</b> (= Vmax / [E]t) and
          <b>kcat/K</b> (Catalytic Efficiency). Leave blank to hide these columns.<br><br>

        <b>4. ANALYSIS & VISUALIZATION:</b><br>
        - <i>Note:</i> All analytical tools are greyed out until valid data (≥ 3 points with S > 0 and v > 0) is detected.<br>
        - Click <b>"Calculate"</b> (or press <b>F5</b>) to fit the selected kinetic model via Non-Linear Least Squares (NLLS).<br>
        - Use the <b>Model Selector</b> dropdown to switch between: Michaelis-Menten, Hill (Allosteric), or Substrate Inhibition.<br>
        - Switch between graph radio buttons (or use <b>Ctrl+1–5</b>) to view the fitted curve or classical linearizations.<br>
        - The <b>Residuals Plot</b> (Ctrl+5) shows experimental minus fitted values — a random scatter around zero indicates a good fit.<br>
        - <b>⚠ Hill Model Warning:</b> If the fitted Hill coefficient n falls outside the typical biological range
          [0.5 – 4.0], a red warning label appears directly on the plot. Values outside this range may indicate
          a poor model fit or an artifact.<br>
        - Go to <b>"Plot Settings..."</b> (Edit menu) to configure publication aesthetics:
          <i>Color Mode</i> (Color for presentations vs. Black &amp; White for journals) and
          <i>Line Thickness</i> (1.0 to 3.0 pt). Changes are applied immediately to the canvas.<br><br>

        <b>5. RESULTS TABLE — STATISTICAL INDICATORS:</b><br>
        - Each fitted condition is shown with its kinetic parameters and <b>95% Confidence Intervals</b> [lower, upper].<br>
        - <b>RMSE</b> (Root Mean Square Error): smaller values indicate a better fit.<br>
        - <b>Shapiro-Wilk (p-val):</b> Tests whether residuals follow a normal distribution. Values marked
          with <b>*</b> and highlighted in <span style="background-color:#FFC8C8;">red</span> indicate
          p &lt; 0.05 — normality is rejected, suggesting the model may not be appropriate or that
          outliers are present. A value ≥ 0.05 means residuals are consistent with normality.<br><br>

        <b>6. ADVANCED DIAGNOSTICS & EXPORT:</b><br>
        - Click <b>"Inhibition Diagnostics (AICc)"</b> to run a multivariable Global Fit across all mechanisms
          (Competitive, Non-Competitive, Uncompetitive, Mixed). Results are ranked by
          <b>Akaike Weight</b> — the percentage probability that each mechanism is the correct one given the data.<br>
        - Go to File → <b>"Save / Export..."</b> to:<br>
          &nbsp;&nbsp;a) <b>Save Session (.kcu):</b> Saves the full project state (data + configuration).
             When re-opened, if the session was previously calculated, KineticCU automatically re-runs
             the fitting and restores the graph — no need to click Calculate again.<br>
          &nbsp;&nbsp;b) <b>Export Excel (.xlsx) or CSV:</b> Exports a structured report with raw data,
             kinetic parameters, and optional Global Diagnostics.<br>
          &nbsp;&nbsp;c) <b>Export STRENDA/EnzymeML (.xml):</b> Generates a FAIR-compliant XML file.
             A metadata dialog will appear asking for: Enzyme Identity, Temperature, pH, and Buffer Composition.
             These fields follow STRENDA guidelines for reproducible biochemical reporting.<br>
        - Go to File → <b>"Export PDF Report"</b> to generate a 2-page detailed document (experimental data table,
          fitted graph, kinetic parameters table, and optional inhibition diagnostics).<br>
        - Go to File → <b>"Export Plot as Image"</b> to render the current canvas at 300 DPI (TIFF, PNG, or PDF vector).
        """
        caja_texto.setHtml(guia)
        layout.addWidget(caja_texto)
        
        # Botón OK centrado
        botones = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        botones.accepted.connect(self.accept)
        botones.setCenterButtons(True)
        layout.addWidget(botones)

class ValidadorCeldaCinetica(QStyledItemDelegate):
    """Delegado que permite notación científica y auto-formatea los números (ej. .3 -> 0.3, 1 -> 1.0)."""
    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        regex = QRegularExpression(r"^[0-9]*[.,]?[0-9]*([eE][-+]?[0-9]+)?$")
        validador = QRegularExpressionValidator(regex, editor)
        editor.setValidator(validador)
        return editor

    def setModelData(self, editor, model, index):
        """Se ejecuta cuando el usuario presiona Enter o cambia de celda."""
        texto = editor.text().strip().replace(',', '.')
        if texto:
            try:
                numero = float(texto)
                # Si el número es un entero exacto (y no es notación científica), le forzamos el ".0"
                if numero.is_integer() and 'e' not in texto.lower():
                    texto_formateado = f"{numero:.1f}"
                else:
                    # Para el resto (como 0.3 o 1e-20), usamos la representación estándar de Python
                    texto_formateado = str(numero)
                model.setData(index, texto_formateado)
            except ValueError:
                model.setData(index, "") # Si hay basura irreconocible, lo deja en blanco
        else:
            model.setData(index, "")


class WorkerCalculo(QThread):
    """Hilo secundario para ajustar de forma masiva las curvas individuales sin congelar la UI."""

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
                    # Ajuste matemático individual
                    res_math = self.motor_cinetico.ajustar_curva(
                        condicion["S"],
                        condicion["v"],
                        self.tipo_modelo,
                        self.usar_ponderacion,
                    )
                    condicion.update(res_math)
                    condicion["failed"] = False
                    condicion["status"] = "Success"

                    # Cálculos enzimáticos complementarios
                    if self.Et_val is not None:
                        kcat = condicion["Vmax"] / self.Et_val
                        condicion["kcat"] = kcat
                        condicion["eficiencia"] = kcat / condicion["K_val"]
                except Exception as e:
                    # Aislamiento de excepciones para evitar la interrupción del hilo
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
    """Hilo secundario para ejecutar los cálculos pesados del Diagnóstico Global sin congelar la UI."""

    # Definimos las señales que enviarán datos de vuelta a la Interfaz Gráfica
    exito = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, motor_cinetico, paquetes_datos, usar_ponderacion):
        super().__init__()
        self.motor_cinetico = motor_cinetico
        self.paquetes_datos = paquetes_datos # Lista de diccionarios con matrices pre-armadas
        self.usar_ponderacion = usar_ponderacion

    def run(self):
        """Este método corre en un núcleo separado del procesador."""
        try:
            mensaje_final = "🏆 ADVANCED INHIBITION DIAGNOSTICS\n"
            mensaje_final += "="*60 + "\n\n"

            for paquete in self.paquetes_datos:
                nombre_inh = paquete['name']
                S_pair = paquete['S_pair']
                v_pair = paquete['v_pair']
                I_pair = paquete['I_pair']

                try:
                    # Matemáticas Pesadas...
                    resultados_aic = self.motor_cinetico.diagnostico_global_inhibicion(S_pair, v_pair, I_pair, self.usar_ponderacion)
                    mejor_modelo = resultados_aic[0]

                    mensaje_final += f"► Analyzed Inhibitor: {nombre_inh}\n"
                    mensaje_final += f"   Most Probable Mechanism: {mejor_modelo['Modelo'].upper()} (Probability: {mejor_modelo['Akaike_Weight']:.1f}%)\n"
                    mensaje_final += f"   Ki Constant(s): {mejor_modelo['Ki_str']}\n"
                    mensaje_final += f"  Vmax Global: {mejor_modelo['Vmax']:.4f} | Km Global: {mejor_modelo['Km']:.4f}\n"

                    estr_peso = "WLS (1/v²)" if self.usar_ponderacion else "OLS"
                    aic_str = " | ".join([f"{r['Modelo']}: {r['Akaike_Weight']:.1f}%" for r in resultados_aic])

                    mensaje_final += f" Statistics: {estr_peso}\n   Akaike Summary -> {aic_str}\n\n"
                except Exception as e_math:
                    mensaje_final += f"► Inhibitor: {nombre_inh}\n  Mathematical Error: {str(e_math)}\n\n"

            # Al terminar TODO el bucle, disparamos la señal de éxito hacia la UI
            self.exito.emit(mensaje_final)

        except Exception as e:
            # Si el hilo colapsa, envía el error a la UI
            self.error.emit(str(e))


class WorkerPDF(QThread):
    """Hilo secundario para generar el PDF con Matplotlib sin congelar la UI."""

    exito = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, motor_cinetico, pdf_data):
        super().__init__()
        self.motor_cinetico = motor_cinetico
        self.data = pdf_data

    def run(self):
        try:
            # 1. Ejecutar Diagnóstico Global si el usuario lo solicitó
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
                        diag_text += f"► Inhibitor: {paquete['name']} (Concentration [I] = {paquete['val']})\n"
                        diag_text += f"  Most Probable Mechanism: {mejor['Modelo'].upper()} (Akaike Probability: {mejor['Akaike_Weight']:.1f}%)\n"
                        diag_text += f"  Constants: {mejor['Ki_str']}\n"
                        diag_text += f"  Global Vmax: {mejor['Vmax']:.4f} | Global Km: {mejor['Km']:.4f}\n\n"
                    except Exception as e_math:
                        diag_text += f"► Inhibitor: {paquete['name']} -> Math Error: {str(e_math)}\n\n"

            # 2. Generar el PDF
            with PdfPages(self.data["ruta"]) as pdf:
                # --- PÁGINA 1 ---
                fig1 = Figure(figsize=(8.27, 11.69), dpi=300)

                # Encabezados principales
                fig1.text(
                    0.5,
                    0.95,
                    "KineticCU v2.0 - Kinetic Analysis Report",
                    ha="center",
                    fontsize=16,
                    fontweight="bold",
                )
                fecha = datetime.datetime.now().strftime("%B %d, %Y - %H:%M")
                fig1.text(
                    0.5,
                    0.92,
                    f"Generated on: {fecha}",
                    ha="center",
                    fontsize=10,
                    color="gray",
                )

                # ========================================================
                # 1. TABLA DE DATOS EXPERIMENTALES (Sección Superior)
                # ========================================================
                datos_raw = [
                    f for f in self.data["datos_raw"] if any(c.strip() for c in f)
                ]
                ax_tab = fig1.add_axes([0.10, 0.55, 0.8, 0.32])
                ax_tab.axis("off")
                ax_tab.set_title("Experimental Raw Data", fontweight="bold")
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

                # ========================================================
                # 2. TOTAL DE ENZIMAS (Texto Divisor Central)
                # ========================================================
                fig1.text(
                    0.15,
                    0.50,
                    f"Experimental Condition -> Total Enzyme [E]t: {self.data['et_texto']}",
                    fontsize=10,
                    style="italic",
                    color="darkred",
                )

                # ========================================================
                # 3. GRÁFICO ACTIVO EN PANTALLA (Sección Inferior)
                # ========================================================
                ax_pdf = fig1.add_axes([0.15, 0.15, 0.7, 0.30])

                # Configurar formateadores de forma condicional
                rb = self.data["rb_checked"]
                import matplotlib.ticker as ticker

                if rb == "residuos":
                    ax_pdf.xaxis.set_major_formatter(ticker.ScalarFormatter())
                    ax_pdf.yaxis.set_major_formatter(ticker.ScalarFormatter())
                else:
                    ax_pdf.xaxis.set_major_formatter(
                        ticker.FuncFormatter(
                            lambda x, pos: "0" if np.isclose(x, 0) else f"{x:g}"
                        )
                    )
                    ax_pdf.yaxis.set_major_formatter(
                        ticker.FuncFormatter(
                            lambda y, pos: "" if np.isclose(y, 0) else f"{y:g}"
                        )
                    )

                # Trazar curvas experimentales y de ajuste
                for idx, cond in enumerate(self.data["resultados_cineticos"]):
                    if cond.get("failed", False):
                        continue

                    color = self.data["colores"][idx % len(self.data["colores"])]
                    marcador = self.data["marcadores"][
                        idx % len(self.data["marcadores"])
                    ]

                    # Máscara estricta anti-infinitos
                    mascara_calc = (cond["S"] > 0) & (cond["v"] > 0)
                    S_filtrado = cond["S"][mascara_calc]
                    v_filtrado = cond["v"][mascara_calc]

                    if len(S_filtrado) == 0:
                        continue

                    S_teo = np.linspace(0, np.max(S_filtrado) * 1.2, 100)
                    if self.data["tipo_modelo"] == 0:
                        v_teo = (cond["Vmax"] * S_teo) / (
                            cond["K_val"] + S_teo + np.finfo(float).eps
                        )
                    elif self.data["tipo_modelo"] == 1:
                        v_teo = (cond["Vmax"] * (S_teo ** cond["Param3_val"])) / (
                            (cond["K_val"] ** cond["Param3_val"])
                            + (S_teo ** cond["Param3_val"])
                            + np.finfo(float).eps
                        )
                    elif self.data["tipo_modelo"] == 2:
                        v_teo = (cond["Vmax"] * S_teo) / (
                            cond["K_val"]
                            + S_teo
                            + (S_teo**2) / (cond["Param3_val"] + np.finfo(float).eps)
                            + np.finfo(float).eps
                        )

                    if rb == "mm":
                        ax_pdf.set_title("Michaelis-Menten Plot", fontweight="bold")
                        ax_pdf.set_xlabel("[S]")
                        ax_pdf.set_ylabel("v0")
                        ax_pdf.plot(
                            S_filtrado,
                            v_filtrado,
                            marcador,
                            color=color,
                            markersize=6,
                            label=cond["name"],
                        )
                        ax_pdf.plot(S_teo, v_teo, "-", color=color, linewidth=1.5)
                    elif rb == "lb":
                        ax_pdf.set_title("Lineweaver-Burk Plot", fontweight="bold")
                        ax_pdf.set_xlabel("1 / [S]")
                        ax_pdf.set_ylabel("1 / v0")

                        inv_S_vals = []
                        for c in self.data["resultados_cineticos"]:
                            if not c.get("failed", False):
                                s_validos = c["S"][(c["S"] > 0) & (c["v"] > 0)]
                                if len(s_validos) > 0:
                                    inv_S_vals.extend(1.0 / s_validos)
                        max_inv_S = np.max(inv_S_vals) if inv_S_vals else 1.0

                        ax_pdf.plot(
                            1 / S_filtrado,
                            1 / v_filtrado,
                            marcador,
                            color=color,
                            markersize=6,
                            label=cond["name"],
                        )
                        x_lin = np.linspace(-1 / cond["K_val"], max_inv_S * 1.1, 100)
                        ax_pdf.plot(
                            x_lin,
                            (cond["K_val"] / cond["Vmax"]) * x_lin + (1 / cond["Vmax"]),
                            "-",
                            color=color,
                            linewidth=1.5,
                        )
                    elif rb == "eh":
                        ax_pdf.set_title("Eadie-Hofstee Plot", fontweight="bold")
                        ax_pdf.set_xlabel("v0 / [S]")
                        ax_pdf.set_ylabel("v0")
                        ax_pdf.plot(
                            v_filtrado / S_filtrado,
                            v_filtrado,
                            marcador,
                            color=color,
                            markersize=6,
                            label=cond["name"],
                        )
                        x_lin = np.linspace(0, cond["Vmax"] / cond["K_val"], 100)
                        ax_pdf.plot(
                            x_lin,
                            -cond["K_val"] * x_lin + cond["Vmax"],
                            "-",
                            color=color,
                            linewidth=1.5,
                        )
                    elif rb == "hw":
                        ax_pdf.set_title("Hanes-Woolf Plot", fontweight="bold")
                        ax_pdf.set_xlabel("[S]")
                        ax_pdf.set_ylabel("[S] / v0")
                        max_S = max(
                            [
                                np.max(c["S"])
                                for c in self.data["resultados_cineticos"]
                                if not c.get("failed", False)
                            ]
                        )
                        ax_pdf.plot(
                            S_filtrado,
                            S_filtrado / v_filtrado,
                            marcador,
                            color=color,
                            markersize=6,
                            label=cond["name"],
                        )
                        x_lin = np.linspace(-cond["K_val"], max_S * 1.1, 100)
                        ax_pdf.plot(
                            x_lin,
                            (1 / cond["Vmax"]) * x_lin + (cond["K_val"] / cond["Vmax"]),
                            "-",
                            color=color,
                            linewidth=1.5,
                        )
                    elif rb == "residuos":
                        ax_pdf.set_title("Residuals Plot", fontweight="bold")
                        ax_pdf.set_xlabel("[S]")
                        ax_pdf.set_ylabel("Residuals")

                        if self.data["tipo_modelo"] == 0:
                            v_teo_exp = (cond["Vmax"] * S_filtrado) / (
                                cond["K_val"] + S_filtrado + np.finfo(float).eps
                            )
                        elif self.data["tipo_modelo"] == 1:
                            v_teo_exp = (
                                cond["Vmax"] * (S_filtrado ** cond["Param3_val"])
                            ) / (
                                (cond["K_val"] ** cond["Param3_val"])
                                + (S_filtrado ** cond["Param3_val"])
                                + np.finfo(float).eps
                            )
                        elif self.data["tipo_modelo"] == 2:
                            v_teo_exp = (cond["Vmax"] * S_filtrado) / (
                                cond["K_val"]
                                + S_filtrado
                                + (S_filtrado**2)
                                / (cond["Param3_val"] + np.finfo(float).eps)
                                + np.finfo(float).eps
                            )

                        residuos = v_filtrado - v_teo_exp

                        ax_pdf.plot(
                            S_filtrado,
                            residuos,
                            marcador,
                            color=color,
                            markersize=6,
                            label=cond["name"],
                        )
                        ax_pdf.plot(S_filtrado, residuos, "-", color=color, alpha=0.3)
                        if idx == 0:
                            ax_pdf.axhline(0, color="black", linestyle="--")

                # Ajuste posicional estricto de los ejes
                if rb == "residuos":
                    ax_pdf.spines["left"].set_position("zero")
                    ax_pdf.spines["bottom"].set_position(("outward", 0))
                else:
                    ax_pdf.spines["left"].set_position("zero")
                    ax_pdf.spines["bottom"].set_position("zero")

                ax_pdf.spines["right"].set_color("none")
                ax_pdf.spines["top"].set_color("none")

                ax_pdf.legend(
                    loc="upper center",
                    bbox_to_anchor=(0.5, -0.20),
                    ncol=3,
                    fontsize=8,
                    frameon=False,
                )

                pdf.savefig(fig1)

                # --- PÁGINA 2 ---
                fig2 = Figure(figsize=(8.27, 11.69), dpi=300)
                modelos_nombres = [
                    "Michaelis-Menten",
                    "Hill Equation (Allosteric)",
                    "Substrate Inhibition",
                ]
                peso_str = (
                    "Weighted Least Squares (WLS, 1/v²)"
                    if self.data["ponderacion"]
                    else "Ordinary Least Squares (OLS)"
                )

                fig2.text(
                    0.05,
                    0.92,
                    "1. Kinetic Parameters (Individual NLLS Regression)",
                    fontweight="bold",
                    fontsize=12,
                )
                fig2.text(
                    0.05,
                    0.89,
                    f"Biological Model Used: {modelos_nombres[self.data['tipo_modelo']]}",
                    fontsize=10,
                )
                fig2.text(0.05, 0.87, f"Statistical Treatment: {peso_str}", fontsize=10)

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
                    fig2.text(
                        0.05,
                        0.58,
                        "2. Global Inhibition Diagnostics (AICc Multi-variable Fit)",
                        fontweight="bold",
                        fontsize=12,
                    )
                    fig2.text(
                        0.05, 0.55, diag_text, va="top", fontsize=10, family="monospace"
                    )
                else:
                    fig2.text(
                        0.05,
                        0.58,
                        "2. Global Inhibition Diagnostics",
                        fontweight="bold",
                        fontsize=12,
                    )
                    fig2.text(
                        0.05,
                        0.55,
                        "No inhibitors analyzed or diagnostics skipped by user.",
                        va="top",
                        fontsize=10,
                    )
                pdf.savefig(fig2)

                plt.close(fig1)
                plt.close(fig2)

            self.exito.emit(self.data["ruta"])
        except Exception as e:
            self.error.emit(str(e))




class KineticCU_App(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Cargar interfaz
        uic.loadUi(resource_path("interfaz.ui"), self)
        
        # Dentro de __init__:
        self.setWindowIcon(QIcon(resource_path("logo.png")))
        self.setWindowTitle("KineticCU v2.0 - Advanced Enzymatic Kinetics")
        # ELIMINADO: bloqueaba el botón de maximizar de la ventana
        # self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowMaximizeButtonHint)
        
        # Inicialización de variables del Motor Científico y Gráfico
        self.grosor_linea = 2.0
        self._proyecto_modificado = False 
        self.historial_undo = []  
        self.historial_redo = []  
        self.motor_cinetico = KineticEngine()
        self.resultados_cineticos = [] 
        self.colores = ['blue', 'red', 'green', 'orange', 'purple', 'brown', 'cyan', 'magenta']
        self.marcadores = ['o', 's', '^', 'D', 'v', 'p', '*', 'h']
        self.modo_grafico = 'color'
        self.grosor_linea = 2.0
        
                # Configurar la gráfica de Matplotlib
        self.setup_grafica()

        # Opción B: reconstruye la interfaz con layouts jerárquicos para que
        # la ventana pueda maximizarse sin deformar botones, tablas ni gráfica
        self._construir_layout_principal()
        
        # Agrupación de RadioButtons para que sean mutuamente excluyentes
        self.grupo_botones_graficas = QButtonGroup(self)
        self.grupo_botones_graficas.addButton(self.rb_mm)
        self.grupo_botones_graficas.addButton(self.rb_residuos)
        self.grupo_botones_graficas.addButton(self.rb_lb)
        self.grupo_botones_graficas.addButton(self.rb_eh)
        self.grupo_botones_graficas.addButton(self.rb_hw)
        
        self.rb_mm.setChecked(True)
        
        # Conexiones de la interfaz
        self.btn_calcular.setEnabled(False) 
        self.tabla_datos.itemChanged.connect(self.validar_estado_boton_calcular) 
        self.tabla_datos.setItemDelegate(ValidadorCeldaCinetica(self))
        
        # MEJORA 9: Guardar snapshot de Undo solo cuando una celda realmente confirma
        # una edición (itemChanged), no en cada doble clic (que puede cancelarse con Escape).
        # La bandera _editando_celda evita snapshots duplicados cuando el propio código
        # setItem() dispara itemChanged internamente.
        self._editando_celda = False

        def _antes_de_editar(row, col):
            """Se llama justo antes de que el editor de celda se abra."""
            self._editando_celda = True
            self.guardar_estado_deshacer()
            self._editando_celda = False

        self.tabla_datos.cellDoubleClicked.connect(_antes_de_editar)
        
        self.btn_add_fila.clicked.connect(self.agregar_fila)
        self.btn_add_columna.clicked.connect(self.agregar_Inhibitor)
        self.btn_calcular.clicked.connect(self.ejecutar_calculo)
        self.btn_diagnostico.clicked.connect(self.ejecutar_diagnostico_global)
        
        self.action_nuevo.triggered.connect(self.nuevo_proyecto)
        self.action_abrir.triggered.connect(self.importar_proyecto_kcu)
        self.action_guardar.triggered.connect(self.exportar_proyecto_kcu)
        self.action_importar.triggered.connect(self.importar_datos_excel_csv)
        
        self.action_configurar_grafico.triggered.connect(self.abrir_configuracion_grafica)
        self.action_exportar_grafico.triggered.connect(self.exportar_grafica_alta_resolucion)
        
        self.combo_modelos.currentIndexChanged.connect(self.ejecutar_calculo)
        self.chk_ponderacion.stateChanged.connect(self.ejecutar_calculo)
        self.grupo_botones_graficas.buttonClicked.connect(self.actualizar_grafica)

        self.action_que_es.triggered.connect(self.mostrar_que_es)
        self.action_guia_operacion.triggered.connect(self.mostrar_guia_operacion)
        self.action_acerca_de.triggered.connect(self.mostrar_acerca_de)

        self.action_exportar_pdf.triggered.connect(self.exportar_reporte_pdf)

        self.tabla_datos.horizontalHeader().sectionDoubleClicked.connect(self.renombrar_condicion)

        # MEJORA 10: Atajos de teclado para power users
        # F5 → Calculate (convención de entornos científicos)
        from PyQt6.QtGui import QShortcut
        atajo_f5 = QShortcut(QKeySequence("F5"), self)
        atajo_f5.activated.connect(self.ejecutar_calculo)

        # Ctrl+1..5 → RadioButtons de gráficas
        _rbs = [self.rb_mm, self.rb_residuos, self.rb_lb, self.rb_eh, self.rb_hw]
        for i, rb in enumerate(_rbs, start=1):
            atajo_rb = QShortcut(QKeySequence(f"Ctrl+{i}"), self)
            atajo_rb.activated.connect(lambda checked=False, r=rb: (r.setChecked(True), self.actualizar_grafica()))

        self.alternar_estado_controles(False)
        

    
    def ejecutar_diagnostico_global(self):
        """Ejecuta el cálculo multivariable llamando a la interfaz de concentraciones unificada."""
        if len(self.resultados_cineticos) < 2:
            QMessageBox.warning(self, "Missing Data", "You must process at least one Control and one Inhibitor.")
            return
            
        cond_control = self.resultados_cineticos[0]
        S_ctrl = cond_control['S']
        v_ctrl = cond_control['v']
        I_ctrl = np.zeros_like(S_ctrl) 
        
        nombres_inhibidores = [cond_inh['name'] for cond_inh in self.resultados_cineticos[1:]]
        
        # Invocar la ventana unificada
        dialogo = DialogoConcentracionesInhibidores(nombres_inhibidores, self)
        if not dialogo.exec(): 
            return
            
        concentraciones = dialogo.obtener_valores()
        paquetes_calculo = []
        
        for cond_inh in self.resultados_cineticos[1:]:
            nombre_inh = cond_inh['name']
            valor_I = concentraciones[nombre_inh]
                
            S_inh = cond_inh['S']
            v_inh = cond_inh['v']
            I_inh = np.full(len(S_inh), valor_I, dtype=float) 
            
            paquete = {
                'name': nombre_inh,
                'S_pair': np.concatenate((S_ctrl, S_inh)),
                'v_pair': np.concatenate((v_ctrl, v_inh)),
                'I_pair': np.concatenate((I_ctrl, I_inh))
            }
            paquetes_calculo.append(paquete)
        
        self.btn_diagnostico.setEnabled(False)
        self.btn_diagnostico.setText("Calculating...")
        setattr(self, 'cursor_ocupado', True)
        
        usar_ponderacion = self.chk_ponderacion.isChecked()
        self.hilo_diag = WorkerDiagnostico(self.motor_cinetico, paquetes_calculo, usar_ponderacion)
        
        self.hilo_diag.exito.connect(self.mostrar_resultado_diagnostico)
        self.hilo_diag.error.connect(self.mostrar_error_diagnostico)
        self.hilo_diag.start()

    def procesar_exito_calculo(self, resultados):
        """Se ejecuta en el hilo principal cuando el WorkerCalculo finaliza con éxito."""
        QApplication.restoreOverrideCursor()
        self.btn_calcular.setEnabled(True)
        self.btn_calcular.setText("Calculate")
        
        # Guardar los resultados obtenidos
        self.resultados_cineticos = resultados
        
        # 1. Habilitar controles analíticos y radio buttons de inmediato
        self.alternar_estado_controles(True)
        
        # 2. Poblar la tabla de parámetros cinéticos en la UI
        self.llenar_tabla_resultados()
        
        # 3. Actualizar y renderizar la representación gráfica
        self.actualizar_grafica()
    
    # --- SLOTS (Receptores) para el Hilo ---
    def mostrar_resultado_diagnostico(self, mensaje_final):
        """Se activa cuando el hilo termina con éxito."""
        self.btn_diagnostico.setEnabled(True)
        self.btn_diagnostico.setText("Inhibition Diagnostics (AICc)")
        QMessageBox.information(self, "Clinical Diagnostics", mensaje_final)

    def mostrar_error_diagnostico(self, error_msg):
        """Se activa si el hilo colapsa."""
        self.btn_diagnostico.setEnabled(True)
        self.btn_diagnostico.setText("Inhibition Diagnostics (AICc)")
        QMessageBox.critical(self, "Fatal Error", f"Diagnostics failed critically:\n{error_msg}")

    def setup_grafica(self):
        layout = QVBoxLayout(self.widget_grafico)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.figura = Figure(figsize=(4.40, 3.40), dpi=100)
        self.canvas = FigureCanvas(self.figura)
        self.ax = self.figura.add_subplot(111)
        self._tiene_advertencia_grafica = False

        self._ajustar_proporciones_figura()
        self.canvas.mpl_connect('resize_event', self._ajustar_proporciones_figura)

        self.toolbar = ToolbarPersonalizada(self.canvas, self)
        self.toolbar.setMinimumHeight(20)

        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, 1)

    def _ajustar_proporciones_figura(self, event=None):
        """Ajusta dinámicamente márgenes y leyenda en pulgadas reales (independiente de DPI y resolución)."""
        if not hasattr(self, 'figura') or not hasattr(self, 'ax'):
            return

        w_in, h_in = self.figura.get_size_inches()
        w_in = max(float(w_in), 2.5)
        h_in = max(float(h_in), 2.0)

        resultados = getattr(self, 'resultados_cineticos', None)
        curvas_activas = [c for c in resultados if not c.get('failed', False)] if resultados else []

        # Caso 1: Lienzo vacío (inicio, Nuevo Proyecto, Importar sin calcular)
        if not curvas_activas:
            self._tiene_advertencia_grafica = False
            left_f = min(0.14, max(0.07, 0.50 / w_in))
            right_f = 1.0 - min(0.07, max(0.03, 0.24 / w_in))
            top_f = 1.0 - min(0.12, max(0.05, 0.28 / h_in))
            bot_f = min(0.16, max(0.08, 0.42 / h_in))
            self.figura.subplots_adjust(left=left_f, right=right_f, bottom=bot_f, top=top_f)
            return

        # Caso 2: Gráfica calculada con curvas y leyenda
        handles, labels = self.ax.get_legend_handles_labels()
        n_curvas = len(handles)
        ncol = 3 if (n_curvas >= 3 and w_in >= 5.5) else 2
        n_filas = max(1, (n_curvas + ncol - 1) // ncol) if n_curvas > 0 else 0

        tiene_adv = bool(getattr(self, '_tiene_advertencia_grafica', False))
        es_residuos = bool(hasattr(self, 'rb_residuos') and self.rb_residuos.isChecked())

        top_in = 0.62 if tiene_adv else 0.42
        bot_in = (0.56 + 0.22 * n_filas) if n_curvas > 0 else 0.46
        left_in = 0.78 if es_residuos else 0.60
        right_in = 0.24

        left_f = min(0.20, max(0.07, left_in / w_in))
        right_f = 1.0 - min(0.08, max(0.03, right_in / w_in))
        top_f = 1.0 - min(0.22, max(0.06, top_in / h_in))
        bot_f = min(0.36, max(0.11, bot_in / h_in))

        self.figura.subplots_adjust(left=left_f, right=right_f, bottom=bot_f, top=top_f)

        if n_curvas > 0:
            axes_h_in = max(h_in * (top_f - bot_f), 1.2)
            anchor_y = -0.45 / axes_h_in
            self.ax.legend(
                loc='upper center',
                bbox_to_anchor=(0.5, anchor_y),
                fancybox=True,
                shadow=False,
                ncol=ncol,
                fontsize=8,
            )

    def _construir_layout_principal(self):
        """(Opción B mejorada) Layouts jerárquicos con proporción científica 4:3 en el gráfico."""
        cw = self.centralwidget

        # ===================================================================
        # COLUMNA IZQUIERDA: título + tabla datos + controles + tabla resultados
        # ===================================================================
        panel_izq = QWidget(cw)
        l_izq = QVBoxLayout(panel_izq)
        l_izq.setContentsMargins(20, 24, 0, 12)
        l_izq.setSpacing(0)

        l_izq.addWidget(self.label, 0, Qt.AlignmentFlag.AlignHCenter)
        l_izq.addSpacing(10)

        self.tabla_datos.setSizePolicy(QSizePolicy.Policy.Expanding,
                                       QSizePolicy.Policy.Expanding)
        self.tabla_datos.setMinimumHeight(150)
        l_izq.addWidget(self.tabla_datos, 1)
        l_izq.addSpacing(9)

        fila_botones = QHBoxLayout()
        fila_botones.setContentsMargins(0, 0, 0, 0)
        fila_botones.setSpacing(6)
        fila_botones.addWidget(self.btn_add_fila)
        fila_botones.addWidget(self.btn_add_columna)
        fila_botones.addWidget(self.btn_calcular)
        fila_botones.addStretch()
        l_izq.addLayout(fila_botones)
        l_izq.addSpacing(14)

        fila_inputs = QHBoxLayout()
        fila_inputs.setContentsMargins(0, 0, 0, 0)
        fila_inputs.setSpacing(6)
        self.input_et.setFixedWidth(133)
        fila_inputs.addWidget(self.input_et)
        fila_inputs.addWidget(self.chk_ponderacion)
        fila_inputs.addStretch()
        l_izq.addLayout(fila_inputs)
        l_izq.addSpacing(14)

        self.combo_modelos.setFixedWidth(191)
        l_izq.addWidget(self.combo_modelos)
        l_izq.addSpacing(8)

        self.tabla_resultados.setSizePolicy(QSizePolicy.Policy.Expanding,
                                            QSizePolicy.Policy.Expanding)
        self.tabla_resultados.setMinimumHeight(150)
        self.tabla_resultados.horizontalHeader().setStretchLastSection(True)
        l_izq.addWidget(self.tabla_resultados, 1)
        l_izq.addSpacing(8)

        fila_diag = QHBoxLayout()
        fila_diag.setContentsMargins(0, 0, 0, 0)
        fila_diag.addStretch()
        fila_diag.addWidget(self.btn_diagnostico)
        fila_diag.addStretch()
        l_izq.addLayout(fila_diag)

        # ===================================================================
        # COLUMNA DERECHA: gráfica + group boxes centrados en la base
        # ===================================================================
        panel_der = QWidget(cw)
        l_der = QVBoxLayout(panel_der)
        # Se elimina el antiguo margen inferior muerto de 130 px y el hueco de 39 px
        # para que el lienzo del gráfico gane ~165 px reales de altura vertical.
        l_der.setContentsMargins(0, 12, 20, 12)
        l_der.setSpacing(12)

        self.widget_grafico.setSizePolicy(QSizePolicy.Policy.Expanding,
                                          QSizePolicy.Policy.Expanding)
        l_der.addWidget(self.widget_grafico, 1)

        gb1 = QVBoxLayout(self.groupBox)
        gb1.setContentsMargins(9, 0, 9, 0)
        gb1.setSpacing(0)
        gb1.addWidget(self.rb_mm)
        gb1.addWidget(self.rb_residuos)

        gb2 = QVBoxLayout(self.groupBox_2)
        gb2.setContentsMargins(9, 0, 9, 8)
        gb2.setSpacing(0)
        gb2.addWidget(self.rb_lb)
        gb2.addWidget(self.rb_eh)
        gb2.addWidget(self.rb_hw)

        fila_gb = QHBoxLayout()
        fila_gb.setContentsMargins(0, 0, 0, 0)
        fila_gb.setSpacing(24)
        fila_gb.addStretch()
        fila_gb.addWidget(self.groupBox)
        fila_gb.addWidget(self.groupBox_2)
        fila_gb.addStretch()
        l_der.addLayout(fila_gb)

        # ===================================================================
        # ENSAMBLADO FINAL EQUILIBRADO (proporción 5 : 6 entre izquierda y derecha)
        # ===================================================================
        main = QHBoxLayout(cw)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(32)

        panel_izq.setMinimumWidth(381)
        panel_izq.setMaximumWidth(740)
        panel_izq.setSizePolicy(QSizePolicy.Policy.Expanding,
                                QSizePolicy.Policy.Expanding)

        panel_der.setSizePolicy(QSizePolicy.Policy.Expanding,
                                QSizePolicy.Policy.Expanding)

        main.addWidget(panel_izq, 5)
        main.addWidget(panel_der, 6)

    
    def alternar_estado_controles(self, estado: bool):
        """Habilita o inhabilita las herramientas de análisis dependiendo de si hay datos calculados."""
        # 1. Controles de Modelado y Ponderación
        self.combo_modelos.setEnabled(estado)
        self.chk_ponderacion.setEnabled(estado)
        
        # 2. Botones de Gráficas (RadioButtons)
        self.rb_mm.setEnabled(estado)
        self.rb_lb.setEnabled(estado)
        self.rb_eh.setEnabled(estado)
        self.rb_hw.setEnabled(estado)
        self.rb_residuos.setEnabled(estado)
        
        # 3. Diagnóstico y Tabla de Resultados
        self.btn_diagnostico.setEnabled(estado)
        self.tabla_resultados.setEnabled(estado)
        
        # 4. Opciones de Exportación Avanzada en el Menú (que dependen del gráfico)
        self.action_exportar_grafico.setEnabled(estado)
        self.action_exportar_pdf.setEnabled(estado)
        self.action_configurar_grafico.setEnabled(estado)
    
    def validar_estado_boton_calcular(self):
        """Escucha la tabla. Activa 'Calcular' solo si hay al menos una curva válida."""
        self._proyecto_modificado = True # <--- Registra que el usuario alteró datos
        filas = self.tabla_datos.rowCount()
        columnas = self.tabla_datos.columnCount()
        
        datos_validos = False
        
        # Revisar cada columna de velocidad (control o inhibidores)
        for c in range(1, columnas):
            puntos_validos_en_curva = 0
            
            for r in range(filas):
                item_s = self.tabla_datos.item(r, 0)
                item_v = self.tabla_datos.item(r, c)
                
                # Verificar que ambas celdas de la fila tengan algo escrito
                if item_s and item_v and item_s.text().strip() and item_v.text().strip():
                    try:
                        s_val = float(item_s.text().replace(',', '.'))
                        v_val = float(item_v.text().replace(',', '.'))
                        
                        # REGLA MATEMÁTICA: Ambos mayores a cero
                        if s_val > 0 and v_val > 0:
                            puntos_validos_en_curva += 1
                    except ValueError:
                        pass # Ignora celdas con texto inválido
            
            # REGLA MATEMÁTICA: Se necesitan al menos 3 puntos para una regresión no lineal
            if puntos_validos_en_curva >= 3:
                datos_validos = True
                break # Encontramos una curva válida, no necesitamos revisar las demás
                
        # Habilita o inhabilita el botón según el resultado
        self.btn_calcular.setEnabled(datos_validos)

    def extraer_datos_multivariables(self) -> list:
        filas = self.tabla_datos.rowCount()
        columnas = self.tabla_datos.columnCount()
        datos_extraidos = []
        for col in range(1, columnas):
            nombre_condicion = self.tabla_datos.horizontalHeaderItem(col).text()
            S_list, v_list = [], []
            for row in range(filas):
                item_v = self.tabla_datos.item(row, col)
                item_S = self.tabla_datos.item(row, 0)
                if item_S and item_v and item_S.text().strip() and item_v.text().strip():
                    try:
                        S_val, v_val = float(item_S.text()), float(item_v.text())
                        if S_val > 0 and v_val > 0:
                            S_list.append(S_val)
                            v_list.append(v_val)
                    except ValueError:
                        continue
            if len(S_list) >= 3:
                datos_extraidos.append({'name': nombre_condicion, 'S': np.array(S_list), 'v': np.array(v_list)})
        return datos_extraidos

    def ejecutar_calculo(self):
        """Prepara los datos y lanza las regresiones en un hilo secundario de forma asíncrona."""
        datos = self.extraer_datos_multivariables()
        if not datos:
            QMessageBox.warning(self, "Insufficient Data", "Not enough valid data (At least 3 points > 0 required).")
            return

        self.tipo_modelo = self.combo_modelos.currentIndex()
        usar_ponderacion = self.chk_ponderacion.isChecked()
        
        try:
            et_str = self.input_et.text().strip()
            self.Et_val = float(et_str.replace(',', '.')) if et_str else None
            if self.Et_val is not None and self.Et_val <= 0:
                QMessageBox.warning(self, "Invalid Value", "Total enzyme concentration [E]t must be greater than zero.")
                self.Et_val = None
                self.input_et.clear()
        except ValueError:
            self.Et_val = None

        # Cambiar estado visual de la UI (Feedback de carga al usuario)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.btn_calcular.setEnabled(False)
        self.btn_calcular.setText("Calculating...")

        # Instanciar y lanzar el hilo secundario
        self.hilo_calculo = WorkerCalculo(
            self.motor_cinetico, datos, self.tipo_modelo, usar_ponderacion, self.Et_val
        )
        
        # Conectar señales a los Slots correspondientes
        self.hilo_calculo.exito.connect(self.procesar_exito_calculo)
        self.hilo_calculo.error.connect(self.procesar_error_calculo)
        
        # Iniciar hilo
        self.hilo_calculo.start()

    # --- SLOTS PARA EL HILO DE CÁLCULO ---
    def procesar_exito_calculo(self, resultados):
        """Se ejecuta en el hilo principal cuando el WorkerCalculo finaliza con éxito."""
        import traceback
        QApplication.restoreOverrideCursor()
        self.btn_calcular.setEnabled(True)
        self.btn_calcular.setText("Calculate")
        
        self.resultados_cineticos = resultados
        
        # 1. Forzar la habilitación de los controles de la UI pase lo que pase
        try:
            self.alternar_estado_controles(True)
        except Exception as e:
            print("--- ERROR ENABLING UI CONTROLS ---")
            traceback.print_exc()

        # 2. Poblar la tabla de resultados de forma segura y tolerante a fallos
        try:
            self.llenar_tabla_resultados()
        except Exception as e:
            print("--- ERROR POPULATING RESULTS TABLE ---")
            traceback.print_exc()
            QMessageBox.warning(
                self, "Table Population Alert", 
                f"The parameters table could not be populated entirely due to an error:\n{str(e)}\n\n"
                "UI controls have been unlocked. Please check the terminal console for details."
            )

        # 3. Dibujar la gráfica
        try:
            self.actualizar_grafica()
        except Exception as e:
            print("--- ERROR RENDERING CHART ---")
            traceback.print_exc()

    def procesar_error_calculo(self, error_msg):
        """Se ejecuta si ocurre un fallo matemático o excepción durante el ajuste."""
        QApplication.restoreOverrideCursor()
        self.btn_calcular.setEnabled(True)
        self.btn_calcular.setText("Calculate")
        QMessageBox.critical(self, "Calculation Error", f"The regression failed:\n{error_msg}")

    def llenar_tabla_resultados(self):
        """Pobla la tabla de resultados de forma ultra-robusta y tolerante a valores nulos o vacíos."""
        if not self.resultados_cineticos:
            return

        has_et = getattr(self, 'Et_val', None) is not None
        
        # Obtener nombres de parámetros de forma segura
        K_name = self.resultados_cineticos[0].get('K_name', 'Km')
        headers = ["Condition", f"{K_name} [95% CI]", "Vmax [95% CI]"]
        
        if self.tipo_modelo in [1, 2]:
            p3_name = self.resultados_cineticos[0].get('Param3_name', 'Param3')
            headers.append(f"{p3_name} [95% CI]")
            
        if has_et:
            headers.extend(["kcat", "kcat/K"])
            
        headers.extend(["RMSE", "Shapiro (p-val)"])
        
        self.tabla_resultados.setColumnCount(len(headers))
        self.tabla_resultados.setHorizontalHeaderLabels(headers)
        self.tabla_resultados.verticalHeader().setVisible(False)
        self.tabla_resultados.setRowCount(len(self.resultados_cineticos))
        
        color_alerta_stat = QColor(255, 200, 200)
        color_nan = QColor("#FFEBEE")  # MEJORA 7: fondo rojo claro para celdas N/A

        def _item_nan(texto="—"):
            """Crea un QTableWidgetItem de N/A con fondo rojo claro."""
            it = QTableWidgetItem(texto)
            it.setBackground(color_nan)
            return it
        
        for fila, cond in enumerate(self.resultados_cineticos):
            if cond.get('failed', False):
                # Caso de fila fallida: rellenar con marcadores seguros sin romper la tabla
                row_data = [cond['name']] + ["Failed / Insufficient points"] * (len(headers) - 1)
                for col, texto in enumerate(row_data):
                    item = QTableWidgetItem(texto)
                    item.setBackground(color_alerta_stat)
                    self.tabla_resultados.setItem(fila, col, item)
                continue

            # --- Formateador Seguro de Vmax ---
            vmax_val = cond.get('Vmax', np.nan)
            vmax_err = cond.get('Vmax_err', 0.0)
            if vmax_val is not None and not np.isnan(vmax_val):
                if vmax_err == 0.0 or vmax_err is None or np.isnan(vmax_err):
                    vmax_str = f"{vmax_val:.4g} [N/A]"
                else:
                    vmax_str = f"{vmax_val:.4g} [{vmax_val-1.96*vmax_err:.4g}, {vmax_val+1.96*vmax_err:.4g}]"
            else:
                vmax_str = None  # señal para usar _item_nan

            # --- Formateador Seguro de Km / K_half ---
            k_val = cond.get('K_val', np.nan)
            k_err = cond.get('K_err', 0.0)
            if k_val is not None and not np.isnan(k_val):
                if k_err == 0.0 or k_err is None or np.isnan(k_err):
                    k_str = f"{k_val:.4g} [N/A]"
                else:
                    k_str = f"{k_val:.4g} [{k_val-1.96*k_err:.4g}, {k_val+1.96*k_err:.4g}]"
            else:
                k_str = None

            row_data = [cond['name'], k_str, vmax_str]

            # --- Formateador Seguro de Parámetro 3 (Hill n / Ki_s) ---
            if self.tipo_modelo in [1, 2]:
                p3_val = cond.get('Param3_val', np.nan)
                p3_err = cond.get('Param3_err', 0.0)
                if p3_val is not None and not np.isnan(p3_val):
                    if p3_err == 0.0 or p3_err is None or np.isnan(p3_err):
                        p3_str = f"{p3_val:.4g} [N/A]"
                    else:
                        p3_str = f"{p3_val:.4g} [{p3_val-1.96*p3_err:.4g}, {p3_val+1.96*p3_err:.4g}]"
                else:
                    p3_str = None
                row_data.append(p3_str)

            # --- Formateador Seguro de Constantes Catalíticas ---
            if has_et:
                kcat_val = cond.get('kcat', np.nan)
                efi_val = cond.get('eficiencia', np.nan)
                kcat_str = f"{kcat_val:.4g}" if (kcat_val is not None and not np.isnan(kcat_val)) else None
                efi_str = f"{efi_val:.4g}" if (efi_val is not None and not np.isnan(efi_val)) else None
                row_data.extend([kcat_str, efi_str])

            # --- Formateador Seguro de Bondad de Ajuste (RMSE y Shapiro-Wilk) ---
            rmse_val = cond.get('RMSE', np.nan)
            rmse_str = f"{rmse_val:.4g}" if (rmse_val is not None and not np.isnan(rmse_val)) else None

            p_val = cond.get('Shapiro_p', np.nan)
            falla_normalidad = False
            if p_val is not None and not np.isnan(p_val):
                p_str = f"{p_val:.3f}"
                if p_val < 0.05:
                    p_str += " *"
                    falla_normalidad = True
            else:
                p_str = None

            row_data.extend([rmse_str, p_str])

            # Insertar los datos en el QTableWidget
            # MEJORA 7: None → "—" con fondo rojo claro; texto válido → ítem normal
            for col, texto in enumerate(row_data):
                if texto is None:
                    item = _item_nan()
                else:
                    item = QTableWidgetItem(texto)
                    if col == len(row_data) - 1 and falla_normalidad:
                        item.setBackground(color_alerta_stat)
                self.tabla_resultados.setItem(fila, col, item)
                
        self.tabla_resultados.resizeColumnsToContents()


    def actualizar_grafica(self):
        """Redibuja el lienzo aplicando el modelo matemático, colores y restricciones estéticas."""
        if not self.resultados_cineticos:
            return

        # Destruir y recrear el Axes completamente para evitar cualquier herencia
        # de posición de espinas, ticks o formateadores entre gráficos
        self.figura.clf()
        self.ax = self.figura.add_subplot(111)
        self._tiene_advertencia_grafica = False

        modo = getattr(self, 'modo_grafico', 'color')
        grosor = getattr(self, 'grosor_linea', 2.0)

        if modo == 'bw':
            self.colores = ['black', 'dimgray', 'gray', 'darkgray', 'silver', 'black', 'dimgray', 'gray']
        else:
            self.colores = ['blue', 'red', 'green', 'orange', 'purple', 'cyan', 'brown', 'magenta']

        self._grosor_plot = grosor
        self._markersize_plot = 6 if grosor < 2.5 else 8

        # Filtrar curvas activas que no hayan fallado en la regresión
        curvas_activas = [cond for cond in self.resultados_cineticos if not cond.get('failed', False)]

        if not curvas_activas:
            self._ajustar_proporciones_figura()
            self.ax.text(0.5, 0.5, "No valid fitting curves available.", ha='center', va='center', transform=self.ax.transAxes, color='red')
            self.canvas.draw()
            return

        if self.rb_mm.isChecked():
            self.dibujar_michaelis_menten()
        elif self.rb_lb.isChecked():
            self.dibujar_lineweaver_burk()
        elif self.rb_eh.isChecked():
            self.dibujar_eadie_hofstee()
        elif self.rb_hw.isChecked():
            self.dibujar_hanes_woolf()
        elif self.rb_residuos.isChecked():
            self.dibujar_residuos()

        self.ax.grid(True, linestyle='--', alpha=0.6)
        self._ajustar_proporciones_figura()
        self.canvas.draw()

    def _agregar_advertencia_roja(self, texto_advertencia):
        self._tiene_advertencia_grafica = True
        self.ax.set_title(self.ax.get_title(), pad=20)
        self.ax.text(0.5, 1.02, texto_advertencia, color='red', fontsize=9, ha='center', va='bottom', transform=self.ax.transAxes)

    # --- GRÁFICAS ---

    def dibujar_michaelis_menten(self):
        titulos = ["Michaelis-Menten Plot", "Allosteric (Hill) Plot", "Substrate Inhibition Plot"]
        self.ax.set_title(titulos[self.tipo_modelo], fontsize=11, fontweight='bold')
        self.ax.set_xlabel("Substrate Concentration [S]", fontsize=10)
        self.ax.set_ylabel("Initial Velocity (v0)", fontsize=10)

        self.ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: "0" if np.isclose(x, 0) else f"{x:g}"))
        self.ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda y, pos: "" if np.isclose(y, 0) else f"{y:g}"))

        lw = getattr(self, '_grosor_plot', 2.0)
        ms = getattr(self, '_markersize_plot', 6)

        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get('failed', False):
                continue
            color, marcador = self.colores[idx % len(self.colores)], self.marcadores[idx % len(self.marcadores)]
            self.ax.plot(cond['S'], cond['v'], marcador, color=color, markersize=ms, label=cond['name'])

            S_teo = np.linspace(0, np.max(cond['S']) * 1.2, 100)

            if self.tipo_modelo == 0:
                v_teo = (cond['Vmax'] * S_teo) / (cond['K_val'] + S_teo)
            elif self.tipo_modelo == 1:
                v_teo = (cond['Vmax'] * (S_teo**cond['Param3_val'])) / ((cond['K_val']**cond['Param3_val']) + (S_teo**cond['Param3_val']))
                n_val = cond['Param3_val']
                if n_val > 4.0 or n_val < 0.5:
                    self._agregar_advertencia_roja(f"Warning: Hill coeff. (n={n_val:.2f}) for '{cond['name']}' outside typical biological range [0.5 - 4.0].")
            elif self.tipo_modelo == 2:
                v_teo = (cond['Vmax'] * S_teo) / (cond['K_val'] + S_teo + (S_teo**2)/cond['Param3_val'])

            self.ax.plot(S_teo, v_teo, '-', color=color, linewidth=lw)
            
        self.ax.spines['left'].set_position('zero')   
        self.ax.spines['bottom'].set_position('zero') 
        self.ax.spines['right'].set_color('none')     
        self.ax.spines['top'].set_color('none')       

    def dibujar_residuos(self):
        self.ax.set_title("Residuals Plot (v_exp - v_calc)", fontsize=11, fontweight='bold')
        self.ax.set_xlabel("Substrate Concentration [S]", fontsize=10)
        
        # Se añade labelpad=15 para evitar colisiones con los ticks numéricos del eje Y
        self.ax.set_ylabel("Residual", fontsize=10, labelpad=6)
        self.ax.axhline(0, color='black', linestyle='--')

        # Se ensancha el margen izquierdo a 0.20 únicamente para este gráfico
        self.figura.subplots_adjust(left=0.16)

        lw = getattr(self, '_grosor_plot', 2.0)
        ms = getattr(self, '_markersize_plot', 6)

        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get('failed', False):
                continue
            color, marcador = self.colores[idx % len(self.colores)], self.marcadores[idx % len(self.marcadores)]

            mascara = (cond['S'] > 0) & (cond['v'] > 0)
            S_filtrado = cond['S'][mascara]
            v_filtrado = cond['v'][mascara]

            if len(S_filtrado) == 0:
                continue

            if self.tipo_modelo == 0:
                v_teo = (cond['Vmax'] * S_filtrado) / (cond['K_val'] + S_filtrado)
            elif self.tipo_modelo == 1:
                v_teo = (cond['Vmax'] * (S_filtrado**cond['Param3_val'])) / ((cond['K_val']**cond['Param3_val']) + (S_filtrado**cond['Param3_val']))
            elif self.tipo_modelo == 2:
                v_teo = (cond['Vmax'] * S_filtrado) / (cond['K_val'] + S_filtrado + (S_filtrado**2)/cond['Param3_val'])

            residuos = v_filtrado - v_teo

            self.ax.plot(S_filtrado, residuos, marcador, color=color, markersize=ms, label=cond['name'])
            self.ax.plot(S_filtrado, residuos, '-', color=color, alpha=0.3, linewidth=lw)
            
        # Posiciona el eje Y (escala de residuos) exactamente en x=0 y el eje X en el extremo inferior
        self.ax.spines['left'].set_position('zero') 
        self.ax.spines['bottom'].set_position(('outward', 0)) 
        self.ax.spines['right'].set_color('none')   
        self.ax.spines['top'].set_color('none')
        
    def dibujar_lineweaver_burk(self):
        self.ax.set_title("Lineweaver-Burk Plot", fontsize=11, fontweight='bold')
        self._agregar_advertencia_roja("Warning: Heteroscedastic distortion. For visual inspection only.")
        self.ax.set_xlabel("1 / [S]", fontsize=10)
        self.ax.set_ylabel("1 / v0", fontsize=10)
        
        curvas_validas = [cond for cond in self.resultados_cineticos if not cond.get('failed', False)]
        if not curvas_validas:
            return

        self.ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: "0" if np.isclose(x, 0) else f"{x:g}"))
        self.ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda y, pos: "" if np.isclose(y, 0) else f"{y:g}"))

        lw = getattr(self, '_grosor_plot', 2.0)
        ms = getattr(self, '_markersize_plot', 6)

        inv_S_vals = []
        for cond in curvas_validas:
            s_validos = cond['S'][(cond['S'] > 0) & (cond['v'] > 0)]
            if len(s_validos) > 0:
                inv_S_vals.extend(1.0 / s_validos)
        max_inv_S = np.max(inv_S_vals) if inv_S_vals else 1.0

        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get('failed', False):
                continue
            color, marcador = self.colores[idx % len(self.colores)], self.marcadores[idx % len(self.marcadores)]
            
            mascara = (cond['S'] > 0) & (cond['v'] > 0)
            S_filtrado = cond['S'][mascara]
            v_filtrado = cond['v'][mascara]
            
            if len(S_filtrado) == 0:
                continue
                
            self.ax.plot(1 / S_filtrado, 1 / v_filtrado, marcador, color=color, markersize=ms, label=cond['name'])

            k_safe = max(cond['K_val'], 1e-10)
            vmax_safe = max(cond['Vmax'], 1e-10)
            x_linea = np.linspace(-1 / k_safe, max_inv_S * 1.1, 100)

            self.ax.plot(x_linea, (k_safe / vmax_safe) * x_linea + (1 / vmax_safe), '-', color=color, linewidth=lw)
            
        self.ax.spines['left'].set_position('zero')
        self.ax.spines['bottom'].set_position('zero')
        self.ax.spines['right'].set_color('none')
        self.ax.spines['top'].set_color('none')

    def dibujar_eadie_hofstee(self):
        self.ax.set_title("Eadie-Hofstee Plot", fontsize=11, fontweight='bold')
        self._agregar_advertencia_roja("Warning: Correlated axes bias. For visual inspection only.")
        self.ax.set_xlabel("v0 / [S]", fontsize=10)
        self.ax.set_ylabel("v0", fontsize=10)

        self.ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: "0" if np.isclose(x, 0) else f"{x:g}"))
        self.ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda y, pos: "" if np.isclose(y, 0) else f"{y:g}"))

        lw = getattr(self, '_grosor_plot', 2.0)
        ms = getattr(self, '_markersize_plot', 6)

        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get('failed', False):
                continue
            color, marcador = self.colores[idx % len(self.colores)], self.marcadores[idx % len(self.marcadores)]

            mascara = (cond['S'] > 0) & (cond['v'] > 0)
            S_filtrado = cond['S'][mascara]
            v_filtrado = cond['v'][mascara]

            if len(S_filtrado) == 0:
                continue

            self.ax.plot(v_filtrado / S_filtrado, v_filtrado, marcador, color=color, markersize=ms, label=cond['name'])

            k_safe = max(cond['K_val'], 1e-10)
            vmax_safe = max(cond['Vmax'], 1e-10)
            x_linea = np.linspace(0, vmax_safe / k_safe, 100)

            self.ax.plot(x_linea, -k_safe * x_linea + vmax_safe, '-', color=color, linewidth=lw)

        self.ax.spines['left'].set_position('zero')   
        self.ax.spines['bottom'].set_position('zero') 
        self.ax.spines['right'].set_color('none')     
        self.ax.spines['top'].set_color('none')       

    def dibujar_hanes_woolf(self):
        self.ax.set_title("Hanes-Woolf Plot", fontsize=11, fontweight='bold')
        self._agregar_advertencia_roja("Warning: Data compression at high [S]. For visual inspection only.")
        self.ax.set_xlabel("[S]", fontsize=10)
        self.ax.set_ylabel("[S] / v0", fontsize=10)

        curvas_validas = [cond for cond in self.resultados_cineticos if not cond.get('failed', False)]
        if not curvas_validas:
            return

        self.ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: "0" if np.isclose(x, 0) else f"{x:g}"))
        self.ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda y, pos: "" if np.isclose(y, 0) else f"{y:g}"))

        lw = getattr(self, '_grosor_plot', 2.0)
        ms = getattr(self, '_markersize_plot', 6)

        max_S = max([np.max(cond['S']) for cond in curvas_validas])
        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get('failed', False):
                continue
            color, marcador = self.colores[idx % len(self.colores)], self.marcadores[idx % len(self.marcadores)]

            mascara = (cond['S'] > 0) & (cond['v'] > 0)
            S_filtrado = cond['S'][mascara]
            v_filtrado = cond['v'][mascara]

            if len(S_filtrado) == 0:
                continue

            self.ax.plot(S_filtrado, S_filtrado / v_filtrado, marcador, color=color, markersize=ms, label=cond['name'])

            k_safe = max(cond['K_val'], 1e-10)
            vmax_safe = max(cond['Vmax'], 1e-10)
            x_linea = np.linspace(-k_safe, max_S * 1.1, 100)

            self.ax.plot(x_linea, (1 / vmax_safe) * x_linea + (k_safe / vmax_safe), '-', color=color, linewidth=lw)

        self.ax.spines['left'].set_position('zero')  
        self.ax.spines['bottom'].set_position('zero') 
        self.ax.spines['right'].set_color('none')    
        self.ax.spines['top'].set_color('none')

    # --- FUNCIONES DE TABLA / ARCHIVO ---
    def agregar_fila(self): 
        self.guardar_estado_deshacer()
        self.tabla_datos.insertRow(self.tabla_datos.rowCount())
        
    def agregar_Inhibitor(self):
        self.guardar_estado_deshacer()
        c = self.tabla_datos.columnCount()
        self.tabla_datos.insertColumn(c)
        self.tabla_datos.setHorizontalHeaderItem(c, QTableWidgetItem(f"v(Inhibitor {c - 1})"))
        
    def exportar_proyecto_kcu(self):
        """Exporta el proyecto como .kcu, Excel, CSV, o EnzymeML (XML/STRENDA)."""
        
        filtros = "KineticCU Project (*.kcu);;Excel Workbook (*.xlsx);;Comma Separated Values (*.csv);;EnzymeML / STRENDA (*.xml)"
        ruta, filtro_seleccionado = QFileDialog.getSaveFileName(self, "Save / Export", "", filtros)
        
        if not ruta: 
            return # El usuario canceló
            
        setattr(self, 'cursor_ocupado', True) 
        
        try:
            # --- OPCIÓN 1: GUARDAR PROYECTO NATIVO (.kcu) CON ESTADO DE SESIÓN ---
            if "kcu" in filtro_seleccionado:
                estado_sesion = {
                    "columnas": [self.tabla_datos.horizontalHeaderItem(c).text() for c in range(self.tabla_datos.columnCount())], 
                    "datos": [[self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else "" for c in range(self.tabla_datos.columnCount())] for r in range(self.tabla_datos.rowCount())],
                    "configuracion": {
                        "modelo_idx": self.combo_modelos.currentIndex(),
                        "ponderacion": self.chk_ponderacion.isChecked(),
                        "et_texto": self.input_et.text(),
                        "calculado": len(self.resultados_cineticos) > 0 # Guarda True si ya habías graficado
                    }
                }
                with open(ruta, 'w', encoding='utf-8') as f: 
                    json.dump(estado_sesion, f, indent=4)
                
                self._proyecto_modificado = False # <--- FLAG RESETEADO
                QMessageBox.information(self, "Saved", ".kcu Project saved successfully (Data and Session State).")
                return

            # Para Excel, CSV y XML, exigimos que el usuario haya calculado resultados primero
            if not self.resultados_cineticos:
                QMessageBox.warning(self, "Insufficient Data", "No calculated results to export. Press 'Calculate' first.")
                return

            modelos_nombres = ["Michaelis-Menten", "Hill Equation (Allosteric)", "Substrate Inhibition"]
            nombre_modelo = modelos_nombres[self.combo_modelos.currentIndex()]
            tratamiento = "Weighted Least Squares (WLS, 1/v²)" if self.chk_ponderacion.isChecked() else "Ordinary Least Squares (OLS)"
            has_et = getattr(self, 'Et_val', None) is not None

            # --- OPCIÓN 2: ENZYMEML / STRENDA (XML) ---
            if "xml" in filtro_seleccionado:
                dialogo = DialogoMetadatosSTRENDA(self)
                if not dialogo.exec():
                    return 
                meta = dialogo.obtener_datos()
                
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
                for c in self.resultados_cineticos:
                    c_elem = ET.SubElement(params_xml, "Condition", name=c["name"])
                    ET.SubElement(c_elem, "Parameter", name=c["K_name"], value=f"{c['K_val']:.4f}", lowerCI=f"{c['K_val']-1.96*c['K_err']:.4f}", upperCI=f"{c['K_val']+1.96*c['K_err']:.4f}")
                    ET.SubElement(c_elem, "Parameter", name="Vmax", value=f"{c['Vmax']:.4f}", lowerCI=f"{c['Vmax']-1.96*c['Vmax_err']:.4f}", upperCI=f"{c['Vmax']+1.96*c['Vmax_err']:.4f}")
                    
                    if self.tipo_modelo in [1, 2]:
                        ET.SubElement(c_elem, "Parameter", name=c['Param3_name'], value=f"{c['Param3_val']:.4f}", lowerCI=f"{c['Param3_val']-1.96*c['Param3_err']:.4f}", upperCI=f"{c['Param3_val']+1.96*c['Param3_err']:.4f}")
                    
                    if has_et:
                        ET.SubElement(c_elem, "Parameter", name="kcat", value=f"{c['kcat']:.4f}")
                        ET.SubElement(c_elem, "Parameter", name="kcat/Km", value=f"{c['eficiencia']:.4f}")
                    
                    ET.SubElement(c_elem, "GoodnessOfFit", metric="RMSE", value=f"{c['RMSE']:.4f}")
                    if not np.isnan(c.get('Shapiro_p', np.nan)):
                        ET.SubElement(c_elem, "GoodnessOfFit", metric="Shapiro_p", value=f"{c['Shapiro_p']:.4f}")

                raw_xml = ET.SubElement(root, "ExperimentalData")
                for c in self.resultados_cineticos:
                    ds_elem = ET.SubElement(raw_xml, "DataSet", condition=c["name"])
                    for s_val, v_val in zip(c['S'], c['v']):
                        ET.SubElement(ds_elem, "DataPoint", S=f"{s_val:.4f}", v=f"{v_val:.4f}")

                ET.indent(root, space="    ", level=0) 
                tree = ET.ElementTree(root)
                tree.write(ruta, encoding="utf-8", xml_declaration=True)
                
                self._proyecto_modificado = False # <--- FLAG RESETEADO
                QMessageBox.information(self, "STRENDA Export", f"EnzymeML file successfully generated at\n{ruta}")
                return

            # --- OPCIÓN 3 y 4: EXPORTAR REPORTE (EXCEL / CSV) ---
            # A. Extraer Datos de Resultados
            cols_res = [self.tabla_resultados.horizontalHeaderItem(i).text() for i in range(self.tabla_resultados.columnCount())]
            datos_res = [[self.tabla_resultados.item(fila, col).text() if self.tabla_resultados.item(fila, col) else "" for col in range(self.tabla_resultados.columnCount())] for fila in range(self.tabla_resultados.rowCount())]
            df_resultados = pd.DataFrame(datos_res, columns=cols_res)
            
            # B. Extraer Datos Crudos
            cols_raw = [self.tabla_datos.horizontalHeaderItem(i).text() for i in range(self.tabla_datos.columnCount())]
            datos_raw = []
            for fila in range(self.tabla_datos.rowCount()):
                fila_datos = []
                for col in range(self.tabla_datos.columnCount()):
                    item = self.tabla_datos.item(fila, col)
                    try: fila_datos.append(float(item.text()) if item and item.text().strip() else None)
                    except ValueError: fila_datos.append(None)
                datos_raw.append(fila_datos)
            df_raw = pd.DataFrame(datos_raw, columns=cols_raw).dropna(how='all')
            
            # C. Crear Metadatos con [E]t
            et_str = self.input_et.text().strip()
            df_metadatos = pd.DataFrame({
                "METADATOS STRENDA": ["Biological Model", "Statistical Treatment", "Enzyme Concentration [E]t"],
                "DESCRIPTION": [nombre_modelo, tratamiento, et_str if et_str else "Not provided"]
            })

            # D. Preguntar por Diagnóstico Global (Akaike)
            df_diag = None
            if len(self.resultados_cineticos) > 1:
                resp = QMessageBox.question(self, "Export Diagnostics", "Do you want to calculate and include Global Inhibition Diagnostics in the Excel/CSV?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                if resp == QMessageBox.StandardButton.Yes:
                    datos_diag = []
                    S_ctrl, v_ctrl = self.resultados_cineticos[0]['S'], self.resultados_cineticos[0]['v']
                    I_ctrl = np.zeros(len(S_ctrl), dtype=float)
                    for cond_inh in self.resultados_cineticos[1:]:
                        val, ok = QInputDialog.getDouble(self, "Inhibitor", f"Enter [I] for '{cond_inh['name']}':", 1.0, 0.0001, 100000.0, 4)
                        if ok:
                            S_pair = np.concatenate((S_ctrl, cond_inh['S']))
                            v_pair = np.concatenate((v_ctrl, cond_inh['v']))
                            I_pair = np.concatenate((I_ctrl, np.full_like(cond_inh['S'], val)))
                            try:
                                res_aic = self.motor_cinetico.diagnostico_global_inhibicion(S_pair, v_pair, I_pair, self.chk_ponderacion.isChecked())
                                mejor = res_aic[0]
                                datos_diag.append([cond_inh['name'], val, mejor['Model'].upper(), f"{mejor['Akaike_Weight']:.1f}%", mejor['Ki_str'], mejor['Vmax'], mejor['Km']])
                            except Exception as e:
                                datos_diag.append([cond_inh['name'], val, "Math Error", "N/A", str(e), "N/A", "N/A"])
                    
                    if datos_diag:
                        df_diag = pd.DataFrame(datos_diag, columns=["Inhibitor", "[I]", "Probable Mechanism", "Probabilidad AICc", "Constantes Ki", "Vmax Global", "Km Global"])

            # E. Guardar Archivo
            if "xlsx" in filtro_seleccionado:
                with pd.ExcelWriter(ruta, engine='openpyxl') as writer:
                    df_metadatos.to_excel(writer, sheet_name="Kinetic_Results", index=False, startrow=0)
                    df_resultados.to_excel(writer, sheet_name="Kinetic_Results", index=False, startrow=5)
                    df_raw.to_excel(writer, sheet_name="Raw_Data", index=False)
                    if df_diag is not None:
                        df_diag.to_excel(writer, sheet_name="Inhibition_Diagnostics", index=False)
                
                self._proyecto_modificado = False # <--- FLAG RESETEADO
                QMessageBox.information(self, "Export Successful", f"Excel report exported to:\n{ruta}")

            elif "csv" in filtro_seleccionado:
                with open(ruta, 'w', encoding='utf-8-sig') as f: f.write("--- STRENDA METADATA ---\n")
                df_metadatos.to_csv(ruta, mode='a', index=False)
                with open(ruta, 'a', encoding='utf-8-sig') as f: f.write("\n--- RESULTADOS CINÉTICOS ---\n")
                df_resultados.to_csv(ruta, mode='a', index=False)
                with open(ruta, 'a', encoding='utf-8-sig') as f: f.write("\n--- EXPERIMENTAL DATA (RAW DATA) ---\n")
                df_raw.to_csv(ruta, mode='a', index=False)
                if df_diag is not None:
                    with open(ruta, 'a', encoding='utf-8-sig') as f: f.write("\n--- GLOBAL INHIBITION DIAGNOSTICS ---\n")
                    df_diag.to_csv(ruta, mode='a', index=False)
                
                self._proyecto_modificado = False # <--- FLAG RESETEADO
                QMessageBox.information(self, "Export Successful", f"Exported flat CSV report:\n{ruta}")
                
        # ====================================================================
        # NUEVO BLOQUE DE CAPTURA DE ERRORES (PermissionError / Excel Abierto)
        # ====================================================================
        except PermissionError:
            setattr(self, 'cursor_ocupado', False)
            QMessageBox.warning(
                self, "File Locked", 
                "The file is currently open in Excel or another program.\nPlease close it and try exporting again."
            )
        except Exception as e:
            setattr(self, 'cursor_ocupado', False)
            QMessageBox.critical(self, "Export Error", f"Could not save the file.\n{str(e)}")
    
    def importar_datos_excel_csv(self):
        """Importa datos desde Excel/CSV con validación ESTRICTA (Rechaza letras, emojis y negativos)."""
        filtros = "Data Files (*.xlsx *.xls *.csv)"
        ruta, _ = QFileDialog.getOpenFileName(self, "Import Experimental Data", "", filtros)
        
        if not ruta:
            return 
            
        if self.tabla_datos.rowCount() > 0:
            respuesta = QMessageBox.question(
                self, "Confirm Import", 
                "Importing new data will clear the current table. Do you wish to continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if respuesta == QMessageBox.StandardButton.No:
                return

        setattr(self, 'cursor_ocupado', True) 
        
        try:
            if ruta.endswith('.csv'):
                df = pd.read_csv(ruta)
            else:
                df = pd.read_excel(ruta)
                
            if df.shape[1] < 2:
                QMessageBox.warning(self, "Format Error", "The file must have at least 2 columns: Concentration [S] and Velocity [v].")
                return
                
            # =========================================================
            # VALIDACIÓN ESTRICTA (Data Integrity Check)
            # =========================================================
            # 1. Guardar un "mapa" de las celdas que venían originalmente vacías (esto sí es válido)
            celdas_vacias_originales = df.isna()
            
            # 2. Intentar forzar toda la matriz a números (letras y emojis fallarán y se volverán nulos)
            df_numerico = df.apply(pd.to_numeric, errors='coerce')
            
            # 3. REGLA 1: Si el mapa de nulos cambió, significa que había texto camuflado
            if not df_numerico.isna().equals(celdas_vacias_originales):
                QMessageBox.critical(
                    self, "Invalid Data Detected", 
                    "The file contains non-numeric characters (letters, symbols or emojis).\n\n"
                    "Please review your Excel file and remove any text from the data area. "
                    "(except for column headers) and try again."
                )
                return # Aborta la importación
                
            # 4. REGLA 2: Buscar cualquier número negativo en la matriz
            if (df_numerico < 0).any().any():
                QMessageBox.critical(
                    self, "Negative Data Detected", 
                    "The file contains negative numbers.\n\n"
                    "Kinetic parameters (Substrate and Velocity) cannot be less than zero. "
                    "Please correct your Excel file and try again."
                )
                return # Aborta la importación
                
            # Si sobrevive a ambas reglas, el DataFrame oficial pasa a ser el numérico puro
            df = df_numerico
            # =========================================================

            # Preparar la tabla de PyQt6
            self.tabla_datos.setRowCount(df.shape[0])
            self.tabla_datos.setColumnCount(df.shape[1])
            self.tabla_datos.setHorizontalHeaderLabels([str(col) for col in df.columns]) 
            
            # Llenar la tabla visual
            self.tabla_datos.blockSignals(True) 
            for r in range(df.shape[0]):
                for c in range(df.shape[1]):
                    valor = df.iloc[r, c]
                    texto_celda = "" if pd.isna(valor) else str(valor)
                    self.tabla_datos.setItem(r, c, QTableWidgetItem(texto_celda))
            self.tabla_datos.blockSignals(False) 
            
            # Reseteo del estado del programa
            self.resultados_cineticos.clear()
            self.figura.clf()
            self.ax = self.figura.add_subplot(111)
            self.figura.subplots_adjust(bottom=0.35, top=0.85)
            self.canvas.draw()
            self.tabla_resultados.setRowCount(0)
            
            # Validaciones de UI
            self.validar_estado_boton_calcular()
            self.alternar_estado_controles(False)

            # MEJORA 11: Contar puntos que serán excluidos del ajuste por ser cero
            # y avisar al usuario con total transparencia.
            filas_excluidas = 0
            for r in range(df.shape[0]):
                s_val = df.iloc[r, 0]
                tiene_cero_en_fila = False
                for c in range(1, df.shape[1]):
                    v_val = df.iloc[r, c]
                    if pd.notna(s_val) and pd.notna(v_val):
                        if s_val == 0 or v_val == 0:
                            tiene_cero_en_fila = True
                            break
                if tiene_cero_en_fila:
                    filas_excluidas += 1

            msg_importacion = f"Loaded {df.shape[0]} rows and {df.shape[1]} columns of 100% valid data."
            if filas_excluidas > 0:
                msg_importacion += (
                    f"\n\n⚠ Note: {filas_excluidas} row(s) contain zero values "
                    f"and will be automatically excluded from the curve fitting "
                    f"(fitting requires S > 0 and v > 0)."
                )
            QMessageBox.information(self, "Import Successful", msg_importacion)
            
        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Could not read the file. Details:\n{str(e)}")

    def abrir_configuracion_grafica(self):
        """Abre el panel de settings y actualiza la gráfica si hay cambios."""
        dialogo = DialogoConfiguracionGrafica(self.modo_grafico, self.grosor_linea, self)
        if dialogo.exec():
            config = dialogo.obtener_configuracion()
            self.modo_grafico = config['modo']
            self.grosor_linea = config['grosor']
            self.actualizar_grafica() # Redibuja con los nuevos ajustes

    def exportar_grafica_alta_resolucion(self):
        """Exporta el lienzo de Matplotlib a 300 DPI en TIFF/PNG."""
        filtros = "TIFF High-Res (*.tiff *.tif);;PNG Image (*.png);;PDF Vector (*.pdf)"
        ruta, _ = QFileDialog.getSaveFileName(self, "Export Plot (Publication Quality)", "Kinetic_Plot", filtros)
        
        if ruta:
            try:
                # bbox_inches='tight' recorta los bordes blancos inútiles
                self.figura.savefig(ruta, dpi=300, bbox_inches='tight')
                QMessageBox.information(self, "Success", f"Plot exported at 300 DPI to:\n{ruta}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Image could not be exported:\n{str(e)}")

    def nuevo_proyecto(self):
        """Restaura el software a su estado inicial de fábrica para un nuevo ensayo."""
        # 1. Advertencia de seguridad
        respuesta = QMessageBox.question(
            self, "New Project", 
            "Are you sure you want to start a new analysis?\nUnsaved data will be lost.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if respuesta == QMessageBox.StandardButton.No:
            return
            
        # ==========================================================
        # FASE DE SILENCIO: Evitar que la UI dispare cálculos al azar
        # ==========================================================
        self.combo_modelos.blockSignals(True)
        self.chk_ponderacion.blockSignals(True)
        self.grupo_botones_graficas.blockSignals(True)
        
        # 2. Restaurar la tabla principal a 2 columnas y 1 fila (Estado Inicial)
        self.tabla_datos.clear() # Borra absolutamente todo (textos y encabezados)
        self.tabla_datos.setColumnCount(2)
        self.tabla_datos.setRowCount(1)
        self.tabla_datos.setHorizontalHeaderLabels(["c(S)", "v(Control)"])
        
        # 3. Limpiar el motor matemático y la tabla de resultados
        self.resultados_cineticos.clear()
        self.tabla_resultados.clear()
        self.tabla_resultados.setRowCount(0)
        self.tabla_resultados.setColumnCount(0)
        
        # 4. RESETEO ABSOLUTO del lienzo de Matplotlib
        self.figura.clf() # Destruye la figura por completo
        self.ax = self.figura.add_subplot(111) # Recrea los ejes vírgenes
        self.figura.subplots_adjust(bottom=0.35, top=0.85) # Restaura los márgenes
        self.canvas.draw() # Pinta el lienzo en blanco
        
        # 5. Restaurar los controles de la interfaz a sus valores por defecto
        self.input_et.clear()
        self.chk_ponderacion.setChecked(False)
        self.combo_modelos.setCurrentIndex(0)
        self.rb_mm.setChecked(True)
        self.alternar_estado_controles(False) # <--- AÑADIR ESTA LÍNEA
        self.modo_grafico = 'color'
        self.grosor_linea = 2.0
        
        # ==========================================================
        # DESPERTAR LA UI: Volver a activar las señales
        # ==========================================================
        self.combo_modelos.blockSignals(False)
        self.chk_ponderacion.blockSignals(False)
        self.grupo_botones_graficas.blockSignals(False)
        self.btn_calcular.setEnabled(False)
        self._proyecto_modificado = False


    def guardar_estado_deshacer(self):
        """Toma una instantánea completa (datos + encabezados) y la almacena en el historial de reversión."""
        if len(self.historial_undo) > 30:
            self.historial_undo.pop(0)

        estado = []
        for r in range(self.tabla_datos.rowCount()):
            fila = []
            for c in range(self.tabla_datos.columnCount()):
                item = self.tabla_datos.item(r, c)
                fila.append(item.text() if item else "")
            estado.append(fila)

        # MEJORA 1: Guardar también los nombres de los encabezados para que
        # Ctrl+Z sea verdaderamente atómico (datos + headers en el mismo snapshot).
        headers = []
        for c in range(self.tabla_datos.columnCount()):
            h = self.tabla_datos.horizontalHeaderItem(c)
            headers.append(h.text() if h else f"Col {c}")

        self.historial_undo.append({
            'filas': self.tabla_datos.rowCount(),
            'cols': self.tabla_datos.columnCount(),
            'datos': estado,
            'headers': headers,
        })
        self.historial_redo.clear()

    def keyPressEvent(self, event):
        """Intercepta eventos del teclado (Deshacer, Rehacer, Copiar, Pegar Inteligente, Borrar)."""
        super().keyPressEvent(event)
        
        if self.tabla_datos.hasFocus():
            
            # --- DESHACER (Ctrl + Z) ---
            if event.matches(QKeySequence.StandardKey.Undo):
                if not self.historial_undo: 
                    return
                
                # MEJORA 1: También guardar snapshot actual con headers antes de Undo
                headers_actuales = []
                for cc in range(self.tabla_datos.columnCount()):
                    h = self.tabla_datos.horizontalHeaderItem(cc)
                    headers_actuales.append(h.text() if h else f"Col {cc}")
                estado_actual = [[self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else "" for c in range(self.tabla_datos.columnCount())] for r in range(self.tabla_datos.rowCount())]
                self.historial_redo.append({
                    'filas': self.tabla_datos.rowCount(),
                    'cols': self.tabla_datos.columnCount(),
                    'datos': estado_actual,
                    'headers': headers_actuales,
                })
                
                estado_pasado = self.historial_undo.pop()
                self.tabla_datos.blockSignals(True)
                self.tabla_datos.setRowCount(estado_pasado['filas'])
                self.tabla_datos.setColumnCount(estado_pasado['cols'])
                # MEJORA 1: Restaurar también los encabezados
                if 'headers' in estado_pasado:
                    self.tabla_datos.setHorizontalHeaderLabels(estado_pasado['headers'])
                for r, fila in enumerate(estado_pasado['datos']):
                    for c, val in enumerate(fila):
                        self.tabla_datos.setItem(r, c, QTableWidgetItem(val))
                self.tabla_datos.blockSignals(False)
                self.validar_estado_boton_calcular()

            # --- REHACER (Ctrl + Y) ---
            elif event.matches(QKeySequence.StandardKey.Redo):
                if not self.historial_redo:
                    return

                self.guardar_estado_deshacer()
                estado_futuro = self.historial_redo.pop()
                self.tabla_datos.blockSignals(True)
                self.tabla_datos.setRowCount(estado_futuro['filas'])
                self.tabla_datos.setColumnCount(estado_futuro['cols'])
                # MEJORA 1: Restaurar también los encabezados
                if 'headers' in estado_futuro:
                    self.tabla_datos.setHorizontalHeaderLabels(estado_futuro['headers'])
                for r, fila in enumerate(estado_futuro['datos']):
                    for c, val in enumerate(fila):
                        self.tabla_datos.setItem(r, c, QTableWidgetItem(val))
                self.tabla_datos.blockSignals(False)
                self.validar_estado_boton_calcular()

            # --- COPIAR (Ctrl + C) ---
            elif event.matches(QKeySequence.StandardKey.Copy):
                seleccion = self.tabla_datos.selectedRanges()
                if seleccion:
                    rango = seleccion[0]
                    texto_copiado = ""
                    for r in range(rango.topRow(), rango.bottomRow() + 1):
                        fila_texto = []
                        for c in range(rango.leftColumn(), rango.rightColumn() + 1):
                            item = self.tabla_datos.item(r, c)
                            fila_texto.append(item.text() if item else "")
                        texto_copiado += "\t".join(fila_texto) + "\n"
                    QApplication.clipboard().setText(texto_copiado)

            # --- PEGAR MATRICIAL MULTIDIMENSIONAL (Ctrl + V) ---
            elif event.matches(QKeySequence.StandardKey.Paste):
                portapapeles = QApplication.clipboard().text()
                if not portapapeles:
                    return

                seleccion = self.tabla_datos.selectedRanges()
                if not seleccion:
                    return

                self.guardar_estado_deshacer()

                fila_inicio = seleccion[0].topRow()
                col_inicio = seleccion[0].leftColumn()
                filas_texto = [f for f in portapapeles.strip('\n').split('\n') if f.strip()]

                if not filas_texto:
                    return

                # ── DETECCIÓN DE FILA DE ENCABEZADOS ─────────────────────────────
                # Una fila se considera "de encabezados" cuando al menos una de sus
                # celdas contiene texto alfabético y NO puede interpretarse como
                # número válido (descartando también celdas vacías). Se acepta si
                # la condición se cumple en ≥1 columna de la primera fila.
                def _es_fila_de_headers(fila_str: str) -> bool:
                    celdas = fila_str.split('\t')
                    for celda in celdas:
                        t = celda.strip()
                        if not t:
                            continue
                        # Intentar parsear como número (acepta notación científica)
                        try:
                            float(t.replace(',', '.'))
                        except ValueError:
                            return True   # Al menos una celda no es numérica → es header
                    return False

                headers_detectados = None
                if _es_fila_de_headers(filas_texto[0]):
                    headers_detectados = [c.strip() for c in filas_texto[0].split('\t')]
                    filas_texto = filas_texto[1:]   # Quitar la fila de headers del bloque de datos
                    if not filas_texto:
                        return

                # Precalcular y expandir dimensiones necesarias
                max_filas_necesarias = fila_inicio + len(filas_texto)
                max_cols_necesarias = col_inicio + max(len(f.split('\t')) for f in filas_texto)

                while self.tabla_datos.rowCount() < max_filas_necesarias:
                    self.tabla_datos.insertRow(self.tabla_datos.rowCount())

                while self.tabla_datos.columnCount() < max_cols_necesarias:
                    self.agregar_Inhibitor()

                # ── APLICAR HEADERS DETECTADOS ────────────────────────────────────
                # Solo se renombran las columnas que forman parte del rango pegado.
                # La columna 0 (c(S)) está protegida: si el header detectado en esa
                # posición es diferente, se ignora silenciosamente para no romper
                # la convención interna. Las columnas de velocidad (≥1) sí se renombran.
                if headers_detectados:
                    for offset, nombre_header in enumerate(headers_detectados):
                        col_destino = col_inicio + offset
                        if col_destino >= self.tabla_datos.columnCount():
                            break
                        nombre_limpio = nombre_header.strip()
                        if not nombre_limpio:
                            continue
                        if col_destino == 0:
                            # Columna de sustrato: protegida, no se renombra
                            continue
                        self.tabla_datos.horizontalHeaderItem(col_destino).setText(nombre_limpio)

                # ── VOLCAR LOS DATOS ──────────────────────────────────────────────
                self.tabla_datos.blockSignals(True)
                for r, fila_texto in enumerate(filas_texto):
                    columnas_texto = fila_texto.split('\t')
                    for c, texto_celda in enumerate(columnas_texto):
                        fila_actual = fila_inicio + r
                        col_actual = col_inicio + c

                        # Limpiar caracteres indeseados conservando notación científica y decimales
                        texto_limpio = re.sub(r'[^\d.,eE+-]', '', texto_celda)
                        if ',' in texto_limpio and '.' in texto_limpio:
                            if texto_limpio.rfind(',') > texto_limpio.rfind('.'):
                                texto_limpio = texto_limpio.replace('.', '').replace(',', '.')
                            else:
                                texto_limpio = texto_limpio.replace(',', '')
                        else:
                            texto_limpio = texto_limpio.replace(',', '.')

                        self.tabla_datos.setItem(fila_actual, col_actual, QTableWidgetItem(texto_limpio))
                self.tabla_datos.blockSignals(False)
                self.validar_estado_boton_calcular()
                
            # --- BORRAR BLOQUE SELECCIONADO (Delete / Suprimir) ---
            elif event.key() == Qt.Key.Key_Delete:
                self.guardar_estado_deshacer()
                self.tabla_datos.blockSignals(True)
                for item in self.tabla_datos.selectedItems():
                    item.setText("")
                self.tabla_datos.blockSignals(False)
                self.validar_estado_boton_calcular()
                
            # --- BORRAR ÚLTIMO CARÁCTER (Backspace / Retroceso) ---
            elif event.key() == Qt.Key.Key_Backspace:
                self.guardar_estado_deshacer()
                self.tabla_datos.blockSignals(True)
                # MEJORA 4: Si hay selección múltiple, Backspace se comporta
                # igual que Delete (borra todo el bloque), en lugar de solo
                # actuar sobre el ítem actual con foco.
                items_seleccionados = self.tabla_datos.selectedItems()
                if len(items_seleccionados) > 1:
                    for item in items_seleccionados:
                        item.setText("")
                else:
                    item = self.tabla_datos.currentItem()
                    if item and item.text():
                        item.setText(item.text()[:-1])
                self.tabla_datos.blockSignals(False)
                self.validar_estado_boton_calcular()
    
    # ========================================================
    # FUNCIONES DEL MENÚ HELP (DOCUMENTACIÓN)
    # ========================================================
    def mostrar_que_es(self):
        mensaje = (
            "<b>KineticCU v2.0 (Python Edition)</b> is a professional-grade software designed for the "
            "rigorous statistical analysis of experimental enzymatic kinetics data.<br><br>"
            
            "Unlike legacy calculators, KineticCU employs robust Non-Linear Least Squares (NLLS) regression "
            "powered by <i>lmfit</i> as the gold standard for calculating Km and Vmax, while also providing "
            "classical linearizations for visual inspection.<br><br>"
            
            "<b>Key Next-Gen Features:</b><br>"
            "• Automatic Inhibition Diagnostics via Multivariable Global Fitting.<br>"
            "• Model selection using <b>Akaike Information Criterion (AICc)</b> and Probability Weights.<br>"
            "• Goodness-of-fit validation via <b>Shapiro-Wilk normality testing</b> on residuals.<br>"
            "• Strict Data Integrity constraints (blocking negative/invalid values).<br>"
            "• Calculation of <i>kcat</i> and Catalytic Efficiency (kcat/Km).<br>"
            "• Exportation to <b>STRENDA/EnzymeML (.xml)</b> standard and 300 DPI images.<br>"
            "• Complete Session state saving and restoration."
        )
        QMessageBox.about(self, "About: Enzymatic Kinetic Module", mensaje)

    def mostrar_guia_operacion(self):
        """Muestra el manual de usuario de forma no modal para evitar bloqueos y permitir lectura simultánea."""
        # Si la ventana no ha sido creada antes, la instanciamos una sola vez
        if not hasattr(self, '_dialogo_guia') or self._dialogo_guia is None:
            self._dialogo_guia = DialogoGuiaOperacion(self)
        
        # Al utilizar show() en lugar de exec(), la ventana no bloquea el hilo principal
        # y el sistema operativo no interpretará la inactividad como un cuelgue.
        self._dialogo_guia.show()
        self._dialogo_guia.raise_()
        self._dialogo_guia.activateWindow()

    def mostrar_acerca_de(self):
        autores = (
            "<h3>KineticCU Version 2.0</h3>"
            "<i>Advanced Software for Enzymatic Kinetic Analysis</i><br>"
            "<b>Migrated to Python:</b> April 2026<br><br>"
            "<b>Authors:</b><br>"
            "-------------<br>"
            "• Ing. Ernesto Rojas Martínez<br>"
            "• Dr. C. Henry Bory Prevez<br>"
            "• MSc. Dunia Rodriguez Heredia<br>"
            "• MSc. Telvia Arias Lafargue<br>"
        )
        QMessageBox.about(self, "About KineticCU", autores)
    
    def renombrar_condicion(self, indice_columna):
        """Permite renombrar la cabecera registrando previamente el cambio en la pila de deshacer."""
        if indice_columna == 0:
            QMessageBox.information(self, "Protected Column", "The Substrate Concentration column 'c(S)' is fixed.")
            return
            
        item_encabezado = self.tabla_datos.horizontalHeaderItem(indice_columna)
        nombre_actual = item_encabezado.text() if item_encabezado else f"Condition {indice_columna}"
        
        nuevo_nombre, ok = QInputDialog.getText(
            self, 
            "Rename Experimental Condition", 
            "Enter the condition name (e.g., 'Aspirin 5mM', 'pH 8.0'):", 
            QLineEdit.EchoMode.Normal, 
            nombre_actual
        )
        
        if ok:
            nuevo_nombre = nuevo_nombre.strip()
            
            if not nuevo_nombre:
                QMessageBox.warning(self, "Invalid Name", "The condition name cannot be empty.")
                return
                
            for col in range(1, self.tabla_datos.columnCount()):
                if col != indice_columna:
                    item_existente = self.tabla_datos.horizontalHeaderItem(col)
                    if item_existente and item_existente.text() == nuevo_nombre:
                        QMessageBox.warning(self, "Duplicate Name", f"The name '{nuevo_nombre}' already exists in another column. Please use unique names.")
                        return

            self.guardar_estado_deshacer()
            self.tabla_datos.horizontalHeaderItem(indice_columna).setText(nuevo_nombre)
            self._proyecto_modificado = True
            
            if self.resultados_cineticos:
                QMessageBox.information(
                    self, "Name Updated", 
                    "Column name changed successfully.\n"
                    "► Click 'Calculate' to update the plot legends and reports."
                )
    
    def exportar_reporte_pdf(self):
        """Lanza el generador de PDF utilizando el ingreso centralizado de concentraciones."""
        if not self.resultados_cineticos:
            QMessageBox.warning(self, "Report Error", "Please load data and calculate before creating a report.")
            return

        filtros = "PDF Report (*.pdf)"
        ruta, _ = QFileDialog.getSaveFileName(self, "Save PDF Report As...", "Kinetic_Report.pdf", filtros)
        if not ruta: 
            return

        paquetes_diag = []
        if len(self.resultados_cineticos) > 1:
            resp = QMessageBox.question(
                self, "Inhibition Diagnostics", 
                "Do you want to run and include Global Inhibition Diagnostics in this PDF?", 
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if resp == QMessageBox.StandardButton.Yes:
                nombres_inhibidores = [cond_inh['name'] for cond_inh in self.resultados_cineticos[1:]]
                dialogo = DialogoConcentracionesInhibidores(nombres_inhibidores, self)
                if not dialogo.exec(): 
                    return
                
                concentraciones = dialogo.obtener_valores()
                S_ctrl, v_ctrl = self.resultados_cineticos[0]['S'], self.resultados_cineticos[0]['v']
                
                for cond_inh in self.resultados_cineticos[1:]:
                    val = concentraciones[cond_inh['name']]
                    paquetes_diag.append({
                        'name': cond_inh['name'], 
                        'val': val,
                        'S_pair': np.concatenate((S_ctrl, cond_inh['S'])),
                        'v_pair': np.concatenate((v_ctrl, cond_inh['v'])),
                        'I_pair': np.concatenate((
                            np.zeros(len(S_ctrl), dtype=float),
                            np.full(len(cond_inh['S']), val, dtype=float)
                        ))
                    })

        rb_checked = 'mm'
        if self.rb_lb.isChecked(): 
            rb_checked = 'lb'
        elif self.rb_eh.isChecked(): 
            rb_checked = 'eh'
        elif self.rb_hw.isChecked(): 
            rb_checked = 'hw'
        elif self.rb_residuos.isChecked(): 
            rb_checked = 'residuos'

        et_str = self.input_et.text().strip()
        pdf_data = {
            'ruta': ruta, 
            'resultados_cineticos': self.resultados_cineticos,
            'tipo_modelo': self.tipo_modelo, 
            'ponderacion': self.chk_ponderacion.isChecked(),
            'rb_checked': rb_checked, 
            'colores': self.colores, 
            'marcadores': self.marcadores,
            'et_texto': et_str if et_str else "Not provided",
            'cols_raw': [self.tabla_datos.horizontalHeaderItem(c).text() for c in range(self.tabla_datos.columnCount())],
            'datos_raw': [[self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else "" for c in range(self.tabla_datos.columnCount())] for r in range(self.tabla_datos.rowCount())],
            'cols_res': [self.tabla_resultados.horizontalHeaderItem(c).text().replace(" [", "\n[") for c in range(self.tabla_resultados.columnCount())],
            'datos_res': [[self.tabla_resultados.item(r, c).text().replace(" [", "\n[") if self.tabla_resultados.item(r, c) else "" for c in range(self.tabla_resultados.columnCount())] for r in range(self.tabla_resultados.rowCount())],
            'paquetes_diag': paquetes_diag
        }

        self.action_exportar_pdf.setEnabled(False)
        setattr(self, 'cursor_ocupado', True)
        self.hilo_pdf = WorkerPDF(self.motor_cinetico, pdf_data)
        self.hilo_pdf.exito.connect(self.mostrar_exito_pdf)
        self.hilo_pdf.error.connect(self.mostrar_error_pdf)
        self.hilo_pdf.start()

    def mostrar_exito_pdf(self, ruta):
        self.action_exportar_pdf.setEnabled(True)
        setattr(self, 'cursor_ocupado', False)
        QMessageBox.information(self, "Report Complete", f"2-Page PDF Report generated successfully in:\n{ruta}")

    def mostrar_error_pdf(self, error_msg):
        self.action_exportar_pdf.setEnabled(True)
        setattr(self, 'cursor_ocupado', False)
        QMessageBox.critical(self, "Report Error", f"Error generating PDF:\n{error_msg}")
    
    def importar_proyecto_kcu(self):
        """Carga un archivo .kcu nativo, restaurando la sesión con máxima eficiencia."""
        item = self.tabla_datos.item(0, 0)
        if item and item.text().strip():
            respuesta = QMessageBox.question(
                self, "Open Project", 
                "Do you want to open a saved project?\nCurrent data on screen will be replaced.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if respuesta == QMessageBox.StandardButton.No:
                return

        filtros = "KineticCU Project (*.kcu)"
        ruta, _ = QFileDialog.getOpenFileName(self, "Open KineticCU Project", "", filtros)
        
        if not ruta:
            return
            
        try:
            with open(ruta, 'r', encoding='utf-8') as f: 
                proyecto = json.load(f)
                
            columnas = proyecto.get("columnas", [])
            datos = proyecto.get("datos", [])
            config = proyecto.get("configuracion", {}) 
            
            self.tabla_datos.clear()
            self.tabla_datos.setRowCount(len(datos))
            self.tabla_datos.setColumnCount(len(columnas))
            self.tabla_datos.setHorizontalHeaderLabels(columnas)
            
            # --- MEJORA: Un solo volcado de datos silencioso ---
            self.tabla_datos.blockSignals(True) 
            for r, fila in enumerate(datos):
                for c, val in enumerate(fila): 
                    self.tabla_datos.setItem(r, c, QTableWidgetItem(str(val)))
            self.tabla_datos.blockSignals(False) 
            
            self.validar_estado_boton_calcular() 
            self._proyecto_modificado = False # Acabamos de cargar un archivo fresco
            
            if config.get("calculado", False):
                self.ejecutar_calculo() 
                QMessageBox.information(self, "Session Restored", "Project loaded and calculations restored successfully.")
            else:
                self.resultados_cineticos.clear()
                self.tabla_resultados.clear()
                self.tabla_resultados.setRowCount(0)
                self.tabla_resultados.setColumnCount(0)
                self.figura.clf() 
                self.ax = self.figura.add_subplot(111)
                self.figura.subplots_adjust(bottom=0.35, top=0.85)
                self.canvas.draw()
                QMessageBox.information(self, "Project Loaded", "Data loaded successfully.\nPress 'Calculate' to analyze.")
            
        except Exception as e:
            QMessageBox.critical(self, "Read Error", f"The file is corrupted or is not a valid project.\nDetails: {str(e)}")
    
    def closeEvent(self, event):
        """Intercepta el botón de cerrar (X) para prevenir pérdida de datos."""
        if self._proyecto_modificado:
            respuesta = QMessageBox.question(
                self, "Exit KineticCU",
                "The project has unsaved changes.\nDo you want to save before exiting?",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
            )

            if respuesta == QMessageBox.StandardButton.Save:
                # MEJORA 3: Solo cerrar si el usuario completó el guardado.
                # exportar_proyecto_kcu() devuelve None siempre, pero resetea
                # _proyecto_modificado = False únicamente si el archivo fue escrito.
                # Capturamos ese estado para decidir si aceptar el evento.
                flag_antes = self._proyecto_modificado
                self.exportar_proyecto_kcu()
                if self._proyecto_modificado:
                    # El usuario canceló el diálogo de archivo → NO cerrar
                    event.ignore()
                else:
                    event.accept()
            elif respuesta == QMessageBox.StandardButton.Discard:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ventana = KineticCU_App()
    ventana.showMaximized()
    sys.exit(app.exec())
