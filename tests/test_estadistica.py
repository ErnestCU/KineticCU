import numpy as np
import pytest

from estadistica_kcu import (
    calcular_estadisticos_prism,
    numero_parametros_modelo,
)


def condicion_ejemplo():
    """Datos y parámetros fijos para las pruebas estadísticas."""
    return {
        "S": np.array([1.0, 2.0, 3.0, 4.0, 5.0]),
        "v": np.array([3.0, 5.0, 5.0, 8.0, 9.0]),
        "Vmax": 10.0,
        "Vmax_err": 1.0,
        "K_val": 2.0,
        "K_err": 0.2,
    }


def test_intervalos_de_confianza_student():
    """Comprueba grados de libertad e intervalos usando un valor t conocido."""
    resultado = calcular_estadisticos_prism(
        condicion_ejemplo(),
        tipo_modelo=0,
    )

    # Valor de referencia: t(0.975, 3).
    t = 3.1824463053

    assert resultado["n_puntos"] == 5
    assert resultado["n_params"] == 2
    assert resultado["gl"] == 3
    assert resultado["t_crit_95"] == pytest.approx(t, rel=1e-9)

    assert resultado["Vmax_ci95"] == pytest.approx(
        (10.0 - t, 10.0 + t)
    )

    assert resultado["K_ci95"] == pytest.approx(
        (2.0 - 0.2 * t, 2.0 + 0.2 * t)
    )


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_r2_contra_calculo_manual(ponderado):
    """Compara R² con un cálculo realizado por separado."""
    condicion = condicion_ejemplo()
    observado = condicion["v"]

    # Valores esperados del modelo con Vmax = 10 y Km = 2.
    predicho = np.array([
        10.0 / 3.0,
        5.0,
        6.0,
        20.0 / 3.0,
        50.0 / 7.0,
    ])

    if ponderado:
        pesos = 1.0 / observado**2
    else:
        pesos = np.ones_like(observado)

    media = np.sum(pesos * observado) / np.sum(pesos)

    suma_residuos = np.sum(
        pesos * (observado - predicho)**2
    )
    suma_total = np.sum(
        pesos * (observado - media)**2
    )

    r2_esperado = 1.0 - suma_residuos / suma_total

    resultado = calcular_estadisticos_prism(
        condicion,
        tipo_modelo=0,
        usar_ponderacion=ponderado,
    )

    assert resultado["R2"] == pytest.approx(
        r2_esperado,
        rel=1e-12,
    )


def test_sin_grados_de_libertad_no_hay_intervalo():
    """Con n = p, no debe mostrarse un intervalo de confianza."""
    condicion = {
        "S": np.array([1.0, 2.0]),
        "v": np.array([3.0, 5.0]),
        "Vmax": 10.0,
        "Vmax_err": 1.0,
        "K_val": 2.0,
        "K_err": 0.2,
    }

    resultado = calcular_estadisticos_prism(
        condicion,
        tipo_modelo=0,
    )

    assert resultado["gl"] == 0
    assert resultado["Vmax_ci95"] is None
    assert resultado["K_ci95"] is None


def test_error_estandar_no_disponible_no_da_intervalo():
    """Sin un error estándar válido, el intervalo debe quedar no disponible."""
    condicion = condicion_ejemplo()
    condicion["Vmax_err"] = 0.0
    condicion["K_err"] = None

    resultado = calcular_estadisticos_prism(
        condicion,
        tipo_modelo=0,
    )

    assert resultado["Vmax_ci95"] is None
    assert resultado["K_ci95"] is None


@pytest.mark.parametrize(
    "modelo, esperado",
    [(0, 2), (1, 3), (2, 3)],
)
def test_numero_parametros_por_modelo(modelo, esperado):
    """Comprueba el número de parámetros para los tres modelos clásicos."""
    assert numero_parametros_modelo({}, modelo) == esperado