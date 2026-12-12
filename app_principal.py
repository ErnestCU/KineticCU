import sys
import os
import re
import io
import time
import ctypes
import textwrap
import json
import traceback

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas

from PyQt6 import uic
from PyQt6.QtCore import Qt, QTimer, QSettings, QRectF
from PyQt6.QtGui import (
    QIcon,
    QAction,
    QActionGroup,
    QShortcut,
    QKeySequence,
    QColor,
    QCursor,
    QImage,
    QPalette,
    QPainter,
    QPen,
    QBrush,
)
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QMenu,
    QMessageBox,
    QAbstractItemView,
    QHeaderView,
    QTableWidgetItem,
    QFileDialog,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QSplitterHandle,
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
from ejemplos_kcu import (
    CATALOGO_EJEMPLOS,
    DialogoCatalogoEjemplos,
    obtener_ejemplo_por_id,
    extraer_concentracion_sugerida,
)
from diagnostico_kcu import (
    WorkerDiagnosticoAvanzado,
    DialogoDiagnosticoAICc,
)
from incertidumbre_kcu import GestorIncertidumbreKCU
from proyectos_kcu import GestorProyectosKCU
from estadistica_kcu import GestorEstadisticaKCU
from inhibicion_global_kcu import GestorInhibicionGlobalKCU
from morrison_kcu import GestorMorrisonKCU
from ayuda_kcu import GestorAyudaKCU


def resource_path(relative_path):
    """Obtiene la ruta correcta tanto en desarrollo como empaquetado con PyInstaller."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

TEXTOS_CTX = {
    "calc_now": ("Calcular ajuste ahora (F5)", "Calculate fit now (F5)"),
    "copy": ("Copiar selección\tCtrl+C", "Copy selection\tCtrl+C"),
    "copy_all_raw": ("Copiar toda la tabla (con encabezados)", "Copy entire table (with headers)"),
    "paste": ("Pegar desde portapapeles\tCtrl+V", "Paste from clipboard\tCtrl+V"),
    "clear_sel": ("Limpiar celdas seleccionadas\tSupr", "Clear selected cells\tDel"),
    "ins_above": ("Insertar fila arriba", "Insert row above"),
    "ins_below": ("Insertar fila abajo", "Insert row below"),
    "clear_row": ("Limpiar fila {r}", "Clear row {r}"),
    "del_row_1": ("Eliminar fila {r}", "Delete row {r}"),
    "del_rows_n": ("Eliminar {n} filas seleccionadas", "Delete {n} selected rows"),
    "sort_s": ("Ordenar filas por c(S) ascendente", "Sort rows by c(S) ascending"),
    "trim_empty": ("Eliminar filas vacías", "Remove empty rows"),
    "add_inh": ("Añadir columna de inhibidor", "Add inhibitor column"),
    "ren_col": ("Renombrar condición «{name}»...", "Rename condition '{name}'..."),
    "clear_col": ("Limpiar datos de «{name}»", "Clear data in '{name}'"),
    "del_col": ("Eliminar columna «{name}»", "Delete column '{name}'"),
    "del_col_prot": ("Eliminar columna «{name}» (protegida)", "Delete column '{name}' (protected)"),
    "warn_del_ctrl_t": ("Confirmar eliminación de Control", "Confirm Control Column Deletion"),
    "warn_del_ctrl_m": (
        "La columna «{name}» actúa como referencia Control ([I] = 0) para el diagnóstico AICc.\n\n"
        "Si la elimina, la siguiente columna pasará a ser el Control. ¿Desea continuar?",
        "Column '{name}' serves as the uninhibited Control ([I] = 0) reference for AICc diagnosis.\n\n"
        "If deleted, the next column will become the Control. Continue?",
    ),
    "undo": ("Deshacer\tCtrl+Z", "Undo\tCtrl+Z"),
    "redo": ("Rehacer\tCtrl+Y", "Redo\tCtrl+Y"),
    "res_copy_cell": ("Copiar selección\tCtrl+C", "Copy selection\tCtrl+C"),
    "res_copy_row": ("Copiar fila «{name}» (con encabezados)", "Copy row '{name}' (with headers)"),
    "res_copy_all": ("Copiar toda la tabla de resultados (Excel / Word)", "Copy entire results table (Excel / Word)"),
    "res_export": ("Guardar / Exportar tabla (Excel, CSV, STRENDA)...", "Save / Export table (Excel, CSV, STRENDA)..."),
    "res_pdf": ("Generar Reporte PDF...", "Generate PDF Report..."),
    "plt_copy": ("Copiar gráfica al portapapeles (300 DPI, fondo blanco)", "Copy plot to clipboard (300 DPI, white background)"),
    "plt_export": ("Exportar gráfica en alta resolución (300 DPI)...", "Export high-resolution plot (300 DPI)..."),
    "plt_style": ("Configurar estilo (Color / B&N / Grosor)...", "Configure style (Color / B&W / Line width)..."),
    "plt_views": ("Cambiar tipo de gráfica", "Switch plot type"),
    "plt_reset": ("Restablecer vista / zoom original", "Reset original view / zoom"),
    "msg_copied_table": ("Tabla copiada al portapapeles.", "Table copied to clipboard."),
    "msg_copied_plot": ("Gráfica copiada al portapapeles (300 DPI, fondo blanco).", "Plot copied to clipboard (300 DPI, white background)."),
    "load_example": ("Cargar ejemplo cinético", "Load kinetic example"),
    "browse_examples": ("Explorar catálogo bioquímico...\tCtrl+E", "Browse biochemical catalog...\tCtrl+E"),
    "msg_example_loaded": ("Ejemplo cargado: {name}", "Example loaded: {name}"),
    "confirm_example_t": ("Reemplazar datos actuales", "Replace Current Data"),
    "confirm_example_m": (
        "La tabla contiene cambios sin guardar. ¿Desea reemplazarlos con el ejemplo seleccionado?",
        "The table contains unsaved changes. Replace them with the selected example?",
    ),
}


def tc(clave: str, **kwargs) -> str:
    par = TEXTOS_CTX.get(clave, (clave, clave))
    plantilla = par[0] if GestorIdioma.idioma_actual() == "es" else par[1]
    return plantilla.format(**kwargs) if kwargs else plantilla


TEMAS_UI = {
    "oscuro": {
        "win_bg": "#161A22",
        "panel_bg": "#1E2430",
        "alt_bg": "#232A38",
        "header_bg": "#262F3F",
        "border": "#333F54",
        "text": "#E2E8F0",
        "text_muted": "#8B9BB4",
        "text_disabled": "#5A677D",
        "btn_bg": "#283244",
        "btn_hover": "#323F56",
        "btn_pressed": "#1E2634",
        "accent": "#2563EB",
        "accent_hover": "#3B82F6",
        "accent_pressed": "#1D4ED8",
        "accent_disabled_bg": "#222938",
        "sel_bg": "#2563EB",
        "sel_text": "#FFFFFF",
        "alerta_bg": "#5C1D24",
        "alerta_fg": "#FECACA",
        "nan_bg": "#3B232A",
        "nan_fg": "#FDA4AF",
        "sp_line": "#2D3748",
        "sp_pill": "#64748B",
        "sp_hover_bg": (59, 130, 246, 35),
        "mpl_fig": "#1A202C",
        "mpl_ax": "#1E2533",
        "mpl_text": "#E2E8F0",
        "mpl_muted": "#94A3B8",
        "mpl_ejes": "#94A3B8",
        "mpl_grid": "#334155",
        "mpl_leg": "#232B3B",
        "mpl_alerta": "#F87171",
        "curvas_color": [
            "#60A5FA", "#F87171", "#4ADE80", "#FBBF24",
            "#C084FC", "#FB923C", "#22D3EE", "#F472B6",
        ],
        "curvas_bw": [
            "#F8FAFC", "#CBD5E1", "#94A3B8", "#64748B",
            "#E2E8F0", "#F8FAFC", "#CBD5E1", "#94A3B8",
        ],
    },
    "claro": {
        "win_bg": "#EAEEF4",
        "panel_bg": "#F7F9FC",
        "alt_bg": "#EFF3F8",
        "header_bg": "#E1E7F0",
        "border": "#C5D0DE",
        "text": "#1E293B",
        "text_muted": "#526277",
        "text_disabled": "#94A3B8",
        "btn_bg": "#E2E8F0",
        "btn_hover": "#D5DFEC",
        "btn_pressed": "#CBD5E1",
        "accent": "#2563EB",
        "accent_hover": "#1D4ED8",
        "accent_pressed": "#1E40AF",
        "accent_disabled_bg": "#D8E0EB",
        "sel_bg": "#2563EB",
        "sel_text": "#FFFFFF",
        "alerta_bg": "#FEE2E2",
        "alerta_fg": "#991B1B",
        "nan_bg": "#FFF1F2",
        "nan_fg": "#9F1239",
        "sp_line": "#CBD5E1",
        "sp_pill": "#94A3B8",
        "sp_hover_bg": (37, 99, 235, 24),
        "mpl_fig": "#F4F7FB",
        "mpl_ax": "#FAFBFD",
        "mpl_text": "#1E293B",
        "mpl_muted": "#64748B",
        "mpl_ejes": "#334155",
        "mpl_grid": "#CBD5E1",
        "mpl_leg": "#F8FAFC",
        "mpl_alerta": "#DC2626",
        "curvas_color": [
            "#2563EB", "#DC2626", "#16A34A", "#D97706",
            "#7C3AED", "#92400E", "#0891B2", "#DB2777",
        ],
        "curvas_bw": [
            "black", "dimgray", "gray", "darkgray",
            "silver", "black", "dimgray", "gray",
        ],
    },
    "sepia": {
        "win_bg": "#EAE4D3",
        "panel_bg": "#F5F0E1",
        "alt_bg": "#EFE9D8",
        "header_bg": "#DFD8C5",
        "border": "#C7BEA6",
        "text": "#2B261F",
        "text_muted": "#665E50",
        "text_disabled": "#9C9382",
        "btn_bg": "#E2DAC6",
        "btn_hover": "#D6CEB8",
        "btn_pressed": "#C9C0A8",
        "accent": "#1D5B79",
        "accent_hover": "#164860",
        "accent_pressed": "#10374A",
        "accent_disabled_bg": "#D9D2C0",
        "sel_bg": "#1D5B79",
        "sel_text": "#FFFFFF",
        "alerta_bg": "#F5D0CC",
        "alerta_fg": "#7F1D1D",
        "nan_bg": "#F9E2DF",
        "nan_fg": "#881337",
        "sp_line": "#C7BEA6",
        "sp_pill": "#8C826D",
        "sp_hover_bg": (29, 91, 121, 28),
        "mpl_fig": "#F2EDE0",
        "mpl_ax": "#F8F4E8",
        "mpl_text": "#2B261F",
        "mpl_muted": "#6E6556",
        "mpl_ejes": "#3D362C",
        "mpl_grid": "#CFC7B2",
        "mpl_leg": "#F5F0E1",
        "mpl_alerta": "#B91C1C",
        "curvas_color": [
            "#1D5B79", "#B91C1C", "#15803D", "#B45309",
            "#6D28D9", "#78350F", "#0E7490", "#BE185D",
        ],
        "curvas_bw": [
            "#1C1917", "#44403C", "#78716C", "#A8A29E",
            "#57534E", "#1C1917", "#44403C", "#78716C",
        ],
    },
}

PALETA_PUBLICACION_BLANCA = {
    "mpl_fig": "#FFFFFF",
    "mpl_ax": "#FFFFFF",
    "mpl_text": "#000000",
    "mpl_muted": "#475569",
    "mpl_ejes": "#000000",
    "mpl_grid": "#CBD5E1",
    "mpl_leg": "#FFFFFF",
    "mpl_alerta": "#DC2626",
    "border": "#CBD5E1",
    "curvas_color": [
        "blue", "red", "green", "orange",
        "purple", "brown", "cyan", "magenta",
    ],
    "curvas_bw": [
        "black", "dimgray", "gray", "darkgray",
        "silver", "black", "dimgray", "gray",
    ],
}


def construir_qpalette(p: dict) -> QPalette:
    """Construye una QPalette completa para que todos los diálogos y controles hereden el tema."""
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(p["win_bg"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(p["text"]))
    pal.setColor(QPalette.ColorRole.Base, QColor(p["panel_bg"]))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(p["alt_bg"]))
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(p["panel_bg"]))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor(p["text"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(p["text"]))
    pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(p["text_muted"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(p["btn_bg"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(p["text"]))
    pal.setColor(QPalette.ColorRole.BrightText, QColor("#FFFFFF"))
    pal.setColor(QPalette.ColorRole.Link, QColor(p["accent"]))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(p["sel_bg"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(p["sel_text"]))

    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(p["text_disabled"]))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(p["text_disabled"]))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(p["text_disabled"]))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Base, QColor(p["win_bg"]))
    return pal


def construir_stylesheet(p: dict) -> str:
    """Genera la hoja de estilos comercial respetando los indicadores vectoriales de Fusion."""
    return f"""
        QMainWindow, QDialog {{ background-color: {p["win_bg"]}; color: {p["text"]}; }}
        QMenuBar {{ background-color: {p["header_bg"]}; color: {p["text"]}; border-bottom: 1px solid {p["border"]}; padding: 2px 4px; }}
        QMenuBar::item {{ background: transparent; padding: 4px 10px; border-radius: 4px; }}
        QMenuBar::item:selected {{ background-color: {p["btn_hover"]}; }}
        QMenu {{ background-color: {p["panel_bg"]}; color: {p["text"]}; border: 1px solid {p["border"]}; padding: 4px; }}
        QMenu::item {{ padding: 5px 24px 5px 22px; border-radius: 4px; }}
        QMenu::item:selected {{ background-color: {p["sel_bg"]}; color: {p["sel_text"]}; }}
        QMenu::item:disabled, QMenu::item:disabled:selected {{ color: {p["text_disabled"]}; background-color: transparent; }}
        QMenu::separator {{ height: 1px; background: {p["border"]}; margin: 4px 8px; }}
        QLabel {{ color: {p["text"]}; }}
        QLabel#label {{ font-weight: 600; }}
        QTableWidget {{
            background-color: {p["panel_bg"]}; alternate-background-color: {p["alt_bg"]};
            color: {p["text"]}; gridline-color: {p["border"]};
            border: 1px solid {p["border"]}; border-radius: 6px;
            selection-background-color: {p["sel_bg"]}; selection-color: {p["sel_text"]};
        }}
        QTableWidget:disabled {{ background-color: {p["win_bg"]}; color: {p["text_disabled"]}; }}
        QTableWidget QLineEdit {{ background-color: {p["panel_bg"]}; color: {p["text"]}; border: 1px solid {p["accent"]}; padding: 1px 4px; }}
        QHeaderView::section {{
            background-color: {p["header_bg"]}; color: {p["text"]}; border: none;
            border-right: 1px solid {p["border"]}; border-bottom: 1px solid {p["border"]};
            padding: 5px 6px; font-weight: 600;
        }}
        QTableCornerButton::section {{
            background-color: {p["header_bg"]}; border: none;
            border-right: 1px solid {p["border"]}; border-bottom: 1px solid {p["border"]};
        }}
        QPushButton {{
            background-color: {p["btn_bg"]}; color: {p["text"]};
            border: 1px solid {p["border"]}; border-radius: 5px;
            padding: 5px 12px; min-height: 18px;
        }}
        QPushButton:hover {{ background-color: {p["btn_hover"]}; }}
        QPushButton:pressed {{ background-color: {p["btn_pressed"]}; }}
        QPushButton:disabled {{ background-color: {p["accent_disabled_bg"]}; color: {p["text_disabled"]}; border-color: {p["border"]}; }}
        QPushButton#btn_calcular, QPushButton#btn_diagnostico {{
            background-color: {p["accent"]}; color: #FFFFFF; border: 1px solid {p["accent"]}; font-weight: 600;
        }}
        QPushButton#btn_calcular:hover, QPushButton#btn_diagnostico:hover {{ background-color: {p["accent_hover"]}; border-color: {p["accent_hover"]}; }}
        QPushButton#btn_calcular:pressed, QPushButton#btn_diagnostico:pressed {{ background-color: {p["accent_pressed"]}; }}
        QPushButton#btn_calcular:disabled, QPushButton#btn_diagnostico:disabled {{
            background-color: {p["accent_disabled_bg"]}; color: {p["text_disabled"]}; border: 1px solid {p["border"]}; font-weight: normal;
        }}
        QLineEdit {{ background-color: {p["panel_bg"]}; color: {p["text"]}; border: 1px solid {p["border"]}; border-radius: 5px; padding: 4px 8px; }}
        QLineEdit:focus {{ border: 1px solid {p["accent"]}; }}
        QComboBox {{ background-color: {p["panel_bg"]}; color: {p["text"]}; border: 1px solid {p["border"]}; border-radius: 5px; padding: 4px 8px; }}
        QComboBox:disabled {{ background-color: {p["win_bg"]}; color: {p["text_disabled"]}; }}
        QGroupBox {{ background-color: {p["panel_bg"]}; border: 1px solid {p["border"]}; border-radius: 6px; margin-top: 10px; padding-top: 6px; }}
        QGroupBox::title {{ subcontrol-origin: margin; subcontrol-position: top left; left: 10px; padding: 0 5px; color: {p["text"]}; font-weight: 600; }}
        QGroupBox:disabled, QRadioButton:disabled, QCheckBox:disabled {{ color: {p["text_disabled"]}; }}
        QToolBar {{ background: transparent; border: none; color: {p["text_muted"]}; }}
        QStatusBar {{ background-color: {p["win_bg"]}; color: {p["text_muted"]}; }}
    """


CLAVE_TEMA_SETTINGS = "tema_preferido_v2"


def obtener_tema_preferido() -> str:
    """Devuelve el tema guardado por el usuario ('claro' por defecto en la primera apertura)."""
    settings = QSettings("UniversidadOriente", "KineticCU")
    guardado = settings.value(CLAVE_TEMA_SETTINGS, "claro")
    return guardado if guardado in TEMAS_UI else "claro"


def aplicar_barra_titulo_windows(widget: QWidget, es_oscuro: bool):
    """Sincroniza el color de la barra de título nativa de Windows 10/11 con el tema activo."""
    if sys.platform != "win32" or widget is None:
        return
    try:
        hwnd = int(widget.winId())
        valor = ctypes.c_int(1 if es_oscuro else 0)
        dwmapi = ctypes.windll.dwmapi
        if dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(valor), ctypes.sizeof(valor)) != 0:
            dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(valor), ctypes.sizeof(valor))
    except Exception:
        pass


def transformar_pixmap_splash(ruta_imagen: str, codigo_tema: str):
    """Adapta en memoria el fondo y trazos de la imagen de presentación al tema activo."""
    if not os.path.isfile(ruta_imagen):
        return None
    try:
        qimg = QImage(ruta_imagen)
        if qimg.isNull():
            return None
        qimg = qimg.convertToFormat(QImage.Format.Format_RGBA8888)
        w, h = qimg.width(), qimg.height()
        ptr = qimg.bits()
        ptr.setsize(h * w * 4)
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape((h, w, 4)).copy()

        pal = TEMAS_UI.get(codigo_tema, TEMAS_UI["claro"])
        c_bg = QColor(pal["win_bg"])
        c_fg = QColor(pal["text"])
        bg = np.array([c_bg.redF(), c_bg.greenF(), c_bg.blueF()], dtype=np.float32)
        fg = np.array([c_fg.redF(), c_fg.greenF(), c_fg.blueF()], dtype=np.float32)

        rgb = arr[..., :3].astype(np.float32) / 255.0
        m = np.min(rgb, axis=-1, keepdims=True)
        alpha = np.clip((0.965 - m) / 0.935, 0.0, 1.0)
        denom = np.maximum(alpha, 1e-4)
        c_pure = np.clip(1.0 - (1.0 - rgb) / denom, 0.0, 1.0)

        chroma = np.max(c_pure, axis=-1, keepdims=True) - np.min(c_pure, axis=-1, keepdims=True)
        w_col = np.clip((chroma - 0.10) / 0.25, 0.0, 1.0)

        if codigo_tema == "oscuro":
            c_toned = 0.30 + 0.70 * c_pure
        elif codigo_tema == "sepia":
            escala_sepia = np.array([0.92, 0.88, 0.78], dtype=np.float32)
            c_toned = c_pure * escala_sepia
        else:
            c_toned = c_pure

        ink = (1.0 - w_col) * fg + w_col * c_toned
        out_rgb = (1.0 - alpha) * bg + alpha * ink
        arr[..., :3] = np.clip(np.rint(out_rgb * 255.0), 0, 255).astype(np.uint8)
        arr[..., 3] = 255

        qimg_out = QImage(arr.data, w, h, w * 4, QImage.Format.Format_RGBA8888).copy()
        from PyQt6.QtGui import QPixmap
        return QPixmap.fromImage(qimg_out)
    except Exception:
        from PyQt6.QtGui import QPixmap
        px = QPixmap(ruta_imagen)
        return px if not px.isNull() else None


class ContenedorGraficaProporcional(QWidget):
    """Mantiene la gráfica en proporción científica (~4:3) ajustando ancho y largo juntos."""

    RELACION_ASPECTO = 1.34
    ALTO_EXTRA_CROMA = 38

    def __init__(self, widget_interno: QWidget, parent=None):
        super().__init__(parent)
        self._interno = widget_interno
        self._interno.setParent(self)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(260, 235)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        W = max(10, self.width())
        H = max(10, self.height())

        w_obj = W
        h_obj = int(round(w_obj / self.RELACION_ASPECTO)) + self.ALTO_EXTRA_CROMA
        if h_obj > H:
            h_obj = H
            w_obj = min(W, int(round(max(40, h_obj - self.ALTO_EXTRA_CROMA) * 1.44)))

        x = (W - w_obj) // 2
        y = (H - h_obj) // 2
        self._interno.setGeometry(x, y, w_obj, h_obj)

class _MangoSplitter(QSplitterHandle):
    """Barra divisoria arrastrable adaptable al tema activo y con doble clic para restablecer."""

    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self._hover = False
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.SplitHCursor)

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            sp = self.splitter()
            if hasattr(sp, "restablecer_proporcion"):
                sp.restablecer_proporcion()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def paintEvent(self, event):
        sp = self.splitter()
        pal = getattr(sp, "paleta_tema", TEMAS_UI["oscuro"])

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0

        if self._hover:
            r, g, b, a = pal["sp_hover_bg"]
            painter.fillRect(self.rect(), QColor(r, g, b, a))

        color_linea = QColor(pal["accent_hover"]) if self._hover else QColor(pal["sp_line"])
        painter.setPen(QPen(color_linea, 1.0))
        painter.drawLine(int(cx), 14, int(cx), max(14, h - 14))

        alto_pill = 46.0
        ancho_pill = 4.0
        rect_pill = QRectF(cx - ancho_pill / 2.0, (h - alto_pill) / 2.0, ancho_pill, alto_pill)
        color_pill = QColor(pal["accent_hover"]) if self._hover else QColor(pal["sp_pill"])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(color_pill))
        painter.drawRoundedRect(rect_pill, 2.0, 2.0)
        painter.end()


class SplitterKinetic(QSplitter):
    """Divisor horizontal suave no colapsable entre el panel de tablas y la gráfica."""

    PROPORCION_DEFECTO = 0.52

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setHandleWidth(14)
        self.setChildrenCollapsible(False)
        self.setOpaqueResize(True)
        self.paleta_tema = TEMAS_UI["oscuro"]
        self._restablecer_cb = None

    def createHandle(self):
        return _MangoSplitter(self.orientation(), self)

    def conectar_restablecimiento(self, callback):
        self._restablecer_cb = callback

    def restablecer_proporcion(self):
        if callable(self._restablecer_cb):
            self._restablecer_cb()

    def actualizar_tema(self, paleta: dict):
        self.paleta_tema = paleta
        if self.count() > 1 and self.handle(1) is not None:
            self.handle(1).update()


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
        self._splitter_inicializado = False
        self._exportando_imagen = False
        self._settings_ui = QSettings("UniversidadOriente", "KineticCU")
        self.tema_actual = self._cargar_preferencia_tema()
        self.historial_undo = []
        self.historial_redo = []
        self.motor_cinetico = KineticEngine()
        self.resultados_cineticos = []
        self.colores = list(TEMAS_UI[self.tema_actual]["curvas_color"])
        self.marcadores = ["o", "s", "^", "D", "v", "p", "*", "h"]
        self._dialogo_guia = None
        self._ejemplo_activo_id = None
        self._concentraciones_inh_sugeridas = {}

        if self.tabla_datos.rowCount() < 6:
            self.tabla_datos.setRowCount(6)
        self.tabla_datos.setAlternatingRowColors(True)
        self.tabla_resultados.setAlternatingRowColors(True)
        self.tabla_resultados.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        self.setup_grafica()
        self._construir_layout_principal()
        self._configurar_menu_ejemplos()
        self._configurar_menu_tema()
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

        self._configurar_menus_contextuales()
        self.alternar_estado_controles(False)
        self.aplicar_tema(self.tema_actual, guardar=False)
        self.retraducir_interfaz()
        self.gestor_incertidumbre = GestorIncertidumbreKCU(self)
        self.gestor_proyectos = GestorProyectosKCU(self)
        self.gestor_estadistica = GestorEstadisticaKCU(self)
        self.gestor_inhibicion_global = GestorInhibicionGlobalKCU(self)
        self.gestor_morrison = GestorMorrisonKCU(self)
        self.gestor_ayuda = GestorAyudaKCU(self)

    def _cargar_preferencia_tema(self) -> str:
        return obtener_tema_preferido()

    def _obtener_paleta_grafica(self) -> dict:
        if getattr(self, "_exportando_imagen", False):
            return PALETA_PUBLICACION_BLANCA
        return TEMAS_UI.get(self.tema_actual, TEMAS_UI["oscuro"])

    def _configurar_menu_ejemplos(self):
        self.menu_ejemplos = QMenu(self.menuArchivo)
        self.menuArchivo.insertMenu(self.action_guardar, self.menu_ejemplos)

        self.act_explorar_ejemplos = QAction(self)
        self.act_explorar_ejemplos.setShortcut(QKeySequence("Ctrl+E"))
        self.act_explorar_ejemplos.triggered.connect(self.abrir_catalogo_ejemplos)
        self.menu_ejemplos.addAction(self.act_explorar_ejemplos)
        self.menu_ejemplos.addSeparator()

        self.acciones_ejemplos = []
        for ej in CATALOGO_EJEMPLOS:
            act = QAction(self)
            act.setData(ej["id"])
            act.triggered.connect(
                lambda checked=False, eid=ej["id"]: self.cargar_ejemplo_cinetico(eid)
            )
            self.menu_ejemplos.addAction(act)
            self.acciones_ejemplos.append(act)

    def _poblar_submenu_ejemplos_contextual(self, menu_padre: QMenu):
        es_es = GestorIdioma.idioma_actual() == "es"
        sub = menu_padre.addMenu(tc("load_example"))
        act_cat = sub.addAction(tc("browse_examples"))
        act_cat.triggered.connect(self.abrir_catalogo_ejemplos)
        sub.addSeparator()
        for ej in CATALOGO_EJEMPLOS:
            titulo = ej["titulo_es"] if es_es else ej["titulo_en"]
            act = sub.addAction(titulo)
            act.triggered.connect(
                lambda checked=False, eid=ej["id"]: self.cargar_ejemplo_cinetico(eid)
            )

    def abrir_catalogo_ejemplos(self):
        es_es = GestorIdioma.idioma_actual() == "es"
        pal = TEMAS_UI.get(self.tema_actual, TEMAS_UI["claro"])
        dlg = DialogoCatalogoEjemplos(es_es, pal, self.tema_actual == "oscuro", self)
        if dlg.exec():
            eid = dlg.obtener_id_seleccionado()
            if eid:
                self.cargar_ejemplo_cinetico(eid)

    def cargar_ejemplo_cinetico(self, ejemplo_id: str):
        if self._calculando_curvas or self._calculando_diag:
            return
        ej = obtener_ejemplo_por_id(ejemplo_id)
        if ej is None:
            return

        tiene_datos = any(
            self.tabla_datos.item(r, c) and self.tabla_datos.item(r, c).text().strip()
            for r in range(self.tabla_datos.rowCount())
            for c in range(self.tabla_datos.columnCount())
        )
        if tiene_datos and self._proyecto_modificado:
            if not pregunta_si_no(self, tc("confirm_example_t"), tc("confirm_example_m")):
                return

        self.guardar_estado_deshacer()
        es_es = GestorIdioma.idioma_actual() == "es"
        columnas = list(ej["columnas_es"] if es_es else ej["columnas_en"])
        datos = ej["datos"]

        self.combo_modelos.blockSignals(True)
        self.chk_ponderacion.blockSignals(True)
        self.grupo_botones_graficas.blockSignals(True)

        self.tabla_datos.blockSignals(True)
        self.tabla_datos.clear()
        self.tabla_datos.setRowCount(len(datos))
        self.tabla_datos.setColumnCount(len(columnas))
        self.tabla_datos.setHorizontalHeaderLabels(columnas)
        for r, fila in enumerate(datos):
            for c, val in enumerate(fila):
                self.tabla_datos.setItem(r, c, QTableWidgetItem(f"{val:g}" if c == 0 else f"{val:.2f}"))
        self.tabla_datos.blockSignals(False)
        self._ajustar_columnas_tabla_datos()

        self.combo_modelos.setCurrentIndex(int(ej["modelo_idx"]))
        self.chk_ponderacion.setChecked(bool(ej["ponderacion"]))
        self.input_et.setText(str(ej["et_texto"]))
        self.rb_mm.setChecked(True)

        self.combo_modelos.blockSignals(False)
        self.chk_ponderacion.blockSignals(False)
        self.grupo_botones_graficas.blockSignals(False)

        self._ejemplo_activo_id = ej["id"]
        self._concentraciones_inh_sugeridas = dict(ej.get("concentraciones_inh", {}))
        self.validar_estado_boton_calcular()
        self._proyecto_modificado = False

        titulo = ej["titulo_es"] if es_es else ej["titulo_en"]
        self.statusBar().showMessage(tc("msg_example_loaded", name=titulo), 5000)
        self.ejecutar_calculo()

    def _prefijar_dialogo_inhibidores(self, dialogo, nombres_inhibidores: list):
        edits = dialogo.findChildren(QLineEdit)
        if len(edits) == len(nombres_inhibidores):
            for edit, nombre in zip(edits, nombres_inhibidores):
                if not edit.text().strip():
                    sug = extraer_concentracion_sugerida(
                        nombre, self._concentraciones_inh_sugeridas
                    )
                    if sug is not None:
                        edit.setText(f"{sug:g}")

    def _configurar_menu_tema(self):
        self.menuTema = QMenu(self.menubar)
        self.menubar.insertMenu(self.menuHelp.menuAction(), self.menuTema)

        grupo_tema = QActionGroup(self)
        grupo_tema.setExclusive(True)

        self.act_tema_oscuro = QAction(self, checkable=True)
        self.act_tema_claro = QAction(self, checkable=True)
        self.act_tema_sepia = QAction(self, checkable=True)

        for act in (self.act_tema_oscuro, self.act_tema_claro, self.act_tema_sepia):
            grupo_tema.addAction(act)
            self.menuTema.addAction(act)

        self.act_tema_oscuro.triggered.connect(lambda: self.aplicar_tema("oscuro"))
        self.act_tema_claro.triggered.connect(lambda: self.aplicar_tema("claro"))
        self.act_tema_sepia.triggered.connect(lambda: self.aplicar_tema("sepia"))

    def aplicar_tema(self, codigo: str, guardar: bool = True):
        if codigo not in TEMAS_UI:
            codigo = "claro"
        self.tema_actual = codigo
        if guardar:
            self._settings_ui.setValue(CLAVE_TEMA_SETTINGS, codigo)

        if hasattr(self, "act_tema_oscuro"):
            self.act_tema_oscuro.setChecked(codigo == "oscuro")
            self.act_tema_claro.setChecked(codigo == "claro")
            self.act_tema_sepia.setChecked(codigo == "sepia")

        pal = TEMAS_UI[codigo]
        app = QApplication.instance()
        if app is not None:
            app.setStyle("Fusion")
            app.setPalette(construir_qpalette(pal))
            app.setStyleSheet(construir_stylesheet(pal))

        aplicar_barra_titulo_windows(self, codigo == "oscuro")
        if hasattr(self, "splitter_principal"):
            self.splitter_principal.actualizar_tema(pal)

        if self._dialogo_guia is not None:
            self._estilizar_dialogo_guia()

        if self.resultados_cineticos:
            self.llenar_tabla_resultados()
            self.actualizar_grafica()
        else:
            self._reiniciar_lienzo_vacio()

    def _estilizar_dialogo_guia(self):
        if self._dialogo_guia is None:
            return
        self._dialogo_guia.retraducir()
        pal = TEMAS_UI[self.tema_actual]
        self._dialogo_guia.caja_texto.setStyleSheet(
            f"background-color: {pal['panel_bg']}; color: {pal['text']}; "
            f"border: 1px solid {pal['border']}; border-radius: 6px; "
            f"padding: 8px; font-size: 11pt;"
        )
        if self.tema_actual == "oscuro":
            html_actual = self._dialogo_guia.caja_texto.toHtml()
            html_oscuro = re.sub(
                r"background-color:\s*#ffc8c8\s*;",
                f"background-color:{pal['alerta_bg']}; color:{pal['alerta_fg']};",
                html_actual,
                flags=re.IGNORECASE,
            )
            self._dialogo_guia.caja_texto.setHtml(html_oscuro)

    def showEvent(self, event):
        super().showEvent(event)
        aplicar_barra_titulo_windows(self, self.tema_actual == "oscuro")
        if not self._splitter_inicializado:
            self._splitter_inicializado = True
            QTimer.singleShot(0, self._aplicar_proporcion_guardada_splitter)

    def _obtener_ratio_splitter_guardado(self) -> float:
        try:
            val = float(
                self._settings_ui.value(
                    "splitter_ratio", SplitterKinetic.PROPORCION_DEFECTO
                )
            )
            if 0.20 <= val <= 0.80:
                return val
        except (TypeError, ValueError):
            pass
        return SplitterKinetic.PROPORCION_DEFECTO

    def _aplicar_proporcion_guardada_splitter(self):
        self._fijar_ratio_splitter(self._obtener_ratio_splitter_guardado(), guardar=False)

    def _restablecer_splitter_defecto(self):
        self._fijar_ratio_splitter(SplitterKinetic.PROPORCION_DEFECTO, guardar=True)

    def _fijar_ratio_splitter(self, ratio: float, guardar: bool = True):
        if not hasattr(self, "splitter_principal"):
            return
        total = sum(self.splitter_principal.sizes())
        if total <= 0:
            total = max(self.width() - self.splitter_principal.handleWidth(), 1000)
        ancho_izq = int(round(total * ratio))
        ancho_der = max(1, total - ancho_izq)
        self.splitter_principal.blockSignals(True)
        self.splitter_principal.setSizes([ancho_izq, ancho_der])
        self.splitter_principal.setStretchFactor(0, max(1, int(round(ratio * 1000))))
        self.splitter_principal.setStretchFactor(1, max(1, int(round((1.0 - ratio) * 1000))))
        self.splitter_principal.blockSignals(False)
        if guardar:
            self._settings_ui.setValue("splitter_ratio", round(ratio, 4))
        self._ajustar_proporciones_figura()
        self.canvas.draw_idle()

    def _al_mover_splitter(self, pos: int, index: int):
        tamanos = self.splitter_principal.sizes()
        total = sum(tamanos)
        if total > 0:
            ratio = max(0.20, min(0.80, tamanos[0] / total))
            self.splitter_principal.setStretchFactor(0, max(1, int(round(ratio * 1000))))
            self.splitter_principal.setStretchFactor(1, max(1, int(round((1.0 - ratio) * 1000))))
            self._settings_ui.setValue("splitter_ratio", round(ratio, 4))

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
        es_es = GestorIdioma.idioma_actual() == "es"

        self.setWindowTitle(t("win_title"))
        self.menuArchivo.setTitle(t("menu_file"))
        self.menuEdit.setTitle(t("menu_edit"))
        self.menuTema.setTitle("Tema" if es_es else "Theme")
        self.menuIdioma.setTitle(t("menu_lang"))
        self.menuHelp.setTitle(t("menu_help"))

        self.act_tema_oscuro.setText(
            "Oscuro (Descanso Visual)" if es_es else "Dark (Eye Comfort)"
        )
        self.act_tema_claro.setText(
            "Claro Suave (Laboratorio)" if es_es else "Soft Light (Laboratory)"
        )
        self.act_tema_sepia.setText(
            "Sepia Cálido (Filtro Luz Azul)" if es_es else "Warm Sepia (Low Blue Light)"
        )

        self.action_nuevo.setText(t("act_new"))
        self.action_abrir.setText(t("act_open"))
        self.action_importar.setText(t("act_import"))
        if hasattr(self, "menu_ejemplos"):
            self.menu_ejemplos.setTitle(tc("load_example"))
            self.act_explorar_ejemplos.setText(tc("browse_examples"))
            for act, ej in zip(self.acciones_ejemplos, CATALOGO_EJEMPLOS):
                act.setText(ej["titulo_es"] if es_es else ej["titulo_en"])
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

        if hasattr(self, "splitter_principal") and self.splitter_principal.count() > 1:
            mango = self.splitter_principal.handle(1)
            if mango is not None:
                mango.setToolTip(
                    "Arrastre para ajustar el tamaño de los paneles (doble clic para restablecer)"
                    if es_es
                    else "Drag to resize panels (double-click to reset)"
                )

        self._retraducir_tablas()

        if self.resultados_cineticos:
            self.actualizar_grafica()
        else:
            self._reiniciar_lienzo_vacio()

        if self._dialogo_guia is not None:
            self._estilizar_dialogo_guia()

    def _retraducir_tablas(self):
        patron_defecto = re.compile(r"^v\((?:Inhibitor|Inhibidor)\s+(\d+)\)$")
        prefijo = t("inh_col_prefix")
        mapa_ejemplo = {}
        if self._ejemplo_activo_id:
            ej = obtener_ejemplo_por_id(self._ejemplo_activo_id)
            if ej:
                es_es = GestorIdioma.idioma_actual() == "es"
                origen = ej["columnas_en"] if es_es else ej["columnas_es"]
                destino = ej["columnas_es"] if es_es else ej["columnas_en"]
                mapa_ejemplo = dict(zip(origen, destino))

        for col in range(1, self.tabla_datos.columnCount()):
            h_item = self.tabla_datos.horizontalHeaderItem(col)
            if h_item:
                txt_h = h_item.text().strip()
                if txt_h in mapa_ejemplo:
                    h_item.setText(mapa_ejemplo[txt_h])
                else:
                    m = patron_defecto.match(txt_h)
                    if m:
                        h_item.setText(f"v({prefijo} {m.group(1)})")

        if self.resultados_cineticos:
            for cond in self.resultados_cineticos:
                txt_c = cond.get("name", "").strip()
                if txt_c in mapa_ejemplo:
                    cond["name"] = mapa_ejemplo[txt_c]
                else:
                    m = patron_defecto.match(txt_c)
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

        self.figura = Figure(figsize=(4.40, 3.30), dpi=100)
        self.canvas = FigureCanvas(self.figura)
        self.ax = self.figura.add_subplot(111)
        self._tiene_advertencia_grafica = False
        self._titulo_raw = ""
        self._texto_central_parrafos = None
        self._artista_texto_central = None
        self._texto_adv_raw = None
        self._artista_adv = None

        self.canvas.mpl_connect("resize_event", self._ajustar_proporciones_figura)

        self.toolbar = ToolbarPersonalizada(self.canvas, self)
        self.toolbar.setMinimumHeight(20)

        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, 1)
        self._reiniciar_lienzo_vacio()

    def _envolver_parrafos_grafica(self, parrafos: list, ax_w_in: float, fsize_max: float = 10.5):
        fsize = min(fsize_max, max(7.6, ax_w_in * 1.95))
        max_chars = max(18, int((0.80 * ax_w_in) / (fsize * 0.60 / 72.0)))
        bloques = [
            textwrap.fill(p, width=max_chars) if p.strip() else ""
            for p in parrafos
        ]
        return "\n".join(bloques), fsize

    def _reiniciar_lienzo_vacio(self):
        if not hasattr(self, "figura"):
            return
        pal = self._obtener_paleta_grafica()
        self._tiene_advertencia_grafica = False
        self._titulo_raw = ""
        self._texto_adv_raw = None
        self._artista_adv = None
        self.figura.clf()
        self.figura.patch.set_facecolor(pal["mpl_fig"])
        self.ax = self.figura.add_subplot(111)
        self.ax.set_facecolor(pal["mpl_ax"])
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        for lado in ("top", "right", "bottom", "left"):
            self.ax.spines[lado].set_color(pal["border"])
            self.ax.spines[lado].set_linewidth(1.0)

        es_es = GestorIdioma.idioma_actual() == "es"
        self._texto_central_parrafos = (
            [
                "KineticCU v2.0",
                "",
                "Ingrese al menos 3 pares válidos ([S] > 0, v > 0) y presione «Calcular» (F5) para visualizar el ajuste.",
            ]
            if es_es
            else [
                "KineticCU v2.0",
                "",
                "Enter at least 3 valid pairs ([S] > 0, v > 0) and press 'Calculate' (F5) to display the curve fit.",
            ]
        )
        self._artista_texto_central = self.ax.text(
            0.5, 0.5, "",
            ha="center", va="center", transform=self.ax.transAxes,
            color=pal["mpl_muted"], fontsize=10.0, linespacing=1.45,
        )
        self._ajustar_proporciones_figura()
        if hasattr(self, "canvas"):
            self.canvas.draw_idle()

    def _aplicar_estilo_tema_ejes(self):
        pal = self._obtener_paleta_grafica()
        self.figura.patch.set_facecolor(pal["mpl_fig"])
        self.ax.set_facecolor(pal["mpl_ax"])
        for lado in ("left", "bottom"):
            if self.ax.spines[lado].get_edgecolor() != (0.0, 0.0, 0.0, 0.0):
                self.ax.spines[lado].set_color(pal["mpl_ejes"])
        self.ax.tick_params(axis="both", colors=pal["mpl_text"], which="both")
        self.ax.title.set_color(pal["mpl_text"])
        self.ax.xaxis.label.set_color(pal["mpl_text"])
        self.ax.yaxis.label.set_color(pal["mpl_text"])
        self.ax.grid(True, linestyle="--", color=pal["mpl_grid"], alpha=0.55)

    def _ajustar_proporciones_figura(self, event=None):
        if not hasattr(self, "figura") or not hasattr(self, "ax"):
            return

        w_in_raw, h_in_raw = self.figura.get_size_inches()
        w_in = max(float(w_in_raw), 1.6)
        h_in = max(float(h_in_raw), 1.4)

        resultados = getattr(self, "resultados_cineticos", None)
        curvas_activas = [c for c in resultados if not c.get("failed", False)] if resultados else []

        if not curvas_activas:
            self._tiene_advertencia_grafica = False
            left_f = min(0.10, max(0.04, 0.24 / w_in))
            right_f = 1.0 - left_f
            top_f = 1.0 - min(0.10, max(0.04, 0.20 / h_in))
            bot_f = min(0.10, max(0.04, 0.20 / h_in))
            self.figura.subplots_adjust(left=left_f, right=right_f, bottom=bot_f, top=top_f)
            if getattr(self, "_artista_texto_central", None) is not None and self._texto_central_parrafos:
                ax_w_in = max(1.4, w_in * (right_f - left_f))
                txt_env, fsize = self._envolver_parrafos_grafica(self._texto_central_parrafos, ax_w_in)
                self._artista_texto_central.set_text(txt_env)
                self._artista_texto_central.set_fontsize(fsize)
            return

        exportando = bool(getattr(self, "_exportando_imagen", False))
        pal = self._obtener_paleta_grafica()

        # Escala tipográfica continua según ancho y alto reales del lienzo
        escala = min(w_in / 4.5, h_in / 3.3)
        escala = max(0.62, min(1.0, escala))

        f_titulo = max(7.8, 11.0 * escala)
        f_adv = max(6.4, 8.8 * escala)
        f_label = max(7.2, 10.0 * escala)
        f_tick = max(6.5, 9.0 * escala)
        f_leg = max(6.3, 8.0 * escala)

        tiene_adv = bool(getattr(self, "_tiene_advertencia_grafica", False) and self._texto_adv_raw)
        es_residuos = bool(hasattr(self, "rb_residuos") and self.rb_residuos.isChecked())

        # Márgenes laterales y centro visual simétrico sobre toda la tarjeta
        left_pt = (44.0 if es_residuos else 34.0) * (0.65 + 0.35 * escala) + 6.0
        right_pt = 12.0 + 6.0 * escala
        left_f = min(0.24, max(0.07, (left_pt / 72.0) / w_in))
        right_f = 1.0 - min(0.09, max(0.03, (right_pt / 72.0) / w_in))
        x_center_ax = 0.5 if exportando else (0.5 - left_f) / max(0.20, right_f - left_f)

        # Ancho útil de encabezado (título + advertencia roja) y cálculo exacto en puntos
        hdr_w_in = max(1.5, (w_in * (right_f - left_f)) if exportando else (w_in * 0.90))

        if tiene_adv and getattr(self, "_artista_adv", None) is not None:
            max_chars_adv = max(18, int(hdr_w_in / (f_adv * 0.61 / 72.0)))
            txt_adv = textwrap.fill(self._texto_adv_raw.strip(), width=max_chars_adv)
            n_lin_adv = txt_adv.count("\n") + 1
            gap_ax_adv_pt = 4.0
            h_adv_pt = n_lin_adv * (f_adv * 1.25)
            self._artista_adv.xy = (x_center_ax, 1.0)
            self._artista_adv.set_position((0, gap_ax_adv_pt))
            self._artista_adv.set_text(txt_adv)
            self._artista_adv.set_fontsize(f_adv)
        else:
            gap_ax_adv_pt = 0.0
            h_adv_pt = 0.0

        titulo_base = getattr(self, "_titulo_raw", "") or self.ax.get_title().replace("\n", " ")
        max_chars_tit = max(16, int(hdr_w_in / (f_titulo * 0.65 / 72.0)))
        txt_titulo = textwrap.fill(titulo_base.strip(), width=max_chars_tit) if titulo_base else ""
        n_lin_tit = (txt_titulo.count("\n") + 1) if txt_titulo else 1
        desc_tit_pt = (n_lin_tit - 1) * (f_titulo * 1.26) + 0.28 * f_titulo

        if tiene_adv:
            gap_adv_tit_pt = 4.5 + 1.5 * escala
            pad_titulo_pt = gap_ax_adv_pt + h_adv_pt + gap_adv_tit_pt + desc_tit_pt
        else:
            pad_titulo_pt = 6.0 + 3.0 * escala + desc_tit_pt

        self.ax.set_title(
            txt_titulo,
            fontsize=f_titulo,
            fontweight="bold",
            color=pal["mpl_text"],
            x=x_center_ax,
            pad=pad_titulo_pt,
        )

        top_needed_pt = pad_titulo_pt + 0.90 * f_titulo + 5.5
        top_frac = min(0.45, max(0.08, (top_needed_pt / 72.0) / h_in))

        # Ejes, marcas y marcadores adaptados al tamaño actual
        pad_lbl = 2.0 + 2.5 * escala
        self.ax.xaxis.label.set_fontsize(f_label)
        self.ax.yaxis.label.set_fontsize(f_label)
        self.ax.xaxis.labelpad = pad_lbl
        self.ax.yaxis.labelpad = pad_lbl + (2.0 if es_residuos else 0.0)
        self.ax.tick_params(axis="both", labelsize=f_tick, pad=2.0 + 1.5 * escala)

        ms_base = float(getattr(self, "_markersize_plot", 6))
        ms_eff = ms_base if exportando else ms_base * (0.72 + 0.28 * escala)
        for linea in self.ax.get_lines():
            if linea.get_marker() not in (None, "None", "", " "):
                linea.set_markersize(ms_eff)

        # Leyenda inferior centrada en la tarjeta con columnas dinámicas sin recorte
        handles, labels = self.ax.get_legend_handles_labels()
        n_curvas = len(handles)
        gap_x_leg_pt = f_tick * 1.42 + f_label * 1.38 + pad_lbl + 6.0

        if n_curvas > 0:
            compacto = w_in < 4.0
            h_len = 1.25 if compacto else 1.8
            h_pad = 0.40 if compacto else 0.65
            c_spc = 0.85 if compacto else 1.4
            b_pad = 0.30 if compacto else 0.40
            l_spc = 0.28 if compacto else 0.42

            leg_w_in = max(1.5, (w_in * (right_f - left_f)) if exportando else (w_in * 0.91))
            max_lbl_1col = max(16, int((leg_w_in - 0.35) / (f_leg * 0.62 / 72.0)))
            labels_mostrar = [
                (lbl[: max_lbl_1col - 1] + "…") if len(lbl) > max_lbl_1col else lbl
                for lbl in labels
            ]
            max_len = max((len(lbl) for lbl in labels_mostrar), default=8)
            ancho_col_in = (f_leg / 72.0) * (max_len * 0.63 + h_len + h_pad + 0.4)
            esp_col_in = (f_leg / 72.0) * c_spc
            borde_in = (f_leg / 72.0) * (2.0 * b_pad + 0.5)

            if n_curvas >= 3 and (3 * ancho_col_in + 2 * esp_col_in + borde_in) <= leg_w_in:
                ncol = 3
            elif n_curvas >= 2 and (2 * ancho_col_in + esp_col_in + borde_in) <= leg_w_in:
                ncol = 2
            else:
                ncol = 1

            n_filas = (n_curvas + ncol - 1) // ncol
            h_leg_pt = n_filas * f_leg * (1.08 + l_spc) + f_leg * (2.0 * b_pad) + 3.5
            bot_needed_pt = gap_x_leg_pt + h_leg_pt + 5.0
        else:
            bot_needed_pt = gap_x_leg_pt

        bot_frac = min(0.46, max(0.11, (bot_needed_pt / 72.0) / h_in))
        top_f = 1.0 - top_frac
        bot_f = min(bot_frac, max(0.11, top_f - 0.25))

        self.figura.subplots_adjust(left=left_f, right=right_f, bottom=bot_f, top=top_f)

        if n_curvas > 0:
            axes_h_in = max(h_in * (top_f - bot_f), 0.35)
            anchor_y = -(gap_x_leg_pt / 72.0) / axes_h_in
            self.ax.legend(
                handles,
                labels_mostrar,
                loc="upper center",
                bbox_to_anchor=(x_center_ax, anchor_y),
                fancybox=True,
                shadow=False,
                ncol=ncol,
                fontsize=f_leg,
                handlelength=h_len,
                handletextpad=h_pad,
                columnspacing=c_spc,
                borderpad=b_pad,
                labelspacing=l_spc,
                facecolor=pal["mpl_leg"],
                edgecolor=pal["border"],
                labelcolor=pal["mpl_text"],
            )

    def _ajustar_columnas_tabla_datos(self):
        hh = self.tabla_datos.horizontalHeader()
        hh.setStretchLastSection(False)
        if self.tabla_datos.columnCount() <= 6:
            hh.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        else:
            hh.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
            hh.setDefaultSectionSize(140)

    def _construir_layout_principal(self):
        cw = self.centralwidget

        panel_izq = QWidget(cw)
        l_izq = QVBoxLayout(panel_izq)
        l_izq.setContentsMargins(20, 16, 8, 12)
        l_izq.setSpacing(0)

        l_izq.addWidget(self.label, 0, Qt.AlignmentFlag.AlignHCenter)
        l_izq.addSpacing(8)

        self.tabla_datos.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabla_datos.setMinimumHeight(150)
        self._ajustar_columnas_tabla_datos()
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
        self.input_et.setFixedWidth(210)
        fila_inputs.addWidget(self.input_et)
        fila_inputs.addWidget(self.chk_ponderacion)
        fila_inputs.addStretch()
        l_izq.addLayout(fila_inputs)
        l_izq.addSpacing(14)

        self.combo_modelos.setFixedWidth(265)
        l_izq.addWidget(self.combo_modelos)
        l_izq.addSpacing(8)

        self.tabla_resultados.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabla_resultados.setMinimumHeight(150)
        hh_res = self.tabla_resultados.horizontalHeader()
        hh_res.setStretchLastSection(False)
        hh_res.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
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
        l_der.setContentsMargins(8, 12, 20, 12)
        l_der.setSpacing(12)

        self.contenedor_grafica = ContenedorGraficaProporcional(self.widget_grafico, panel_der)
        l_der.addWidget(self.contenedor_grafica, 1)

        self.groupBox.setMinimumWidth(155)
        gb1 = QVBoxLayout(self.groupBox)
        gb1.setContentsMargins(10, 6, 10, 6)
        gb1.setSpacing(4)
        gb1.addWidget(self.rb_mm)
        gb1.addWidget(self.rb_residuos)

        self.groupBox_2.setMinimumWidth(160)
        gb2 = QVBoxLayout(self.groupBox_2)
        gb2.setContentsMargins(10, 6, 10, 8)
        gb2.setSpacing(4)
        gb2.addWidget(self.rb_lb)
        gb2.addWidget(self.rb_eh)
        gb2.addWidget(self.rb_hw)

        fila_gb = QHBoxLayout()
        fila_gb.setContentsMargins(0, 0, 0, 0)
        fila_gb.setSpacing(10)
        fila_gb.addStretch()
        fila_gb.addWidget(self.groupBox)
        fila_gb.addWidget(self.groupBox_2)
        fila_gb.addStretch()
        l_der.addLayout(fila_gb)

        panel_izq.setMinimumWidth(415)
        panel_der.setMinimumWidth(345)
        panel_izq.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        panel_der.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.splitter_principal = SplitterKinetic(cw)
        self.splitter_principal.addWidget(panel_izq)
        self.splitter_principal.addWidget(panel_der)
        self.splitter_principal.setStretchFactor(0, 52)
        self.splitter_principal.setStretchFactor(1, 48)
        self.splitter_principal.setSizes([5200, 4800])
        self.splitter_principal.splitterMoved.connect(self._al_mover_splitter)
        self.splitter_principal.conectar_restablecimiento(self._restablecer_splitter_defecto)

        main = QHBoxLayout(cw)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        main.addWidget(self.splitter_principal)

    def ejecutar_diagnostico_global(self):
        if len(self.resultados_cineticos) < 2:
            QMessageBox.warning(self, t("diag_missing_title"), t("diag_missing_msg"))
            return

        cond_control = self.resultados_cineticos[0]
        info_control = {
            "name": cond_control["name"],
            "S": cond_control["S"],
            "v": cond_control["v"],
        }

        nombres_inhibidores = [cond_inh["name"] for cond_inh in self.resultados_cineticos[1:]]
        dialogo = DialogoConcentracionesInhibidores(nombres_inhibidores, self)
        self._prefijar_dialogo_inhibidores(dialogo, nombres_inhibidores)
        if not dialogo.exec():
            return

        concentraciones = dialogo.obtener_valores()
        lista_inhibidores = []
        for cond_inh in self.resultados_cineticos[1:]:
            nombre_inh = cond_inh["name"]
            lista_inhibidores.append(
                {
                    "name": nombre_inh,
                    "I_val": float(concentraciones[nombre_inh]),
                    "S": cond_inh["S"],
                    "v": cond_inh["v"],
                }
            )

        self._calculando_diag = True
        self.btn_diagnostico.setEnabled(False)
        self.btn_diagnostico.setText(t("btn_calculating"))

        usar_ponderacion = self.chk_ponderacion.isChecked()
        self.hilo_diag = WorkerDiagnosticoAvanzado(
            self.motor_cinetico, info_control, lista_inhibidores, usar_ponderacion
        )
        self.hilo_diag.exito.connect(self.mostrar_resultado_diagnostico)
        self.hilo_diag.error.connect(self.mostrar_error_diagnostico)
        self.hilo_diag.start()

    def mostrar_resultado_diagnostico(self, datos_diag):
        self._calculando_diag = False
        self.btn_diagnostico.setEnabled(True)
        self.btn_diagnostico.setText(t("btn_diag"))

        es_es = GestorIdioma.idioma_actual() == "es"
        es_oscuro = self.tema_actual == "oscuro"
        pal = TEMAS_UI.get(self.tema_actual, TEMAS_UI["claro"])
        dlg = DialogoDiagnosticoAICc(
            datos_diag,
            es_es=es_es,
            paleta=pal,
            paleta_blanca=PALETA_PUBLICACION_BLANCA,
            es_oscuro=es_oscuro,
            parent=self,
        )
        dlg.exec()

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
            self._reiniciar_lienzo_vacio()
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

        pal = TEMAS_UI[self.tema_actual]
        color_alerta_bg = QColor(pal["alerta_bg"])
        color_alerta_fg = QColor(pal["alerta_fg"])
        color_nan_bg = QColor(pal["nan_bg"])
        color_nan_fg = QColor(pal["nan_fg"])

        def _item_nan(texto="—"):
            it = QTableWidgetItem(texto)
            it.setBackground(color_nan_bg)
            it.setForeground(color_nan_fg)
            return it

        for fila, cond in enumerate(self.resultados_cineticos):
            if cond.get("failed", False):
                row_data = [cond["name"]] + [t("row_failed")] * (len(headers) - 1)
                for col, texto in enumerate(row_data):
                    item = QTableWidgetItem(texto)
                    item.setBackground(color_alerta_bg)
                    item.setForeground(color_alerta_fg)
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
                        item.setBackground(color_alerta_bg)
                        item.setForeground(color_alerta_fg)
                if item.text():
                    item.setToolTip(item.text())
                self.tabla_resultados.setItem(fila, col, item)

        hh_res = self.tabla_resultados.horizontalHeader()
        hh_res.setStretchLastSection(False)
        hh_res.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def actualizar_grafica(self):
        if not self.resultados_cineticos:
            self._reiniciar_lienzo_vacio()
            return

        pal_mpl = self._obtener_paleta_grafica()
        self.figura.clf()
        self.figura.patch.set_facecolor(pal_mpl["mpl_fig"])
        self.ax = self.figura.add_subplot(111)
        self.ax.set_facecolor(pal_mpl["mpl_ax"])
        self._tiene_advertencia_grafica = False
        self._titulo_raw = ""
        self._texto_central_parrafos = None
        self._artista_texto_central = None
        self._texto_adv_raw = None
        self._artista_adv = None

        modo = getattr(self, "modo_grafico", "color")
        grosor = getattr(self, "grosor_linea", 2.0)

        if modo == "bw":
            self.colores = list(pal_mpl["curvas_bw"])
        else:
            self.colores = list(pal_mpl["curvas_color"])

        self._grosor_plot = grosor
        self._markersize_plot = 6 if grosor < 2.5 else 8

        curvas_activas = [cond for cond in self.resultados_cineticos if not cond.get("failed", False)]
        if not curvas_activas:
            self.ax.set_xticks([])
            self.ax.set_yticks([])
            for lado in ("top", "right", "bottom", "left"):
                self.ax.spines[lado].set_color(pal_mpl["border"])
            self._texto_central_parrafos = [t("plot_no_curves")]
            self._artista_texto_central = self.ax.text(
                0.5, 0.5, "",
                ha="center", va="center", transform=self.ax.transAxes, color=pal_mpl["mpl_alerta"],
            )
            self._ajustar_proporciones_figura()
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

        self._titulo_raw = self.ax.get_title()
        self._aplicar_estilo_tema_ejes()
        self._ajustar_proporciones_figura()
        self.canvas.draw()

    def _agregar_advertencia_roja(self, texto_advertencia):
        pal_mpl = self._obtener_paleta_grafica()
        self._tiene_advertencia_grafica = True
        self._texto_adv_raw = texto_advertencia
        if getattr(self, "_artista_adv", None) is not None:
            self._artista_adv.set_text(texto_advertencia)
            self._artista_adv.set_color(pal_mpl["mpl_alerta"])
        else:
            self._artista_adv = self.ax.annotate(
                texto_advertencia,
                xy=(0.5, 1.0),
                xycoords="axes fraction",
                xytext=(0, 4.0),
                textcoords="offset points",
                ha="center",
                va="bottom",
                color=pal_mpl["mpl_alerta"],
                fontsize=8.5,
                linespacing=1.18,
                annotation_clip=False,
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
        pal_mpl = self._obtener_paleta_grafica()
        self.ax.set_title(t("plot_title_res"), fontsize=11, fontweight="bold")
        self.ax.set_xlabel(t("axis_s"), fontsize=10)
        self.ax.set_ylabel(t("axis_res"), fontsize=10, labelpad=6)
        self.ax.axhline(0, color=pal_mpl["mpl_ejes"], linestyle="--", linewidth=1.1)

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
            self.ax.plot(S_filtrado, residuos, "-", color=color, alpha=0.35, linewidth=lw)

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
        self._ajustar_columnas_tabla_datos()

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
                        val_sug = extraer_concentracion_sugerida(
                            cond_inh["name"], self._concentraciones_inh_sugeridas
                        ) or 1.0
                        val, ok = QInputDialog.getDouble(
                            self, t("ask_inh_val_title"), t("ask_inh_val_msg", name=cond_inh["name"]),
                            val_sug, 0.0001, 100000.0, 4,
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

        tiene_datos = any(
            self.tabla_datos.item(r, c) and self.tabla_datos.item(r, c).text().strip()
            for r in range(self.tabla_datos.rowCount())
            for c in range(self.tabla_datos.columnCount())
        )
        if tiene_datos:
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
            self._ajustar_columnas_tabla_datos()

            self.tabla_datos.blockSignals(True)
            for r in range(df.shape[0]):
                for c in range(df.shape[1]):
                    valor = df.iloc[r, c]
                    texto_celda = "" if pd.isna(valor) else str(valor)
                    self.tabla_datos.setItem(r, c, QTableWidgetItem(texto_celda))
            self.tabla_datos.blockSignals(False)

            self._ejemplo_activo_id = None
            self._concentraciones_inh_sugeridas.clear()
            self.resultados_cineticos.clear()
            self._reiniciar_lienzo_vacio()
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
                w_prev, h_prev = self.figura.get_size_inches()
                self._exportando_imagen = True
                try:
                    if w_prev < 5.6 or h_prev < 4.2:
                        self.figura.set_size_inches(6.2, 4.6, forward=False)
                    self.actualizar_grafica()
                    self.figura.savefig(ruta, dpi=300, bbox_inches="tight", facecolor="white")
                finally:
                    self._exportando_imagen = False
                    self.figura.set_size_inches(w_prev, h_prev, forward=False)
                    self.actualizar_grafica()
                QMessageBox.information(self, t("img_ok_title"), t("img_ok_msg", path=ruta))
            except Exception as e:
                QMessageBox.critical(self, t("img_err_title"), t("img_err_msg", err=str(e)))
        ruta, _ = QFileDialog.getSaveFileName(self, t("img_dlg_title"), "Kinetic_Plot", t("img_filters"))
        if ruta:
            try:
                self._exportando_imagen = True
                try:
                    self.actualizar_grafica()
                    self.figura.savefig(ruta, dpi=300, bbox_inches="tight", facecolor="white")
                finally:
                    self._exportando_imagen = False
                    self.actualizar_grafica()
                QMessageBox.information(self, t("img_ok_title"), t("img_ok_msg", path=ruta))
            except Exception as e:
                QMessageBox.critical(self, t("img_err_title"), t("img_err_msg", err=str(e)))

    def nuevo_proyecto(self):
        if not pregunta_si_no(self, t("new_title"), t("new_msg")):
            return False

        self.combo_modelos.blockSignals(True)
        self.chk_ponderacion.blockSignals(True)
        self.grupo_botones_graficas.blockSignals(True)

        self.tabla_datos.clear()
        self.tabla_datos.setColumnCount(2)
        self.tabla_datos.setRowCount(6)
        self.tabla_datos.setHorizontalHeaderLabels(["c(S)", "v(Control)"])
        self._ajustar_columnas_tabla_datos()

        self.resultados_cineticos.clear()
        self.tabla_resultados.clear()
        self.tabla_resultados.setRowCount(0)
        headers_ini = t("init_res_headers")
        self.tabla_resultados.setColumnCount(len(headers_ini))
        self.tabla_resultados.setHorizontalHeaderLabels(headers_ini)

        self._reiniciar_lienzo_vacio()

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
        self._ejemplo_activo_id = None
        self._concentraciones_inh_sugeridas.clear()
        self._proyecto_modificado = False
        return True

    def guardar_estado_deshacer(self):
        if len(self.historial_undo) > 30:
            self.historial_undo.pop(0)
        self.historial_undo.append(self._capturar_snapshot_tabla())
        self.historial_redo.clear()

    def _configurar_menus_contextuales(self):
        self._ultimo_menu_ts = 0.0

        for w in (self.tabla_datos, self.tabla_datos.viewport()):
            w.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            w.customContextMenuRequested.connect(self._menu_contextual_tabla_datos)

        hh_datos = self.tabla_datos.horizontalHeader()
        hh_datos.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hh_datos.customContextMenuRequested.connect(self._menu_contextual_header_horizontal)

        vh_datos = self.tabla_datos.verticalHeader()
        vh_datos.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        vh_datos.customContextMenuRequested.connect(self._menu_contextual_header_vertical)

        for w in (self.tabla_resultados, self.tabla_resultados.viewport(), self.tabla_resultados.horizontalHeader()):
            w.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            w.customContextMenuRequested.connect(self._menu_contextual_tabla_resultados)

        self.canvas.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.canvas.customContextMenuRequested.connect(self._menu_contextual_grafica)

    def _filas_seleccionadas_tabla_datos(self, fila_fallback: int = -1) -> list:
        filas = set()
        for rng in self.tabla_datos.selectedRanges():
            for r in range(rng.topRow(), rng.bottomRow() + 1):
                filas.add(r)
        if not filas and 0 <= fila_fallback < self.tabla_datos.rowCount():
            filas.add(fila_fallback)
        return sorted(filas)

    def _celda_esta_seleccionada(self, tabla, fila: int, col: int) -> bool:
        for rng in tabla.selectedRanges():
            if rng.topRow() <= fila <= rng.bottomRow() and rng.leftColumn() <= col <= rng.rightColumn():
                return True
        return False

    def _construir_menu_datos(self, fila_ref: int, col_ref: int, pos_global):
        menu = QMenu(self)

        if self.btn_calcular.isEnabled():
            act_calc = menu.addAction(tc("calc_now"))
            act_calc.triggered.connect(self.ejecutar_calculo)
            menu.addSeparator()

        tiene_sel = bool(self.tabla_datos.selectedRanges())
        portapapeles_txt = QApplication.clipboard().text().strip()
        tiene_texto_sel = any(
            it.text().strip() for it in self.tabla_datos.selectedItems() if it is not None
        )

        act_copiar = menu.addAction(tc("copy"))
        act_copiar.setEnabled(tiene_sel)
        act_copiar.triggered.connect(self.copiar_seleccion_tabla_datos)

        act_copiar_todo = menu.addAction(tc("copy_all_raw"))
        act_copiar_todo.triggered.connect(lambda: self._copiar_tabla_completa(self.tabla_datos))

        act_pegar = menu.addAction(tc("paste"))
        act_pegar.setEnabled(bool(portapapeles_txt))
        act_pegar.triggered.connect(
            lambda: self.pegar_en_tabla_datos(
                fila_defecto=max(0, fila_ref), col_defecto=max(0, col_ref)
            )
        )

        act_limpiar_sel = menu.addAction(tc("clear_sel"))
        act_limpiar_sel.setEnabled(tiene_texto_sel)
        act_limpiar_sel.triggered.connect(self.limpiar_seleccion_tabla_datos)

        menu.addSeparator()

        fila_ins = fila_ref if 0 <= fila_ref < self.tabla_datos.rowCount() else self.tabla_datos.rowCount()
        act_ins_arriba = menu.addAction(tc("ins_above"))
        act_ins_arriba.triggered.connect(lambda: self.insertar_fila_en(fila_ins))

        pos_abajo = (fila_ref + 1) if 0 <= fila_ref < self.tabla_datos.rowCount() else self.tabla_datos.rowCount()
        act_ins_abajo = menu.addAction(tc("ins_below"))
        act_ins_abajo.triggered.connect(lambda: self.insertar_fila_en(pos_abajo))

        filas_sel = self._filas_seleccionadas_tabla_datos(fila_ref)
        if len(filas_sel) > 1:
            txt_del_fila = tc("del_rows_n", n=len(filas_sel))
        else:
            num_mostrar = (filas_sel[0] + 1) if filas_sel else self.tabla_datos.rowCount()
            txt_del_fila = tc("del_row_1", r=num_mostrar)
        act_del_fila = menu.addAction(txt_del_fila)
        act_del_fila.setEnabled(bool(filas_sel))
        act_del_fila.triggered.connect(lambda: self.eliminar_filas_datos(filas_sel))

        act_ordenar = menu.addAction(tc("sort_s"))
        act_ordenar.triggered.connect(self.ordenar_filas_por_sustrato)

        act_limpiar_vacias = menu.addAction(tc("trim_empty"))
        act_limpiar_vacias.triggered.connect(self.eliminar_filas_vacias)

        menu.addSeparator()

        act_add_inh = menu.addAction(tc("add_inh"))
        act_add_inh.triggered.connect(self.agregar_Inhibitor)

        if 0 <= col_ref < self.tabla_datos.columnCount():
            h_item = self.tabla_datos.horizontalHeaderItem(col_ref)
            nombre_col = h_item.text() if h_item else f"Col {col_ref}"

            act_ren = menu.addAction(tc("ren_col", name=nombre_col))
            act_ren.setEnabled(col_ref >= 1)
            act_ren.triggered.connect(lambda: self.renombrar_condicion(col_ref))

            act_limpiar_col = menu.addAction(tc("clear_col", name=nombre_col))
            act_limpiar_col.triggered.connect(lambda: self.limpiar_columna_datos(col_ref))

            puede_borrar_col = (col_ref >= 1) and (self.tabla_datos.columnCount() > 2)
            txt_del_col = (
                tc("del_col", name=nombre_col)
                if puede_borrar_col
                else tc("del_col_prot", name=nombre_col)
            )
            act_del_col = menu.addAction(txt_del_col)
            act_del_col.setEnabled(puede_borrar_col)
            act_del_col.triggered.connect(lambda: self.eliminar_columna_datos(col_ref))

        menu.addSeparator()

        act_undo = menu.addAction(tc("undo"))
        act_undo.setEnabled(bool(self.historial_undo))
        act_undo.triggered.connect(self.deshacer_tabla_datos)

        act_redo = menu.addAction(tc("redo"))
        act_redo.setEnabled(bool(self.historial_redo))
        act_redo.triggered.connect(self.rehacer_tabla_datos)

        menu.addSeparator()
        self._poblar_submenu_ejemplos_contextual(menu)

        menu.exec(pos_global)

    def _menu_contextual_tabla_datos(self, _pos=None):
        ahora = time.monotonic()
        if ahora - self._ultimo_menu_ts < 0.08:
            return
        self._ultimo_menu_ts = ahora

        pos_global = QCursor.pos()
        pos_vp = self.tabla_datos.viewport().mapFromGlobal(pos_global)
        fila = self.tabla_datos.rowAt(pos_vp.y())
        col = self.tabla_datos.columnAt(pos_vp.x())

        if fila >= 0 and col >= 0 and not self._celda_esta_seleccionada(self.tabla_datos, fila, col):
            self.tabla_datos.setCurrentCell(fila, col)

        if fila < 0:
            fila = self.tabla_datos.currentRow()
            if fila < 0 and self.tabla_datos.rowCount() > 0:
                fila = self.tabla_datos.rowCount() - 1
        if col < 0:
            col = self.tabla_datos.currentColumn()
            if col < 0 and self.tabla_datos.columnCount() > 0:
                col = self.tabla_datos.columnCount() - 1

        self._construir_menu_datos(fila, col, pos_global)

    def _menu_contextual_header_horizontal(self, pos):
        ahora = time.monotonic()
        if ahora - self._ultimo_menu_ts < 0.08:
            return
        self._ultimo_menu_ts = ahora

        col = self.tabla_datos.horizontalHeader().logicalIndexAt(pos)
        if col >= 0:
            self.tabla_datos.selectColumn(col)
        else:
            col = max(0, self.tabla_datos.columnCount() - 1)
        fila = max(0, self.tabla_datos.currentRow())
        self._construir_menu_datos(fila, col, QCursor.pos())

    def _menu_contextual_header_vertical(self, pos):
        ahora = time.monotonic()
        if ahora - self._ultimo_menu_ts < 0.08:
            return
        self._ultimo_menu_ts = ahora

        fila = self.tabla_datos.verticalHeader().logicalIndexAt(pos)
        if fila >= 0:
            self.tabla_datos.selectRow(fila)
        else:
            fila = max(0, self.tabla_datos.rowCount() - 1)
        col = max(0, self.tabla_datos.currentColumn())
        self._construir_menu_datos(fila, col, QCursor.pos())

    def _menu_contextual_tabla_resultados(self, _pos=None):
        ahora = time.monotonic()
        if ahora - self._ultimo_menu_ts < 0.08:
            return
        self._ultimo_menu_ts = ahora

        if not self.resultados_cineticos or self.tabla_resultados.rowCount() == 0:
            return

        pos_global = QCursor.pos()
        pos_vp = self.tabla_resultados.viewport().mapFromGlobal(pos_global)
        fila = self.tabla_resultados.rowAt(pos_vp.y())
        col = self.tabla_resultados.columnAt(pos_vp.x())
        if fila >= 0 and col >= 0 and not self._celda_esta_seleccionada(self.tabla_resultados, fila, col):
            self.tabla_resultados.setCurrentCell(fila, col)
        elif fila < 0 and self.tabla_resultados.currentRow() >= 0:
            fila = self.tabla_resultados.currentRow()

        menu = QMenu(self)

        tiene_sel = bool(self.tabla_resultados.selectedRanges())
        act_celda = menu.addAction(tc("res_copy_cell"))
        act_celda.setEnabled(tiene_sel)
        act_celda.triggered.connect(self.copiar_seleccion_tabla_resultados)

        if 0 <= fila < self.tabla_resultados.rowCount():
            it_nom = self.tabla_resultados.item(fila, 0)
            nom_fila = it_nom.text() if it_nom else f"#{fila + 1}"
            act_fila = menu.addAction(tc("res_copy_row", name=nom_fila))
            act_fila.triggered.connect(lambda: self._copiar_fila_con_headers(self.tabla_resultados, fila))

        act_todo = menu.addAction(tc("res_copy_all"))
        act_todo.triggered.connect(lambda: self._copiar_tabla_completa(self.tabla_resultados))

        menu.addSeparator()

        act_exp = menu.addAction(tc("res_export"))
        act_exp.triggered.connect(self.exportar_proyecto_kcu)

        act_pdf = menu.addAction(tc("res_pdf"))
        act_pdf.triggered.connect(self.exportar_reporte_pdf)

        menu.exec(pos_global)

    def _menu_contextual_grafica(self, pos):
        if getattr(self.toolbar, "mode", ""):
            return

        hay_curvas = bool(self.resultados_cineticos)
        menu = QMenu(self)

        act_copy = menu.addAction(tc("plt_copy"))
        act_copy.setEnabled(hay_curvas)
        act_copy.triggered.connect(self.copiar_grafica_portapapeles)

        act_exp = menu.addAction(tc("plt_export"))
        act_exp.setEnabled(hay_curvas)
        act_exp.triggered.connect(self.exportar_grafica_alta_resolucion)

        act_cfg = menu.addAction(tc("plt_style"))
        act_cfg.setEnabled(hay_curvas)
        act_cfg.triggered.connect(self.abrir_configuracion_grafica)

        if hay_curvas:
            menu.addSeparator()
            sub_vistas = menu.addMenu(tc("plt_views"))
            opciones_rb = [
                (self.rb_mm, t("rb_mm")),
                (self.rb_residuos, t("rb_residuals")),
                (self.rb_lb, t("rb_lb")),
                (self.rb_eh, t("rb_eh")),
                (self.rb_hw, t("rb_hw")),
            ]
            for rb, etiqueta in opciones_rb:
                act_v = sub_vistas.addAction(etiqueta)
                act_v.setCheckable(True)
                act_v.setChecked(rb.isChecked())
                act_v.triggered.connect(
                    lambda checked=False, r=rb: (r.setChecked(True), self.actualizar_grafica())
                )

            menu.addSeparator()
            act_reset = menu.addAction(tc("plt_reset"))
            act_reset.triggered.connect(self.toolbar.home)

        menu.exec(self.canvas.mapToGlobal(pos))

    def copiar_grafica_portapapeles(self):
        if not self.resultados_cineticos:
            return
        buf = io.BytesIO()
        w_prev, h_prev = self.figura.get_size_inches()
        self._exportando_imagen = True
        try:
            if w_prev < 5.6 or h_prev < 4.2:
                self.figura.set_size_inches(6.2, 4.6, forward=False)
            self.actualizar_grafica()
            self.figura.savefig(buf, format="png", dpi=300, bbox_inches="tight", facecolor="white")
        finally:
            self._exportando_imagen = False
            self.figura.set_size_inches(w_prev, h_prev, forward=False)
            self.actualizar_grafica()

        img = QImage.fromData(buf.getvalue(), "PNG")
        if not img.isNull():
            QApplication.clipboard().setImage(img)
            self.statusBar().showMessage(tc("msg_copied_plot"), 4000)
            
    def _copiar_tabla_completa(self, tabla):
        cols = tabla.columnCount()
        filas = tabla.rowCount()
        if cols == 0:
            return
        headers = [
            tabla.horizontalHeaderItem(c).text().replace("\n", " ")
            if tabla.horizontalHeaderItem(c)
            else f"Col {c}"
            for c in range(cols)
        ]
        lineas = ["\t".join(headers)]
        for r in range(filas):
            celdas = [
                tabla.item(r, c).text().replace("\n", " ") if tabla.item(r, c) else ""
                for c in range(cols)
            ]
            if any(x.strip() for x in celdas):
                lineas.append("\t".join(celdas))
        QApplication.clipboard().setText("\n".join(lineas) + "\n")
        self.statusBar().showMessage(tc("msg_copied_table"), 3500)

    def _copiar_fila_con_headers(self, tabla, fila: int):
        cols = tabla.columnCount()
        if not (0 <= fila < tabla.rowCount()) or cols == 0:
            return
        headers = [
            tabla.horizontalHeaderItem(c).text().replace("\n", " ")
            if tabla.horizontalHeaderItem(c)
            else f"Col {c}"
            for c in range(cols)
        ]
        celdas = [
            tabla.item(fila, c).text().replace("\n", " ") if tabla.item(fila, c) else ""
            for c in range(cols)
        ]
        QApplication.clipboard().setText("\t".join(headers) + "\n" + "\t".join(celdas) + "\n")
        self.statusBar().showMessage(tc("msg_copied_table"), 3500)

    def copiar_seleccion_tabla_resultados(self):
        seleccion = self.tabla_resultados.selectedRanges()
        if not seleccion:
            return
        rango = seleccion[0]
        lineas = []
        for r in range(rango.topRow(), rango.bottomRow() + 1):
            fila_txt = [
                self.tabla_resultados.item(r, c).text().replace("\n", " ")
                if self.tabla_resultados.item(r, c)
                else ""
                for c in range(rango.leftColumn(), rango.rightColumn() + 1)
            ]
            lineas.append("\t".join(fila_txt))
        QApplication.clipboard().setText("\n".join(lineas) + "\n")
        self.statusBar().showMessage(tc("msg_copied_table"), 3000)

    def insertar_fila_en(self, indice_fila: int):
        self.guardar_estado_deshacer()
        pos = max(0, min(indice_fila, self.tabla_datos.rowCount()))
        self.tabla_datos.insertRow(pos)
        self.tabla_datos.setCurrentCell(pos, 0)
        self._proyecto_modificado = True

    def limpiar_fila_datos(self, fila: int):
        if not (0 <= fila < self.tabla_datos.rowCount()):
            return
        tiene_algo = any(
            self.tabla_datos.item(fila, c) and self.tabla_datos.item(fila, c).text().strip()
            for c in range(self.tabla_datos.columnCount())
        )
        if not tiene_algo:
            return
        self.guardar_estado_deshacer()
        self.tabla_datos.blockSignals(True)
        for c in range(self.tabla_datos.columnCount()):
            it = self.tabla_datos.item(fila, c)
            if it:
                it.setText("")
        self.tabla_datos.blockSignals(False)
        self.validar_estado_boton_calcular()
        if self.resultados_cineticos:
            self.ejecutar_calculo()

    def eliminar_filas_datos(self, filas: list):
        filas_validas = sorted(
            {r for r in filas if 0 <= r < self.tabla_datos.rowCount()},
            reverse=True,
        )
        if not filas_validas:
            return
        tenia_datos = any(
            self.tabla_datos.item(r, c) and self.tabla_datos.item(r, c).text().strip()
            for r in filas_validas
            for c in range(self.tabla_datos.columnCount())
        )
        self.guardar_estado_deshacer()
        self.tabla_datos.blockSignals(True)
        for r in filas_validas:
            self.tabla_datos.removeRow(r)
        if self.tabla_datos.rowCount() == 0:
            self.tabla_datos.setRowCount(1)
        self.tabla_datos.blockSignals(False)
        self.validar_estado_boton_calcular()
        if tenia_datos and self.resultados_cineticos:
            self.ejecutar_calculo()

    def eliminar_filas_vacias(self):
        vacias = [
            r
            for r in range(self.tabla_datos.rowCount())
            if not any(
                self.tabla_datos.item(r, c) and self.tabla_datos.item(r, c).text().strip()
                for c in range(self.tabla_datos.columnCount())
            )
        ]
        if not vacias:
            return
        if len(vacias) == self.tabla_datos.rowCount() and self.tabla_datos.rowCount() <= 1:
            return
        self.guardar_estado_deshacer()
        self.tabla_datos.blockSignals(True)
        for r in reversed(vacias):
            if self.tabla_datos.rowCount() > 1:
                self.tabla_datos.removeRow(r)
        self.tabla_datos.blockSignals(False)
        self._proyecto_modificado = True

    def ordenar_filas_por_sustrato(self):
        filas_totales = self.tabla_datos.rowCount()
        cols_totales = self.tabla_datos.columnCount()
        con_s = []
        sin_s = []

        for r in range(filas_totales):
            valores_fila = [
                self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else ""
                for c in range(cols_totales)
            ]
            txt_s = valores_fila[0].strip()
            if txt_s:
                try:
                    s_num = float(txt_s.replace(",", "."))
                    con_s.append((s_num, r, valores_fila))
                    continue
                except ValueError:
                    pass
            sin_s.append(valores_fila)

        if len(con_s) < 2:
            return

        con_s.sort(key=lambda item: (item[0], item[1]))
        nuevas_filas = [item[2] for item in con_s] + sin_s

        self.guardar_estado_deshacer()
        self.tabla_datos.blockSignals(True)
        for r, fila_vals in enumerate(nuevas_filas):
            for c, val in enumerate(fila_vals):
                self.tabla_datos.setItem(r, c, QTableWidgetItem(val))
        self.tabla_datos.blockSignals(False)
        self.validar_estado_boton_calcular()

    def limpiar_columna_datos(self, col: int):
        if not (0 <= col < self.tabla_datos.columnCount()):
            return
        tenia_datos = any(
            self.tabla_datos.item(r, col) and self.tabla_datos.item(r, col).text().strip()
            for r in range(self.tabla_datos.rowCount())
        )
        if not tenia_datos:
            return
        self.guardar_estado_deshacer()
        self.tabla_datos.blockSignals(True)
        for r in range(self.tabla_datos.rowCount()):
            it = self.tabla_datos.item(r, col)
            if it:
                it.setText("")
        self.tabla_datos.blockSignals(False)
        self.validar_estado_boton_calcular()
        if self.resultados_cineticos:
            self.ejecutar_calculo()

    def eliminar_columna_datos(self, col: int):
        if col <= 0 or self.tabla_datos.columnCount() <= 2 or col >= self.tabla_datos.columnCount():
            return

        h_item = self.tabla_datos.horizontalHeaderItem(col)
        nombre_col = h_item.text() if h_item else f"Col {col}"

        if col == 1:
            if not pregunta_si_no(
                self, tc("warn_del_ctrl_t"), tc("warn_del_ctrl_m", name=nombre_col)
            ):
                return

        tenia_datos = any(
            self.tabla_datos.item(r, col) and self.tabla_datos.item(r, col).text().strip()
            for r in range(self.tabla_datos.rowCount())
        )
        self.guardar_estado_deshacer()
        self.tabla_datos.removeColumn(col)
        self._ajustar_columnas_tabla_datos()
        self.validar_estado_boton_calcular()
        if tenia_datos and self.resultados_cineticos:
            self.ejecutar_calculo()

    def _capturar_snapshot_tabla(self) -> dict:
        return {
            "filas": self.tabla_datos.rowCount(),
            "cols": self.tabla_datos.columnCount(),
            "datos": [
                [
                    self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else ""
                    for c in range(self.tabla_datos.columnCount())
                ]
                for r in range(self.tabla_datos.rowCount())
            ],
            "headers": [
                self.tabla_datos.horizontalHeaderItem(c).text()
                if self.tabla_datos.horizontalHeaderItem(c)
                else f"Col {c}"
                for c in range(self.tabla_datos.columnCount())
            ],
        }

    def _restaurar_snapshot_tabla(self, snap: dict):
        self.tabla_datos.blockSignals(True)
        self.tabla_datos.setRowCount(snap["filas"])
        self.tabla_datos.setColumnCount(snap["cols"])
        if "headers" in snap:
            self.tabla_datos.setHorizontalHeaderLabels(snap["headers"])
        self._ajustar_columnas_tabla_datos()
        for r, fila in enumerate(snap["datos"]):
            for c, val in enumerate(fila):
                self.tabla_datos.setItem(r, c, QTableWidgetItem(val))
        self.tabla_datos.blockSignals(False)
        self.validar_estado_boton_calcular()
        if self.resultados_cineticos:
            self.ejecutar_calculo()

    def deshacer_tabla_datos(self):
        if not self.historial_undo:
            return
        self.historial_redo.append(self._capturar_snapshot_tabla())
        estado_pasado = self.historial_undo.pop()
        self._restaurar_snapshot_tabla(estado_pasado)

    def rehacer_tabla_datos(self):
        if not self.historial_redo:
            return
        estado_futuro = self.historial_redo.pop()
        if len(self.historial_undo) > 30:
            self.historial_undo.pop(0)
        self.historial_undo.append(self._capturar_snapshot_tabla())
        self._restaurar_snapshot_tabla(estado_futuro)

    def copiar_seleccion_tabla_datos(self):
        seleccion = self.tabla_datos.selectedRanges()
        if not seleccion:
            return
        rango = seleccion[0]
        texto_copiado = ""
        for r in range(rango.topRow(), rango.bottomRow() + 1):
            fila_texto = [
                self.tabla_datos.item(r, c).text() if self.tabla_datos.item(r, c) else ""
                for c in range(rango.leftColumn(), rango.rightColumn() + 1)
            ]
            texto_copiado += "\t".join(fila_texto) + "\n"
        QApplication.clipboard().setText(texto_copiado)

    def pegar_en_tabla_datos(self, fila_defecto: int = 0, col_defecto: int = 0):
        portapapeles = QApplication.clipboard().text()
        if not portapapeles:
            return

        seleccion = self.tabla_datos.selectedRanges()
        if seleccion:
            fila_inicio = seleccion[0].topRow()
            col_inicio = seleccion[0].leftColumn()
        else:
            fila_inicio = max(0, fila_defecto)
            col_inicio = max(0, col_defecto)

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

        self.guardar_estado_deshacer()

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
            c = self.tabla_datos.columnCount()
            self.tabla_datos.insertColumn(c)
            prefijo = t("inh_col_prefix")
            self.tabla_datos.setHorizontalHeaderItem(c, QTableWidgetItem(f"v({prefijo} {c - 1})"))
        self._ajustar_columnas_tabla_datos()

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

    def limpiar_seleccion_tabla_datos(self):
        seleccionados = self.tabla_datos.selectedItems()
        if not seleccionados:
            return
        self.guardar_estado_deshacer()
        self.tabla_datos.blockSignals(True)
        for item in seleccionados:
            item.setText("")
        self.tabla_datos.blockSignals(False)
        self.validar_estado_boton_calcular()

    def keyPressEvent(self, event):
        super().keyPressEvent(event)
        if self.tabla_resultados.hasFocus() and event.matches(QKeySequence.StandardKey.Copy):
            self.copiar_seleccion_tabla_resultados()
            return

        if not self.tabla_datos.hasFocus():
            return

        if event.matches(QKeySequence.StandardKey.Undo):
            self.deshacer_tabla_datos()
        elif event.matches(QKeySequence.StandardKey.Redo):
            self.rehacer_tabla_datos()
        elif event.matches(QKeySequence.StandardKey.Copy):
            self.copiar_seleccion_tabla_datos()
        elif event.matches(QKeySequence.StandardKey.Paste):
            self.pegar_en_tabla_datos()
        elif event.key() == Qt.Key.Key_Delete:
            self.limpiar_seleccion_tabla_datos()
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
        self._estilizar_dialogo_guia()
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
                self._prefijar_dialogo_inhibidores(dialogo, nombres_inhibidores)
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

        colores_pdf = list(
            PALETA_PUBLICACION_BLANCA["curvas_bw"]
            if self.modo_grafico == "bw"
            else PALETA_PUBLICACION_BLANCA["curvas_color"]
        )

        et_str = self.input_et.text().strip()
        pdf_data = {
            "ruta": ruta,
            "resultados_cineticos": self.resultados_cineticos,
            "tipo_modelo": self.tipo_modelo,
            "ponderacion": self.chk_ponderacion.isChecked(),
            "rb_checked": rb_checked,
            "colores": colores_pdf,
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
        tiene_datos = any(
            self.tabla_datos.item(r, c) and self.tabla_datos.item(r, c).text().strip()
            for r in range(self.tabla_datos.rowCount())
            for c in range(self.tabla_datos.columnCount())
        )
        if tiene_datos:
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
            self.tabla_datos.setRowCount(max(len(datos), 6))
            self.tabla_datos.setColumnCount(len(columnas))
            self.tabla_datos.setHorizontalHeaderLabels(columnas)
            self._ajustar_columnas_tabla_datos()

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

            self._ejemplo_activo_id = None
            self._concentraciones_inh_sugeridas.clear()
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
                self._reiniciar_lienzo_vacio()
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