import sys
import os
import ctypes

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QProgressBar, QVBoxLayout
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtSignal
from PyQt6.QtGui import (
    QPixmap,
    QPainter,
    QBrush,
    QLinearGradient,
    QColor,
    QFont,
    QPen,
    QFontDatabase,
)

def resource_path(relative_path):
    """Obtiene la ruta correcta tanto en desarrollo como empaquetado."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# ── Archivo de fondo ────────────────────────────────────────────────────────
IMAGE_PATH = resource_path("Presentacion_Vent_Princ.jpg")  # o .png

# Duración total del splash en milisegundos (4 segundos)
DURACION_TOTAL_MS = 4000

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
    Ventana de inicio que simula la ventana de trabajo en tamaño, bordes,
    barra de título y botones del sistema, con fondo blanco unificado.
    """

    carga_terminada = pyqtSignal()

    def __init__(self, width, height):
        super().__init__()

        # ── Configuración geométrica idéntica a la ventana principal ────────
        self.setFixedSize(width, height)

        # ── Configuración de ventana (Con bordes y barra de título) ─────────
        # Dentro de __init__:
        self.setWindowIcon(QIcon(resource_path("logo.png")))
        self.setWindowTitle("KineticCU V2.0")
        self.setWindowFlags(
            Qt.WindowType.Window  # Ventana normal con bordes decorativos de OS
            | Qt.WindowType.WindowMinMaxButtonsHint  # Botones de minimizar y maximizar
            | Qt.WindowType.WindowCloseButtonHint  # Botón de cerrar
        )

        # ── Cargar imagen de fondo (opcional) ──────────────────────────────
        self._pixmap_bg = None
        if os.path.isfile(IMAGE_PATH):
            px = QPixmap(IMAGE_PATH)
            if not px.isNull():
                self._pixmap_bg = px

        # ── Panel inferior: aloja la barra de progreso ───────────────────────
        self._panel_inferior = QWidget(self)
        self._panel_inferior.setObjectName("panel_inferior")
        self._panel_inferior.setStyleSheet("""
            QWidget#panel_inferior {
                background-color: transparent;
            }
        """)

        # ── Barra de progreso ajustada para fondo claro ──────────────────────
        self._barra = QProgressBar(self._panel_inferior)
        self._barra.setRange(0, 100)
        self._barra.setValue(0)
        self._barra.setTextVisible(False)
        self._barra.setFixedHeight(10)
        self._barra.setStyleSheet("""
            QProgressBar {
                background-color: #E0E0E0; /* Gris claro para contraste sobre fondo blanco */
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

        # ── Layout del panel inferior ────────────────────────────────────────
        layout_panel = QVBoxLayout(self._panel_inferior)
        layout_panel.setContentsMargins(40, 0, 40, 20)
        layout_panel.setSpacing(0)
        layout_panel.addWidget(self._barra)

        # ── Animación de la barra ────────────────────────────────────────────
        self._anim = QPropertyAnimation(self._barra, b"value")
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)

        # ── Timer para avanzar los pasos de inicialización ───────────────────
        self._paso_actual = 0
        intervalo = DURACION_TOTAL_MS // len(PASOS)
        self._timer = QTimer(self)
        self._timer.setInterval(intervalo)
        self._timer.timeout.connect(self._avanzar_paso)
        self._timer.start()

    # ── Geometría responsiva interna ─────────────────────────────────────────
    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height()

        # Posicionamiento del panel de progreso al fondo del widget
        alto_panel = 40
        self._panel_inferior.setGeometry(0, h - alto_panel, w, alto_panel)

    # ── Pintar imagen de fondo y relleno blanco ──────────────────────────────
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # Rellenar con blanco puro (#FFFFFF) para unificar con la imagen de presentación
        fondo_color = QColor("#FFFFFF")
        painter.fillRect(self.rect(), fondo_color)

        if self._pixmap_bg:
            # Escala la imagen para que quepa COMPLETAMENTE (KeepAspectRatio)
            px_escalado = self._pixmap_bg.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            # Centrado de la imagen dentro de la ventana de fondo
            x = (self.width() - px_escalado.width()) // 2
            y = (self.height() - px_escalado.height()) // 2
            painter.drawPixmap(x, y, px_escalado)
        else:
            # Graduación de reserva en tonos claros en caso de ausencia de la imagen
            grad = QLinearGradient(0, 0, 0, self.height())
            grad.setColorAt(0.0, QColor("#F5F7FA"))
            grad.setColorAt(1.0, QColor("#E4E7EB"))
            painter.fillRect(self.rect(), QBrush(grad))

    # ── Lógica de avance de pasos ────────────────────────────────────────────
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
    # Fuerza a Windows a reconocer el ID único de su aplicación en la barra de tareas
    try:
        myappid = "universidad_oriente.kineticcu.v1"
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("KineticCU")
    app.setApplicationVersion("1.0")

    # Importación diferida para evitar dependencias cíclicas en el módulo
    from app_principal import KineticCU_App

    # 1. Instanciamos la ventana principal en memoria para interrogar su geometría de Designer.
    #    MEJORA 2: Envolver en try/except para mostrar un error útil si interfaz.ui falta.
    try:
        ventana_principal = KineticCU_App()
    except Exception as e:
        from PyQt6.QtWidgets import QMessageBox
        splash_err = QApplication.instance()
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

    # 2. Creamos el splash pasándole el tamaño exacto de la ventana de trabajo
    splash = SplashKineticCU(main_width, main_height)

    # 3. Calculamos la posición centrada respecto al monitor primario del usuario
    screen_geometry = app.primaryScreen().geometry()
    pos_x = (screen_geometry.width() - main_width) // 2
    pos_y = (screen_geometry.height() - main_height) // 2

    # 4. Posicionamos y mostramos el splash con bordes
    splash.move(pos_x, pos_y)
    splash.show()

    def abrir_ventana_principal():
        """Transfiere la posición espacial del splash a la ventana principal."""
        # MEJORA 12: Capturar cualquier excepción al mostrar la ventana para
        # no dejar al usuario con el splash completo y la app desaparecida.
        try:
            coordenada_actual = splash.pos()
            splash.close()
            ventana_principal.move(coordenada_actual)
            ventana_principal.show()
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

    # Conectar el fin del loading con el despliegue de la interfaz científica
    splash.carga_terminada.connect(abrir_ventana_principal)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
