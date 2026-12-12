from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from scipy import stats

import app_principal as app
import componentes_kcu as componentes
import morrison_kcu as morrison
from cinetica_matematica import KineticEngine


class Celda:
    def __init__(self, texto=""):
        self._texto = str(texto)
        self.tooltip = ""

    def text(self):
        return self._texto

    def setToolTip(self, valor):
        self.tooltip = valor

    def setBackground(self, *args):
        pass

    def setForeground(self, *args):
        pass

    def setTextAlignment(self, *args):
        pass


class Tabla:
    def __init__(self):
        self.encabezados = []
        self.celdas = {}

    def setColumnCount(self, n):
        self.ncols = n

    def setHorizontalHeaderLabels(self, textos):
        self.encabezados = [Celda(s) for s in textos]

    def horizontalHeaderItem(self, i):
        return self.encabezados[i]

    def setRowCount(self, n):
        self.nrows = n

    def setItem(self, fila, col, item):
        self.celdas[fila, col] = item

    def verticalHeader(self):
        return Mock()

    def horizontalHeader(self):
        return Mock()

    def resizeColumnsToContents(self):
        pass


def resultado_falso():
    return {
        "name": "Control", "K_name": "Km", "K_val": 2.0,
        "K_err": 0.1, "Vmax": 10.0, "Vmax_err": 0.2,
        "RMSE": 0.1234, "Shapiro_p": 0.42,
        "Param3_name": "n", "Param3_val": 2.0, "Param3_err": 0.1,
    }


@pytest.mark.parametrize("modelo", [0, 1, 2])
@pytest.mark.parametrize("ponderado", [False, True], ids=["OLS", "WLS"])
@pytest.mark.parametrize("idioma", ["es", "en"])
def test_etiquetas_clasicas(monkeypatch, modelo, ponderado, idioma):
    monkeypatch.setattr(app, "QTableWidgetItem", Celda)
    monkeypatch.setattr(app, "QColor", lambda *a: None)
    monkeypatch.setattr(app, "QHeaderView", SimpleNamespace(
        ResizeMode=SimpleNamespace(Stretch=0)))
    monkeypatch.setattr(app.GestorIdioma, "idioma_actual", lambda: idioma)
    monkeypatch.setattr(app, "t", lambda clave: clave)
    cond = resultado_falso()
    cond["_residuos_ponderados"] = ponderado
    tabla = Tabla()
    ventana = SimpleNamespace(
        resultados_cineticos=[cond], tipo_modelo=modelo,
        tabla_resultados=tabla, tema_actual="claro", Et_val=None,
        chk_ponderacion=SimpleNamespace(isChecked=lambda: not ponderado),
    )
    app.KineticCU_App.llenar_tabla_resultados(ventana)

    if ponderado:
        assert tabla.encabezados[-2].text() == "RMSE (res./v)"
        assert tabla.encabezados[-1].text() == "Shapiro p (res./v)"
        assert "1e-8" in tabla.encabezados[-2].tooltip
        assert "1e-8" in tabla.encabezados[-1].tooltip
    else:
        assert tabla.encabezados[-2].text() == "RMSE"
        assert tabla.encabezados[-1].text() == "col_shapiro"
    assert tabla.celdas[0, tabla.ncols - 2].text() == "0.1234"
    assert tabla.celdas[0, tabla.ncols - 1].text() == "0.420"


@pytest.mark.parametrize("ponderado", [False, True], ids=["OLS", "WLS"])
@pytest.mark.parametrize("idioma", ["es", "en"])
def test_etiquetas_morrison_sin_ponderar(monkeypatch, ponderado, idioma):
    monkeypatch.setattr(morrison, "QTableWidgetItem", Celda)
    monkeypatch.setattr(morrison, "QColor", lambda *a: None)
    monkeypatch.setattr(morrison, "Qt", SimpleNamespace(
        AlignmentFlag=SimpleNamespace(AlignCenter=0)))
    monkeypatch.setattr(morrison, "_detectar_idioma", lambda ventana=None: idioma)
    monkeypatch.setattr(morrison, "_detectar_paleta_ui", lambda ventana=None: {
        "alerta_bg": "red", "nan_bg": "gray"})
    tabla = Tabla()
    v = SimpleNamespace(
        resultados_cineticos=[resultado_falso()], tabla_resultados=tabla,
        chk_ponderacion=SimpleNamespace(isChecked=lambda: ponderado),
    )
    gestor = SimpleNamespace(ventana=v, config_ki_intrinseca={"activa": False})
    morrison.GestorMorrisonKCU._poblar_tabla_resultados_morrison(gestor)
    texto = "sin pond." if idioma == "es" else "unweighted"
    assert texto in tabla.encabezados[-2].text()
    assert texto in tabla.encabezados[-1].text()
    assert tabla.encabezados[-2].tooltip
    assert tabla.encabezados[-1].tooltip
    assert tabla.celdas[0, tabla.ncols - 2].text() == "0.1234"
    assert tabla.celdas[0, tabla.ncols - 1].text() == "0.420"


@pytest.mark.parametrize("tipo_modelo", [0, 1, 2, 3])
@pytest.mark.parametrize("ponderado", [False, True])
def test_worker_registra_tipo_residuos(tipo_modelo, ponderado):
    cond = {"name": "Control", "S": np.array([1., 2., 3.]),
            "v": np.array([1., 2., 3.])}
    worker = SimpleNamespace(
        datos=[cond], tipo_modelo=tipo_modelo, usar_ponderacion=ponderado,
        Et_val=None, motor_cinetico=SimpleNamespace(
            ajustar_curva=Mock(return_value={"Vmax": 10.0, "K_val": 2.0})),
        exito=Mock(), error=Mock(),
    )
    componentes.WorkerCalculo.run(worker)
    worker.error.emit.assert_not_called()
    worker.exito.emit.assert_called_once()
    assert cond["_residuos_ponderados"] == (ponderado and tipo_modelo != 3)


@pytest.mark.parametrize("ponderado", [False, True], ids=["OLS", "WLS"])
def test_base_residuos_michaelis_menten(ponderado):
    s = np.array([.02, .02, .06, .06, .11, .11, .22, .22, .56, .56, 1.1])
    v = np.array([67., 51., 84., 86., 98., 115., 131., 124., 144., 158., 160.])
    motor = KineticEngine()
    r = motor.ajustar_curva(s, v, tipo_modelo=0, usar_ponderacion=ponderado)
    pred = motor._michaelis_menten(s, r["Vmax"], r["K_val"])
    residuos = v - pred
    if ponderado:
        residuos = residuos / np.clip(v, 1e-8, None)
    assert r["RMSE"] == pytest.approx(np.sqrt(np.mean(residuos ** 2)), rel=1e-7)
    assert r["Shapiro_p"] == pytest.approx(stats.shapiro(residuos).pvalue, rel=1e-6)


@pytest.mark.parametrize("ponderado", [False, True], ids=["OLS", "WLS"])
def test_base_residuos_morrison(ponderado):
    x = np.array([0., 1., 2., 4., 8., 16., 32.])
    v = np.array([100., 94., 86., 72., 48., 25., 12.])
    r = morrison.ajustar_curva_morrison(x, v, Et_val=10., usar_ponderacion=ponderado)
    pred = morrison.evaluar_morrison(x, 10., r["Vmax"], r["K_val"])
    residuos = v - pred
    assert r["RMSE"] == pytest.approx(np.sqrt(np.mean(residuos ** 2)), rel=1e-7)
    assert r["Shapiro_p"] == pytest.approx(stats.shapiro(residuos).pvalue, rel=1e-6)