import numpy as np
import pytest

from cinetica_matematica import KineticEngine


@pytest.mark.parametrize(
    "modelo",
    [-1, 3, 99, None],
    ids=[
        "negativo",
        "morrison-directo",
        "desconocido",
        "ausente",
    ],
)
def test_motor_individual_rechaza_modelo_no_admitido(modelo):
    s = np.array([0.5, 1.0, 2.0, 4.0, 8.0])
    v = 12.0 * s / (2.0 + s)

    original_s = s.copy()
    original_v = v.copy()

    with pytest.raises(
        ValueError,
        match="Unsupported individual model",
    ):
        KineticEngine().ajustar_curva(s, v, modelo)

    np.testing.assert_array_equal(s, original_s)
    np.testing.assert_array_equal(v, original_v)