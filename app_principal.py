import sys
import os
import re
import json
import traceback

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas

from PyQt6 import uic
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QAction, QActionGroup, QShortcut, QKeySequence, QColor
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QMenu,
    QMessageBox,
    QTableWidgetItem,
    QFileDialog,
    QVBoxLayout,
    QHBoxLayout,
    QSizePolicy,
    QButtonGroup,
    QInputDialog,
    QLineEdit,
)

from cinetica_matematica import KineticEngine
from idiomas import GestorIdioma, t, traducir_mecanismo, pregunta_si_no
from componentes_kcu import (
    ToolbarPersonalizada,
    DialogoMetadatosSTRENDA,
    DialogoConcentracionesInhibidores,
    DialogoConfiguracionGrafica,
    DialogoGuiaOperacion,
    ValidadorCeldaCinetica,
    WorkerCalculo,
    WorkerDiagnostico,
    WorkerPDF,
    escribir_xml_strenda,
    escribir_reporte_tabular,
    formatear_ic95,
    configurar_ejes_origen,
)


def resource_path(relative_path):
    """Obtiene la ruta correcta tanto en desarrollo como empaquetado con PyInstaller."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


class KineticCU_App(QMainWindow):
    def __init__(self):
        super().__init__()

        uic.loadUi(resource_path("interfaz.ui"), self)
        self.setWindowIcon(QIcon(resource_path("logo.png")))

        self.grosor_linea = 2.0
        self.modo_grafico = "color"
        self.tipo_modelo = 0
        self.Et_val = None
        self._calculando_curvas = False
        self._calculando_diag = False
        self._proyecto_modificado = False
        self.historial_undo = []
        self.historial_redo = []
        self.motor_cinetico = KineticEngine()
        self.resultados_cineticos = []
        self.colores = ["blue", "red", "green", "orange", "purple", "brown", "cyan", "magenta"]
        self.marcadores = ["o", "s", "^", "D", "v", "p", "*", "h"]
        self._dialogo_guia = None

        self.setup_grafica()
        self._construir_layout_principal()
        self._configurar_menu_idioma()

        self.grupo_botones_graficas = QButtonGroup(self)
        for rb in (self.rb_mm, self.rb_residuos, self.rb_lb, self.rb_eh, self.rb_hw):
            self.grupo_botones_graficas.addButton(rb)
        self.rb_mm.setChecked(True)

        self.btn_calcular.setEnabled(False)
        self.tabla_datos.itemChanged.connect(self.validar_estado_boton_calcular)
        self.tabla_datos.setItemDelegate(ValidadorCeldaCinetica(self))

        self._editando_celda = False

        def _antes_de_editar(row, col):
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
        self.action_exportar_pdf.triggered.connect(self.exportar_reporte_pdf)

        self.combo_modelos.currentIndexChanged.connect(self.ejecutar_calculo)
        self.chk_ponderacion.stateChanged.connect(self.ejecutar_calculo)
        self.grupo_botones_graficas.buttonClicked.connect(self.actualizar_grafica)

        self.action_que_es.triggered.connect(self.mostrar_que_es)
        self.action_guia_operacion.triggered.connect(self.mostrar_guia_operacion)
        self.action_acerca_de.triggered.connect(self.mostrar_acerca_de)

        self.tabla_datos.horizontalHeader().sectionDoubleClicked.connect(self.renombrar_condicion)

        atajo_f5 = QShortcut(QKeySequence("F5"), self)
        atajo_f5.activated.connect(self.ejecutar_calculo)

        _rbs = [self.rb_mm, self.rb_residuos, self.rb_lb, self.rb_eh, self.rb_hw]
        for i, rb in enumerate(_rbs, start=1):
            atajo_rb = QShortcut(QKeySequence(f"Ctrl+{i}"), self)
            atajo_rb.activated.connect(lambda checked=False, r=rb: (r.setChecked(True), self.actualizar_grafica()))

        self.alternar_estado_controles(False)
        self.retraducir_interfaz()

    def _configurar_menu_idioma(self):
        self.menuIdioma = QMenu(self.menubar)
        self.menubar.insertMenu(self.menuHelp.menuAction(), self.menuIdioma)

        grupo_idioma = QActionGroup(self)
        grupo_idioma.setExclusive(True)

        self.act_lang_en = QAction("English", self, checkable=True)
        self.act_lang_es = QAction("Español", self, checkable=True)
        grupo_idioma.addAction(self.act_lang_en)
        grupo_idioma.addAction(self.act_lang_es)
        self.menuIdioma.addAction(self.act_lang_en)
        self.menuIdioma.addAction(self.act_lang_es)

        idioma_ini = GestorIdioma.cargar_preferencia()
        self.act_lang_es.setChecked(idioma_ini == "es")
        self.act_lang_en.setChecked(idioma_ini != "es")

        self.act_lang_en.triggered.connect(lambda: self.cambiar_idioma("en"))
        self.act_lang_es.triggered.connect(lambda: self.cambiar_idioma("es"))

    def cambiar_idioma(self, codigo: str):
        GestorIdioma.establecer(codigo)
        self.act_lang_es.setChecked(codigo == "es")
        self.act_lang_en.setChecked(codigo != "es")
        self.retraducir_interfaz()

    def retraducir_interfaz(self):
        self.setWindowTitle(t("win_title"))
        self.menuArchivo.setTitle(t("menu_file"))
        self.menuEdit.setTitle(t("menu_edit"))
        self.menuIdioma.setTitle(t("menu_lang"))
        self.menuHelp.setTitle(t("menu_help"))

        self.action_nuevo.setText(t("act_new"))
        self.action_abrir.setText(t("act_open"))
        self.action_importar.setText(t("act_import"))
        self.action_guardar.setText(t("act_save"))
        self.action_exportar_grafico.setText(t("act_export_plot"))
        self.action_exportar_pdf.setText(t("act_export_pdf"))
        self.action_configurar_grafico.setText(t("act_plot_settings"))
        self.action_que_es.setText(t("act_what_is"))
        self.action_guia_operacion.setText(t("act_guide"))
        self.action_acerca_de.setText(t("act_about"))

        self.label.setText(t("lbl_data_table"))
        self.btn_add_fila.setText(t("btn_add_row"))
        self.btn_add_columna.setText(t("btn_add_inh"))
        self.btn_calcular.setText(t("btn_calculating") if self._calculando_curvas else t("btn_calc"))
        self.btn_diagnostico.setText(t("btn_calculating") if self._calculando_diag else t("btn_diag"))
        self.input_et.setPlaceholderText(t("ph_et"))
        self.chk_ponderacion.setText(t("chk_wls"))

        self.combo_modelos.blockSignals(True)
        self.combo_modelos.setItemText(0, t("mod_0"))
        self.combo_modelos.setItemText(1, t("mod_1"))
        self.combo_modelos.setItemText(2, t("mod_2"))
        self.combo_modelos.blockSignals(False)

        self.groupBox.setTitle(t("gb_rigorous"))
        self.groupBox_2.setTitle(t("gb_legacy"))
        self.rb_mm.setText(t("rb_mm"))
        self.rb_residuos.setText(t("rb_residuals"))
        self.rb_lb.setText(t("rb_lb"))
        self.rb_eh.setText(t("rb_eh"))
        self.rb_hw.setText(t("rb_hw"))

        self._retraducir_tablas()

        if self.resultados_cineticos:
            self.actualizar_grafica()
        if self._dialogo_guia is not None:
            self._dialogo_guia.retraducir()

    def _retraducir_tablas(self):
        patron_defecto = re.compile(r"^v\((?:Inhibitor|Inhibidor)\s+(\d+)\)$")
        prefijo = t("inh_col_prefix")

        for col in range(1, self.tabla_datos.columnCount()):
            h_item = self.tabla_datos.horizontalHeaderItem(col)
            if h_item:
                m = patron_defecto.match(h_item.text().strip())
                if m:
                    h_item.setText(f"v({prefijo} {m.group(1)})")

        if self.resultados_cineticos:
            for cond in self.resultados_cineticos:
                m = patron_defecto.match(cond.get("name", "").strip())
                if m:
                    cond["name"] = f"v({prefijo} {m.group(1)})"
            self.llenar_tabla_resultados()
        else:
            headers_ini = t("init_res_headers")
            self.tabla_resultados.setColumnCount(len(headers_ini))
            self.tabla_resultados.setHorizontalHeaderLabels(headers_ini)

    def setup_grafica(self):
        layout = QVBoxLayout(self.widget_grafico)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.figura = Figure(figsize=(4.40, 3.40), dpi=100)
        self.canvas = FigureCanvas(self.figura)
        self.ax = self.figura.add_subplot(111)
        self._tiene_advertencia_grafica = False

        self._ajustar_proporciones_figura()
        self.canvas.mpl_connect("resize_event", self._ajustar_proporciones_figura)

        self.toolbar = ToolbarPersonalizada(self.canvas, self)
        self.toolbar.setMinimumHeight(20)

        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, 1)

    def _ajustar_proporciones_figura(self, event=None):
        if not hasattr(self, "figura") or not hasattr(self, "ax"):
            return

        w_in, h_in = self.figura.get_size_inches()
        w_in = max(float(w_in), 2.5)
        h_in = max(float(h_in), 2.0)

        resultados = getattr(self, "resultados_cineticos", None)
        curvas_activas = [c for c in resultados if not c.get("failed", False)] if resultados else []

        if not curvas_activas:
            self._tiene_advertencia_grafica = False
            left_f = min(0.14, max(0.07, 0.50 / w_in))
            right_f = 1.0 - min(0.07, max(0.03, 0.24 / w_in))
            top_f = 1.0 - min(0.12, max(0.05, 0.28 / h_in))
            bot_f = min(0.16, max(0.08, 0.42 / h_in))
            self.figura.subplots_adjust(left=left_f, right=right_f, bottom=bot_f, top=top_f)
            return

        handles, _ = self.ax.get_legend_handles_labels()
        n_curvas = len(handles)
        ncol = 3 if (n_curvas >= 3 and w_in >= 5.5) else 2
        n_filas = max(1, (n_curvas + ncol - 1) // ncol) if n_curvas > 0 else 0

        tiene_adv = bool(getattr(self, "_tiene_advertencia_grafica", False))
        es_residuos = bool(hasattr(self, "rb_residuos") and self.rb_residuos.isChecked())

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
                loc="upper center",
                bbox_to_anchor=(0.5, anchor_y),
                fancybox=True,
                shadow=False,
                ncol=ncol,
                fontsize=8,
            )

    def _construir_layout_principal(self):
        cw = self.centralwidget

        panel_izq = QWidget(cw)
        l_izq = QVBoxLayout(panel_izq)
        l_izq.setContentsMargins(20, 16, 0, 12)
        l_izq.setSpacing(0)

        l_izq.addWidget(self.label, 0, Qt.AlignmentFlag.AlignHCenter)
        l_izq.addSpacing(8)

        self.tabla_datos.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabla_datos.setMinimumHeight(150)
        self.tabla_datos.horizontalHeader().setDefaultSectionSize(145)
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
        fila_inputs.setSpacing(8)
        self.input_et.setFixedWidth(195)
        fila_inputs.addWidget(self.input_et)
        fila_inputs.addWidget(self.chk_ponderacion)
        fila_inputs.addStretch()
        l_izq.addLayout(fila_inputs)
        l_izq.addSpacing(14)

        self.combo_modelos.setFixedWidth(240)
        l_izq.addWidget(self.combo_modelos)
        l_izq.addSpacing(8)

        self.tabla_resultados.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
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

        panel_der = QWidget(cw)
        l_der = QVBoxLayout(panel_der)
        l_der.setContentsMargins(0, 12, 20, 12)
        l_der.setSpacing(12)

        self.widget_grafico.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        l_der.addWidget(self.widget_grafico, 1)

        self.groupBox.setMinimumWidth(170)
        gb1 = QVBoxLayout(self.groupBox)
        gb1.setContentsMargins(10, 0, 10, 4)
        gb1.setSpacing(2)
        gb1.addWidget(self.rb_mm)
        gb1.addWidget(self.rb_residuos)

        self.groupBox_2.setMinimumWidth(180)
        gb2 = QVBoxLayout(self.groupBox_2)
        gb2.setContentsMargins(10, 0, 10, 8)
        gb2.setSpacing(2)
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

        main = QHBoxLayout(cw)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(32)

        panel_izq.setMinimumWidth(395)
        panel_izq.setMaximumWidth(740)
        panel_izq.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        panel_der.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        main.addWidget(panel_izq, 5)
        main.addWidget(panel_der, 6)

    def ejecutar_diagnostico_global(self):
        if len(self.resultados_cineticos) < 2:
            QMessageBox.warning(self, t("diag_missing_title"), t("diag_missing_msg"))
            return

        cond_control = self.resultados_cineticos[0]
        S_ctrl = cond_control["S"]
        v_ctrl = cond_control["v"]
        I_ctrl = np.zeros_like(S_ctrl)

        nombres_inhibidores = [cond_inh["name"] for cond_inh in self.resultados_cineticos[1:]]
        dialogo = DialogoConcentracionesInhibidores(nombres_inhibidores, self)
        if not dialogo.exec():
            return

        concentraciones = dialogo.obtener_valores()
        paquetes_calculo = []
        for cond_inh in self.resultados_cineticos[1:]:
            nombre_inh = cond_inh["name"]
            valor_I = concentraciones[nombre_inh]
            S_inh = cond_inh["S"]
            v_inh = cond_inh["v"]
            I_inh = np.full(len(S_inh), valor_I, dtype=float)
            paquetes_calculo.append(
                {
                    "name": nombre_inh,
                    "S_pair": np.concatenate((S_ctrl, S_inh)),
                    "v_pair": np.concatenate((v_ctrl, v_inh)),
                    "I_pair": np.concatenate((I_ctrl, I_inh)),
                }
            )

        self._calculando_diag = True
        self.btn_diagnostico.setEnabled(False)
        self.btn_diagnostico.setText(t("btn_calculating"))

        usar_ponderacion = self.chk_ponderacion.isChecked()
        self.hilo_diag = WorkerDiagnostico(self.motor_cinetico, paquetes_calculo, usar_ponderacion)
        self.hilo_diag.exito.connect(self.mostrar_resultado_diagnostico)
        self.hilo_diag.error.connect(self.mostrar_error_diagnostico)
        self.hilo_diag.start()

    def mostrar_resultado_diagnostico(self, mensaje_final):
        self._calculando_diag = False
        self.btn_diagnostico.setEnabled(True)
        self.btn_diagnostico.setText(t("btn_diag"))
        QMessageBox.information(self, t("diag_done_title"), mensaje_final)

    def mostrar_error_diagnostico(self, error_msg):
        self._calculando_diag = False
        self.btn_diagnostico.setEnabled(True)
        self.btn_diagnostico.setText(t("btn_diag"))
        QMessageBox.critical(self, t("diag_err_title"), t("diag_err_msg", err=error_msg))

    def alternar_estado_controles(self, estado: bool):
        self.combo_modelos.setEnabled(estado)
        self.chk_ponderacion.setEnabled(estado)
        self.rb_mm.setEnabled(estado)
        self.rb_lb.setEnabled(estado)
        self.rb_eh.setEnabled(estado)
        self.rb_hw.setEnabled(estado)
        self.rb_residuos.setEnabled(estado)
        self.btn_diagnostico.setEnabled(estado)
        self.tabla_resultados.setEnabled(estado)
        self.action_exportar_grafico.setEnabled(estado)
        self.action_exportar_pdf.setEnabled(estado)
        self.action_configurar_grafico.setEnabled(estado)

    def validar_estado_boton_calcular(self):
        self._proyecto_modificado = True
        filas = self.tabla_datos.rowCount()
        columnas = self.tabla_datos.columnCount()
        datos_validos = False

        for c in range(1, columnas):
            puntos_validos = 0
            for r in range(filas):
                item_s = self.tabla_datos.item(r, 0)
                item_v = self.tabla_datos.item(r, c)
                if item_s and item_v and item_s.text().strip() and item_v.text().strip():
                    try:
                        s_val = float(item_s.text().replace(",", "."))
                        v_val = float(item_v.text().replace(",", "."))
                        if s_val > 0 and v_val > 0:
                            puntos_validos += 1
                    except ValueError:
                        pass
            if puntos_validos >= 3:
                datos_validos = True
                break

        self.btn_calcular.setEnabled(datos_validos)

    def extraer_datos_multivariables(self) -> list:
        filas = self.tabla_datos.rowCount()
        columnas = self.tabla_datos.columnCount()
        datos_extraidos = []
        for col in range(1, columnas):
            h_item = self.tabla_datos.horizontalHeaderItem(col)
            nombre_condicion = h_item.text() if h_item else f"Col {col}"
            S_list, v_list = [], []
            for row in range(filas):
                item_v = self.tabla_datos.item(row, col)
                item_S = self.tabla_datos.item(row, 0)
                if item_S and item_v and item_S.text().strip() and item_v.text().strip():
                    try:
                        S_val = float(item_S.text().replace(",", "."))
                        v_val = float(item_v.text().replace(",", "."))
                        S_list.append(S_val)
                        v_list.append(v_val)
                    except ValueError:
                        pass
            if len(S_list) >= 3:
                datos_extraidos.append(
                    {
                        "name": nombre_condicion,
                        "S": np.array(S_list, dtype=float),
                        "v": np.array(v_list, dtype=float),
                    }
                )
        return datos_extraidos

    def ejecutar_calculo(self):
        datos = self.extraer_datos_multivariables()
        if not datos:
            self.resultados_cineticos.clear()
            self.tabla_resultados.setRowCount(0)
            self.figura.clf()
            self.ax = self.figura.add_subplot(111)
            self._ajustar_proporciones_figura()
            self.canvas.draw()
            self.alternar_estado_controles(False)
            return

        self.tipo_modelo = self.combo_modelos.currentIndex()
        usar_ponderacion = self.chk_ponderacion.isChecked()

        try:
            et_str = self.input_et.text().strip()
            self.Et_val = float(et_str.replace(",", ".")) if et_str else None
            if self.Et_val is not None and self.Et_val <= 0:
                QMessageBox.warning(self, t("et_invalid_title"), t("et_invalid_msg"))
                self.Et_val = None
                self.input_et.clear()
        except ValueError:
            self.Et_val = None

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self._calculando_curvas = True
        self.btn_calcular.setEnabled(False)
        self.btn_calcular.setText(t("btn_calculating"))

        self.hilo_calculo = WorkerCalculo(
            self.motor_cinetico, datos, self.tipo_modelo, usar_ponderacion, self.Et_val
        )
        self.hilo_calculo.exito.connect(self.procesar_exito_calculo)
        self.hilo_calculo.error.connect(self.procesar_error_calculo)
        self.hilo_calculo.start()

    def procesar_exito_calculo(self, resultados):
        QApplication.restoreOverrideCursor()
        self._calculando_curvas = False
        self.btn_calcular.setEnabled(True)
        self.btn_calcular.setText(t("btn_calc"))
        self.resultados_cineticos = resultados

        try:
            self.alternar_estado_controles(True)
        except Exception:
            traceback.print_exc()

        try:
            self.llenar_tabla_resultados()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.warning(self, t("tbl_alert_title"), t("tbl_alert_msg", err=str(e)))

        try:
            self.actualizar_grafica()
        except Exception:
            traceback.print_exc()

    def procesar_error_calculo(self, error_msg):
        QApplication.restoreOverrideCursor()
        self._calculando_curvas = False
        self.btn_calcular.setEnabled(True)
        self.btn_calcular.setText(t("btn_calc"))
        QMessageBox.critical(self, t("calc_err_title"), t("calc_err_msg", err=error_msg))

    def llenar_tabla_resultados(self):
        if not self.resultados_cineticos:
            return

        has_et = getattr(self, "Et_val", None) is not None
        ci_lbl = t("ci_95")
        K_name = self.resultados_cineticos[0].get("K_name", "Km")
        headers = [t("col_condition"), f"{K_name} [{ci_lbl}]", f"Vmax [{ci_lbl}]"]

        if self.tipo_modelo in (1, 2):
            p3_name = self.resultados_cineticos[0].get("Param3_name", "Param3")
            headers.append(f"{p3_name} [{ci_lbl}]")

        if has_et:
            headers.extend(["kcat", "kcat/K"])

        headers.extend(["RMSE", t("col_shapiro")])

        self.tabla_resultados.setColumnCount(len(headers))
        self.tabla_resultados.setHorizontalHeaderLabels(headers)
        self.tabla_resultados.verticalHeader().setVisible(False)
        self.tabla_resultados.setRowCount(len(self.resultados_cineticos))

        color_alerta_stat = QColor(255, 200, 200)
        color_nan = QColor("#FFEBEE")

        def _item_nan(texto="—"):
            it = QTableWidgetItem(texto)
            it.setBackground(color_nan)
            return it

        for fila, cond in enumerate(self.resultados_cineticos):
            if cond.get("failed", False):
                row_data = [cond["name"]] + [t("row_failed")] * (len(headers) - 1)
                for col, texto in enumerate(row_data):
                    item = QTableWidgetItem(texto)
                    item.setBackground(color_alerta_stat)
                    self.tabla_resultados.setItem(fila, col, item)
                continue

            k_str = formatear_ic95(cond.get("K_val", np.nan), cond.get("K_err", 0.0))
            vmax_str = formatear_ic95(cond.get("Vmax", np.nan), cond.get("Vmax_err", 0.0))
            row_data = [cond["name"], k_str, vmax_str]

            if self.tipo_modelo in (1, 2):
                p3_str = formatear_ic95(cond.get("Param3_val", np.nan), cond.get("Param3_err", 0.0))
                row_data.append(p3_str)

            if has_et:
                kcat_val = cond.get("kcat", np.nan)
                efi_val = cond.get("eficiencia", np.nan)
                kcat_str = f"{kcat_val:.4g}" if (kcat_val is not None and not np.isnan(kcat_val)) else None
                efi_str = f"{efi_val:.4g}" if (efi_val is not None and not np.isnan(efi_val)) else None
                row_data.extend([kcat_str, efi_str])

            rmse_val = cond.get("RMSE", np.nan)
            rmse_str = f"{rmse_val:.4g}" if (rmse_val is not None and not np.isnan(rmse_val)) else None

            p_val = cond.get("Shapiro_p", np.nan)
            falla_normalidad = False
            if p_val is not None and not np.isnan(p_val):
                p_str = f"{p_val:.3f}"
                if p_val < 0.05:
                    p_str += " *"
                    falla_normalidad = True
            else:
                p_str = None

            row_data.extend([rmse_str, p_str])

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
        if not self.resultados_cineticos:
            return

        self.figura.clf()
        self.ax = self.figura.add_subplot(111)
        self._tiene_advertencia_grafica = False

        modo = getattr(self, "modo_grafico", "color")
        grosor = getattr(self, "grosor_linea", 2.0)

        if modo == "bw":
            self.colores = ["black", "dimgray", "gray", "darkgray", "silver", "black", "dimgray", "gray"]
        else:
            self.colores = ["blue", "red", "green", "orange", "purple", "brown", "cyan", "magenta"]

        self._grosor_plot = grosor
        self._markersize_plot = 6 if grosor < 2.5 else 8

        curvas_activas = [cond for cond in self.resultados_cineticos if not cond.get("failed", False)]
        if not curvas_activas:
            self._ajustar_proporciones_figura()
            self.ax.text(
                0.5, 0.5, t("plot_no_curves"),
                ha="center", va="center", transform=self.ax.transAxes, color="red",
            )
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

        self.ax.grid(True, linestyle="--", alpha=0.6)
        self._ajustar_proporciones_figura()
        self.canvas.draw()

    def _agregar_advertencia_roja(self, texto_advertencia):
        self._tiene_advertencia_grafica = True
        self.ax.set_title(self.ax.get_title(), pad=20)
        self.ax.text(
            0.5, 1.02, texto_advertencia,
            color="red", fontsize=9, ha="center", va="bottom", transform=self.ax.transAxes,
        )

    def dibujar_michaelis_menten(self):
        titulos = [t("plot_title_mm"), t("plot_title_hill"), t("plot_title_subinh")]
        self.ax.set_title(titulos[self.tipo_modelo], fontsize=11, fontweight="bold")
        self.ax.set_xlabel(t("axis_s"), fontsize=10)
        self.ax.set_ylabel(t("axis_v0"), fontsize=10)

        lw = getattr(self, "_grosor_plot", 2.0)
        ms = getattr(self, "_markersize_plot", 6)

        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get("failed", False):
                continue
            color = self.colores[idx % len(self.colores)]
            marcador = self.marcadores[idx % len(self.marcadores)]
            self.ax.plot(cond["S"], cond["v"], marcador, color=color, markersize=ms, label=cond["name"])

            S_teo = np.linspace(0, np.max(cond["S"]) * 1.2, 100)
            if self.tipo_modelo == 0:
                v_teo = (cond["Vmax"] * S_teo) / (cond["K_val"] + S_teo)
            elif self.tipo_modelo == 1:
                v_teo = (cond["Vmax"] * (S_teo ** cond["Param3_val"])) / (
                    (cond["K_val"] ** cond["Param3_val"]) + (S_teo ** cond["Param3_val"])
                )
                n_val = cond["Param3_val"]
                if n_val > 4.0 or n_val < 0.5:
                    self._agregar_advertencia_roja(t("warn_hill", n=n_val, name=cond["name"]))
            elif self.tipo_modelo == 2:
                v_teo = (cond["Vmax"] * S_teo) / (cond["K_val"] + S_teo + (S_teo ** 2) / cond["Param3_val"])

            self.ax.plot(S_teo, v_teo, "-", color=color, linewidth=lw)

        configurar_ejes_origen(self.ax)

    def dibujar_residuos(self):
        self.ax.set_title(t("plot_title_res"), fontsize=11, fontweight="bold")
        self.ax.set_xlabel(t("axis_s"), fontsize=10)
        self.ax.set_ylabel(t("axis_res"), fontsize=10, labelpad=6)
        self.ax.axhline(0, color="black", linestyle="--")

        lw = getattr(self, "_grosor_plot", 2.0)
        ms = getattr(self, "_markersize_plot", 6)

        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get("failed", False):
                continue
            color = self.colores[idx % len(self.colores)]
            marcador = self.marcadores[idx % len(self.marcadores)]

            mascara = (cond["S"] > 0) & (cond["v"] > 0)
            S_filtrado = cond["S"][mascara]
            v_filtrado = cond["v"][mascara]
            if len(S_filtrado) == 0:
                continue

            if self.tipo_modelo == 0:
                v_teo = (cond["Vmax"] * S_filtrado) / (cond["K_val"] + S_filtrado)
            elif self.tipo_modelo == 1:
                v_teo = (cond["Vmax"] * (S_filtrado ** cond["Param3_val"])) / (
                    (cond["K_val"] ** cond["Param3_val"]) + (S_filtrado ** cond["Param3_val"])
                )
            elif self.tipo_modelo == 2:
                v_teo = (cond["Vmax"] * S_filtrado) / (
                    cond["K_val"] + S_filtrado + (S_filtrado ** 2) / cond["Param3_val"]
                )

            residuos = v_filtrado - v_teo
            self.ax.plot(S_filtrado, residuos, marcador, color=color, markersize=ms, label=cond["name"])
            self.ax.plot(S_filtrado, residuos, "-", color=color, alpha=0.3, linewidth=lw)

        configurar_ejes_origen(self.ax, ocultar_cero_y=False, origen_y_cero=False)

    def dibujar_lineweaver_burk(self):
        self.ax.set_title(t("plot_title_lb"), fontsize=11, fontweight="bold")
        self._agregar_advertencia_roja(t("warn_lb"))
        self.ax.set_xlabel("1 / [S]", fontsize=10)
        self.ax.set_ylabel("1 / v0", fontsize=10)

        curvas_validas = [cond for cond in self.resultados_cineticos if not cond.get("failed", False)]
        if not curvas_validas:
            return

        lw = getattr(self, "_grosor_plot", 2.0)
        ms = getattr(self, "_markersize_plot", 6)

        inv_S_vals = []
        for cond in curvas_validas:
            s_validos = cond["S"][(cond["S"] > 0) & (cond["v"] > 0)]
            if len(s_validos) > 0:
                inv_S_vals.extend(1.0 / s_validos)
        max_inv_S = np.max(inv_S_vals) if inv_S_vals else 1.0

        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get("failed", False):
                continue
            color = self.colores[idx % len(self.colores)]
            marcador = self.marcadores[idx % len(self.marcadores)]
            mascara = (cond["S"] > 0) & (cond["v"] > 0)
            S_filtrado = cond["S"][mascara]
            v_filtrado = cond["v"][mascara]
            if len(S_filtrado) == 0:
                continue

            self.ax.plot(1 / S_filtrado, 1 / v_filtrado, marcador, color=color, markersize=ms, label=cond["name"])
            k_safe = max(cond["K_val"], 1e-10)
            vmax_safe = max(cond["Vmax"], 1e-10)
            x_linea = np.linspace(-1 / k_safe, max_inv_S * 1.1, 100)
            self.ax.plot(x_linea, (k_safe / vmax_safe) * x_linea + (1 / vmax_safe), "-", color=color, linewidth=lw)

        configurar_ejes_origen(self.ax)

    def dibujar_eadie_hofstee(self):
        self.ax.set_title(t("plot_title_eh"), fontsize=11, fontweight="bold")
        self._agregar_advertencia_roja(t("warn_eh"))
        self.ax.set_xlabel("v0 / [S]", fontsize=10)
        self.ax.set_ylabel("v0", fontsize=10)

        lw = getattr(self, "_grosor_plot", 2.0)
        ms = getattr(self, "_markersize_plot", 6)

        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get("failed", False):
                continue
            color = self.colores[idx % len(self.colores)]
            marcador = self.marcadores[idx % len(self.marcadores)]
            mascara = (cond["S"] > 0) & (cond["v"] > 0)
            S_filtrado = cond["S"][mascara]
            v_filtrado = cond["v"][mascara]
            if len(S_filtrado) == 0:
                continue

            self.ax.plot(v_filtrado / S_filtrado, v_filtrado, marcador, color=color, markersize=ms, label=cond["name"])
            k_safe = max(cond["K_val"], 1e-10)
            vmax_safe = max(cond["Vmax"], 1e-10)
            x_linea = np.linspace(0, vmax_safe / k_safe, 100)
            self.ax.plot(x_linea, -k_safe * x_linea + vmax_safe, "-", color=color, linewidth=lw)

        configurar_ejes_origen(self.ax)

    def dibujar_hanes_woolf(self):
        self.ax.set_title(t("plot_title_hw"), fontsize=11, fontweight="bold")
        self._agregar_advertencia_roja(t("warn_hw"))
        self.ax.set_xlabel("[S]", fontsize=10)
        self.ax.set_ylabel("[S] / v0", fontsize=10)

        curvas_validas = [cond for cond in self.resultados_cineticos if not cond.get("failed", False)]
        if not curvas_validas:
            return

        lw = getattr(self, "_grosor_plot", 2.0)
        ms = getattr(self, "_markersize_plot", 6)

        max_S = max(np.max(cond["S"]) for cond in curvas_validas)
        for idx, cond in enumerate(self.resultados_cineticos):
            if cond.get("failed", False):
                continue
            color = self.colores[idx % len(self.colores)]
            marcador = self.marcadores[idx % len(self.marcadores)]
            mascara = (cond["S"] > 0) & (cond["v"] > 0)
            S_filtrado = cond["S"][mascara]
            v_filtrado = cond["v"][mascara]
            if len(S_filtrado) == 0:
                continue

            self.ax.plot(S_filtrado, S_filtrado / v_filtrado, marcador, color=color, markersize=ms, label=cond["name"])
            k_safe = max(cond["K_val"], 1e-10)
            vmax_safe = max(cond["Vmax"], 1e-10)
            x_linea = np.linspace(-k_safe, max_S * 1.1, 100)
            self.ax.plot(x_linea, (1 / vmax_safe) * x_linea + (k_safe / vmax_safe), "-", color=color, linewidth=lw)

        configurar_ejes_origen(self.ax)

    def agregar_fila(self):
        self.guardar_estado_deshacer()
        self.tabla_datos.insertRow(self.tabla_datos.rowCount())

    def agregar_Inhibitor(self):
        self.guardar_estado_deshacer()
        c = self.tabla_datos.columnCount()
        self.tabla_datos.insertColumn(c)
        prefijo = t("inh_col_prefix")
        self.tabla_datos.setHorizontalHeaderItem(c, QTableWidgetItem(f"v({prefijo} {c - 1})"))

    def exportar_proyecto_kcu(self):
        ruta, filtro_seleccionado = QFileDialog.getSaveFileName(
            self, t("save_dlg_title"), "", t("save_filters")
        )
        if not ruta:
            return

        setattr(self, "cursor_ocupado", True)
        try:
            if "kcu" in filtro_seleccionado:
                estado_sesion = {
                    "columnas": [
                        self.tabla_datos.horizontalHeaderItem(c).text()
                        for c in range(self.tabla_datos.columnCount())
                    ],
                    "datos": [
                        [
                            self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else ""
                            for c in range(self.tabla_datos.columnCount())
                        ]
                        for r in range(self.tabla_datos.rowCount())
                    ],
                    "configuracion": {
                        "modelo_idx": self.combo_modelos.currentIndex(),
                        "ponderacion": self.chk_ponderacion.isChecked(),
                        "et_texto": self.input_et.text(),
                        "calculado": len(self.resultados_cineticos) > 0,
                    },
                }
                with open(ruta, "w", encoding="utf-8") as f:
                    json.dump(estado_sesion, f, indent=4)

                self._proyecto_modificado = False
                QMessageBox.information(self, t("kcu_saved_title"), t("kcu_saved_msg"))
                return

            if not self.resultados_cineticos:
                QMessageBox.warning(self, t("no_res_title"), t("no_res_msg"))
                return

            modelos_nombres = [t("mod_name_0"), t("mod_name_1"), t("mod_name_2")]
            nombre_modelo = modelos_nombres[self.combo_modelos.currentIndex()]
            tratamiento = t("treat_wls") if self.chk_ponderacion.isChecked() else t("treat_ols")
            has_et = getattr(self, "Et_val", None) is not None

            if "xml" in filtro_seleccionado:
                dialogo = DialogoMetadatosSTRENDA(self)
                if not dialogo.exec():
                    return
                escribir_xml_strenda(
                    ruta, dialogo.obtener_datos(), nombre_modelo, tratamiento,
                    self.resultados_cineticos, self.tipo_modelo, has_et,
                )
                self._proyecto_modificado = False
                QMessageBox.information(self, t("xml_ok_title"), t("xml_ok_msg", path=ruta))
                return

            cols_res = [self.tabla_resultados.horizontalHeaderItem(i).text() for i in range(self.tabla_resultados.columnCount())]
            datos_res = [
                [
                    self.tabla_resultados.item(fila, col).text() if self.tabla_resultados.item(fila, col) else ""
                    for col in range(self.tabla_resultados.columnCount())
                ]
                for fila in range(self.tabla_resultados.rowCount())
            ]
            df_resultados = pd.DataFrame(datos_res, columns=cols_res)

            cols_raw = [self.tabla_datos.horizontalHeaderItem(i).text() for i in range(self.tabla_datos.columnCount())]
            datos_raw = []
            for fila in range(self.tabla_datos.rowCount()):
                fila_datos = []
                for col in range(self.tabla_datos.columnCount()):
                    item = self.tabla_datos.item(fila, col)
                    try:
                        fila_datos.append(float(item.text()) if item and item.text().strip() else None)
                    except ValueError:
                        fila_datos.append(None)
                datos_raw.append(fila_datos)
            df_raw = pd.DataFrame(datos_raw, columns=cols_raw).dropna(how="all")

            et_str = self.input_et.text().strip()
            df_metadatos = pd.DataFrame(
                {
                    t("meta_col_1"): t("meta_rows"),
                    t("meta_col_2"): [nombre_modelo, tratamiento, et_str if et_str else t("not_provided")],
                }
            )

            df_diag = None
            if len(self.resultados_cineticos) > 1:
                if pregunta_si_no(self, t("ask_diag_export_title"), t("ask_diag_export_msg")):
                    datos_diag = []
                    S_ctrl, v_ctrl = self.resultados_cineticos[0]["S"], self.resultados_cineticos[0]["v"]
                    I_ctrl = np.zeros(len(S_ctrl), dtype=float)
                    for cond_inh in self.resultados_cineticos[1:]:
                        val, ok = QInputDialog.getDouble(
                            self, t("ask_inh_val_title"), t("ask_inh_val_msg", name=cond_inh["name"]),
                            1.0, 0.0001, 100000.0, 4,
                        )
                        if ok:
                            S_pair = np.concatenate((S_ctrl, cond_inh["S"]))
                            v_pair = np.concatenate((v_ctrl, cond_inh["v"]))
                            I_pair = np.concatenate((I_ctrl, np.full_like(cond_inh["S"], val)))
                            try:
                                res_aic = self.motor_cinetico.diagnostico_global_inhibicion(
                                    S_pair, v_pair, I_pair, self.chk_ponderacion.isChecked()
                                )
                                mejor = res_aic[0]
                                mech_str = traducir_mecanismo(mejor["Modelo"]).upper()
                                datos_diag.append(
                                    [
                                        cond_inh["name"], val, mech_str,
                                        f"{mejor['Akaike_Weight']:.1f}%",
                                        mejor["Ki_str"], mejor["Vmax"], mejor["Km"],
                                    ]
                                )
                            except Exception as e:
                                datos_diag.append(
                                    [cond_inh["name"], val, t("math_error_short"), "N/A", str(e), "N/A", "N/A"]
                                )
                    if datos_diag:
                        df_diag = pd.DataFrame(datos_diag, columns=t("diag_df_cols"))

            if "xlsx" in filtro_seleccionado or "csv" in filtro_seleccionado:
                es_xlsx = "xlsx" in filtro_seleccionado
                escribir_reporte_tabular(ruta, es_xlsx, df_metadatos, df_resultados, df_raw, df_diag)
                self._proyecto_modificado = False
                clave_msg = "xlsx_ok_msg" if es_xlsx else "csv_ok_msg"
                QMessageBox.information(self, t("xlsx_ok_title"), t(clave_msg, path=ruta))

        except PermissionError:
            setattr(self, "cursor_ocupado", False)
            QMessageBox.warning(self, t("file_locked_title"), t("file_locked_msg"))
        except Exception as e:
            setattr(self, "cursor_ocupado", False)
            QMessageBox.critical(self, t("export_err_title"), t("export_err_msg", err=str(e)))

    def importar_datos_excel_csv(self):
        ruta, _ = QFileDialog.getOpenFileName(self, t("imp_dlg_title"), "", t("imp_filters"))
        if not ruta:
            return

        if self.tabla_datos.rowCount() > 0:
            if not pregunta_si_no(self, t("imp_confirm_title"), t("imp_confirm_msg")):
                return

        setattr(self, "cursor_ocupado", True)
        try:
            df = pd.read_csv(ruta) if ruta.endswith(".csv") else pd.read_excel(ruta)
            if df.shape[1] < 2:
                QMessageBox.warning(self, t("imp_fmt_title"), t("imp_fmt_msg"))
                return

            celdas_vacias_originales = df.isna()
            df_numerico = df.apply(pd.to_numeric, errors="coerce")

            if not df_numerico.isna().equals(celdas_vacias_originales):
                QMessageBox.critical(self, t("imp_nan_title"), t("imp_nan_msg"))
                return

            if (df_numerico < 0).any().any():
                QMessageBox.critical(self, t("imp_neg_title"), t("imp_neg_msg"))
                return

            df = df_numerico
            self.tabla_datos.setRowCount(df.shape[0])
            self.tabla_datos.setColumnCount(df.shape[1])
            self.tabla_datos.setHorizontalHeaderLabels([str(col) for col in df.columns])

            self.tabla_datos.blockSignals(True)
            for r in range(df.shape[0]):
                for c in range(df.shape[1]):
                    valor = df.iloc[r, c]
                    texto_celda = "" if pd.isna(valor) else str(valor)
                    self.tabla_datos.setItem(r, c, QTableWidgetItem(texto_celda))
            self.tabla_datos.blockSignals(False)

            self.resultados_cineticos.clear()
            self.figura.clf()
            self.ax = self.figura.add_subplot(111)
            self._ajustar_proporciones_figura()
            self.canvas.draw()
            self.tabla_resultados.setRowCount(0)

            self.validar_estado_boton_calcular()
            self.alternar_estado_controles(False)

            filas_excluidas = 0
            for r in range(df.shape[0]):
                s_val = df.iloc[r, 0]
                for c in range(1, df.shape[1]):
                    v_val = df.iloc[r, c]
                    if pd.notna(s_val) and pd.notna(v_val) and (s_val == 0 or v_val == 0):
                        filas_excluidas += 1
                        break

            msg_importacion = t("imp_ok_msg", rows=df.shape[0], cols=df.shape[1])
            if filas_excluidas > 0:
                msg_importacion += t("imp_zero_note", n=filas_excluidas)
            QMessageBox.information(self, t("imp_ok_title"), msg_importacion)

        except Exception as e:
            QMessageBox.critical(self, t("imp_err_title"), t("imp_err_msg", err=str(e)))

    def abrir_configuracion_grafica(self):
        dialogo = DialogoConfiguracionGrafica(self.modo_grafico, self.grosor_linea, self)
        if dialogo.exec():
            config = dialogo.obtener_configuracion()
            self.modo_grafico = config["modo"]
            self.grosor_linea = config["grosor"]
            self.actualizar_grafica()

    def exportar_grafica_alta_resolucion(self):
        ruta, _ = QFileDialog.getSaveFileName(self, t("img_dlg_title"), "Kinetic_Plot", t("img_filters"))
        if ruta:
            try:
                self.figura.savefig(ruta, dpi=300, bbox_inches="tight")
                QMessageBox.information(self, t("img_ok_title"), t("img_ok_msg", path=ruta))
            except Exception as e:
                QMessageBox.critical(self, t("img_err_title"), t("img_err_msg", err=str(e)))

    def nuevo_proyecto(self):
        if not pregunta_si_no(self, t("new_title"), t("new_msg")):
            return

        self.combo_modelos.blockSignals(True)
        self.chk_ponderacion.blockSignals(True)
        self.grupo_botones_graficas.blockSignals(True)

        self.tabla_datos.clear()
        self.tabla_datos.setColumnCount(2)
        self.tabla_datos.setRowCount(1)
        self.tabla_datos.setHorizontalHeaderLabels(["c(S)", "v(Control)"])

        self.resultados_cineticos.clear()
        self.tabla_resultados.clear()
        self.tabla_resultados.setRowCount(0)
        headers_ini = t("init_res_headers")
        self.tabla_resultados.setColumnCount(len(headers_ini))
        self.tabla_resultados.setHorizontalHeaderLabels(headers_ini)

        self.figura.clf()
        self.ax = self.figura.add_subplot(111)
        self._ajustar_proporciones_figura()
        self.canvas.draw()

        self.input_et.clear()
        self.chk_ponderacion.setChecked(False)
        self.combo_modelos.setCurrentIndex(0)
        self.rb_mm.setChecked(True)
        self.alternar_estado_controles(False)
        self.modo_grafico = "color"
        self.grosor_linea = 2.0

        self.combo_modelos.blockSignals(False)
        self.chk_ponderacion.blockSignals(False)
        self.grupo_botones_graficas.blockSignals(False)
        self.btn_calcular.setEnabled(False)
        self._proyecto_modificado = False

    def guardar_estado_deshacer(self):
        if len(self.historial_undo) > 30:
            self.historial_undo.pop(0)

        estado = [
            [
                self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else ""
                for c in range(self.tabla_datos.columnCount())
            ]
            for r in range(self.tabla_datos.rowCount())
        ]
        headers = [
            self.tabla_datos.horizontalHeaderItem(c).text()
            if self.tabla_datos.horizontalHeaderItem(c)
            else f"Col {c}"
            for c in range(self.tabla_datos.columnCount())
        ]
        self.historial_undo.append(
            {
                "filas": self.tabla_datos.rowCount(),
                "cols": self.tabla_datos.columnCount(),
                "datos": estado,
                "headers": headers,
            }
        )
        self.historial_redo.clear()

    def keyPressEvent(self, event):
        super().keyPressEvent(event)
        if not self.tabla_datos.hasFocus():
            return

        if event.matches(QKeySequence.StandardKey.Undo):
            if not self.historial_undo:
                return
            headers_actuales = [
                self.tabla_datos.horizontalHeaderItem(cc).text()
                if self.tabla_datos.horizontalHeaderItem(cc)
                else f"Col {cc}"
                for cc in range(self.tabla_datos.columnCount())
            ]
            estado_actual = [
                [
                    self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else ""
                    for c in range(self.tabla_datos.columnCount())
                ]
                for r in range(self.tabla_datos.rowCount())
            ]
            self.historial_redo.append(
                {
                    "filas": self.tabla_datos.rowCount(),
                    "cols": self.tabla_datos.columnCount(),
                    "datos": estado_actual,
                    "headers": headers_actuales,
                }
            )
            estado_pasado = self.historial_undo.pop()
            self.tabla_datos.blockSignals(True)
            self.tabla_datos.setRowCount(estado_pasado["filas"])
            self.tabla_datos.setColumnCount(estado_pasado["cols"])
            if "headers" in estado_pasado:
                self.tabla_datos.setHorizontalHeaderLabels(estado_pasado["headers"])
            for r, fila in enumerate(estado_pasado["datos"]):
                for c, val in enumerate(fila):
                    self.tabla_datos.setItem(r, c, QTableWidgetItem(val))
            self.tabla_datos.blockSignals(False)
            self.validar_estado_boton_calcular()

        elif event.matches(QKeySequence.StandardKey.Redo):
            if not self.historial_redo:
                return
            self.guardar_estado_deshacer()
            estado_futuro = self.historial_redo.pop()
            self.tabla_datos.blockSignals(True)
            self.tabla_datos.setRowCount(estado_futuro["filas"])
            self.tabla_datos.setColumnCount(estado_futuro["cols"])
            if "headers" in estado_futuro:
                self.tabla_datos.setHorizontalHeaderLabels(estado_futuro["headers"])
            for r, fila in enumerate(estado_futuro["datos"]):
                for c, val in enumerate(fila):
                    self.tabla_datos.setItem(r, c, QTableWidgetItem(val))
            self.tabla_datos.blockSignals(False)
            self.validar_estado_boton_calcular()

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

        elif event.matches(QKeySequence.StandardKey.Paste):
            portapapeles = QApplication.clipboard().text()
            seleccion = self.tabla_datos.selectedRanges()
            if not portapapeles or not seleccion:
                return

            self.guardar_estado_deshacer()
            fila_inicio = seleccion[0].topRow()
            col_inicio = seleccion[0].leftColumn()
            filas_texto = [f for f in portapapeles.strip("\n").split("\n") if f.strip()]
            if not filas_texto:
                return

            def _es_fila_de_headers(fila_str: str) -> bool:
                for celda in fila_str.split("\t"):
                    txt = celda.strip()
                    if not txt:
                        continue
                    try:
                        float(txt.replace(",", "."))
                    except ValueError:
                        return True
                return False

            headers_detectados = None
            if _es_fila_de_headers(filas_texto[0]):
                headers_detectados = [c.strip() for c in filas_texto[0].split("\t")]
                filas_texto = filas_texto[1:]
                if not filas_texto:
                    return

            max_filas = fila_inicio + len(filas_texto)
            max_cols = col_inicio + max(len(f.split("\t")) for f in filas_texto)

            while self.tabla_datos.rowCount() < max_filas:
                self.tabla_datos.insertRow(self.tabla_datos.rowCount())
            while self.tabla_datos.columnCount() < max_cols:
                self.agregar_Inhibitor()

            if headers_detectados:
                for offset, nombre_header in enumerate(headers_detectados):
                    col_destino = col_inicio + offset
                    if col_destino >= self.tabla_datos.columnCount():
                        break
                    nombre_limpio = nombre_header.strip()
                    if nombre_limpio and col_destino > 0:
                        self.tabla_datos.horizontalHeaderItem(col_destino).setText(nombre_limpio)

            self.tabla_datos.blockSignals(True)
            for r, fila_texto in enumerate(filas_texto):
                for c, texto_celda in enumerate(fila_texto.split("\t")):
                    fila_actual = fila_inicio + r
                    col_actual = col_inicio + c
                    texto_limpio = re.sub(r"[^\d.,eE+-]", "", texto_celda)
                    if "," in texto_limpio and "." in texto_limpio:
                        if texto_limpio.rfind(",") > texto_limpio.rfind("."):
                            texto_limpio = texto_limpio.replace(".", "").replace(",", ".")
                        else:
                            texto_limpio = texto_limpio.replace(",", "")
                    else:
                        texto_limpio = texto_limpio.replace(",", ".")
                    self.tabla_datos.setItem(fila_actual, col_actual, QTableWidgetItem(texto_limpio))
            self.tabla_datos.blockSignals(False)
            self.validar_estado_boton_calcular()

        elif event.key() == Qt.Key.Key_Delete:
            self.guardar_estado_deshacer()
            self.tabla_datos.blockSignals(True)
            for item in self.tabla_datos.selectedItems():
                item.setText("")
            self.tabla_datos.blockSignals(False)
            self.validar_estado_boton_calcular()

        elif event.key() == Qt.Key.Key_Backspace:
            self.guardar_estado_deshacer()
            self.tabla_datos.blockSignals(True)
            items_sel = self.tabla_datos.selectedItems()
            if len(items_sel) > 1:
                for item in items_sel:
                    item.setText("")
            else:
                item = self.tabla_datos.currentItem()
                if item and item.text():
                    item.setText(item.text()[:-1])
            self.tabla_datos.blockSignals(False)
            self.validar_estado_boton_calcular()

    def mostrar_que_es(self):
        QMessageBox.about(self, t("what_is_title"), t("what_is_html"))

    def mostrar_guia_operacion(self):
        if self._dialogo_guia is None:
            self._dialogo_guia = DialogoGuiaOperacion(self)
        else:
            self._dialogo_guia.retraducir()
        self._dialogo_guia.show()
        self._dialogo_guia.raise_()
        self._dialogo_guia.activateWindow()

    def mostrar_acerca_de(self):
        QMessageBox.about(self, t("about_title"), t("about_html"))

    def renombrar_condicion(self, indice_columna):
        if indice_columna == 0:
            QMessageBox.information(self, t("ren_prot_title"), t("ren_prot_msg"))
            return

        item_encabezado = self.tabla_datos.horizontalHeaderItem(indice_columna)
        nombre_actual = item_encabezado.text() if item_encabezado else f"Col {indice_columna}"

        nuevo_nombre, ok = QInputDialog.getText(
            self, t("ren_dlg_title"), t("ren_dlg_msg"), QLineEdit.EchoMode.Normal, nombre_actual
        )
        if not ok:
            return

        nuevo_nombre = nuevo_nombre.strip()
        if not nuevo_nombre:
            QMessageBox.warning(self, t("ren_empty_title"), t("ren_empty_msg"))
            return

        for col in range(1, self.tabla_datos.columnCount()):
            if col != indice_columna:
                item_existente = self.tabla_datos.horizontalHeaderItem(col)
                if item_existente and item_existente.text() == nuevo_nombre:
                    QMessageBox.warning(self, t("ren_dup_title"), t("ren_dup_msg", name=nuevo_nombre))
                    return

        self.guardar_estado_deshacer()
        self.tabla_datos.horizontalHeaderItem(indice_columna).setText(nuevo_nombre)
        self._proyecto_modificado = True

        if self.resultados_cineticos:
            QMessageBox.information(self, t("ren_ok_title"), t("ren_ok_msg"))

    def exportar_reporte_pdf(self):
        if not self.resultados_cineticos:
            QMessageBox.warning(self, t("pdf_no_data_title"), t("pdf_no_data_msg"))
            return

        ruta, _ = QFileDialog.getSaveFileName(
            self, t("pdf_save_title"), "Kinetic_Report.pdf", t("pdf_filters")
        )
        if not ruta:
            return

        paquetes_diag = []
        if len(self.resultados_cineticos) > 1:
            if pregunta_si_no(self, t("pdf_ask_diag_title"), t("pdf_ask_diag_msg")):
                nombres_inhibidores = [c["name"] for c in self.resultados_cineticos[1:]]
                dialogo = DialogoConcentracionesInhibidores(nombres_inhibidores, self)
                if not dialogo.exec():
                    return
                concentraciones = dialogo.obtener_valores()
                S_ctrl, v_ctrl = self.resultados_cineticos[0]["S"], self.resultados_cineticos[0]["v"]
                for cond_inh in self.resultados_cineticos[1:]:
                    val = concentraciones[cond_inh["name"]]
                    paquetes_diag.append(
                        {
                            "name": cond_inh["name"],
                            "val": val,
                            "S_pair": np.concatenate((S_ctrl, cond_inh["S"])),
                            "v_pair": np.concatenate((v_ctrl, cond_inh["v"])),
                            "I_pair": np.concatenate(
                                (
                                    np.zeros(len(S_ctrl), dtype=float),
                                    np.full(len(cond_inh["S"]), val, dtype=float),
                                )
                            ),
                        }
                    )

        rb_checked = "mm"
        if self.rb_lb.isChecked():
            rb_checked = "lb"
        elif self.rb_eh.isChecked():
            rb_checked = "eh"
        elif self.rb_hw.isChecked():
            rb_checked = "hw"
        elif self.rb_residuos.isChecked():
            rb_checked = "residuos"

        et_str = self.input_et.text().strip()
        pdf_data = {
            "ruta": ruta,
            "resultados_cineticos": self.resultados_cineticos,
            "tipo_modelo": self.tipo_modelo,
            "ponderacion": self.chk_ponderacion.isChecked(),
            "rb_checked": rb_checked,
            "colores": self.colores,
            "marcadores": self.marcadores,
            "et_texto": et_str if et_str else t("not_provided"),
            "cols_raw": [self.tabla_datos.horizontalHeaderItem(c).text() for c in range(self.tabla_datos.columnCount())],
            "datos_raw": [
                [
                    self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else ""
                    for c in range(self.tabla_datos.columnCount())
                ]
                for r in range(self.tabla_datos.rowCount())
            ],
            "cols_res": [
                self.tabla_resultados.horizontalHeaderItem(c).text().replace(" [", "\n[")
                for c in range(self.tabla_resultados.columnCount())
            ],
            "datos_res": [
                [
                    self.tabla_resultados.item(r, c).text().replace(" [", "\n[")
                    if self.tabla_resultados.item(r, c)
                    else ""
                    for c in range(self.tabla_resultados.columnCount())
                ]
                for r in range(self.tabla_resultados.rowCount())
            ],
            "paquetes_diag": paquetes_diag,
        }

        self.action_exportar_pdf.setEnabled(False)
        setattr(self, "cursor_ocupado", True)
        self.hilo_pdf = WorkerPDF(self.motor_cinetico, pdf_data)
        self.hilo_pdf.exito.connect(self.mostrar_exito_pdf)
        self.hilo_pdf.error.connect(self.mostrar_error_pdf)
        self.hilo_pdf.start()

    def mostrar_exito_pdf(self, ruta):
        self.action_exportar_pdf.setEnabled(True)
        setattr(self, "cursor_ocupado", False)
        QMessageBox.information(self, t("pdf_done_title"), t("pdf_done_msg", path=ruta))

    def mostrar_error_pdf(self, error_msg):
        self.action_exportar_pdf.setEnabled(True)
        setattr(self, "cursor_ocupado", False)
        QMessageBox.critical(self, t("pdf_no_data_title"), t("pdf_err_msg", err=error_msg))

    def importar_proyecto_kcu(self):
        item = self.tabla_datos.item(0, 0)
        if item and item.text().strip():
            if not pregunta_si_no(self, t("open_confirm_title"), t("open_confirm_msg")):
                return

        ruta, _ = QFileDialog.getOpenFileName(self, t("open_dlg_title"), "", t("open_filters"))
        if not ruta:
            return

        try:
            with open(ruta, "r", encoding="utf-8") as f:
                proyecto = json.load(f)

            columnas = proyecto.get("columnas", [])
            datos = proyecto.get("datos", [])
            config = proyecto.get("configuracion", {})

            self.tabla_datos.clear()
            self.tabla_datos.setRowCount(len(datos))
            self.tabla_datos.setColumnCount(len(columnas))
            self.tabla_datos.setHorizontalHeaderLabels(columnas)

            self.tabla_datos.blockSignals(True)
            for r, fila in enumerate(datos):
                for c, val in enumerate(fila):
                    self.tabla_datos.setItem(r, c, QTableWidgetItem(str(val)))
            self.tabla_datos.blockSignals(False)

            self.combo_modelos.blockSignals(True)
            self.chk_ponderacion.blockSignals(True)
            self.combo_modelos.setCurrentIndex(int(config.get("modelo_idx", 0)))
            self.chk_ponderacion.setChecked(bool(config.get("ponderacion", False)))
            self.input_et.setText(str(config.get("et_texto", "")))
            self.combo_modelos.blockSignals(False)
            self.chk_ponderacion.blockSignals(False)

            self.validar_estado_boton_calcular()
            self._proyecto_modificado = False

            if config.get("calculado", False):
                self.ejecutar_calculo()
                QMessageBox.information(self, t("open_restored_title"), t("open_restored_msg"))
            else:
                self.resultados_cineticos.clear()
                self.tabla_resultados.clear()
                self.tabla_resultados.setRowCount(0)
                headers_ini = t("init_res_headers")
                self.tabla_resultados.setColumnCount(len(headers_ini))
                self.tabla_resultados.setHorizontalHeaderLabels(headers_ini)
                self.figura.clf()
                self.ax = self.figura.add_subplot(111)
                self._ajustar_proporciones_figura()
                self.canvas.draw()
                QMessageBox.information(self, t("open_loaded_title"), t("open_loaded_msg"))

        except Exception as e:
            QMessageBox.critical(self, t("open_err_title"), t("open_err_msg", err=str(e)))

    def closeEvent(self, event):
        if self._proyecto_modificado:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setWindowTitle(t("exit_title"))
            msg.setText(t("exit_msg"))
            btn_guardar = msg.addButton(t("btn_save"), QMessageBox.ButtonRole.AcceptRole)
            btn_descartar = msg.addButton(t("btn_discard"), QMessageBox.ButtonRole.DestructiveRole)
            msg.addButton(t("btn_cancel"), QMessageBox.ButtonRole.RejectRole)
            msg.setDefaultButton(btn_guardar)
            msg.exec()

            clic = msg.clickedButton()
            if clic == btn_guardar:
                self.exportar_proyecto_kcu()
                if self._proyecto_modificado:
                    event.ignore()
                else:
                    event.accept()
            elif clic == btn_descartar:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = KineticCU_App()
    ventana.showMaximized()
    sys.exit(app.exec())