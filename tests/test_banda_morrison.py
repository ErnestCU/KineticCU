from types import SimpleNamespace

import numpy as np
import pytest
from matplotlib.figure import Figure

import morrison_kcu as morrison


@pytest.mark.parametrize("activo", [False, True])
def test_control_ic95_se_sincroniza_con_morrison(activo):
    """Morrison debe leer el estado del control IC 95 %."""
    gestor = SimpleNamespace(
        ventana=SimpleNamespace(
            gestor_incertidumbre=SimpleNamespace(
                mostrar_ic95=activo,
            )
        )
    )

    estado = morrison.GestorMorrisonKCU._bandas_ic_activas(gestor)
    assert estado is activo


@pytest.mark.parametrize("activo", [False, True])
def test_banda_morrison_respeta_control_y_covarianza(monkeypatch, activo):
    """Comprueba la banda con una covarianza de ejemplo."""
    monkeypatch.setattr(
        morrison,
        "_detectar_idioma",
        lambda ventana=None: "es",
    )

    x = np.array([0.0, 1.0, 5.0, 10.0, 20.0])
    et, v0, ki = 10.0, 100.0, 2.0
    v = morrison.evaluar_morrison(x, et, v0, ki)

    cov = np.array([
        [0.04, 0.001],
        [0.001, 0.01],
    ])
    t = 2.3

    condicion = {
        "name": "Inhibidor A",
        "S": x,
        "v": v,
        "Vmax": v0,
        "K_val": ki,
        "Et_usado": et,
        "razon_et_ki": et / ki,
        "_morrison_covar": cov,
        "t_crit_95": t,
    }

    figura = Figure()
    ax = figura.subplots()

    ventana = SimpleNamespace(
        ax=ax,
        figura=figura,
        resultados_cineticos=[condicion],
        Et_val=et,
        colores=["blue"],
        marcadores=["o"],
        modo_grafico="color",
        gestor_incertidumbre=SimpleNamespace(mostrar_ic95=activo),
    )

    gestor = SimpleNamespace(
        ventana=ventana,
        _color_texto_lienzo_actual=lambda: ("black", "gray", "red"),
        _obtener_simbolo_unidad=lambda tipo: "",
    )

    gestor._bandas_ic_activas = lambda: (
        morrison.GestorMorrisonKCU._bandas_ic_activas(gestor)
    )

    bandas = []
    fill_original = ax.fill_between

    def observar_banda(*args, **kwargs):
        bandas.append(tuple(np.asarray(z) for z in args[:3]))
        return fill_original(*args, **kwargs)

    monkeypatch.setattr(ax, "fill_between", observar_banda)

    morrison.GestorMorrisonKCU._dibujar_curva_morrison(gestor)

    assert len(bandas) == (1 if activo else 0)

    if activo:
        grid, inferior, superior = bandas[0]
        centro = morrison.evaluar_morrison(grid, et, v0, ki)

        # Derivadas numéricas para comparar con el Jacobiano usado
        # por la aplicación.
        h = 1e-4
        dv0 = (
            morrison.evaluar_morrison(grid, et, v0 + h, ki)
            - morrison.evaluar_morrison(grid, et, v0 - h, ki)
        ) / (2 * h)

        dki = (
            morrison.evaluar_morrison(grid, et, v0, ki + h)
            - morrison.evaluar_morrison(grid, et, v0, ki - h)
        ) / (2 * h)

        varianza = (
            cov[0, 0] * dv0**2
            + 2 * cov[0, 1] * dv0 * dki
            + cov[1, 1] * dki**2
        )
        margen = t * np.sqrt(varianza)

        np.testing.assert_allclose(
            inferior,
            np.maximum(0.0, centro - margen),
            rtol=1e-7,
            atol=1e-7,
        )
        np.testing.assert_allclose(
            superior,
            centro + margen,
            rtol=1e-7,
            atol=1e-7,
        )
def test_alternar_ic_no_cambia_datos_ni_curva(monkeypatch):
    """Activar la banda no debe modificar puntos ni curva ajustada."""
    monkeypatch.setattr(
        morrison,
        "_detectar_idioma",
        lambda ventana=None: "es",
    )

    x = np.array([0.0, 1.0, 5.0, 10.0, 20.0])
    y = np.array([100.0, 93.0, 69.0, 48.0, 25.0])

    resultado = morrison.ajustar_curva_morrison(x, y, 10.0)
    resultado.update({
        "name": "Inhibidor A",
        "S": x,
        "v": y,
    })

    curvas = []
    puntos = []
    bandas = []

    for activo in (False, True):
        figura = Figure()
        ax = figura.subplots()

        ventana = SimpleNamespace(
            ax=ax,
            figura=figura,
            resultados_cineticos=[resultado],
            Et_val=10.0,
            colores=["red"],
            marcadores=["o"],
            modo_grafico="color",
            gestor_incertidumbre=SimpleNamespace(
                mostrar_ic95=activo
            ),
        )

        gestor = SimpleNamespace(
            ventana=ventana,
            _color_texto_lienzo_actual=lambda: ("black", "gray", "red"),
            _obtener_simbolo_unidad=lambda tipo: "",
        )
        gestor._bandas_ic_activas = lambda: (
            morrison.GestorMorrisonKCU._bandas_ic_activas(gestor)
        )

        morrison.GestorMorrisonKCU._dibujar_curva_morrison(gestor)

        linea_puntos = next(
            linea
            for linea in ax.lines
            if linea.get_label() == "Inhibidor A"
        )
        indice = list(ax.lines).index(linea_puntos)
        linea_curva = ax.lines[indice + 1]

        puntos.append((
            np.array(linea_puntos.get_xdata()),
            np.array(linea_puntos.get_ydata()),
        ))
        curvas.append((
            np.array(linea_curva.get_xdata()),
            np.array(linea_curva.get_ydata()),
        ))
        bandas.append(len(ax.collections))

    # La banda aparece solo cuando está activada.
    assert bandas == [0, 1]

    # Las coordenadas de los puntos y de la curva no deben cambiar.
    np.testing.assert_array_equal(puntos[0][0], puntos[1][0])
    np.testing.assert_array_equal(puntos[0][1], puntos[1][1])
    np.testing.assert_array_equal(curvas[0][0], curvas[1][0])
    np.testing.assert_array_equal(curvas[0][1], curvas[1][1])