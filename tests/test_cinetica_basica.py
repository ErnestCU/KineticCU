import numpy as np
import pytest

from cinetica_matematica import KineticEngine


def test_michaelis_menten_valores_conocidos():
    """Comprueba la ecuación con valores calculados manualmente."""
    s = np.array([0.0, 2.0, 4.0])

    velocidades = KineticEngine._michaelis_menten(
        s,
        Vmax=12.0,
        Km=2.0,
    )

    np.testing.assert_allclose(
        velocidades,
        [0.0, 6.0, 8.0],
        rtol=1e-12,
        atol=1e-12,
    )


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_ajuste_michaelis_menten_sin_ruido(ponderado):
    """Comprueba si el ajuste recupera parámetros conocidos."""
    s = np.array([0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0])

    # Datos simulados con Vmax = 12 y Km = 2.
    v = 12.0 * s / (2.0 + s)

    resultado = KineticEngine().ajustar_curva(
        s,
        v,
        tipo_modelo=0,
        usar_ponderacion=ponderado,
    )

    assert resultado["K_name"] == "Km"
    assert resultado["Vmax"] == pytest.approx(12.0, rel=1e-4)
    assert resultado["K_val"] == pytest.approx(2.0, rel=1e-4)


def test_ajuste_requiere_tres_puntos_validos():
    """Comprueba que no se ajusten menos de tres puntos válidos."""
    s = np.array([1.0, 2.0, 0.0, -1.0])
    v = np.array([1.0, 2.0, 3.0, 4.0])

    with pytest.raises(
        ValueError,
        match="At least 3 valid data points",
    ):
        KineticEngine().ajustar_curva(
            s,
            v,
            tipo_modelo=0,
        )