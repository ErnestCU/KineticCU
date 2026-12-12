import numpy as np
import pytest
from scipy.optimize import differential_evolution

from cinetica_matematica import KineticEngine


@pytest.fixture
def datos_modelos():
    s = np.array([
        0.2, 0.4, 0.8, 1.5, 2.0,
        3.0, 5.0, 8.0, 12.0, 20.0,
    ])
    factor = np.array([
        1.08, 0.91, 1.10, 0.93, 1.06,
        0.94, 1.08, 0.92, 1.05, 0.95,
    ])

    return {
        # Hill: Vmax = 10, K_half = 2, n = 2.
        1: (
            s.copy(),
            (10.0 * s**2 / (2.0**2 + s**2)) * factor,
        ),

        # Inhibición por sustrato: Vmax = 12, Km = 2, Ki_s = 4.
        2: (
            s.copy(),
            (12.0 * s / (2.0 + s + s**2 / 4.0)) * factor,
        ),
    }


def evaluar_modelo(modelo, s, parametros):
    vmax, k, parametro_3 = parametros

    if modelo == 1:
        return (
            vmax * s**parametro_3
            / (k**parametro_3 + s**parametro_3)
        )

    return vmax * s / (k + s + s**2 / parametro_3)


@pytest.mark.parametrize(
    "modelo",
    [1, 2],
    ids=["Hill", "Sustrato"],
)
@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_modelos_minimizan_objetivo_correcto(
    datos_modelos, modelo, ponderado
):
    s, v = datos_modelos[modelo]

    pesos = 1.0 / v**2 if ponderado else np.ones_like(v)

    def error(parametros):
        prediccion = evaluar_modelo(modelo, s, parametros)
        return np.sum(pesos * (v - prediccion)**2)

    if modelo == 1:
        limites = [
            (1.0, 40.0),   # Vmax
            (0.05, 20.0),  # K_half
            (0.2, 6.0),    # n
        ]
    else:
        limites = [
            (1.0, 40.0),   # Vmax
            (0.05, 20.0),  # Km
            (0.05, 30.0),  # Ki_s
        ]

    referencia = differential_evolution(
        error,
        limites,
        seed=1234,
        maxiter=500,
        popsize=10,
        tol=1e-8,
        polish=True,
    )
    assert referencia.success

    resultado = KineticEngine().ajustar_curva(
        s, v, modelo, ponderado
    )
    parametros = np.array([
        resultado["Vmax"],
        resultado["K_val"],
        resultado["Param3_val"],
    ])

    # La comparación se limita al intervalo explorado.
    assert all(
        minimo < valor < maximo
        for valor, (minimo, maximo) in zip(parametros, limites)
    )
    assert error(parametros) == pytest.approx(
        referencia.fun, rel=1e-4, abs=1e-8
    )