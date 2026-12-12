import numpy as np
import pytest
from lmfit import Model

from cinetica_matematica import KineticEngine


@pytest.fixture
def capturar_llamadas(monkeypatch):
    """Observa las llamadas sin sustituir el ajuste real."""
    llamadas = []
    original = Model.fit

    def observar(modelo, datos, *args, **kwargs):
        pesos = kwargs.get("weights")

        llamadas.append({
            "v": np.array(datos, copy=True),
            "s": np.array(kwargs["S"], copy=True),
            "i": (
                None if "I" not in kwargs
                else np.array(kwargs["I"], copy=True)
            ),
            "pesos": (
                None if pesos is None
                else np.array(pesos, copy=True)
            ),
        })

        return original(modelo, datos, *args, **kwargs)

    monkeypatch.setattr(Model, "fit", observar)
    return llamadas


def verificar_llamada(llamada, s, v, ponderado, i=None):
    np.testing.assert_allclose(llamada["s"], s)
    np.testing.assert_allclose(llamada["v"], v)

    if i is not None:
        np.testing.assert_allclose(llamada["i"], i)

    if ponderado:
        np.testing.assert_allclose(llamada["pesos"], 1.0 / v)
    else:
        assert llamada["pesos"] is None


@pytest.mark.parametrize(
    "modelo",
    [0, 1, 2],
    ids=["MM", "Hill", "Sustrato"],
)
@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_pesos_y_datos_ajuste_individual(
    capturar_llamadas, modelo, ponderado
):
    s = np.array([
        0.2, 0.4, 0.8, 1.5, 2.0,
        3.0, 5.0, 8.0, 12.0, 20.0,
    ])
    factores = np.array([
        1.01, 0.99, 1.005, 0.995, 1.008,
        0.992, 1.01, 0.99, 1.005, 0.995,
    ])

    velocidades = {
        0: 12.0 * s / (2.0 + s),
        1: 10.0 * s**2 / (2.0**2 + s**2),
        2: 12.0 * s / (2.0 + s + s**2 / 4.0),
    }
    v = velocidades[modelo] * factores

    # Añadimos filas no finitas que deben filtrarse.
    s_crudo = np.append(s, [np.inf, 1.0])
    v_crudo = np.append(v, [1.0, np.inf])

    KineticEngine().ajustar_curva(
        s_crudo, v_crudo, modelo, ponderado
    )

    assert len(capturar_llamadas) == 1
    verificar_llamada(
        capturar_llamadas[0], s, v, ponderado
    )


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_pesos_y_datos_diagnostico_global(
    capturar_llamadas, ponderado
):
    niveles = np.array([0.5, 1.0, 2.0, 4.0, 8.0, 16.0])
    s = np.tile(niveles, 3)
    i = np.repeat([0.0, 1.0, 3.0], len(niveles))

    factores = np.array([
        1.01, 0.99, 1.005, 0.995, 1.008, 0.992
    ] * 3)

    v = (
        12.0 * s / (2.0 * (1.0 + i / 3.0) + s)
    ) * factores

    s_crudo = np.append(s, [np.inf, 1.0, 1.0])
    v_crudo = np.append(v, [1.0, np.inf, 1.0])
    i_crudo = np.append(i, [1.0, 1.0, np.inf])

    resultados = KineticEngine().diagnostico_global_inhibicion(
        s_crudo, v_crudo, i_crudo, ponderado
    )

    assert len(resultados) == 4
    assert len(capturar_llamadas) == 4

    for llamada in capturar_llamadas:
        verificar_llamada(llamada, s, v, ponderado, i)