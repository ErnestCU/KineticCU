import numpy as np
import pytest

from incertidumbre_kcu import MotorIncertidumbreCinetica as Motor
from morrison_kcu import evaluar_morrison


def datos_replicas():
    """Tres mediciones sin inhibidor y tres con [I]t = 2."""
    return {
        "name": "Inhibidor A",
        "S": np.array([0.0, 0.0, 0.0, 2.0, 2.0, 2.0]),
        "v": np.array([90.0, 100.0, 110.0, 60.0, 64.0, 68.0]),
        "Vmax": 100.0,
        "K_val": 2.0,
        "Et_usado": 10.0,
        "_incluir_x_cero": True,
    }


def test_replicas_incluyen_control_cero():
    """La vista directa debe incluir las réplicas con [I]t = 0."""
    resultado = Motor.estadisticas_replicas_vista(
        datos_replicas(),
        tipo_modelo=3,
        vista="mm",
        modo_error="sd",
    )

    assert resultado["valido"] is True
    assert resultado["n_grupos_rep"] == 2

    np.testing.assert_allclose(
        resultado["x_mean"],
        [0.0, 2.0],
    )
    np.testing.assert_allclose(
        resultado["y_mean"],
        [100.0, 64.0],
    )
    np.testing.assert_allclose(
        resultado["y_err"],
        [10.0, 4.0],
    )


def test_resumen_replicas_incluye_control_cero():
    """El resumen debe incluir las tres mediciones sin inhibidor."""
    resumen = Motor.tabla_resumen_replicas([datos_replicas()])

    assert len(resumen) == 2

    grupo = resumen[0]
    assert grupo["S"] == 0.0
    assert grupo["n"] == 3
    assert grupo["media"] == pytest.approx(100.0)
    assert grupo["sd"] == pytest.approx(10.0)

    # Valor de referencia t(0.975, 2).
    margen = 4.3026527297 * 10.0 / np.sqrt(3.0)
    assert grupo["ic_low"] == pytest.approx(
        100.0 - margen,
        abs=1e-8,
    )


def test_residuos_replicas_usan_morrison():
    """Los residuos deben calcularse respecto a la curva de Morrison."""
    condicion = datos_replicas()

    resultado = Motor.estadisticas_replicas_vista(
        condicion,
        tipo_modelo=3,
        vista="residuos",
        modo_error="sd",
    )

    prediccion = evaluar_morrison(
        np.array([0.0, 2.0]),
        10.0,
        100.0,
        2.0,
    )

    np.testing.assert_allclose(resultado["x_mean"], [0.0, 2.0])
    np.testing.assert_allclose(
        resultado["y_mean"],
        np.array([100.0, 64.0]) - prediccion,
        atol=1e-10,
    )
    np.testing.assert_allclose(resultado["y_err"], [10.0, 4.0])


def test_prediccion_y_jacobiano_morrison():
    """Compara la predicción y el Jacobiano con diferencias numéricas."""
    condicion = datos_replicas()
    x = np.array([0.0, 1.0, 5.0, 10.0, 20.0])
    h = 1e-4

    valor, jacobiano = Motor.evaluar_modelo_y_jacobiano(
        x,
        condicion,
        tipo_modelo=3,
    )

    esperado = evaluar_morrison(x, 10.0, 100.0, 2.0)

    dv0 = (
        evaluar_morrison(x, 10.0, 100.0 + h, 2.0)
        - evaluar_morrison(x, 10.0, 100.0 - h, 2.0)
    ) / (2 * h)

    dki = (
        evaluar_morrison(x, 10.0, 100.0, 2.0 + h)
        - evaluar_morrison(x, 10.0, 100.0, 2.0 - h)
    ) / (2 * h)

    np.testing.assert_allclose(valor, esperado)
    np.testing.assert_allclose(
        jacobiano,
        np.column_stack((dv0, dki)),
        atol=1e-7,
        rtol=1e-7,
    )


def test_replicas_ignoran_cero_en_modelos_clasicos():
    """Comprueba que no cambiemos el comportamiento clásico actual."""
    condicion = datos_replicas()
    condicion.pop("_incluir_x_cero")

    resultado = Motor.estadisticas_replicas_vista(
        condicion,
        tipo_modelo=0,
        vista="mm",
        modo_error="sd",
    )

    np.testing.assert_allclose(resultado["x_mean"], [2.0])

    resumen = Motor.tabla_resumen_replicas([condicion])
    assert len(resumen) == 1
    assert resumen[0]["S"] == 2.0