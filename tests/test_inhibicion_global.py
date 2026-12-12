import numpy as np
import pytest

from inhibicion_global_kcu import (
    evaluar_superficie_inhibicion,
    calcular_ic50_cheng_prusoff,
    ajustar_familia_global_multi_i,
)


MODELOS = [
    "Competitive",
    "Non-Competitive",
    "Uncompetitive",
    "Mixed",
]


@pytest.mark.parametrize("modelo", MODELOS)
def test_sin_inhibidor_equivale_a_michaelis_menten(modelo):
    """Sin inhibidor, los cuatro modelos deben coincidir con Michaelis-Menten."""
    s = np.array([1.0, 2.0, 4.0, 8.0])
    inhibidor = np.zeros_like(s)

    velocidad = evaluar_superficie_inhibicion(
        s,
        inhibidor,
        modelo,
        vmax=12.0,
        km=2.0,
        kic=3.0,
        kiu=6.0,
    )

    velocidad_esperada = 12.0 * s / (2.0 + s)

    np.testing.assert_allclose(
        velocidad,
        velocidad_esperada,
        rtol=1e-12,
        atol=1e-12,
    )


@pytest.mark.parametrize(
    "modelo, esperado",
    [
        ("Competitive", 9.0),
        ("Non-Competitive", 3.0),
        ("Uncompetitive", 9.0),
        ("Mixed", 4.5),
    ],
)
def test_ic50_valores_conocidos(modelo, esperado):
    """Comprueba las relaciones de IC50 con valores calculados aparte."""
    valor, _ = calcular_ic50_cheng_prusoff(
        S_val=4.0,
        modelo_nombre=modelo,
        km=2.0,
        kic=3.0,
        kiu=6.0,
    )

    assert valor == pytest.approx(esperado)


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
def test_ajuste_global_competitivo(ponderado):
    """Comprueba un ajuste global con datos competitivos simulados."""
    s = np.tile(
        np.array([0.5, 1.0, 2.0, 4.0, 8.0, 16.0]),
        4,
    )
    inhibidor = np.repeat(
        np.array([0.0, 1.0, 3.0, 8.0]),
        6,
    )

    # Parámetros conocidos: Vmax = 20, Km = 2 y Kic = 3.
    velocidad = (
        20.0 * s
        / (2.0 * (1.0 + inhibidor / 3.0) + s)
    )

    # Pequeña variación fija y reproducible.
    velocidad *= 1.0 + 0.002 * np.sin(np.arange(len(s)))

    resultados = ajustar_familia_global_multi_i(
        s,
        velocidad,
        inhibidor,
        usar_ponderacion=ponderado,
    )

    # En este conjunto simulado deben ajustarse los cuatro modelos.
    assert {r["Modelo"] for r in resultados} == set(MODELOS)

    # Comprobación específica para estos datos simulados.
    mejor = resultados[0]
    assert mejor["Modelo"] == "Competitive"
    assert mejor["Vmax"] == pytest.approx(20.0, rel=0.02)
    assert mejor["Km"] == pytest.approx(2.0, rel=0.02)
    assert mejor["Kic"] == pytest.approx(3.0, rel=0.02)

    # Los pesos están expresados como porcentaje.
    suma_pesos = sum(r["Akaike_Weight"] for r in resultados)
    assert suma_pesos == pytest.approx(100.0)

    aicc = [r["AICc"] for r in resultados]
    assert all(np.isfinite(valor) for valor in aicc)
    assert aicc == sorted(aicc)


def test_global_requiere_seis_puntos_validos():
    """No debe ajustar una familia global con menos de seis puntos."""
    s = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    velocidad = np.ones(5)
    inhibidor = np.ones(5)

    with pytest.raises(
        ValueError,
        match="At least 6 valid global data points",
    ):
        ajustar_familia_global_multi_i(s, velocidad, inhibidor)


def test_global_requiere_inhibidor_positivo():
    """Debe existir al menos un dato con inhibidor mayor que cero."""
    s = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    velocidad = np.ones(6)
    inhibidor = np.zeros(6)

    with pytest.raises(
        ValueError,
        match="At least one series",
    ):
        ajustar_familia_global_multi_i(s, velocidad, inhibidor)