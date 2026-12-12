from types import SimpleNamespace

import numpy as np
import pytest
from matplotlib.figure import Figure

import morrison_kcu as morrison
from incertidumbre_kcu import renderizar_incertidumbre_en_axes


@pytest.mark.parametrize("vista", ["mm", "residuos"])
@pytest.mark.parametrize("mostrar_ic95", [False, True])
def test_renderizador_no_altera_grafica_morrison(
    monkeypatch,
    vista,
    mostrar_ic95,
):
    """Comprueba que el renderizador general no modifique Morrison."""
    monkeypatch.setattr(
        morrison,
        "_detectar_idioma",
        lambda ventana=None: "es",
    )

    x = np.array([0.0, 1.0, 5.0, 10.0, 20.0])

    pred = morrison.evaluar_morrison(
        x, 10.0, 100.0, 2.0
    )

    v = pred * np.array([1.0, 1.01, 0.99, 1.01, 0.99])

    condicion = {
        "name": "Inhibidor A",
        "S": x,
        "v": v,
        "Vmax": 100.0,
        "K_val": 2.0,
        "Et_usado": 10.0,
        "razon_et_ki": 5.0,
    }

    figura = Figure()
    ax = figura.subplots()

    ventana = SimpleNamespace(
        ax=ax,
        figura=figura,
        resultados_cineticos=[condicion],
        Et_val=10.0,
        colores=["blue"],
        marcadores=["o"],
        modo_grafico="color",
    )

    gestor = SimpleNamespace(
        ventana=ventana,
        _color_texto_lienzo_actual=lambda: ("black", "gray", "red"),
        _obtener_simbolo_unidad=lambda tipo: "",
        _bandas_ic_activas=lambda: False,
    )

    if vista == "mm":
        morrison.GestorMorrisonKCU._dibujar_curva_morrison(gestor)
    else:
        morrison.GestorMorrisonKCU._dibujar_residuos_morrison(gestor)

    puntos = next(
        linea
        for linea in ax.lines
        if linea.get_label() == "Inhibidor A"
    )

    indice = list(ax.lines).index(puntos)
    linea = ax.lines[indice + 1]

    previo_x = np.array(linea.get_xdata(), copy=True)
    previo_y = np.array(linea.get_ydata(), copy=True)

    # El punto sin inhibidor debe estar presente.
    np.testing.assert_allclose(puntos.get_xdata(), x)

    if vista == "mm":
        esperado = morrison.evaluar_morrison(
            previo_x, 10.0, 100.0, 2.0
        )
        np.testing.assert_allclose(previo_y, esperado)
        assert previo_y[0] == pytest.approx(100.0)
    else:
        np.testing.assert_allclose(previo_y, v - pred)

    n_lineas = len(ax.lines)
    n_bandas = len(ax.collections)

    renderizar_incertidumbre_en_axes(
        ax,
        [condicion],
        tipo_modelo=3,
        usar_ponderacion=False,
        vista=vista,
        mostrar_ic95=mostrar_ic95,
        mostrar_barras_error=True,
        modo_error="ci95",
    )

    np.testing.assert_array_equal(linea.get_xdata(), previo_x)
    np.testing.assert_array_equal(linea.get_ydata(), previo_y)
    assert len(ax.lines) == n_lineas
    assert len(ax.collections) == n_bandas

def test_linea_residuos_ordenada_con_replicas_agregadas_al_final(monkeypatch):
    monkeypatch.setattr(
        morrison, "_detectar_idioma", lambda ventana=None: "es"
    )

    # Réplicas añadidas después de concentraciones mayores.
    x = np.array([0., 1., 5., 10., 80., 0., 0., 5., 5.])
    v = np.array([100., 90., 45., 24., 1., 95., 105., 40., 50.])

    cond = {
        "name": "Inhibidor A",
        "S": x,
        "v": v,
        "Vmax": 100.,
        "K_val": 2.,
        "Et_usado": 10.,
    }

    fig = Figure()
    ax = fig.subplots()

    ventana = SimpleNamespace(
        ax=ax,
        figura=fig,
        resultados_cineticos=[cond],
        Et_val=10.,
        colores=["blue"],
        marcadores=["o"],
    )
    gestor = SimpleNamespace(
        ventana=ventana,
        _color_texto_lienzo_actual=lambda: ("black", "gray", "red"),
        _obtener_simbolo_unidad=lambda tipo: "",
    )

    morrison.GestorMorrisonKCU._dibujar_residuos_morrison(gestor)

    puntos = next(
        linea for linea in ax.lines
        if linea.get_label() == "Inhibidor A"
    )
    linea = ax.lines[list(ax.lines).index(puntos) + 1]

    residuos = v - morrison.evaluar_morrison(x, 10., 100., 2.)

    # Los puntos deben conservar sus datos originales.
    np.testing.assert_array_equal(puntos.get_xdata(), x)
    np.testing.assert_allclose(puntos.get_ydata(), residuos)

    # La línea debe unirlos en orden de concentración.
    orden = np.argsort(x, kind="stable")
    np.testing.assert_array_equal(linea.get_xdata(), x[orden])
    np.testing.assert_allclose(linea.get_ydata(), residuos[orden])