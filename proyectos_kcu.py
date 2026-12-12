import os
import tempfile
import sys
import json
import datetime
import pandas as pd

from PyQt6.QtCore import Qt, QObject, QEvent, QSettings, QTimer
from PyQt6.QtGui import QAction, QColor, QKeySequence
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMenu, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout,
)

MAX_RECIENTES = 10

# =====================================================================
# DICCIONARIO BILINGÜE AUTOCONTENIDO: clave -> (Español, English)
# =====================================================================
TEXTOS_PROJ = {
    "sin_titulo": ("Sin título", "Untitled"),
    "menu_recientes": ("Proyectos Recientes", "Recent Projects"),
    "menu_sin_recientes": ("(Sin proyectos recientes)", "(No recent projects)"),
    "menu_admin_recientes": (
        "🗂 Administrar proyectos recientes…",
        "🗂 Manage Recent Projects…",
    ),
    "menu_limpiar_recientes": (
        "🧹 Limpiar lista de recientes",
        "🧹 Clear Recent List",
    ),
    "act_guardar_rapido": ("Guardar Proyecto (.kcu)", "Save Project (.kcu)"),
    "act_guardar_como": (
        "Guardar como / Exportar (.kcu, Excel, CSV, XML)…",
        "Save As / Export (.kcu, Excel, CSV, XML)…",
    ),
    "act_notas_proyecto": (
        "📝 Notas y metadatos del ensayo…",
        "📝 Assay Notes & Metadata…",
    ),
    "pill_notas": ("📝 Notas", "📝 Notes"),
    "pill_notas_con_datos": ("📝 Notas ✓", "📝 Notes ✓"),
    "tip_pill_notas": (
        "Abrir el cuaderno de notas experimentales y metadatos STRENDA del proyecto (Ctrl+M).",
        "Open experimental lab notes and STRENDA metadata for this project (Ctrl+M).",
    ),
    "pill_archivo_limpio": ("📄 {nom} ✓", "📄 {nom} ✓"),
    "pill_archivo_mod": ("● {nom} (sin guardar)", "● {nom} (unsaved)"),
    "tip_pill_archivo": (
        "Proyecto actual: {ruta}\nClic para administrar proyectos recientes (Ctrl+Shift+O).",
        "Current project: {ruta}\nClick to manage recent projects (Ctrl+Shift+O).",
    ),
    "status_guardado_ok": (
        "✓ Proyecto guardado en '{nom}' ({hora})",
        "✓ Project saved to '{nom}' ({hora})",
    ),
    "status_cargado_ok": (
        "✓ Proyecto cargado: '{nom}'",
        "✓ Project loaded: '{nom}'",
    ),
    "dlg_cambios_tit": ("Cambios sin guardar", "Unsaved Changes"),
    "dlg_cambios_txt": (
        "El proyecto «{nom}» tiene cambios sin guardar.\n¿Desea guardarlos antes de continuar?",
        "Project '{nom}' has unsaved changes.\nDo you want to save them before continuing?",
    ),
    "btn_guardar": ("Guardar", "Save"),
    "btn_descartar": ("No guardar", "Don't Save"),
    "btn_cancelar": ("Cancelar", "Cancel"),
    "dlg_guardar_kcu_tit": ("Guardar Proyecto KineticCU (.kcu)", "Save KineticCU Project (.kcu)"),
    "dlg_abrir_kcu_tit": ("Abrir Proyecto KineticCU (.kcu)", "Open KineticCU Project (.kcu)"),
    "filtro_kcu": ("Proyecto KineticCU (*.kcu)", "KineticCU Project (*.kcu)"),
    "msg_no_existe_tit": ("Archivo no encontrado", "File Not Found"),
    "msg_no_existe_txt": (
        "El archivo ya no existe en la ubicación:\n{ruta}\n\n¿Desea quitarlo de Proyectos Recientes?",
        "The file was not found at:\n{ruta}\n\nRemove it from Recent Projects?",
    ),
    "msg_error_lectura_tit": ("Error al abrir proyecto", "Project Read Error"),
    "msg_error_lectura_txt": (
        "El archivo está dañado o no tiene un formato .kcu válido.\nDetalle: {err}",
        "The file is corrupted or is not a valid .kcu project.\nDetails: {err}",
    ),
    "msg_error_escritura_tit": ("Error al guardar", "Save Error"),
    "msg_error_escritura_txt": (
        "No se pudo guardar el proyecto en disco:\n{err}",
        "Could not write the project file:\n{err}",
    ),
    "msg_recientes_limpiados": (
        "Lista de proyectos recientes vaciada.",
        "Recent projects list cleared.",
    ),
    # Diálogo Gestor de Proyectos Recientes
    "dlg_rec_tit": ("Proyectos Recientes — KineticCU", "Recent Projects — KineticCU"),
    "dlg_rec_cols": (
        ["Proyecto", "Condiciones", "Filas", "Modelo", "Guardado", "Carpeta"],
        ["Project", "Conditions", "Rows", "Model", "Last Saved", "Folder"],
    ),
    "dlg_rec_preview_vacio": (
        "Seleccione un proyecto de la tabla para ver sus notas experimentales y metadatos.",
        "Select a project above to preview its experimental notes and metadata.",
    ),
    "dlg_rec_sin_notas": ("(Sin notas registradas en este proyecto)", "(No lab notes saved in this project)"),
    "dlg_rec_no_disp": ("No encontrado en disco", "Missing on disk"),
    "btn_rec_abrir": ("📂 Abrir seleccionado", "📂 Open Selected"),
    "btn_rec_quitar": ("🗑 Quitar de la lista", "🗑 Remove Entry"),
    "btn_rec_depurar": ("🧹 Quitar inexistentes", "🧹 Prune Missing"),
    "btn_cerrar": ("Cerrar", "Close"),
    "modelos_cortos": (
        ["Michaelis-Menten", "Hill (Alostérico)", "Inh. Sustrato"],
        ["Michaelis-Menten", "Hill (Allosteric)", "Substrate Inh."],
    ),
    # Diálogo Notas y Metadatos del Proyecto
    "dlg_notas_tit": (
        "Notas Experimentales y Metadatos del Proyecto",
        "Experimental Lab Notes & Project Metadata",
    ),
    "dlg_notas_sub": (
        "Esta información se guarda directamente dentro del archivo <b>.kcu</b> del proyecto.",
        "This information is saved directly inside the project's <b>.kcu</b> file.",
    ),
    "lbl_enzima": ("Enzima / Identidad:", "Enzyme / Identity:"),
    "ph_enzima": ("ej. Hexoquinasa (UniProt: P04806, EC 2.7.1.1)", "e.g. Hexokinase (UniProt: P04806, EC 2.7.1.1)"),
    "lbl_temp": ("Temperatura:", "Temperature:"),
    "ph_temp": ("ej. 25 °C (298.15 K)", "e.g. 25 °C (298.15 K)"),
    "lbl_ph": ("pH:", "pH:"),
    "ph_ph": ("ej. 7.4", "e.g. 7.4"),
    "lbl_buffer": ("Tampón / Cofactores:", "Buffer / Cofactors:"),
    "ph_buffer": ("ej. 50 mM Tris-HCl, 10 mM MgCl2", "e.g. 50 mM Tris-HCl, 10 mM MgCl2"),
    "lbl_notas": ("Notas de laboratorio / Observaciones:", "Lab Notes / Observations:"),
    "ph_notas": (
        "Escriba detalles del lote enzimático, diluciones, tiempos de incubación u observaciones…",
        "Record enzyme batch details, dilutions, incubation times, or assay observations…",
    ),
    # Arrastre de archivos
    "drop_import_ok": (
        "Datos importados por arrastre desde '{nom}' ({f} filas × {c} columnas).",
        "Imported data via drag-and-drop from '{nom}' ({f} rows × {c} columnas).",
    ),
    "drop_err_texto": (
        "El archivo arrastrado contiene texto no numérico o valores negativos en el área de datos.",
        "The dropped file contains non-numeric text or negative values in the data area.",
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


def _tr(clave: str, ventana=None, **kwargs):
    """Traduce una clave según el idioma activo."""
    idx = 1 if _detectar_idioma(ventana) == "en" else 0
    par = TEXTOS_PROJ.get(clave)
    val = par[idx] if par is not None else clave
    if kwargs and isinstance(val, str):
        try:
            return val.format(**kwargs)
        except Exception:
            return val
    return val


def _detectar_paleta_ui(ventana=None) -> dict:
    """Obtiene los colores adaptados al tema activo (Oscuro, Claro Suave, Sepia Cálido)."""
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
            "id": "oscuro", "bg_dialog": "#181D27", "bg_alt": "#232A38",
            "bg_bar": "#1E2430", "border": "#333D52", "fg": "#E6ECF5",
            "fg_muted": "#9AA6BC", "btn_bg": "#263246", "btn_hover": "#31425C",
            "pill_ok_bg": "#173B34", "pill_ok_fg": "#6EE7B7",
            "pill_dirty_bg": "#4A3419", "pill_dirty_fg": "#FCD34D",
            "pill_neutral_bg": "#262E3D", "pill_neutral_fg": "#C3CEE0",
            "warn_fg": "#FCA5A5",
        }
    if "sepia" in clave:
        return {
            "id": "sepia_calido", "bg_dialog": "#F6F0E4", "bg_alt": "#FAF6EE",
            "bg_bar": "#EFE6D5", "border": "#CFC0A6", "fg": "#3B3126",
            "fg_muted": "#6E5F4E", "btn_bg": "#E5D8C1", "btn_hover": "#D9C8AB",
            "pill_ok_bg": "#DCEAD9", "pill_ok_fg": "#24592B",
            "pill_dirty_bg": "#F6E3BA", "pill_dirty_fg": "#7A4B0A",
            "pill_neutral_bg": "#E4D8C4", "pill_neutral_fg": "#4E4133",
            "warn_fg": "#991B1B",
        }
    return {
        "id": "claro_suave", "bg_dialog": "#F5F7FA", "bg_alt": "#FFFFFF",
        "bg_bar": "#EEF2F7", "border": "#CBD5E1", "fg": "#1E293B",
        "fg_muted": "#526075", "btn_bg": "#E2E8F0", "btn_hover": "#CBD5E1",
        "pill_ok_bg": "#DCFCE7", "pill_ok_fg": "#166534",
        "pill_dirty_bg": "#FEF3C7", "pill_dirty_fg": "#92400E",
        "pill_neutral_bg": "#E2E8F0", "pill_neutral_fg": "#334155",
        "warn_fg": "#B91C1C",
    }


def _estilo_dialogo_proj(p: dict) -> str:
    """QSS unificado para los diálogos de gestión de proyectos y notas."""
    return f"""
        QDialog {{ background-color: {p['bg_dialog']}; color: {p['fg']}; }}
        QLabel {{ color: {p['fg']}; font-size: 9.5pt; }}
        QLineEdit, QTextEdit {{
            background-color: {p['bg_alt']}; color: {p['fg']};
            border: 1px solid {p['border']}; border-radius: 5px;
            padding: 5px; font-size: 9.5pt;
        }}
        QTableWidget {{
            background-color: {p['bg_alt']}; alternate-background-color: {p['bg_bar']};
            color: {p['fg']}; gridline-color: {p['border']};
            border: 1px solid {p['border']}; border-radius: 5px;
        }}
        QHeaderView::section {{
            background-color: {p['bg_bar']}; color: {p['fg']}; font-weight: bold;
            padding: 5px; border: 1px solid {p['border']};
        }}
        QPushButton {{
            background-color: {p['btn_bg']}; color: {p['fg']};
            border: 1px solid {p['border']}; border-radius: 5px;
            padding: 5px 12px; font-weight: 500;
        }}
        QPushButton:hover {{ background-color: {p['btn_hover']}; }}
    """


def _inspeccionar_resumen_kcu(ruta: str, ventana=None) -> dict:
    """Lee de forma ligera los metadatos de un archivo .kcu para la vista previa."""
    info = {
        "ruta": ruta,
        "nombre": os.path.basename(ruta),
        "carpeta": os.path.dirname(ruta),
        "existe": os.path.isfile(ruta),
        "condiciones": "—",
        "filas": "—",
        "modelo": "—",
        "guardado": "—",
        "notas": "",
        "strenda": {},
    }
    if not info["existe"]:
        info["guardado"] = _tr("dlg_rec_no_disp", ventana)
        return info

    try:
        with open(ruta, "r", encoding="utf-8") as f:
            data = json.load(f)
        cols = data.get("columnas", [])
        datos = data.get("datos", [])
        cfg = data.get("configuracion", {})
        n_cond = max(0, len(cols) - 1)
        nombres_c = ", ".join(cols[1:4])
        if len(cols) > 4:
            nombres_c += "…"
        info["condiciones"] = f"{n_cond} ({nombres_c})" if n_cond > 0 else "0"
        filas_no_vacias = sum(1 for fila in datos if any(str(x).strip() for x in fila))
        info["filas"] = str(filas_no_vacias)

        modelos = _tr("modelos_cortos", ventana)
        m_idx = int(cfg.get("modelo_idx", 0))
        info["modelo"] = modelos[m_idx] if 0 <= m_idx < len(modelos) else modelos[0]

        ts = data.get("guardado_en", "")
        if ts:
            info["guardado"] = ts.replace("T", " ")[:16]
        else:
            mtime = datetime.datetime.fromtimestamp(os.path.getmtime(ruta))
            info["guardado"] = mtime.strftime("%Y-%m-%d %H:%M")

        info["notas"] = str(data.get("notas_proyecto", "") or "").strip()
        info["strenda"] = data.get("metadatos_strenda", {}) or {}
    except Exception:
        pass
    return info


# =====================================================================
# DIÁLOGO 1: CUADERNO DE NOTAS EXPERIMENTALES Y METADATOS (.kcu)
# =====================================================================
class DialogoNotasProyecto(QDialog):
    """Editor de notas de laboratorio y metadatos STRENDA persistidos en .kcu."""

    def __init__(self, ventana, notas_actuales: str, strenda_actual: dict):
        super().__init__(ventana)
        self.ventana = ventana
        self.setWindowTitle(_tr("dlg_notas_tit", ventana))
        self.resize(560, 440)
        p = _detectar_paleta_ui(ventana)
        self.setStyleSheet(_estilo_dialogo_proj(p))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)

        lbl_sub = QLabel(_tr("dlg_notas_sub", ventana))
        lbl_sub.setWordWrap(True)
        lbl_sub.setStyleSheet(f"color: {p['fg_muted']}; font-size: 9pt;")
        layout.addWidget(lbl_sub)

        form = QFormLayout()
        form.setSpacing(8)
        self.in_enzima = QLineEdit(strenda_actual.get("enzima", ""))
        self.in_enzima.setPlaceholderText(_tr("ph_enzima", ventana))
        self.in_temp = QLineEdit(strenda_actual.get("temp", ""))
        self.in_temp.setPlaceholderText(_tr("ph_temp", ventana))
        self.in_ph = QLineEdit(strenda_actual.get("ph", ""))
        self.in_ph.setPlaceholderText(_tr("ph_ph", ventana))
        self.in_buffer = QLineEdit(strenda_actual.get("buffer", ""))
        self.in_buffer.setPlaceholderText(_tr("ph_buffer", ventana))

        form.addRow(_tr("lbl_enzima", ventana), self.in_enzima)
        form.addRow(_tr("lbl_temp", ventana), self.in_temp)
        form.addRow(_tr("lbl_ph", ventana), self.in_ph)
        form.addRow(_tr("lbl_buffer", ventana), self.in_buffer)
        layout.addLayout(form)

        layout.addWidget(QLabel(_tr("lbl_notas", ventana)))
        self.txt_notas = QTextEdit()
        self.txt_notas.setPlaceholderText(_tr("ph_notas", ventana))
        self.txt_notas.setPlainText(notas_actuales or "")
        layout.addWidget(self.txt_notas, 1)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addWidget(botones)

    def obtener_datos(self) -> tuple:
        notas = self.txt_notas.toPlainText().strip()
        strenda = {
            "enzima": self.in_enzima.text().strip(),
            "temp": self.in_temp.text().strip(),
            "ph": self.in_ph.text().strip(),
            "buffer": self.in_buffer.text().strip(),
        }
        return notas, strenda


# =====================================================================
# DIÁLOGO 2: ADMINISTRADOR VISUAL DE PROYECTOS RECIENTES
# =====================================================================
class DialogoProyectosRecientes(QDialog):
    """Explorador interactivo de proyectos recientes con vista previa de notas."""

    def __init__(self, gestor):
        super().__init__(gestor.ventana)
        self.gestor = gestor
        self.ventana = gestor.ventana
        self.ruta_elegida = None
        self._paleta = _detectar_paleta_ui(self.ventana)

        self.setWindowTitle(_tr("dlg_rec_tit", self.ventana))
        self.resize(840, 480)
        self.setStyleSheet(_estilo_dialogo_proj(self._paleta))
        self._construir_ui()
        self._cargar_tabla()

    def _construir_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)

        self.tabla = QTableWidget()
        self.tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabla.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.verticalHeader().setVisible(False)

        cols = _tr("dlg_rec_cols", self.ventana)
        self.tabla.setColumnCount(len(cols))
        self.tabla.setHorizontalHeaderLabels(cols)
        hdr = self.tabla.horizontalHeader()
        hdr.setStretchLastSection(False)
        for c in range(len(cols)):
            modo = (
                QHeaderView.ResizeMode.ResizeToContents
                if c in (2, 4) else QHeaderView.ResizeMode.Stretch
            )
            hdr.setSectionResizeMode(c, modo)

        self.tabla.itemSelectionChanged.connect(self._actualizar_preview)
        self.tabla.cellDoubleClicked.connect(lambda _r, _c: self._abrir_seleccionado())
        layout.addWidget(self.tabla, 1)

        self.txt_preview = QTextEdit()
        self.txt_preview.setReadOnly(True)
        self.txt_preview.setFixedHeight(105)
        self.txt_preview.setPlaceholderText(_tr("dlg_rec_preview_vacio", self.ventana))
        layout.addWidget(self.txt_preview)

        fila_btn = QHBoxLayout()
        self.btn_abrir = QPushButton(_tr("btn_rec_abrir", self.ventana))
        self.btn_quitar = QPushButton(_tr("btn_rec_quitar", self.ventana))
        self.btn_depurar = QPushButton(_tr("btn_rec_depurar", self.ventana))
        btn_cerrar = QPushButton(_tr("btn_cerrar", self.ventana))

        self.btn_abrir.clicked.connect(self._abrir_seleccionado)
        self.btn_quitar.clicked.connect(self._quitar_seleccionado)
        self.btn_depurar.clicked.connect(self._depurar_inexistentes)
        btn_cerrar.clicked.connect(self.reject)

        fila_btn.addWidget(self.btn_abrir)
        fila_btn.addWidget(self.btn_quitar)
        fila_btn.addWidget(self.btn_depurar)
        fila_btn.addStretch(1)
        fila_btn.addWidget(btn_cerrar)
        layout.addLayout(fila_btn)

    def _cargar_tabla(self):
        rutas = self.gestor.obtener_rutas_recientes()
        self._infos = [_inspeccionar_resumen_kcu(r, self.ventana) for r in rutas]
        self.tabla.setRowCount(len(self._infos))
        fg_warn = QColor(self._paleta["warn_fg"])

        for r, inf in enumerate(self._infos):
            textos = [
                inf["nombre"], inf["condiciones"], inf["filas"],
                inf["modelo"], inf["guardado"], inf["carpeta"],
            ]
            for c, t_val in enumerate(textos):
                it = QTableWidgetItem(t_val)
                it.setToolTip(inf["ruta"])
                if c in (2, 3, 4):
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if not inf["existe"]:
                    it.setForeground(fg_warn)
                self.tabla.setItem(r, c, it)

        if self._infos:
            self.tabla.selectRow(0)
        else:
            self.txt_preview.clear()
        self._actualizar_estado_botones()

    def _fila_actual(self) -> int:
        sel = self.tabla.selectionModel().selectedRows()
        return sel[0].row() if sel else -1

    def _actualizar_estado_botones(self):
        idx = self._fila_actual()
        hay_sel = 0 <= idx < len(self._infos)
        self.btn_abrir.setEnabled(hay_sel and self._infos[idx]["existe"])
        self.btn_quitar.setEnabled(hay_sel)
        self.btn_depurar.setEnabled(any(not inf["existe"] for inf in self._infos))

    def _actualizar_preview(self):
        self._actualizar_estado_botones()
        idx = self._fila_actual()
        if not (0 <= idx < len(self._infos)):
            self.txt_preview.clear()
            return

        inf = self._infos[idx]
        partes = [f"<b>{inf['ruta']}</b>"]
        st = inf.get("strenda") or {}
        meta_items = [
            f"{etq}: {st[k]}"
            for k, etq in (("enzima", "Enzyme"), ("temp", "T"), ("ph", "pH"), ("buffer", "Buffer"))
            if st.get(k)
        ]
        if meta_items:
            partes.append(" | ".join(meta_items))
        if inf.get("notas"):
            partes.append(inf["notas"])
        else:
            partes.append(f"<i>{_tr('dlg_rec_sin_notas', self.ventana)}</i>")
        self.txt_preview.setHtml("<br>".join(partes))

    def _abrir_seleccionado(self):
        idx = self._fila_actual()
        if 0 <= idx < len(self._infos) and self._infos[idx]["existe"]:
            self.ruta_elegida = self._infos[idx]["ruta"]
            self.accept()

    def _quitar_seleccionado(self):
        idx = self._fila_actual()
        if 0 <= idx < len(self._infos):
            self.gestor.quitar_ruta_reciente(self._infos[idx]["ruta"])
            self._cargar_tabla()

    def _depurar_inexistentes(self):
        for inf in list(self._infos):
            if not inf["existe"]:
                self.gestor.quitar_ruta_reciente(inf["ruta"])
        self._cargar_tabla()


# =====================================================================
# CONTROLADOR PRINCIPAL DE PROYECTOS (.kcu v2.1 + RECIENTES + TÍTULO)
# =====================================================================
class GestorProyectosKCU(QObject):
    """
    Controlador acoplable en 1 línea al final de KineticCU_App.__init__:
        self.gestor_proyectos = GestorProyectosKCU(self)
    """

    def __init__(self, ventana):
        super().__init__(ventana)
        self.ventana = ventana
        self._settings = QSettings("KineticCU", "ProyectosKCU")
        self.ruta_proyecto_actual = None
        self.notas_proyecto = ""
        self.metadatos_strenda = {"enzima": "", "temp": "", "ph": "", "buffer": ""}

        self._titulo_base = ventana.windowTitle() or "KineticCU v2.0"
        self._actualizando_titulo = False
        self._cargando_proyecto = False

        # Habilitar soporte de arrastrar y soltar archivos (.kcu / .xlsx / .csv)
        ventana.setAcceptDrops(True)

        self._instalar_menus_y_atajos()
        self._instalar_pildoras_statusbar()
        self._conectar_rastreadores_modificacion()
        self._envolver_metodos_proyecto()

        ventana.installEventFilter(self)
        self._conectar_observadores_idioma_tema()
        self.actualizar_indicadores_estado()

    # -----------------------------------------------------------------
    # GESTIÓN DE LISTA PERSISTENTE DE RECIENTES
    # -----------------------------------------------------------------
    def obtener_rutas_recientes(self) -> list:
        val = self._settings.value("rutas_recientes", [])
        if isinstance(val, str):
            lista = [val] if val.strip() else []
        elif isinstance(val, list):
            lista = [str(x) for x in val if str(x).strip()]
        else:
            lista = []
        limpias = []
        vistos = set()
        for r in lista:
            norm = os.path.normcase(os.path.abspath(r))
            if norm not in vistos:
                vistos.add(norm)
                limpias.append(os.path.abspath(r))
        return limpias[:MAX_RECIENTES]

    def registrar_ruta_reciente(self, ruta: str):
        if not ruta:
            return
        ruta_abs = os.path.abspath(ruta)
        norm_nueva = os.path.normcase(ruta_abs)
        actuales = [
            r for r in self.obtener_rutas_recientes()
            if os.path.normcase(r) != norm_nueva
        ]
        actuales.insert(0, ruta_abs)
        self._settings.setValue("rutas_recientes", actuales[:MAX_RECIENTES])
        self._reconstruir_menu_recientes()

    def quitar_ruta_reciente(self, ruta: str):
        norm_q = os.path.normcase(os.path.abspath(ruta))
        nuevas = [
            r for r in self.obtener_rutas_recientes()
            if os.path.normcase(r) != norm_q
        ]
        self._settings.setValue("rutas_recientes", nuevas)
        self._reconstruir_menu_recientes()

    def limpiar_rutas_recientes(self):
        self._settings.setValue("rutas_recientes", [])
        self._reconstruir_menu_recientes()
        sb = getattr(self.ventana, "statusbar", None)
        if sb is not None:
            sb.showMessage(_tr("msg_recientes_limpiados", self.ventana), 4000)

    # -----------------------------------------------------------------
    # MENÚ ARCHIVO, SUBMENÚ RECIENTES Y BARRA DE ESTADO
    # -----------------------------------------------------------------
    def _instalar_menus_y_atajos(self):
        v = self.ventana
        menu_archivo = getattr(v, "menuArchivo", None)

        # Atajos estándar en Nuevo y Abrir si aún no tenían secuencia asignada
        if getattr(v, "action_nuevo", None) is not None and v.action_nuevo.shortcut().isEmpty():
            v.action_nuevo.setShortcut(QKeySequence.StandardKey.New)
        if getattr(v, "action_abrir", None) is not None and v.action_abrir.shortcut().isEmpty():
            v.action_abrir.setShortcut(QKeySequence.StandardKey.Open)

        # Configurar acción Guardar rápido (Ctrl+S) y Guardar como / Exportar (Ctrl+Shift+S)
        if getattr(v, "action_guardar", None) is not None:
            v.action_guardar.setShortcut(QKeySequence.StandardKey.Save)

        self.act_guardar_como = QAction(self)
        self.act_guardar_como.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self.act_guardar_como.triggered.connect(self.guardar_como_o_exportar)

        self.act_notas = QAction(self)
        self.act_notas.setShortcut(QKeySequence("Ctrl+M"))
        self.act_notas.triggered.connect(self.abrir_dialogo_notas)

        self.act_admin_recientes = QAction(self)
        self.act_admin_recientes.setShortcut(QKeySequence("Ctrl+Shift+O"))
        self.act_admin_recientes.triggered.connect(self.abrir_gestor_recientes)

        self.menu_recientes = QMenu(v)

        if menu_archivo is not None:
            ref_importar = getattr(v, "action_importar", None)
            if ref_importar is not None:
                menu_archivo.insertMenu(ref_importar, self.menu_recientes)
            else:
                menu_archivo.addMenu(self.menu_recientes)

            ref_exp_graf = getattr(v, "action_exportar_grafico", None)
            if ref_exp_graf is not None:
                menu_archivo.insertAction(ref_exp_graf, self.act_guardar_como)
                menu_archivo.insertAction(ref_exp_graf, self.act_notas)
            else:
                menu_archivo.addAction(self.act_guardar_como)
                menu_archivo.addAction(self.act_notas)

        # Reconectar acciones de Nuevo, Abrir y Guardar a nuestros flujos enriquecidos
        for nombre_act, slot in (
            ("action_nuevo", self.accion_nuevo_proyecto),
            ("action_abrir", self.abrir_proyecto_dialogo),
            ("action_guardar", self.guardar_proyecto_rapido),
        ):
            act = getattr(v, nombre_act, None)
            if act is not None:
                try:
                    act.triggered.disconnect()
                except TypeError:
                    pass
                act.triggered.connect(slot)

        self._retraducir_menus()

    def _reconstruir_menu_recientes(self):
        v = self.ventana
        self.menu_recientes.clear()
        rutas = self.obtener_rutas_recientes()

        if not rutas:
            act_vacio = self.menu_recientes.addAction(_tr("menu_sin_recientes", v))
            act_vacio.setEnabled(False)
        else:
            for idx, ruta in enumerate(rutas, start=1):
                nom = os.path.basename(ruta)
                carpeta = os.path.dirname(ruta)
                if len(carpeta) > 42:
                    carpeta = "…" + carpeta[-39:]
                etiqueta = f"{idx}. {nom}   —   {carpeta}"
                if not os.path.isfile(ruta):
                    etiqueta += "  [⚠]"
                act = self.menu_recientes.addAction(etiqueta)
                act.setStatusTip(ruta)
                act.setToolTip(ruta)
                act.triggered.connect(lambda _chk=False, r=ruta: self.abrir_proyecto_desde_ruta(r))

        self.menu_recientes.addSeparator()
        self.menu_recientes.addAction(self.act_admin_recientes)
        act_limpiar = self.menu_recientes.addAction(_tr("menu_limpiar_recientes", v))
        act_limpiar.setEnabled(bool(rutas))
        act_limpiar.triggered.connect(self.limpiar_rutas_recientes)

    def _retraducir_menus(self):
        v = self.ventana
        self.menu_recientes.setTitle(_tr("menu_recientes", v))
        if getattr(v, "action_guardar", None) is not None:
            v.action_guardar.setText(_tr("act_guardar_rapido", v))
        self.act_guardar_como.setText(_tr("act_guardar_como", v))
        self.act_notas.setText(_tr("act_notas_proyecto", v))
        self.act_admin_recientes.setText(_tr("menu_admin_recientes", v))
        self._reconstruir_menu_recientes()

    def _instalar_pildoras_statusbar(self):
        sb = getattr(self.ventana, "statusbar", None)
        if sb is None:
            self.btn_estado_archivo = None
            self.btn_notas_sb = None
            return

        self.btn_estado_archivo = QPushButton()
        self.btn_estado_archivo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_estado_archivo.setFlat(True)
        self.btn_estado_archivo.clicked.connect(self.abrir_gestor_recientes)

        self.btn_notas_sb = QPushButton()
        self.btn_notas_sb.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_notas_sb.setFlat(True)
        self.btn_notas_sb.clicked.connect(self.abrir_dialogo_notas)

        sb.addPermanentWidget(self.btn_estado_archivo)
        sb.addPermanentWidget(self.btn_notas_sb)

    # -----------------------------------------------------------------
    # RASTREO DE CAMBIOS (*) Y TÍTULO DINÁMICO DE VENTANA
    # -----------------------------------------------------------------
    def marcar_modificado(self, estado: bool = True):
        if self._cargando_proyecto:
            return
        self.ventana._proyecto_modificado = bool(estado)
        self.actualizar_indicadores_estado()

    def _conectar_rastreadores_modificacion(self):
        v = self.ventana
        v.tabla_datos.itemChanged.connect(lambda _it: self.marcar_modificado(True))
        if getattr(v, "input_et", None) is not None:
            v.input_et.textEdited.connect(lambda _t: self.marcar_modificado(True))
        if getattr(v, "combo_modelos", None) is not None:
            v.combo_modelos.currentIndexChanged.connect(lambda _i: self.marcar_modificado(True))
        if getattr(v, "chk_ponderacion", None) is not None:
            v.chk_ponderacion.toggled.connect(lambda _b: self.marcar_modificado(True))

    def actualizar_indicadores_estado(self):
        v = self.ventana
        mod = bool(getattr(v, "_proyecto_modificado", False))
        nom = (
            os.path.basename(self.ruta_proyecto_actual)
            if self.ruta_proyecto_actual else _tr("sin_titulo", v)
        )
        prefijo = "* " if mod else ""
        nuevo_titulo = f"{prefijo}{nom} — {self._titulo_base}"

        self._actualizando_titulo = True
        try:
            v.setWindowTitle(nuevo_titulo)
        finally:
            self._actualizando_titulo = False

        p = _detectar_paleta_ui(v)
        if self.btn_estado_archivo is not None:
            if mod:
                txt_a = _tr("pill_archivo_mod", v, nom=nom)
                bg, fg = p["pill_dirty_bg"], p["pill_dirty_fg"]
            elif self.ruta_proyecto_actual:
                txt_a = _tr("pill_archivo_limpio", v, nom=nom)
                bg, fg = p["pill_ok_bg"], p["pill_ok_fg"]
            else:
                txt_a = f"📄 {nom}"
                bg, fg = p["pill_neutral_bg"], p["pill_neutral_fg"]

            ruta_tip = self.ruta_proyecto_actual or nom
            self.btn_estado_archivo.setText(txt_a)
            self.btn_estado_archivo.setToolTip(_tr("tip_pill_archivo", v, ruta=ruta_tip))
            self.btn_estado_archivo.setStyleSheet(
                f"QPushButton {{ background-color: {bg}; color: {fg}; "
                f"border: 1px solid {p['border']}; border-radius: 8px; "
                f"padding: 1px 8px; font-size: 8.4pt; font-weight: 600; }}"
            )

        if self.btn_notas_sb is not None:
            tiene_notas = bool(self.notas_proyecto.strip()) or any(
                val.strip() for val in self.metadatos_strenda.values()
            )
            txt_n = _tr("pill_notas_con_datos" if tiene_notas else "pill_notas", v)
            bg_n = p["pill_ok_bg"] if tiene_notas else p["pill_neutral_bg"]
            fg_n = p["pill_ok_fg"] if tiene_notas else p["pill_neutral_fg"]
            self.btn_notas_sb.setText(txt_n)
            self.btn_notas_sb.setToolTip(_tr("tip_pill_notas", v))
            self.btn_notas_sb.setStyleSheet(
                f"QPushButton {{ background-color: {bg_n}; color: {fg_n}; "
                f"border: 1px solid {p['border']}; border-radius: 8px; "
                f"padding: 1px 8px; font-size: 8.4pt; font-weight: 600; }}"
            )

    # -----------------------------------------------------------------
    # SERIALIZACIÓN Y RESTAURACIÓN COMPLETA DE .KCU v2.1
    # -----------------------------------------------------------------
    def _vista_grafica_actual(self) -> str:
        v = self.ventana
        for attr, clave in (("rb_lb", "lb"), ("rb_eh", "eh"), ("rb_hw", "hw"), ("rb_residuos", "residuos")):
            rb = getattr(v, attr, None)
            if rb is not None and rb.isChecked():
                return clave
        return "mm"

    def construir_diccionario_kcu(self) -> dict:
        """Empaqueta el estado completo del proyecto en formato .kcu v2.1 retrocompatible."""
        v = self.ventana
        td = v.tabla_datos
        columnas = [
            td.horizontalHeaderItem(c).text() if td.horizontalHeaderItem(c) else f"Col {c}"
            for c in range(td.columnCount())
        ]
        datos = [
            [
                td.item(r, c).text() if td.item(r, c) else ""
                for c in range(td.columnCount())
            ]
            for r in range(td.rowCount())
        ]

        inc = getattr(v, "gestor_incertidumbre", None)
        cfg_inc = {
            "mostrar_ic95": bool(getattr(inc, "mostrar_ic95", True)),
            "mostrar_barras_error": bool(getattr(inc, "mostrar_barras_error", True)),
            "modo_error": str(getattr(inc, "modo_error", "sd")),
        }

        return {
            "formato": "KineticCU_Project",
            "version_kcu": "2.1",
            "guardado_en": datetime.datetime.now().isoformat(timespec="seconds"),
            "columnas": columnas,
            "datos": datos,
            "notas_proyecto": self.notas_proyecto,
            "metadatos_strenda": dict(self.metadatos_strenda),
            "configuracion": {
                "modelo_idx": v.combo_modelos.currentIndex(),
                "ponderacion": v.chk_ponderacion.isChecked(),
                "et_texto": v.input_et.text().strip(),
                "calculado": len(getattr(v, "resultados_cineticos", [])) > 0,
                "vista_grafica": self._vista_grafica_actual(),
                "modo_grafico": getattr(v, "modo_grafico", "color"),
                "grosor_linea": float(getattr(v, "grosor_linea", 2.0)),
                "incertidumbre": cfg_inc,
            },
        }

    def _escribir_kcu_en_disco(self, ruta: str) -> bool:
        v = self.ventana
        ruta_temporal = None

        try:
            payload = self.construir_diccionario_kcu()
            ruta_destino = os.path.abspath(ruta)
            directorio = os.path.dirname(ruta_destino)

            # Escribir en la misma carpeta que el proyecto.
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=directorio,
                prefix=".kineticcu_",
                suffix=".tmp",
                delete=False,
            ) as archivo:
                ruta_temporal = archivo.name
                json.dump(
                    payload,
                    archivo,
                    indent=2,
                    ensure_ascii=False,
                )

            # El archivo temporal ya está cerrado antes de reemplazar.
            os.replace(ruta_temporal, ruta_destino)
            ruta_temporal = None

            self.ruta_proyecto_actual = ruta_destino
            v._proyecto_modificado = False
            self.registrar_ruta_reciente(self.ruta_proyecto_actual)
            self.actualizar_indicadores_estado()

            sb = getattr(v, "statusbar", None)
            if sb is not None:
                hora = datetime.datetime.now().strftime("%H:%M:%S")
                sb.showMessage(
                    _tr(
                        "status_guardado_ok",
                        v,
                        nom=os.path.basename(ruta),
                        hora=hora,
                    ),
                    5000,
                )
            return True

        except Exception as e:
            QMessageBox.critical(
                v,
                _tr("msg_error_escritura_tit", v),
                _tr("msg_error_escritura_txt", v, err=str(e)),
            )
            return False

        finally:
            if ruta_temporal is not None:
                try:
                    os.remove(ruta_temporal)
                except OSError:
                    pass

    def confirmar_cambios_sin_guardar(self) -> bool:
        """
        Si hay modificaciones pendientes, pregunta Guardar / No guardar / Cancelar.
        Retorna True si es seguro proseguir, o False si el usuario canceló.
        """
        v = self.ventana
        if not getattr(v, "_proyecto_modificado", False):
            return True

        nom = (
            os.path.basename(self.ruta_proyecto_actual)
            if self.ruta_proyecto_actual else _tr("sin_titulo", v)
        )
        caja = QMessageBox(v)
        caja.setIcon(QMessageBox.Icon.Warning)
        caja.setWindowTitle(_tr("dlg_cambios_tit", v))
        caja.setText(_tr("dlg_cambios_txt", v, nom=nom))
        btn_s = caja.addButton(_tr("btn_guardar", v), QMessageBox.ButtonRole.AcceptRole)
        btn_d = caja.addButton(_tr("btn_descartar", v), QMessageBox.ButtonRole.DestructiveRole)
        btn_c = caja.addButton(_tr("btn_cancelar", v), QMessageBox.ButtonRole.RejectRole)
        caja.setDefaultButton(btn_s)
        caja.exec()

        pulsado = caja.clickedButton()
        if pulsado == btn_c or pulsado is None:
            return False
        if pulsado == btn_s:
            return self.guardar_proyecto_rapido()
        return pulsado == btn_d

    def guardar_proyecto_rapido(self) -> bool:
        """Ctrl+S: Guarda directamente sobre el archivo .kcu abierto o pide ruta si es nuevo."""
        if self.ruta_proyecto_actual:
            return self._escribir_kcu_en_disco(self.ruta_proyecto_actual)

        v = self.ventana
        ruta, _ = QFileDialog.getSaveFileName(
            v, _tr("dlg_guardar_kcu_tit", v), "Proyecto_Cinetico.kcu", _tr("filtro_kcu", v)
        )
        if not ruta:
            return False
        if not ruta.lower().endswith(".kcu"):
            ruta += ".kcu"
        return self._escribir_kcu_en_disco(ruta)

    def guardar_como_o_exportar(self):
        """
        Ctrl+Shift+S: Abre el diálogo multi-formato (.kcu, .xlsx, .csv, .xml).
        Si se elige .kcu, guarda el formato enriquecido v2.1 y registra en Recientes;
        para Excel, CSV o XML delega intacto al exportador nativo de KineticCU.
        """
        orig_get_save = QFileDialog.getSaveFileName
        capturado_kcu = {"manejado": False}

        def _interceptar_save(*args, **kwargs):
            ruta, filtro = orig_get_save(*args, **kwargs)
            if ruta and ("kcu" in str(filtro).lower() or ruta.lower().endswith(".kcu")):
                if not ruta.lower().endswith(".kcu"):
                    ruta += ".kcu"
                self._escribir_kcu_en_disco(ruta)
                capturado_kcu["manejado"] = True
                return "", ""
            return ruta, filtro

        QFileDialog.getSaveFileName = _interceptar_save
        try:
            self._orig_exportar_proyecto()
        finally:
            QFileDialog.getSaveFileName = orig_get_save

    def abrir_proyecto_dialogo(self):
        if not self.confirmar_cambios_sin_guardar():
            return
        v = self.ventana
        ruta, _ = QFileDialog.getOpenFileName(
            v, _tr("dlg_abrir_kcu_tit", v), "", _tr("filtro_kcu", v)
        )
        if ruta:
            self.abrir_proyecto_desde_ruta(ruta, confirmar_sin_guardar=False)

    def abrir_proyecto_desde_ruta(self, ruta: str, confirmar_sin_guardar: bool = True) -> bool:
        v = self.ventana
        ruta_abs = os.path.abspath(ruta)
        if not os.path.isfile(ruta_abs):
            resp = QMessageBox.question(
                v,
                _tr("msg_no_existe_tit", v),
                _tr("msg_no_existe_txt", v, ruta=ruta_abs),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if resp == QMessageBox.StandardButton.Yes:
                self.quitar_ruta_reciente(ruta_abs)
            return False

        if confirmar_sin_guardar and not self.confirmar_cambios_sin_guardar():
            return False

        try:
            with open(ruta_abs, "r", encoding="utf-8") as f:
                proyecto = json.load(f)

            if not isinstance(proyecto, dict):
                raise ValueError("El proyecto debe ser un objeto JSON.")

            columnas = proyecto.get("columnas", [])
            datos = proyecto.get("datos", [])

            if (
                not isinstance(columnas, list)
                or len(columnas) < 2
                or not isinstance(datos, list)
            ):
                raise ValueError("Estructura de columnas/datos inválida.")

            if not all(isinstance(fila, list) for fila in datos):
                raise ValueError("Cada fila de datos debe ser una lista.")

            cfg = proyecto.get("configuracion", {}) or {}
            if not isinstance(cfg, dict):
                raise ValueError("La configuración debe ser un objeto.")

            modelo_idx_validado = int(cfg.get("modelo_idx", 0))

            metadatos = proyecto.get("metadatos_strenda") or {}
            if not isinstance(metadatos, dict):
                raise ValueError("Los metadatos deben ser un objeto.")

            preparar_morrison = getattr(
                self,
                "_preparar_carga_morrison",
                None,
            )
            if callable(preparar_morrison):
                preparar_morrison(cfg)

            self._cargando_proyecto = True
            try:
                # 1. Restaurar tabla de datos experimentales
                td = v.tabla_datos
                td.blockSignals(True)
                td.clear()
                td.setRowCount(max(1, len(datos)))
                td.setColumnCount(len(columnas))
                td.setHorizontalHeaderLabels([str(c) for c in columnas])
                for r, fila in enumerate(datos):
                    for c, val in enumerate(fila):
                        if c < len(columnas):
                            td.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))
                td.blockSignals(False)

                if hasattr(v, "historial_undo"):
                    v.historial_undo.clear()
                if hasattr(v, "historial_redo"):
                    v.historial_redo.clear()

                # 2. Restaurar modelo, ponderación WLS y [E]t (corrige omisión histórica)
                v.combo_modelos.blockSignals(True)
                m_idx = modelo_idx_validado
                if 0 <= m_idx < v.combo_modelos.count():
                    v.combo_modelos.setCurrentIndex(m_idx)
                v.combo_modelos.blockSignals(False)

                v.chk_ponderacion.blockSignals(True)
                v.chk_ponderacion.setChecked(bool(cfg.get("ponderacion", False)))
                v.chk_ponderacion.blockSignals(False)

                v.input_et.blockSignals(True)
                v.input_et.setText(str(cfg.get("et_texto", "") or ""))
                v.input_et.blockSignals(False)

                # 3. Restaurar estética y vista gráfica seleccionada
                modo_g = str(cfg.get("modo_grafico", getattr(v, "modo_grafico", "color")))
                if modo_g in ("color", "bw"):
                    v.modo_grafico = modo_g
                if "grosor_linea" in cfg:
                    try:
                        v.grosor_linea = float(cfg["grosor_linea"])
                    except (TypeError, ValueError):
                        pass

                mapa_rb = {
                    "mm": getattr(v, "rb_mm", None),
                    "residuos": getattr(v, "rb_residuos", None),
                    "lb": getattr(v, "rb_lb", None),
                    "eh": getattr(v, "rb_eh", None),
                    "hw": getattr(v, "rb_hw", None),
                }
                rb_dest = mapa_rb.get(str(cfg.get("vista_grafica", "mm")), getattr(v, "rb_mm", None))
                if getattr(v, "grupo_botones_graficas", None) is not None:
                    v.grupo_botones_graficas.blockSignals(True)
                if rb_dest is not None:
                    rb_dest.setChecked(True)
                if getattr(v, "grupo_botones_graficas", None) is not None:
                    v.grupo_botones_graficas.blockSignals(False)

                # 4. Restaurar preferencias de incertidumbre y réplicas si existen
                inc = getattr(v, "gestor_incertidumbre", None)
                cfg_inc = cfg.get("incertidumbre")
                if inc is not None and isinstance(cfg_inc, dict):
                    inc.mostrar_ic95 = bool(cfg_inc.get("mostrar_ic95", inc.mostrar_ic95))
                    inc.mostrar_barras_error = bool(
                        cfg_inc.get("mostrar_barras_error", inc.mostrar_barras_error)
                    )
                    modo_e = str(cfg_inc.get("modo_error", inc.modo_error))
                    if modo_e in ("sd", "sem", "ci95", "superplot"):
                        inc.modo_error = modo_e
                    inc.barra.chk_ic95.blockSignals(True)
                    inc.barra.chk_ic95.setChecked(inc.mostrar_ic95)
                    inc.barra.chk_ic95.blockSignals(False)
                    inc.barra.chk_error.blockSignals(True)
                    inc.barra.chk_error.setChecked(inc.mostrar_barras_error)
                    inc.barra.chk_error.blockSignals(False)
                    idx_me = inc.barra.combo_modo.findData(inc.modo_error)
                    if idx_me >= 0:
                        inc.barra.combo_modo.blockSignals(True)
                        inc.barra.combo_modo.setCurrentIndex(idx_me)
                        inc.barra.combo_modo.blockSignals(False)

                # 5. Restaurar notas experimentales y metadatos STRENDA
                self.notas_proyecto = str(proyecto.get("notas_proyecto", "") or "")
                st_in = proyecto.get("metadatos_strenda") or {}
                self.metadatos_strenda = {
                    k: str(st_in.get(k, "") or "")
                    for k in ("enzima", "temp", "ph", "buffer")
                }

                v.validar_estado_boton_calcular()
            finally:
                self._cargando_proyecto = False

            self.ruta_proyecto_actual = ruta_abs
            v._proyecto_modificado = False
            self.registrar_ruta_reciente(ruta_abs)
            self.actualizar_indicadores_estado()

            if cfg.get("calculado", False) and v.btn_calcular.isEnabled():
                v.ejecutar_calculo()
                hilo = getattr(v, "hilo_calculo", None)
                if hilo is not None and hasattr(hilo, "exito"):
                    hilo.exito.connect(lambda _res: self._asegurar_limpio_tras_carga())
                QTimer.singleShot(150, self._asegurar_limpio_tras_carga)
            else:
                v.resultados_cineticos.clear()
                v.tabla_resultados.clear()
                v.tabla_resultados.setRowCount(0)
                v.tabla_resultados.setColumnCount(0)
                v.figura.clf()
                v.ax = v.figura.add_subplot(111)
                v.canvas.draw()
                v.alternar_estado_controles(False)
                v._proyecto_modificado = False
                self.actualizar_indicadores_estado()

            sb = getattr(v, "statusbar", None)
            if sb is not None:
                sb.showMessage(
                    _tr("status_cargado_ok", v, nom=os.path.basename(ruta_abs)), 5000
                )
            return True

        except Exception as e:
            self._cargando_proyecto = False
            QMessageBox.critical(
                v,
                _tr("msg_error_lectura_tit", v),
                _tr("msg_error_lectura_txt", v, err=str(e)),
            )
            return False

    def _asegurar_limpio_tras_carga(self):
        self.ventana._proyecto_modificado = False
        self.actualizar_indicadores_estado()

    def accion_nuevo_proyecto(self):
        """Flujo mejorado de Nuevo Proyecto con opción de Guardar antes de limpiar."""
        if not self.confirmar_cambios_sin_guardar():
            return

        v = self.ventana
        self._cargando_proyecto = True
        try:
            v.combo_modelos.blockSignals(True)
            v.chk_ponderacion.blockSignals(True)
            if getattr(v, "grupo_botones_graficas", None) is not None:
                v.grupo_botones_graficas.blockSignals(True)

            v.tabla_datos.blockSignals(True)
            v.tabla_datos.clear()
            v.tabla_datos.setColumnCount(2)
            v.tabla_datos.setRowCount(1)
            v.tabla_datos.setHorizontalHeaderLabels(["c(S)", "v(Control)"])
            v.tabla_datos.blockSignals(False)

            if hasattr(v, "historial_undo"):
                v.historial_undo.clear()
            if hasattr(v, "historial_redo"):
                v.historial_redo.clear()

            v.resultados_cineticos.clear()
            v.tabla_resultados.clear()
            v.tabla_resultados.setRowCount(0)
            v.tabla_resultados.setColumnCount(0)

            v.figura.clf()
            v.ax = v.figura.add_subplot(111)
            v.canvas.draw()

            v.input_et.clear()
            v.chk_ponderacion.setChecked(False)
            v.combo_modelos.setCurrentIndex(0)
            v.rb_mm.setChecked(True)
            v.modo_grafico = "color"
            v.grosor_linea = 2.0
            v.alternar_estado_controles(False)
            v.btn_calcular.setEnabled(False)

            v.combo_modelos.blockSignals(False)
            v.chk_ponderacion.blockSignals(False)
            if getattr(v, "grupo_botones_graficas", None) is not None:
                v.grupo_botones_graficas.blockSignals(False)
        finally:
            self._cargando_proyecto = False

        self.ruta_proyecto_actual = None
        self.notas_proyecto = ""
        self.metadatos_strenda = {"enzima": "", "temp": "", "ph": "", "buffer": ""}
        v._proyecto_modificado = False
        self.actualizar_indicadores_estado()
        return True

    def _envolver_metodos_proyecto(self):
        v = self.ventana
        self._orig_exportar_proyecto = v.exportar_proyecto_kcu
        v.importar_proyecto_kcu = self.abrir_proyecto_dialogo

        if hasattr(v, "guardar_estado_deshacer"):
            orig_undo = v.guardar_estado_deshacer

            def _undo_envuelto(*a, **kw):
                r = orig_undo(*a, **kw)
                self.marcar_modificado(True)
                return r

            v.guardar_estado_deshacer = _undo_envuelto

        # Al importar un Excel/CSV nuevo o cargar un ejemplo integrado, desvincular
        # la ruta .kcu previa para que Ctrl+S no sobrescriba el proyecto anterior.
        if hasattr(v, "importar_datos_excel_csv"):
            orig_imp_datos = v.importar_datos_excel_csv

            def _imp_datos_envuelto(*a, **kw):
                snap_headers = [
                    v.tabla_datos.horizontalHeaderItem(c).text()
                    for c in range(v.tabla_datos.columnCount())
                    if v.tabla_datos.horizontalHeaderItem(c)
                ]
                snap_filas = v.tabla_datos.rowCount()
                res = orig_imp_datos(*a, **kw)
                nuevos_headers = [
                    v.tabla_datos.horizontalHeaderItem(c).text()
                    for c in range(v.tabla_datos.columnCount())
                    if v.tabla_datos.horizontalHeaderItem(c)
                ]
                if nuevos_headers != snap_headers or v.tabla_datos.rowCount() != snap_filas:
                    self.ruta_proyecto_actual = None
                    v._proyecto_modificado = True
                    self.actualizar_indicadores_estado()
                return res

            v.importar_datos_excel_csv = _imp_datos_envuelto
            act_imp = getattr(v, "action_importar", None)
            if act_imp is not None:
                try:
                    act_imp.triggered.disconnect()
                except TypeError:
                    pass
                act_imp.triggered.connect(v.importar_datos_excel_csv)

        inc = getattr(v, "gestor_incertidumbre", None)
        if inc is not None and hasattr(inc, "cargar_ejemplo_triplicados"):
            orig_ej_trip = inc.cargar_ejemplo_triplicados

            def _ej_trip_envuelto(*a, **kw):
                r = orig_ej_trip(*a, **kw)
                if getattr(v, "_proyecto_modificado", False):
                    self.ruta_proyecto_actual = None
                    self.actualizar_indicadores_estado()
                return r

            inc.cargar_ejemplo_triplicados = _ej_trip_envuelto
            if hasattr(inc, "act_ejemplo_trip"):
                try:
                    inc.act_ejemplo_trip.triggered.disconnect()
                except TypeError:
                    pass
                inc.act_ejemplo_trip.triggered.connect(inc.cargar_ejemplo_triplicados)

        # Sincronizar metadatos STRENDA del proyecto con DialogoMetadatosSTRENDA al exportar XML
        for mod_name in ("componentes_kcu", "__main__", "app_principal"):
            mod = sys.modules.get(mod_name)
            cls_st = getattr(mod, "DialogoMetadatosSTRENDA", None) if mod else None
            if cls_st is not None and not getattr(cls_st, "_kcu_strenda_sync", False):
                orig_st_init = cls_st.__init__
                cls_st._kcu_strenda_sync = True

                def _crear_st_init(fn_init):
                    def _st_init_envuelto(dlg_self, parent=None, *a, **kw):
                        fn_init(dlg_self, parent, *a, **kw)
                        gp = getattr(parent, "gestor_proyectos", None)
                        if gp is not None:
                            st = gp.metadatos_strenda
                            for attr_in, k_st in (
                                ("input_enzima", "enzima"),
                                ("input_temp", "temp"),
                                ("input_ph", "ph"),
                                ("input_buffer", "buffer"),
                            ):
                                w_in = getattr(dlg_self, attr_in, None)
                                if w_in is not None and st.get(k_st, "").strip():
                                    w_in.setText(st[k_st])
                            dlg_self.accepted.connect(
                                lambda d=dlg_self, g=gp: g.metadatos_strenda.update(d.obtener_datos())
                            )
                    return _st_init_envuelto

                cls_st.__init__ = _crear_st_init(orig_st_init)

    # -----------------------------------------------------------------
    # DIÁLOGOS AUXILIARES (NOTAS Y PROYECTOS RECIENTES)
    # -----------------------------------------------------------------
    def abrir_dialogo_notas(self):
        dlg = DialogoNotasProyecto(
            self.ventana, self.notas_proyecto, self.metadatos_strenda
        )
        if dlg.exec():
            nuevas_notas, nuevo_st = dlg.obtener_datos()
            if nuevas_notas != self.notas_proyecto or nuevo_st != self.metadatos_strenda:
                self.notas_proyecto = nuevas_notas
                self.metadatos_strenda = nuevo_st
                self.marcar_modificado(True)

    def abrir_gestor_recientes(self):
        dlg = DialogoProyectosRecientes(self)
        if dlg.exec() and dlg.ruta_elegida:
            self.abrir_proyecto_desde_ruta(dlg.ruta_elegida)

    # -----------------------------------------------------------------
    # FILTRO DE EVENTOS: CIERRE SEGURO, ARRASTRE Y SINCRONIZACIÓN UI
    # -----------------------------------------------------------------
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

    def sincronizar_idioma_y_tema(self):
        self._retraducir_menus()
        self.actualizar_indicadores_estado()

    def _importar_tabla_arrastrada(self, ruta: str):
        v = self.ventana
        if not self.confirmar_cambios_sin_guardar():
            return
        try:
            df = pd.read_csv(ruta) if ruta.lower().endswith(".csv") else pd.read_excel(ruta)
            if df.shape[1] < 2:
                return
            vacias = df.isna()
            df_num = df.apply(pd.to_numeric, errors="coerce")
            if not df_num.isna().equals(vacias) or (df_num < 0).any().any():
                QMessageBox.critical(v, "KineticCU", _tr("drop_err_texto", v))
                return

            if hasattr(v, "guardar_estado_deshacer"):
                v.guardar_estado_deshacer()

            td = v.tabla_datos
            td.blockSignals(True)
            td.clear()
            td.setRowCount(df_num.shape[0])
            td.setColumnCount(df_num.shape[1])
            td.setHorizontalHeaderLabels([str(c) for c in df_num.columns])
            for r in range(df_num.shape[0]):
                for c in range(df_num.shape[1]):
                    val = df_num.iloc[r, c]
                    td.setItem(r, c, QTableWidgetItem("" if pd.isna(val) else str(val)))
            td.blockSignals(False)

            self.ruta_proyecto_actual = None
            v._proyecto_modificado = True
            v.validar_estado_boton_calcular()
            self.actualizar_indicadores_estado()
            sb = getattr(v, "statusbar", None)
            if sb is not None:
                sb.showMessage(
                    _tr(
                        "drop_import_ok", v,
                        nom=os.path.basename(ruta), f=df_num.shape[0], c=df_num.shape[1],
                    ),
                    5000,
                )
        except Exception as e:
            QMessageBox.critical(v, "KineticCU", str(e))

    def eventFilter(self, obj, event):
        if obj is self.ventana:
            tipo = event.type()

            # Capturar nuevo título base si el gestor de idioma cambia el título
            if tipo == QEvent.Type.WindowTitleChange and not self._actualizando_titulo:
                t_actual = self.ventana.windowTitle()
                if " — " not in t_actual and t_actual.strip():
                    self._titulo_base = t_actual.strip()
                QTimer.singleShot(0, self.actualizar_indicadores_estado)

            elif tipo in (
                QEvent.Type.StyleChange, QEvent.Type.PaletteChange, QEvent.Type.LanguageChange,
            ):
                QTimer.singleShot(15, self.sincronizar_idioma_y_tema)

            # Interceptar cierre de ventana con diálogo bilingüe y guardado directo
            elif tipo == QEvent.Type.Close:
                if getattr(self.ventana, "_proyecto_modificado", False):
                    if not self.confirmar_cambios_sin_guardar():
                        event.ignore()
                        return True
                    self.ventana._proyecto_modificado = False

            # Soporte Drag & Drop de archivos .kcu, .xlsx, .xls y .csv
            elif tipo == QEvent.Type.DragEnter:
                mime = event.mimeData()
                if mime is not None and mime.hasUrls():
                    for url in mime.urls():
                        if url.isLocalFile() and url.toLocalFile().lower().endswith(
                            (".kcu", ".xlsx", ".xls", ".csv")
                        ):
                            event.acceptProposedAction()
                            return True

            elif tipo == QEvent.Type.Drop:
                mime = event.mimeData()
                if mime is not None and mime.hasUrls():
                    for url in mime.urls():
                        if url.isLocalFile():
                            ruta_f = url.toLocalFile()
                            ext = ruta_f.lower()
                            if ext.endswith(".kcu"):
                                self.abrir_proyecto_desde_ruta(ruta_f)
                                event.acceptProposedAction()
                                return True
                            if ext.endswith((".xlsx", ".xls", ".csv")):
                                self._importar_tabla_arrastrada(ruta_f)
                                event.acceptProposedAction()
                                return True

        return super().eventFilter(obj, event)