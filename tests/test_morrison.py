import numpy as np
import pytest

from morrison_kcu import evaluar_morrison, ajustar_curva_morrison


def test_morrison_sin_inhibidor_y_en_ic50():
    """Comprueba la velocidad sin inhibidor y en la IC50."""
    et = 10.0
    ki = 2.0
    v0 = 100.0

    # Para Morrison, IC50 = Ki_app + Et / 2.
    inhibidor = np.array([0.0, ki + et / 2.0])

    velocidades = evaluar_morrison(inhibidor, et, v0, ki)

    np.testing.assert_allclose(
        velocidades,
        [100.0, 50.0],
        rtol=1e-12,
        atol=1e-12,
    )


def test_morrison_velocidad_disminuye_con_inhibidor():
    """Comprueba que la curva se mantenga finita y decreciente."""
    inhibidor = np.array([0.0, 1.0, 5.0, 10.0, 20.0, 100.0])

    # Convierte divisiones por cero y operaciones inválidas en errores.
    with np.errstate(divide="raise", invalid="raise", over="raise"):
        velocidades = evaluar_morrison(
            inhibidor,
            Et=10.0,
            v0=100.0,
            Ki_app=2.0,
        )

    assert np.all(np.isfinite(velocidades))
    assert np.all(velocidades > 0.0)
    assert np.all(velocidades <= 100.0)
    assert np.all(np.diff(velocidades) < 0.0)


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_ajuste_morrison_parametros_conocidos(ponderado):
    """Comprueba el ajuste usando datos simulados."""
    inhibidor = np.array([
        0.0, 1.0, 2.5, 5.0, 7.5, 10.0, 15.0, 25.0, 40.0
    ])

    et = 10.0
    ki = 2.0
    v0 = 100.0

    # Ecuación cuadrática clásica, calculada por separado de
    # la función evaluar_morrison.
    suma = et + inhibidor + ki

    velocidad = v0 * (
        1.0
        - (
            suma - np.sqrt(suma**2 - 4.0 * et * inhibidor)
        ) / (2.0 * et)
    )

    # Variación pequeña y fija para que la prueba sea reproducible.
    variacion = np.array([
        1.001, 0.998, 1.002, 0.999, 1.001,
        0.998, 1.002, 0.999, 1.001
    ])

    resultado = ajustar_curva_morrison(
        inhibidor,
        velocidad * variacion,
        et,
        usar_ponderacion=ponderado,
    )

    assert resultado["Vmax"] == pytest.approx(v0, rel=0.02)
    assert resultado["K_val"] == pytest.approx(ki, rel=0.02)
    assert resultado["IC50_morrison"] == pytest.approx(
        ki + et / 2.0,
        rel=0.02,
    )


@pytest.mark.parametrize(
    "et",
    [0.0, -1.0, None],
    ids=["cero", "negativa", "ausente"],
)
def test_morrison_requiere_enzima_positiva(et):
    """El ajuste debe rechazar una concentración de enzima no válida."""
    inhibidor = np.array([0.0, 1.0, 2.0])
    velocidades = np.array([10.0, 8.0, 6.0])

    with pytest.raises(
        ValueError,
        match="Total active enzyme concentration",
    ):
        ajustar_curva_morrison(inhibidor, velocidades, et)


def test_morrison_requiere_inhibidor_positivo():
    """Debe existir al menos una concentración de inhibidor mayor que cero."""
    inhibidor = np.array([0.0, 0.0, 0.0])
    velocidades = np.array([10.0, 9.8, 10.2])

    with pytest.raises(
        ValueError,
        match="At least 3 valid points",
    ):
        ajustar_curva_morrison(inhibidor, velocidades, 10.0)