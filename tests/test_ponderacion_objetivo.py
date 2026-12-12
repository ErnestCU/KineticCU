import numpy as np
import pytest
from scipy.optimize import minimize_scalar

from cinetica_matematica import KineticEngine


@pytest.fixture
def datos_con_dispersion():
    s = np.array([
        0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0
    ])
    factor = np.array([
        1.14, 0.83, 1.11, 0.91, 1.15, 0.90, 1.08, 0.94
    ])

    v = (12.0 * s / (2.0 + s)) * factor
    return s, v


def referencia_mm(s, v, ponderado):
    """Calcula una referencia para el objetivo de MM."""
    pesos = 1.0 / v**2 if ponderado else np.ones_like(v)

    def vmax_y_error(km):
        f = s / (km + s)

        # Para cada Km, calcula el Vmax que minimiza el error.
        vmax = np.sum(pesos * f * v) / np.sum(pesos * f**2)
        error = np.sum(pesos * (v - vmax * f)**2)

        return vmax, error

    busqueda = minimize_scalar(
        lambda km: vmax_y_error(km)[1],
        bounds=(0.001, 100.0),
        method="bounded",
        options={"xatol": 1e-10},
    )

    assert busqueda.success
    assert 0.001 < busqueda.x < 100.0

    km = busqueda.x
    vmax, error = vmax_y_error(km)

    return vmax, km, error


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_ajuste_mm_minimiza_objetivo_esperado(
    datos_con_dispersion, ponderado
):
    s, v = datos_con_dispersion

    vmax_ref, km_ref, error_ref = referencia_mm(
        s, v, ponderado
    )

    resultado = KineticEngine().ajustar_curva(
        s, v, 0, ponderado
    )
    vmax = resultado["Vmax"]
    km = resultado["K_val"]

    pesos = 1.0 / v**2 if ponderado else np.ones_like(v)
    prediccion = vmax * s / (km + s)
    error = np.sum(pesos * (v - prediccion)**2)

    assert vmax == pytest.approx(vmax_ref, rel=1e-4)
    assert km == pytest.approx(km_ref, rel=1e-4)
    assert error == pytest.approx(
        error_ref, rel=1e-6, abs=1e-10
    )


def test_ponderacion_cambia_ajuste_en_datos_con_dispersion(
    datos_con_dispersion
):
    s, v = datos_con_dispersion
    motor = KineticEngine()

    ols = motor.ajustar_curva(s, v, 0, False)
    wls = motor.ajustar_curva(s, v, 0, True)

    assert abs(ols["K_val"] - wls["K_val"]) > 1e-3