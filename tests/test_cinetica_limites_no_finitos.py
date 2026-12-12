import numpy as np
import pytest

from cinetica_matematica import KineticEngine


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
@pytest.mark.parametrize(
    "campo",
    ["sustrato", "velocidad"],
)
@pytest.mark.parametrize(
    "invalido",
    [np.nan, np.inf, -np.inf],
    ids=["nan", "inf", "menos_inf"],
)
def test_individual_no_cuenta_valores_no_finitos(
    modelo, ponderado, campo, invalido
):
    # Tres filas, pero una será inválida.
    s = np.array([1.0, 2.0, 3.0])
    v = np.array([2.0, 3.0, 4.0])

    if campo == "sustrato":
        s[2] = invalido
    else:
        v[2] = invalido

    s_original = s.copy()
    v_original = v.copy()

    with pytest.raises(
        ValueError,
        match="At least 3 valid data points",
    ):
        KineticEngine().ajustar_curva(
            s, v, modelo, ponderado
        )

    np.testing.assert_array_equal(s, s_original)
    np.testing.assert_array_equal(v, v_original)


@pytest.mark.parametrize(
    "ponderado",
    [False, True],
    ids=["OLS", "WLS"],
)
@pytest.mark.parametrize(
    "campo",
    ["sustrato", "velocidad", "inhibidor"],
)
@pytest.mark.parametrize(
    "invalido",
    [np.nan, np.inf, -np.inf],
    ids=["nan", "inf", "menos_inf"],
)
def test_global_no_cuenta_valores_no_finitos(
    ponderado, campo, invalido
):
    # Seis filas, pero una será inválida.
    s = np.array([1., 2., 3., 4., 5., 6.])
    v = np.array([2., 3., 4., 5., 6., 7.])
    i = np.array([0., 0., 1., 1., 2., 2.])

    if campo == "sustrato":
        s[-1] = invalido
    elif campo == "velocidad":
        v[-1] = invalido
    else:
        i[-1] = invalido

    s_original = s.copy()
    v_original = v.copy()
    i_original = i.copy()

    with pytest.raises(
        ValueError,
        match="Not enough global data points",
    ):
        KineticEngine().diagnostico_global_inhibicion(
            s, v, i, ponderado
        )

    np.testing.assert_array_equal(s, s_original)
    np.testing.assert_array_equal(v, v_original)
    np.testing.assert_array_equal(i, i_original)