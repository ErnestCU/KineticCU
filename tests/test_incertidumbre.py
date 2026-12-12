import numpy as np
import pytest

from incertidumbre_kcu import MotorIncertidumbreCinetica as Motor


def datos_replicas():
    """Un grupo con tres réplicas y otro con una sola medición."""
    return {
        "name": "Control",
        "S": np.array([2.0, 1.0, 1.0, 1.0]),
        "v": np.array([5.0, 2.0, 4.0, 6.0]),
    }


def test_resumen_de_replicas():
    """Comprueba media, dispersión e intervalo del grupo de tres réplicas."""
    resumen = Motor.tabla_resumen_replicas([datos_replicas()])

    assert len(resumen) == 2

    grupo = resumen[0]

    assert grupo["condicion"] == "Control"
    assert grupo["S"] == pytest.approx(1.0)
    assert grupo["n"] == 3
    assert grupo["media"] == pytest.approx(4.0)
    assert grupo["sd"] == pytest.approx(2.0)
    assert grupo["sem"] == pytest.approx(2.0 / np.sqrt(3.0))

    # Valor de referencia: t(0.975, 2).
    t = 4.3026527297
    margen = t * (2.0 / np.sqrt(3.0))

    assert grupo["ic_low"] == pytest.approx(
        4.0 - margen,
        abs=1e-9,
    )
    assert grupo["ic_high"] == pytest.approx(
        4.0 + margen,
        abs=1e-9,
    )
    assert grupo["v_min"] == 2.0
    assert grupo["v_max"] == 6.0


def test_replica_unica_no_tiene_dispersion_en_resumen():
    """Con una sola medición no se estima la dispersión muestral."""
    resumen = Motor.tabla_resumen_replicas([datos_replicas()])
    grupo = resumen[1]

    assert grupo["n"] == 1

    for campo in ("sd", "sem", "cv_pct", "ic_low", "ic_high"):
        assert np.isnan(grupo[campo])


@pytest.mark.parametrize(
    "modo, error_esperado",
    [
        ("sd", 2.0),
        ("sem", 2.0 / np.sqrt(3.0)),
        ("ci95", 4.3026527297 * 2.0 / np.sqrt(3.0)),
    ],
)
def test_barras_error_de_replicas(modo, error_esperado):
    """Comprueba los valores preparados para las barras de error."""
    resultado = Motor.estadisticas_replicas_vista(
        datos_replicas(),
        tipo_modelo=0,
        vista="mm",
        modo_error=modo,
    )

    assert resultado["valido"] is True
    assert resultado["tiene_replicas"] is True
    assert resultado["n_grupos_rep"] == 1

    np.testing.assert_allclose(
        resultado["x_mean"],
        [1.0, 2.0],
    )
    np.testing.assert_allclose(
        resultado["y_mean"],
        [4.0, 5.0],
    )

    assert resultado["y_err"][0] == pytest.approx(
        error_esperado,
        abs=1e-9,
    )

    # Es el valor usado para representar un punto sin barra.
    # No significa que su incertidumbre experimental sea cero.
    assert resultado["y_err"][1] == 0.0


def test_banda_michaelis_menten_con_datos_suficientes():
    """Comprueba propiedades básicas de una banda de confianza."""
    s = np.array([0.5, 1.0, 2.0, 4.0, 8.0])

    v = (
        10.0 * s / (2.0 + s)
        * np.array([1.02, 0.99, 1.01, 0.98, 1.02])
    )

    condicion = {
        "S": s,
        "v": v,
        "Vmax": 10.0,
        "K_val": 2.0,
    }

    grid = np.array([0.0, 1.0, 4.0])

    banda = Motor.calcular_banda_ic95(
        condicion,
        tipo_modelo=0,
        usar_ponderacion=False,
        S_grid=grid,
    )

    assert banda["valido"] is True
    assert banda["dof"] == 3

    np.testing.assert_allclose(
        banda["v_fit"],
        10.0 * grid / (2.0 + grid),
        rtol=1e-12,
        atol=1e-12,
    )

    assert np.all(np.isfinite(banda["v_low"]))
    assert np.all(np.isfinite(banda["v_high"]))
    assert np.all(banda["v_low"] <= banda["v_fit"])
    assert np.all(banda["v_fit"] <= banda["v_high"])
    assert banda["half_width"][1] > 0.0


def test_banda_no_disponible_sin_grados_libertad():
    """Con n = p, la banda no debe marcarse como válida."""
    condicion = {
        "S": np.array([1.0, 2.0]),
        "v": np.array([3.0, 5.0]),
        "Vmax": 10.0,
        "K_val": 2.0,
    }

    banda = Motor.calcular_banda_ic95(
        condicion,
        tipo_modelo=0,
        usar_ponderacion=False,
        S_grid=np.array([1.0, 2.0]),
    )

    assert banda["valido"] is False
    assert banda["dof"] == 0