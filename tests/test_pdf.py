from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from matplotlib.axes import Axes

import app_principal as app
import componentes_kcu as componentes


class Celda:
    """Simula una celda de tabla."""

    def __init__(self, texto):
        self._texto = texto

    def text(self):
        return self._texto


class Tabla:
    """Simula las operaciones de tabla necesarias para el PDF."""

    def __init__(self, columnas, filas):
        self.columnas = columnas
        self.filas = filas

    def columnCount(self):
        return len(self.columnas)

    def rowCount(self):
        return len(self.filas)

    def horizontalHeaderItem(self, columna):
        return Celda(self.columnas[columna])

    def item(self, fila, columna):
        return Celda(self.filas[fila][columna])


def preparar_pdf(tmp_path, monkeypatch, cantidad_filas):
    """Prepara la exportación sin abrir diálogos ni iniciar un hilo."""
    archivo = tmp_path / "reporte.pdf"

    selector_archivo = SimpleNamespace(
        getSaveFileName=lambda *args: (str(archivo), "PDF")
    )
    monkeypatch.setattr(app, "QFileDialog", selector_archivo)
    monkeypatch.setattr(app, "t", lambda clave, **kwargs: clave)

    # Captura los datos enviados al trabajador sin iniciar el hilo.
    trabajador_simulado = Mock()
    trabajador_simulado.exito = Mock()
    trabajador_simulado.error = Mock()

    fabrica_trabajador = Mock(return_value=trabajador_simulado)
    monkeypatch.setattr(app, "WorkerPDF", fabrica_trabajador)

    filas_resultados = [
        [f"condicion-{i}", f"valor-{i}", f"error-{i}"]
        for i in range(cantidad_filas)
    ]

    controles = [
        SimpleNamespace(isChecked=lambda: False)
        for _ in range(4)
    ]

    ventana = SimpleNamespace(
        resultados_cineticos=[
            {
                "name": "Control",
                "S": np.array([1.0, 2.0, 4.0, 8.0]),
                "v": np.array([3.0, 5.0, 6.0, 8.0]),
                "Vmax": 10.0,
                "K_val": 2.0,
            }
        ],
        rb_lb=controles[0],
        rb_eh=controles[1],
        rb_hw=controles[2],
        rb_residuos=controles[3],
        modo_grafico="color",
        input_et=SimpleNamespace(text=lambda: ""),
        tipo_modelo=0,
        chk_ponderacion=SimpleNamespace(isChecked=lambda: False),
        marcadores=["o"],
        tabla_datos=Tabla(
            ["[S]", "v"],
            [["1", "3"], ["2", "5"]],
        ),
        tabla_resultados=Tabla(
            ["Condicion", "Vmax", "Km"],
            filas_resultados,
        ),
        action_exportar_pdf=Mock(),
        motor_cinetico=Mock(),
        mostrar_exito_pdf=Mock(),
        mostrar_error_pdf=Mock(),
    )

    app.KineticCU_App.exportar_reporte_pdf(ventana)

    trabajador_simulado.start.assert_called_once()

    datos_pdf = fabrica_trabajador.call_args.args[1]
    return archivo, datos_pdf, filas_resultados


@pytest.mark.parametrize("cantidad", [1, 4, 8])
def test_pdf_incluye_todas_las_filas(tmp_path, monkeypatch, cantidad):
    """Comprueba tablas con menos y más filas que columnas."""
    _, datos_pdf, filas_esperadas = preparar_pdf(
        tmp_path,
        monkeypatch,
        cantidad,
    )

    assert datos_pdf["datos_res"] == filas_esperadas
    assert len(datos_pdf["cols_res"]) == 3


def test_generacion_pdf_incluye_tabla_de_resultados(tmp_path, monkeypatch):
    """Genera un PDF temporal y observa los datos de su tabla."""
    archivo, datos_pdf, filas_esperadas = preparar_pdf(
        tmp_path,
        monkeypatch,
        cantidad_filas=4,
    )

    monkeypatch.setattr(
        componentes,
        "t",
        lambda clave, **kwargs: clave,
    )

    tablas_observadas = []
    tabla_original = Axes.table

    def observar_tabla(ejes, *args, **kwargs):
        tablas_observadas.append(
            (kwargs.get("colLabels"), kwargs.get("cellText"))
        )
        return tabla_original(ejes, *args, **kwargs)

    monkeypatch.setattr(Axes, "table", observar_tabla)

    # Ejecutamos el trabajador directamente, sin iniciar un hilo.
    trabajador = componentes.WorkerPDF(None, datos_pdf)
    exitos = []
    errores = []

    trabajador.exito.connect(lambda ruta: exitos.append(ruta))
    trabajador.error.connect(lambda error: errores.append(error))
    trabajador.run()

    assert not errores, f"Error al generar PDF: {errores}"
    assert exitos == [str(archivo)]
    assert archivo.read_bytes().startswith(b"%PDF-")

    assert (
        datos_pdf["cols_res"],
        filas_esperadas,
    ) in tablas_observadas