import numpy as np
import pytest

from cinetica_matematica import KineticEngine


@pytest.fixture
def datos_por_modelo():
    """Datos reproducibles para los tres modelos clásicos."""
    s = np.array([
        0.2, 0.4, 0.8, 1.5, 2.0,
        3.0, 5.0, 8.0, 12.0, 20.0,
    ])

    variacion = np.array([
        1.001, 0.998, 1.002, 0.999, 1.001,
        0.998, 1.002, 0.999, 1.001, 0.998,
    ])

    velocidades = {
        # Michaelis-Menten
        0: 12.0 * s / (2.0 + s),

        # Hill
        1: 10.0 * s**2 / (2.0**2 + s**2),

        # Inhibición por sustrato
        2: 12.0 * s / (2.0 + s + s**2 / 4.0),
    }

    return {
        modelo: (s.copy(), v * variacion)
        for modelo, v in velocidades.items()
    }


def comprobar_parametros_iguales(a, b, modelo):
    """Compara dos ajustes con tolerancia numérica."""
    assert a["K_name"] == b["K_name"]

    claves = ["Vmax", "K_val", "RMSE"]

    if modelo in (1, 2):
        assert a["Param3_name"] == b["Param3_name"]
        claves.append("Param3_val")

    for clave in claves:
        assert np.isfinite(a[clave]), f"{clave} no es finito"
        assert np.isfinite(b[clave]), f"{clave} no es finito"
        assert a[clave] == pytest.approx(
            b[clave], rel=1e-4, abs=1e-8
        )


@pytest.mark.parametrize(
    "modelo",
    [0, 1, 2],
    ids=["MM", "Hill", "Sustrato"],
)
@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_ajuste_invariante_al_orden_de_filas(
    datos_por_modelo, modelo, ponderado
):
    """Cambiar el orden de las filas no debe cambiar el ajuste."""
    s, v = datos_por_modelo[modelo]

    orden = np.array([9, 2, 6, 0, 8, 4, 1, 7, 5, 3])

    motor = KineticEngine()

    original = motor.ajustar_curva(
        s, v, modelo, ponderado
    )
    reordenado = motor.ajustar_curva(
        s[orden], v[orden], modelo, ponderado
    )

    comprobar_parametros_iguales(original, reordenado, modelo)


@pytest.mark.parametrize(
    "modelo",
    [0, 1, 2],
    ids=["MM", "Hill", "Sustrato"],
)
@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_ajuste_no_modifica_los_datos(
    datos_por_modelo, modelo, ponderado
):
    """El ajuste debe conservar los arreglos recibidos."""
    s, v = datos_por_modelo[modelo]
    s_antes = s.copy()
    v_antes = v.copy()

    KineticEngine().ajustar_curva(
        s, v, modelo, ponderado
    )

    np.testing.assert_array_equal(s, s_antes)
    np.testing.assert_array_equal(v, v_antes)


@pytest.mark.parametrize(
    "modelo",
    [0, 1, 2],
    ids=["MM", "Hill", "Sustrato"],
)
@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_filtra_ceros_negativos_y_nan(
    datos_por_modelo, modelo, ponderado
):
    """Los pares no válidos no deben alterar este ajuste."""
    s, v = datos_por_modelo[modelo]

    s_con_invalidos = np.concatenate([
        s,
        [0.0, -1.0, np.nan, 1.0, 2.0, 3.0],
    ])
    v_con_invalidos = np.concatenate([
        v,
        [2.0, 2.0, 2.0, 0.0, -1.0, np.nan],
    ])

    motor = KineticEngine()

    valido = motor.ajustar_curva(
        s, v, modelo, ponderado
    )
    filtrado = motor.ajustar_curva(
        s_con_invalidos, v_con_invalidos, modelo, ponderado
    )

    comprobar_parametros_iguales(valido, filtrado, modelo)


@pytest.mark.parametrize(
    "modelo",
    [0, 1, 2],
    ids=["MM", "Hill", "Sustrato"],
)
@pytest.mark.parametrize("cantidad", [0, 1, 2])
def test_rechaza_menos_de_tres_puntos_validos(modelo, cantidad):
    """Comprueba el mínimo exigido por el código actual."""
    s = np.array([1.0, 2.0])[:cantidad]
    v = np.array([2.0, 3.0])[:cantidad]

    with pytest.raises(
        ValueError,
        match="At least 3 valid data points",
    ):
        KineticEngine().ajustar_curva(s, v, modelo)

@pytest.mark.parametrize(
    "campo",
    ["concentracion", "velocidad"],
)
def test_infinito_positivo_no_altera_ajuste_valido(
    datos_por_modelo, campo
):
    """Un par con infinito no debe alterar los datos válidos."""
    s, v = datos_por_modelo[0]
    motor = KineticEngine()

    referencia = motor.ajustar_curva(
        s, v, 0, False
    )

    s_extra = np.append(
        s,
        np.inf if campo == "concentracion" else 1.0,
    )
    v_extra = np.append(
        v,
        np.inf if campo == "velocidad" else 1.0,
    )

    resultado = motor.ajustar_curva(
        s_extra, v_extra, 0, False
    )

    comprobar_parametros_iguales(referencia, resultado, 0)