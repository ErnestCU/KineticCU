import numpy as np
import pytest

from morrison_kcu import evaluar_morrison, ajustar_curva_morrison
from estadistica_kcu import calcular_estadisticos_prism


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_r2_morrison_se_conserva_al_calcular_estadisticas(ponderado):
    """Compara R² del ajuste y del módulo estadístico con un cálculo aparte."""
    x = np.array([
        0.0, 1.0, 2.5, 5.0, 7.5, 10.0, 15.0, 25.0, 40.0
    ])

    variacion = np.array([
        1.02, 0.99, 1.01, 0.98, 1.02, 0.99, 1.01, 0.98, 1.02
    ])

    v = evaluar_morrison(x, 10.0, 100.0, 2.0) * variacion

    resultado = ajustar_curva_morrison(
        x,
        v,
        10.0,
        usar_ponderacion=ponderado,
    )

    r2_ajuste = resultado["R2"]

    # Simula la combinación de datos y resultados que hace la aplicación.
    resultado.update({
        "S": x,
        "v": v,
        "name": "Inhibidor A",
    })

    pred = evaluar_morrison(
        x,
        10.0,
        resultado["Vmax"],
        resultado["K_val"],
    )

    if ponderado:
        pesos = 1.0 / v**2
    else:
        pesos = np.ones_like(v)

    media = np.sum(pesos * v) / np.sum(pesos)

    suma_residuos = np.sum(pesos * (v - pred)**2)
    suma_total = np.sum(pesos * (v - media)**2)
    r2_esperado = 1.0 - suma_residuos / suma_total

    calcular_estadisticos_prism(
        resultado,
        tipo_modelo=3,
        usar_ponderacion=ponderado,
    )

    # Se incluye el punto con [I]t = 0.
    assert resultado["n_puntos"] == len(x)
    assert resultado["gl"] == len(x) - 2

    assert np.isfinite(resultado["R2"])
    assert resultado["R2"] == pytest.approx(r2_ajuste, rel=1e-12)
    assert resultado["R2"] == pytest.approx(r2_esperado, rel=1e-12)

    # Ambas formas de llamar a la función de predicción deben funcionar.
    np.testing.assert_allclose(resultado["_v_pred_fn"](x), pred)
    np.testing.assert_allclose(resultado["_v_pred_fn"](x, resultado), pred)