import numpy as np
import pytest

from cinetica_matematica import KineticEngine


@pytest.mark.parametrize(
    "modelo",
    [0, 1, 2],
    ids=["MM", "Hill", "Sustrato"],
)
@pytest.mark.parametrize(
    "campo_corto",
    ["sustrato", "velocidad"],
)
def test_ajuste_individual_rechaza_longitudes_distintas(
    modelo, campo_corto
):
    s = np.array([1.0, 2.0, 3.0, 4.0])
    v = np.array([2.0, 3.0, 4.0, 5.0])

    if campo_corto == "sustrato":
        s = s[:1]
    else:
        v = v[:1]

    antes_s = s.copy()
    antes_v = v.copy()

    with pytest.raises(ValueError, match="same length"):
        KineticEngine().ajustar_curva(s, v, modelo)

    np.testing.assert_array_equal(s, antes_s)
    np.testing.assert_array_equal(v, antes_v)


@pytest.mark.parametrize(
    "campo_corto",
    ["sustrato", "velocidad", "inhibidor"],
)
def test_diagnostico_global_rechaza_longitudes_distintas(campo_corto):
    s = np.array([1., 2., 3., 4., 5., 6.])
    v = np.array([2., 3., 4., 5., 6., 7.])
    i = np.array([0., 0., 1., 1., 2., 2.])

    if campo_corto == "sustrato":
        s = s[:1]
    elif campo_corto == "velocidad":
        v = v[:1]
    else:
        i = i[:1]

    antes_s = s.copy()
    antes_v = v.copy()
    antes_i = i.copy()

    with pytest.raises(ValueError, match="same length"):
        KineticEngine().diagnostico_global_inhibicion(s, v, i)

    np.testing.assert_array_equal(s, antes_s)
    np.testing.assert_array_equal(v, antes_v)
    np.testing.assert_array_equal(i, antes_i)