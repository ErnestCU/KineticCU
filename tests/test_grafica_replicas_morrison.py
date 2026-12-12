import numpy as np
from matplotlib.figure import Figure

from incertidumbre_kcu import renderizar_incertidumbre_en_axes
from morrison_kcu import evaluar_morrison, jacobiano_morrison


def datos():
    """Datos y covarianza de ejemplo para las pruebas gráficas."""
    x = np.array([0.0, 0.0, 0.0, 2.0, 2.0, 2.0])
    v = np.array([90.0, 100.0, 110.0, 60.0, 64.0, 68.0])

    return {
        "name": "Inhibidor A",
        "S": x,
        "v": v,
        "Et_usado": 10.0,
        "Vmax": 100.0,
        "K_val": 2.0,
        "_incluir_x_cero": True,
        "_morrison_covar": np.diag([0.04, 0.01]),
        "t_crit_95": 2.3,
    }


def grafica(vista):
    """Crea una gráfica temporal de curva o residuos."""
    condicion = datos()
    figura = Figure()
    ax = figura.subplots()

    x = condicion["S"]
    v = condicion["v"]

    if vista == "residuos":
        ax.axhline(0.0, color="black")
        residuos = v - evaluar_morrison(x, 10.0, 100.0, 2.0)

        puntos, = ax.plot(
            x, residuos, "o", color="red", label="Inhibidor A"
        )
        curva, = ax.plot(x, residuos, "-", color="red")
    else:
        puntos, = ax.plot(
            x, v, "o", color="red", label="Inhibidor A"
        )

        grid = np.linspace(0.0, 5.0, 50)
        prediccion = evaluar_morrison(grid, 10.0, 100.0, 2.0)
        curva, = ax.plot(grid, prediccion, "-", color="red")

    return condicion, ax, puntos, curva


def aplicar(ax, condicion, vista, ic=True, barras=True):
    renderizar_incertidumbre_en_axes(
        ax,
        [condicion],
        tipo_modelo=3,
        usar_ponderacion=False,
        vista=vista,
        mostrar_ic95=ic,
        mostrar_barras_error=barras,
        modo_error="sd",
    )


def test_replicas_en_curva_preservan_ajuste(monkeypatch):
    """Las barras deben incluir [I]t = 0 sin cambiar la curva."""
    condicion, ax, puntos, curva = grafica("mm")

    curva_x = np.array(curva.get_xdata())
    curva_y = np.array(curva.get_ydata())

    barras = []
    errorbar_original = ax.errorbar

    def observar_barras(*args, **kwargs):
        barras.append((
            np.asarray(args[0]),
            np.asarray(args[1]),
            np.asarray(kwargs["yerr"]),
        ))
        return errorbar_original(*args, **kwargs)

    monkeypatch.setattr(ax, "errorbar", observar_barras)

    aplicar(ax, condicion, "mm", ic=True, barras=True)

    np.testing.assert_allclose(puntos.get_xdata(), [0.0, 2.0])
    np.testing.assert_allclose(puntos.get_ydata(), [100.0, 64.0])

    assert len(barras) == 1
    np.testing.assert_allclose(barras[0][0], [0.0, 2.0])
    np.testing.assert_allclose(barras[0][2], [10.0, 4.0])

    np.testing.assert_array_equal(curva.get_xdata(), curva_x)
    np.testing.assert_array_equal(curva.get_ydata(), curva_y)


def test_banda_y_replicas_en_residuos(monkeypatch):
    """Comprueba barras y banda alrededor de cero en residuos."""
    condicion, ax, puntos, curva = grafica("residuos")

    bandas = []
    fill_original = ax.fill_between

    def observar_banda(*args, **kwargs):
        bandas.append(tuple(np.asarray(a) for a in args[:3]))
        return fill_original(*args, **kwargs)

    monkeypatch.setattr(ax, "fill_between", observar_banda)

    aplicar(ax, condicion, "residuos", ic=True, barras=True)

    assert len(bandas) == 1
    x, inferior, superior = bandas[0]

    assert x[0] == 0.0

    jacobiano = jacobiano_morrison(x, 10.0, 100.0, 2.0)
    varianza = np.einsum(
        "ij,jk,ik->i",
        jacobiano,
        condicion["_morrison_covar"],
        jacobiano,
    )
    margen = 2.3 * np.sqrt(varianza)

    np.testing.assert_allclose(inferior, -margen)
    np.testing.assert_allclose(superior, margen)

    esperado = (
        np.array([100.0, 64.0])
        - evaluar_morrison(
            np.array([0.0, 2.0]),
            10.0,
            100.0,
            2.0,
        )
    )

    np.testing.assert_allclose(puntos.get_xdata(), [0.0, 2.0])
    np.testing.assert_allclose(puntos.get_ydata(), esperado)
    np.testing.assert_allclose(curva.get_ydata(), esperado)


def test_sin_controles_no_altera_datos():
    """Con banda y barras desactivadas, no debe modificar los datos."""
    condicion, ax, puntos, _ = grafica("mm")

    x = np.array(puntos.get_xdata())
    y = np.array(puntos.get_ydata())
    n_lineas = len(ax.lines)
    n_bandas = len(ax.collections)

    aplicar(ax, condicion, "mm", ic=False, barras=False)

    np.testing.assert_array_equal(puntos.get_xdata(), x)
    np.testing.assert_array_equal(puntos.get_ydata(), y)
    assert len(ax.lines) == n_lineas
    assert len(ax.collections) == n_bandas


def test_residuos_sin_covarianza_no_muestra_banda():
    """Sin covarianza disponible no debe inventarse una banda."""
    condicion, ax, _, _ = grafica("residuos")
    condicion["_morrison_covar"] = None

    aplicar(ax, condicion, "residuos", ic=True, barras=False)

    assert len(ax.collections) == 0
def test_limites_no_recortan_barras():
    cond, ax, _, _ = grafica("mm")
    ax.set_ylim(0, 105)

    aplicar(ax, cond, "mm", ic=False, barras=True)

    abajo, arriba = ax.get_ylim()
    assert abajo <= 60.0
    assert arriba >= 110.0


def test_covarianza_invalida_no_muestra_banda():
    cond, ax, _, _ = grafica("residuos")
    cond["_morrison_covar"] = np.array([
        [1.0, 0.0],
        [0.0, -1.0],
    ])

    aplicar(ax, cond, "residuos", ic=True, barras=False)

    assert len(ax.collections) == 0


def test_vista_lineal_no_hace_transformaciones_morrison():
    cond, ax, puntos, curva = grafica("mm")
    x = np.array(puntos.get_xdata())
    y = np.array(puntos.get_ydata())

    aplicar(ax, cond, "lb", ic=True, barras=True)

    np.testing.assert_array_equal(puntos.get_xdata(), x)
    np.testing.assert_array_equal(puntos.get_ydata(), y)
    assert len(ax.collections) == 0


def test_superplot_preserva_curva_y_agrega_replicas():
    cond, ax, puntos, curva = grafica("mm")
    y_curva = np.array(curva.get_ydata())

    renderizar_incertidumbre_en_axes(
        ax, [cond], 3, False, "mm", False, True, "superplot"
    )

    np.testing.assert_allclose(puntos.get_xdata(), [0.0, 2.0])
    np.testing.assert_array_equal(curva.get_ydata(), y_curva)
    assert any(
        linea.get_label() == "_nolegend_"
        and len(linea.get_xdata()) == 6
        for linea in ax.lines
    )


def test_dos_condiciones_morrison_con_curvas_nativas(monkeypatch):
    from types import SimpleNamespace
    import morrison_kcu as morrison

    monkeypatch.setattr(
        morrison, "_detectar_idioma", lambda ventana=None: "es"
    )

    cond_a = datos()
    cond_b = dict(
        datos(),
        name="Inhibidor B",
        K_val=4.0,
        v=np.array([89.0, 100.0, 111.0, 65.0, 69.0, 73.0]),
    )

    fig = Figure()
    ax = fig.subplots()

    ventana = SimpleNamespace(
        ax=ax,
        figura=fig,
        resultados_cineticos=[cond_a, cond_b],
        Et_val=10.0,
        colores=["blue", "red"],
        marcadores=["o", "s"],
        modo_grafico="color",
    )
    gestor = SimpleNamespace(
        ventana=ventana,
        _color_texto_lienzo_actual=lambda: ("black", "gray", "red"),
        _obtener_simbolo_unidad=lambda tipo: "",
        _bandas_ic_activas=lambda: False,
    )

    morrison.GestorMorrisonKCU._dibujar_curva_morrison(gestor)

    curvas = {}
    for nombre in ("Inhibidor A", "Inhibidor B"):
        indice = next(
            i for i, linea in enumerate(ax.lines)
            if linea.get_label() == nombre
        )
        curva = ax.lines[indice + 1]
        curvas[nombre] = (curva, np.array(curva.get_ydata()))

    renderizar_incertidumbre_en_axes(
        ax, [cond_a, cond_b], 3, False, "mm", True, True, "sd"
    )

    for nombre, (curva, valores_originales) in curvas.items():
        np.testing.assert_array_equal(curva.get_ydata(), valores_originales)
        puntos = next(
            linea for linea in ax.lines if linea.get_label() == nombre
        )
        np.testing.assert_allclose(puntos.get_xdata(), [0.0, 2.0])