import sys
import os
import ctypes

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtSignal
from PyQt6.QtGui import (
    QIcon,
    QPainter,
    QBrush,
    QLinearGradient,
    QColor,
)
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QMessageBox,
)


def resource_path(relative_path):
    """Obtiene la ruta correcta tanto en desarrollo como empaquetado con PyInstaller."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


IMAGE_PATH = resource_path("Presentacion_Vent_Princ.jpg")
DURACION_TOTAL_MS = 3600

PASOS_CARGA = [
    (12, "Inicializando módulos...", "Initializing modules..."),
    (28, "Cargando motor matemático...", "Loading mathematical engine..."),
    (46, "Configurando modelos cinéticos...", "Setting up kinetic models..."),
    (64, "Preparando estructuras de datos...", "Preparing data structures..."),
    (82, "Aplicando tema e interfaz gráfica...", "Applying theme and graphical interface..."),
    (100, "¡Listo!", "Ready!"),
]


class SplashKineticCU(QWidget):
    """Ventana de presentación redimensionable y sincronizada con el tema elegido por el usuario."""

    carga_terminada = pyqtSignal()

    def __init__(self, codigo_tema: str, paleta: dict, pixmap_adaptado, es_es: bool):
        super().__init__()
        self._codigo_tema = codigo_tema
        self._pal = paleta
        self._pixmap_bg = pixmap_adaptado
        self._es_es = es_es

        self.setMinimumSize(900, 600)
        self.resize(1200, 760)
        self.setWindowIcon(QIcon(resource_path("logo.png")))
        self.setWindowTitle("KineticCU v2.0")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )

        self._panel_inferior = QWidget(self)
        self._panel_inferior.setStyleSheet("background-color: transparent;")

        self._lbl_estado = QLabel(PASOS_CARGA[0][1] if es_es else PASOS_CARGA[0][2], self._panel_inferior)
        self._lbl_estado.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_estado.setStyleSheet(
            f"color: {self._pal['text_muted']}; background: transparent; font-size: 9.5pt;"
        )

        color_pista = self._pal["header_bg"] if codigo_tema == "oscuro" else self._pal["border"]
        self._barra = QProgressBar(self._panel_inferior)
        self._barra.setRange(0, 100)
        self._barra.setValue(0)
        self._barra.setTextVisible(False)
        self._barra.setFixedHeight(10)
        self._barra.setStyleSheet(
            f"""
            QProgressBar {{
                background-color: {color_pista};
                border-radius: 5px;
                border: none;
            }}
            QProgressBar::chunk {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2563EB,
                    stop:1 #00D4FF
                );
                border-radius: 5px;
            }}
            """
        )

        layout_panel = QVBoxLayout(self._panel_inferior)
        layout_panel.setContentsMargins(48, 0, 48, 22)
        layout_panel.setSpacing(6)
        layout_panel.addWidget(self._lbl_estado)
        layout_panel.addWidget(self._barra)

        self._anim = QPropertyAnimation(self._barra, b"value")
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)

        self._paso_actual = 0
        intervalo = DURACION_TOTAL_MS // len(PASOS_CARGA)
        self._timer = QTimer(self)
        self._timer.setInterval(intervalo)
        self._timer.timeout.connect(self._avanzar_paso)
        self._timer.start()

    def showEvent(self, event):
        super().showEvent(event)
        from app_principal import aplicar_barra_titulo_windows
        aplicar_barra_titulo_windows(self, self._codigo_tema == "oscuro")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height()
        alto_panel = 62
        self._panel_inferior.setGeometry(0, h - alto_panel, w, alto_panel)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        color_fondo = QColor(self._pal["win_bg"])
        painter.fillRect(self.rect(), color_fondo)

        if self._pixmap_bg is not None and not self._pixmap_bg.isNull():
            margen_inf = 68
            area_disp_w = max(100, self.width() - 40)
            area_disp_h = max(100, self.height() - margen_inf - 20)
            px_escalado = self._pixmap_bg.scaled(
                area_disp_w,
                area_disp_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (self.width() - px_escalado.width()) // 2
            y = max(10, (self.height() - margen_inf - px_escalado.height()) // 2)
            painter.drawPixmap(x, y, px_escalado)
        else:
            grad = QLinearGradient(0, 0, 0, self.height())
            grad.setColorAt(0.0, QColor(self._pal["panel_bg"]))
            grad.setColorAt(1.0, QColor(self._pal["win_bg"]))
            painter.fillRect(self.rect(), QBrush(grad))
        painter.end()

    def _avanzar_paso(self):
        if self._paso_actual >= len(PASOS_CARGA):
            self._timer.stop()
            return

        valor, msg_es, msg_en = PASOS_CARGA[self._paso_actual]
        self._lbl_estado.setText(msg_es if self._es_es else msg_en)

        self._anim.stop()
        self._anim.setStartValue(self._barra.value())
        self._anim.setEndValue(valor)
        self._anim.setDuration(340)
        self._anim.start()

        self._paso_actual += 1
        if valor == 100:
            QTimer.singleShot(450, self._finalizar)

    def _finalizar(self):
        self._timer.stop()
        self.carga_terminada.emit()


def main():
    try:
        myappid = "universidad_oriente.kineticcu.v2"
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("KineticCU")
    app.setApplicationVersion("2.0")

    try:
        from idiomas import GestorIdioma
        from app_principal import (
            KineticCU_App,
            TEMAS_UI,
            obtener_tema_preferido,
            transformar_pixmap_splash,
        )

        codigo_tema = obtener_tema_preferido()
        paleta = TEMAS_UI.get(codigo_tema, TEMAS_UI["claro"])
        es_es = GestorIdioma.cargar_preferencia() == "es"
        pixmap_tema = transformar_pixmap_splash(IMAGE_PATH, codigo_tema)
        ventana_principal = KineticCU_App()
    except Exception as e:
        QMessageBox.critical(
            None,
            "Startup Error",
            f"KineticCU could not load the main interface.\n\nDetails: {e}",
        )
        sys.exit(1)

    splash = SplashKineticCU(codigo_tema, paleta, pixmap_tema, es_es)
    splash.showMaximized()

    def abrir_ventana_principal():
        try:
            estaba_max = splash.isMaximized()
            geometria = splash.geometry()
            splash.close()
            if estaba_max:
                ventana_principal.showMaximized()
            else:
                ventana_principal.setGeometry(geometria)
                ventana_principal.show()
            app._ventana_principal = ventana_principal
        except Exception as e:
            splash.close()
            QMessageBox.critical(
                None,
                "Launch Error",
                f"KineticCU encountered an error while opening the main window.\n\nDetails: {e}",
            )
            sys.exit(1)

    splash.carga_terminada.connect(abrir_ventana_principal)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()