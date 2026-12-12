import numpy as np
import pytest

from cinetica_matematica import KineticEngine


@pytest.mark.parametrize(
    "campo",
    ["sustrato", "velocidad", "inhibidor"],
)
@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_global_ignora_filas_con_infinito(campo, ponderado):
    """Una fila no finita no debe alterar el diagnóstico válido."""
    niveles_s = np.array([0.5, 1.0, 2.0, 4.0, 8.0, 16.0])
    s = np.tile(niveles_s, 3)
    i = np.repeat([0.0, 1.0, 3.0], len(niveles_s))

    variacion = np.array([
        1.01, 0.99, 1.005, 0.995, 1.008, 0.992,
        0.995, 1.008, 0.992, 1.01, 0.99, 1.005,
        1.008, 0.992, 1.01, 0.99, 1.005, 0.995,
    ])

    v = (
        12.0 * s / (2.0 * (1.0 + i / 3.0) + s)
    ) * variacion

    motor = KineticEngine()

    originales = motor.diagnostico_global_inhibicion(
        s, v, i, ponderado
    )
    esperados = {
        resultado["Modelo"]: resultado
        for resultado in originales
    }

    assert len(esperados) == 4

    s_extra = np.append(
        s, np.inf if campo == "sustrato" else 1.0
    )
    v_extra = np.append(
        v, np.inf if campo == "velocidad" else 1.0
    )
    i_extra = np.append(
        i, np.inf if campo == "inhibidor" else 1.0
    )

    resultados = motor.diagnostico_global_inhibicion(
        s_extra, v_extra, i_extra, ponderado
    )
    obtenidos = {
        resultado["Modelo"]: resultado
        for resultado in resultados
    }

    assert obtenidos.keys() == esperados.keys()

    for nombre in esperados:
        for clave in ("Vmax", "Km", "AICc", "Akaike_Weight"):
            assert np.isfinite(esperados[nombre][clave])
            assert obtenidos[nombre][clave] == pytest.approx(
                esperados[nombre][clave],
                rel=1e-4,
                abs=1e-8,
            )