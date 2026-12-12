from unittest.mock import Mock

import numpy as np
import pytest

import cinetica_matematica as cinetica


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
@pytest.mark.parametrize(
    "residuos, constantes",
    [
        ([0.0] * 7, True),
        ([2.0] * 7, True),
        ([0.0, 0.2, -0.1, 0.3, -0.2, 0.1, -0.3], False),
    ],
    ids=["todos_cero", "constantes_no_cero", "variables"],
)
def test_shapiro_con_residuos_controlados(
    monkeypatch,
    ponderado,
    residuos,
    constantes,
):
    motor = cinetica.KineticEngine()
    ajuste_real = motor.mod_mm.fit

    def ajuste_con_residuos(*args, **kwargs):
        resultado = ajuste_real(*args, **kwargs)
        resultado.residual = np.array(residuos, dtype=float)
        return resultado

    monkeypatch.setattr(
        motor.mod_mm,
        "fit",
        ajuste_con_residuos,
    )

    shapiro = Mock(return_value=(0.95, 0.42))
    monkeypatch.setattr(cinetica.stats, "shapiro", shapiro)

    s = np.array([0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0])
    v = 12.0 * s / (2.0 + s)

    resultado = motor.ajustar_curva(
        s,
        v,
        tipo_modelo=0,
        usar_ponderacion=ponderado,
    )

    if constantes:
        shapiro.assert_not_called()
        assert np.isnan(resultado["Shapiro_p"])
    else:
        shapiro.assert_called_once()
        np.testing.assert_array_equal(
            shapiro.call_args.args[0],
            residuos,
        )
        assert resultado["Shapiro_p"] == pytest.approx(0.42)