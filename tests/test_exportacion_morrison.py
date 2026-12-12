import csv
from types import SimpleNamespace
from unittest.mock import Mock
import xml.etree.ElementTree as ET

import numpy as np
import pytest
from openpyxl import load_workbook

import proyectos_kcu as proyectos
import estadistica_kcu as estadistica
import morrison_kcu as morrison


class Celda:
    def __init__(self, texto):
        self._texto = str(texto)

    def text(self):
        return self._texto


class Tabla:
    def __init__(self, columnas, filas):
        self.columnas = columnas
        self.filas = filas

    def horizontalHeaderItem(self, columna):
        return Celda(self.columnas[columna])

    def columnCount(self):
        return len(self.columnas)

    def rowCount(self):
        return len(self.filas)

    def item(self, fila, columna):
        return Celda(self.filas[fila][columna])


class VentanaSimulada:
    pass


@pytest.mark.parametrize("extension", ["xlsx", "csv", "xml"])
def test_exportar_morrison_a_archivo(tmp_path, monkeypatch, extension):
    """Exporta datos simulados y comprueba el contenido del archivo."""
    archivo = tmp_path / f"morrison.{extension}"

    dialogo = SimpleNamespace(
        getSaveFileName=lambda *args, **kwargs: (
            str(archivo),
            f"Archivo (*.{extension})",
        )
    )

    for modulo in (proyectos, estadistica, morrison):
        monkeypatch.setattr(modulo, "QFileDialog", dialogo)

    monkeypatch.setattr(
        morrison,
        "_detectar_idioma",
        lambda ventana=None: "es",
    )

    mensajes = SimpleNamespace(
        information=Mock(),
        warning=Mock(),
        critical=Mock(),
    )
    monkeypatch.setattr(morrison, "QMessageBox", mensajes)

    ventana = VentanaSimulada()
    ventana.combo_modelos = SimpleNamespace(currentIndex=lambda: 3)
    ventana.input_et = SimpleNamespace(text=lambda: "10")
    ventana.chk_ponderacion = SimpleNamespace(isChecked=lambda: False)
    ventana.motor_cinetico = SimpleNamespace(ajustar_curva=Mock())
    ventana.btn_calcular = SimpleNamespace(
        clicked=SimpleNamespace(disconnect=Mock(), connect=Mock())
    )

    ventana.resultados_cineticos = [
        {
            "name": "Inhibidor A",
            "S": np.array([0.0, 1.0, 5.0]),
            "v": np.array([100.0, 90.0, 50.0]),
            "K_val": 2.0,
            "K_ci_95": (1.8, 2.2),
            "Vmax": 100.0,
            "Vmax_ci_95": (99.0, 101.0),
            "IC50_morrison": 7.0,
            "IC50_ci_95": (6.8, 7.2),
            "razon_et_ki": 5.0,
            "R2": 0.99,
            "RMSE": 0.2,
        }
    ]

    ventana.tabla_datos = Tabla(
        ["[I]t", "v"],
        [["0", "100"], ["1", "90"], ["5", "50"]],
    )
    ventana.tabla_resultados = Tabla(
        ["Condicion", "Ki_app"],
        [["Inhibidor A", "2"]],
    )
    ventana.exportar_proyecto_kcu = Mock()

    gestor_proyectos = SimpleNamespace(
        ventana=ventana,
        _orig_exportar_proyecto=ventana.exportar_proyecto_kcu,
    )
    ventana.gestor_proyectos = gestor_proyectos

    gestor_estadistica = SimpleNamespace(
        ventana=ventana,
        _actualizar_xml_strenda_prism=Mock(),
    )
    estadistica.GestorEstadisticaKCU._envolver_exportacion_xml_strenda(
        gestor_estadistica
    )

    gestor_morrison = SimpleNamespace(
        ventana=ventana,
        INDICE_MORRISON=3,
        es_modo_morrison_seleccionado=lambda: True,
        es_resultado_morrison_activo=lambda: True,
        _orig_exportar_kcu=ventana.exportar_proyecto_kcu,
        _orig_dibujar_lb=Mock(),
        _orig_dibujar_eh=Mock(),
        _orig_dibujar_hw=Mock(),
        config_ki_intrinseca={"activa": False},
        _marcar_proyecto_limpio=Mock(),
    )

    gestor_morrison._exportar_proyecto_modo_morrison = lambda: (
        morrison.GestorMorrisonKCU._exportar_proyecto_modo_morrison(
            gestor_morrison
        )
    )

    morrison.GestorMorrisonKCU._instalar_hooks_motor_y_ui(
        gestor_morrison
    )
    proyectos.GestorProyectosKCU.guardar_como_o_exportar(
        gestor_proyectos
    )

    assert archivo.exists(), (
        f"No se creó el archivo. Error: {mensajes.critical.call_args}"
    )
    mensajes.critical.assert_not_called()
    mensajes.warning.assert_not_called()

    if extension == "xlsx":
        libro = load_workbook(
            archivo,
            read_only=True,
            data_only=True,
        )
        try:
            assert libro.sheetnames == ["Morrison_Results", "Raw_Data"]
            assert libro["Morrison_Results"]["A7"].value == "Inhibidor A"
            assert libro["Raw_Data"]["A2"].value == 0
            assert libro["Raw_Data"]["B2"].value == 100
        finally:
            libro.close()

    elif extension == "csv":
        with archivo.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as f:
            filas = list(csv.reader(f))

        assert ["Inhibidor A", "2"] in filas
        assert ["0.0", "100.0"] in filas

    else:
        raiz = ET.parse(archivo).getroot()
        parametro = raiz.find(".//Parameter[@name='Ki_app']")

        assert float(parametro.get("value")) == pytest.approx(2.0)
        assert float(parametro.get("lowerCI95")) == pytest.approx(1.8)
        assert float(parametro.get("upperCI95")) == pytest.approx(2.2)

        primer_punto = raiz.find(".//DataPoint")
        assert float(primer_punto.get("I_total")) == 0.0
        assert float(primer_punto.get("v")) == 100.0