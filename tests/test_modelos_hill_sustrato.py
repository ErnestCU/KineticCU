import numpy as np
import pytest

from cinetica_matematica import KineticEngine


def test_ecuacion_hill_valores_conocidos():
    """Comprueba la ecuación de Hill con valores conocidos."""
    s = np.array([0.0, 2.0, 4.0])

    velocidades = KineticEngine._ecuacion_hill(
        s,
        Vmax=10.0,
        K_half=2.0,
        n=2.0,
    )

    np.testing.assert_allclose(
        velocidades,
        [0.0, 5.0, 8.0],
        rtol=1e-12,
        atol=1e-12,
    )


def test_ecuacion_inhibicion_sustrato_valores_conocidos():
    """Comprueba la ecuación con valores conocidos."""
    s = np.array([0.0, 2.0, 4.0])

    velocidades = KineticEngine._inhibicion_sustrato(
        s,
        Vmax=12.0,
        Km=2.0,
        Ki_s=4.0,
    )

    np.testing.assert_allclose(
        velocidades,
        [0.0, 4.8, 4.8],
        rtol=1e-12,
        atol=1e-12,
    )


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_ajuste_hill(ponderado):
    """Comprueba el ajuste de Hill con datos simulados."""
    s = np.array([
        0.2, 0.4, 0.8, 1.5, 2.0, 3.0, 5.0, 8.0, 12.0
    ])

    # Pequeña variación fija para que la prueba sea reproducible.
    variacion = np.array([
        1.001, 0.998, 1.002, 0.999, 1.001,
        0.998, 1.002, 0.999, 1.001
    ])

    # Parámetros conocidos: Vmax = 10, K_half = 2, n = 2.
    v = (10.0 * s**2 / (2.0**2 + s**2)) * variacion

    resultado = KineticEngine().ajustar_curva(
        s,
        v,
        tipo_modelo=1,
        usar_ponderacion=ponderado,
    )

    assert resultado["K_name"] == "K_half"
    assert resultado["Vmax"] == pytest.approx(10.0, rel=0.02)
    assert resultado["K_val"] == pytest.approx(2.0, rel=0.02)
    assert resultado["Param3_val"] == pytest.approx(2.0, rel=0.02)


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_ajuste_inhibicion_sustrato(ponderado):
    """Comprueba el ajuste de inhibición por sustrato."""
    s = np.array([
        0.2, 0.4, 0.8, 1.5, 2.0,
        3.0, 5.0, 8.0, 12.0, 20.0
    ])

    variacion = np.array([
        1.001, 0.998, 1.002, 0.999, 1.001,
        0.998, 1.002, 0.999, 1.001, 0.998
    ])

    # Parámetros conocidos: Vmax = 12, Km = 2, Ki_s = 4.
    v = (12.0 * s / (2.0 + s + s**2 / 4.0)) * variacion

    resultado = KineticEngine().ajustar_curva(
        s,
        v,
        tipo_modelo=2,
        usar_ponderacion=ponderado,
    )

    assert resultado["K_name"] == "Km"
    assert resultado["Vmax"] == pytest.approx(12.0, rel=0.02)
    assert resultado["K_val"] == pytest.approx(2.0, rel=0.02)
    assert resultado["Param3_val"] == pytest.approx(4.0, rel=0.02)