import sys
import os
import ctypes

from PyQt6.QtGui import (
    QIcon,
    QPixmap,
    QPainter,
    QBrush,
    QLinearGradient,
    QColor,
)
from PyQt6.QtWidgets import QApplication, QWidget, QProgressBar, QVBoxLayout
from PyQt6.QtCore import Qt, QSize, QTimer, QPropertyAnimation, QEasingCurve, pyqtSignal


def resource_path(relative_path):
    """Obtiene la ruta correcta tanto en desarrollo como empaquetado."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


# ── Archivo de fondo (1920x1080 Full HD, formato 16:9) ───────────────────────
IMAGE_PATH = resource_path("Presentacion_Vent_Princ.jpg")

# Duración total del splash en milisegundos (4 segundos)
DURACION_TOTAL_MS = 4000

# Altura reservada abajo para la barra de progreso (evita que pise el eje X de la imagen)
ALTO_PANEL_BARRA = 48

# Pasos de la barra de progreso con sus mensajes
PASOS = [
    (10, "Initializing modules..."),
    (25, "Loading mathematical engine..."),
    (45, "Setting up kinetic models..."),
    (60, "Preparing data structures..."),
    (75, "Loading graphical interface..."),
    (90, "Verifying dependencies..."),
    (100, "Ready!"),
]


class SplashKineticCU(QWidget):
    """
    Ventana de inicio maximizable con fondo blanco continuo (#FFFFFF) que se
    funde sin costuras con Presentacion_Vent_Princ.jpg (1920x1080 Full HD).
    """

    carga_terminada = pyqtSignal()

    def __init__(self, width, height):
        super().__init__()

        # Tamaño mínimo = diseño base (876x668), SIN setFixedSize para permitir maximizar
        self.setMinimumSize(width, height)
        self.resize(width, height)

        # Ventana con bordes y botones nativos del sistema operativo
        self.setWindowIcon(QIcon(resource_path("logo.png")))
        self.setWindowTitle("KineticCU V2.0")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )

        # Cargar imagen de presentación y caché del escalado
        self._pixmap_bg = None
        self._pixmap_cache = None
        if os.path.isfile(IMAGE_PATH):
            px = QPixmap(IMAGE_PATH)
            if not px.isNull():
                self._pixmap_bg = px

        # Panel inferior: aloja la barra de progreso
        self._panel_inferior = QWidget(self)
        self._panel_inferior.setObjectName("panel_inferior")
        self._panel_inferior.setStyleSheet("""
            QWidget#panel_inferior {
                background-color: transparent;
            }
        """)

        # Barra de progreso estilizada sobre fondo blanco
        self._barra = QProgressBar(self._panel_inferior)
        self._barra.setRange(0, 100)
        self._barra.setValue(0)
        self._barra.setTextVisible(False)
        self._barra.setFixedHeight(10)
        self._barra.setStyleSheet("""
            QProgressBar {
                background-color: #E0E0E0;
                border-radius: 5px;
                border: none;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2979FF,
                    stop:1 #00E5FF
                );
                border-radius: 5px;
            }
        """)

        # Layout del panel inferior
        layout_panel = QVBoxLayout(self._panel_inferior)
        layout_panel.setContentsMargins(60, 0, 60, 22)
        layout_panel.setSpacing(0)
        layout_panel.addWidget(self._barra)

        # Animación suave de la barra
        self._anim = QPropertyAnimation(self._barra, b"value")
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)

        # Timer para avanzar los pasos de inicialización
        self._paso_actual = 0
        intervalo = DURACION_TOTAL_MS // len(PASOS)
        self._timer = QTimer(self)
        self._timer.setInterval(intervalo)
        self._timer.timeout.connect(self._avanzar_paso)
        self._timer.start()

    def _actualizar_cache_imagen(self):
        """Pre-escala la imagen en máxima nitidez (HiDPI) solo cuando cambia el tamaño de ventana."""
        if not self._pixmap_bg:
            self._pixmap_cache = None
            return

        w = max(1, self.width())
        h_util = max(1, self.height() - ALTO_PANEL_BARRA)
        dpr = self.devicePixelRatioF() or 1.0

        target_size = QSize(int(w * dpr), int(h_util * dpr))
        px_esc = self._pixmap_bg.scaled(
            target_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        px_esc.setDevicePixelRatio(dpr)
        self._pixmap_cache = px_esc

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height()
        self._panel_inferior.setGeometry(0, h - ALTO_PANEL_BARRA, w, ALTO_PANEL_BARRA)
        self._actualizar_cache_imagen()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # Fondo blanco puro (#FFFFFF): llena el 100 % de la pantalla y se unifica
        # de forma invisible con el blanco de Presentacion_Vent_Princ.jpg.
        painter.fillRect(self.rect(), QColor("#FFFFFF"))

        if self._pixmap_bg:
            if self._pixmap_cache is None:
                self._actualizar_cache_imagen()

            dpr = self._pixmap_cache.devicePixelRatioF() or 1.0
            pw = int(self._pixmap_cache.width() / dpr)
            ph = int(self._pixmap_cache.height() / dpr)
            h_util = max(1, self.height() - ALTO_PANEL_BARRA)

            x = (self.width() - pw) // 2
            y = (h_util - ph) // 2
            painter.drawPixmap(x, y, self._pixmap_cache)
        else:
            grad = QLinearGradient(0, 0, 0, self.height())
            grad.setColorAt(0.0, QColor("#F5F7FA"))
            grad.setColorAt(1.0, QColor("#E4E7EB"))
            painter.fillRect(self.rect(), QBrush(grad))

    def _avanzar_paso(self):
        if self._paso_actual >= len(PASOS):
            self._timer.stop()
            return

        valor, _mensaje = PASOS[self._paso_actual]

        self._anim.stop()
        self._anim.setStartValue(self._barra.value())
        self._anim.setEndValue(valor)
        self._anim.setDuration(350)
        self._anim.start()

        self._paso_actual += 1

        if valor == 100:
            QTimer.singleShot(600, self._finalizar)

    def _finalizar(self):
        self._timer.stop()
        self.carga_terminada.emit()


# ═══════════════════════════════════════════════════════════════════════════════
# PUNTO DE ENTRADA Y GESTIÓN DE GEOMETRÍA COHERENTE
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    try:
        myappid = "universidad_oriente.kineticcu.v1"
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("KineticCU")
    app.setApplicationVersion("2.0")

    from app_principal import KineticCU_App

    try:
        ventana_principal = KineticCU_App()
    except Exception as e:
        import traceback
        traceback.print_exc()
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.critical(
            None,
            "Startup Error",
            f"KineticCU could not load the main interface.\n\n"
            f"Details: {str(e)}\n\n"
            "Please verify that 'interfaz.ui' is present in the application folder "
            "and reinstall if necessary."
        )
        sys.exit(1)

    main_width = ventana_principal.width()
    main_height = ventana_principal.height()

    # Creamos el splash con tamaño base (por si el usuario pulsa Restaurar)
    splash = SplashKineticCU(main_width, main_height)

    # Centramos su geometría base antes de maximizar
    screen_geometry = app.primaryScreen().availableGeometry()
    pos_x = screen_geometry.x() + (screen_geometry.width() - main_width) // 2
    pos_y = screen_geometry.y() + (screen_geometry.height() - main_height) // 2
    splash.move(pos_x, pos_y)

    # Abrimos el Splash directamente MAXIMIZADO a pantalla completa
    splash.showMaximized()

    def abrir_ventana_principal():
        """Transición sin parpadeo del Splash a la ventana de trabajo."""
        try:
            estaba_maximizado = splash.isMaximized()
            coordenada_actual = splash.pos()
            tamano_actual = splash.size()

            if estaba_maximizado:
                ventana_principal.showMaximized()
            else:
                ventana_principal.resize(tamano_actual)
                ventana_principal.move(coordenada_actual)
                ventana_principal.show()

            # Cerrar el splash justo después de abrir la principal evita el destello del escritorio
            splash.close()
            app._ventana_principal = ventana_principal
        except Exception as e:
            splash.close()
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(
                None,
                "Launch Error",
                f"KineticCU encountered an error while opening the main window.\n\n"
                f"Details: {str(e)}\n\n"
                "Please check your installation and try again."
            )
            sys.exit(1)

    splash.carga_terminada.connect(abrir_ventana_principal)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
