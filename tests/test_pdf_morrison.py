import sys
from types import SimpleNamespace

import numpy as np
import pytest
from matplotlib.axes import Axes

import morrison_kcu as morrison


class VentanaSimulada:
    pass


class SenalSimulada:
    def __init__(self):
        self.valores = []

    def emit(self, valor):
        self.valores.append(valor)


def instalar_trabajador(monkeypatch):
    """Prepara un trabajador simulado y le aplica el tratamiento de Morrison."""

    class TrabajadorSimulado:
        def __init__(self, datos):
            self.data = datos
            self.exito = SenalSimulada()
            self.error = SenalSimulada()
            self.ejecuciones_originales = 0

        def run(self):
            self.ejecuciones_originales += 1

    modulo = sys.modules[__name__]

    monkeypatch.setattr(
        modulo,
        "WorkerPDF",
        TrabajadorSimulado,
        raising=False,
    )

    ventana = VentanaSimulada()
    gestor = SimpleNamespace(ventana=ventana)

    gestor._generar_pdf_morrison = lambda datos: (
        morrison.GestorMorrisonKCU._generar_pdf_morrison(
            gestor,
            datos,
        )
    )

    morrison.GestorMorrisonKCU._parchear_worker_pdf(gestor)

    return TrabajadorSimulado


def datos_morrison(archivo, vista):
    """Prepara datos conocidos para generar un PDF temporal."""
    inhibidor = np.array([0.0, 1.0, 5.0, 10.0, 20.0])

    velocidades = morrison.evaluar_morrison(
        inhibidor,
        10.0,   # [E]t
        100.0,  # v0
        2.0,    # Ki_app
    )

    return {
        "ruta": str(archivo),
        "tipo_modelo": 3,
        "rb_checked": vista,
        "datos_raw": [
            [str(x), f"{v:.4f}"]
            for x, v in zip(inhibidor, velocidades)
        ],
        "cols_raw": ["[I]t", "v"],
        "et_texto": "10",
        "resultados_cineticos": [
            {
                "name": "Inhibidor A",
                "S": inhibidor,
                "v": velocidades,
                "Et_usado": 10.0,
                "Vmax": 100.0,
                "K_val": 2.0,
                "IC50_morrison": 7.0,
                "razon_et_ki": 5.0,
            }
        ],
        "colores": ["blue"],
        "marcadores": ["o"],
        "ponderacion": False,
        "cols_res": ["Condicion", "Ki_app"],
        "datos_res": [["Inhibidor A", "2.0"]],
    }


@pytest.mark.parametrize("vista", ["mm", "residuos"])
def test_pdf_morrison_incluye_cero_y_resultados(
    tmp_path,
    monkeypatch,
    vista,
):
    """Comprueba la generación del PDF para curva y residuos."""
    monkeypatch.setattr(
        morrison,
        "_detectar_idioma",
        lambda ventana=None: "es",
    )

    trabajador_cls = instalar_trabajador(monkeypatch)

    paginas = []
    tablas = []
    puntos = []

    pdf_original = morrison.PdfPages
    tabla_original = Axes.table
    plot_original = Axes.plot

    class PdfObservado(pdf_original):
        def savefig(self, *args, **kwargs):
            paginas.append(1)
            return super().savefig(*args, **kwargs)

    def observar_tabla(ejes, *args, **kwargs):
        tablas.append(
            (kwargs.get("colLabels"), kwargs.get("cellText"))
        )
        return tabla_original(ejes, *args, **kwargs)

    def observar_plot(ejes, *args, **kwargs):
        if kwargs.get("label") == "Inhibidor A":
            puntos.append(
                np.asarray(args[0], dtype=float).copy()
            )
        return plot_original(ejes, *args, **kwargs)

    monkeypatch.setattr(morrison, "PdfPages", PdfObservado)
    monkeypatch.setattr(Axes, "table", observar_tabla)
    monkeypatch.setattr(Axes, "plot", observar_plot)

    archivo = tmp_path / "morrison.pdf"
    datos = datos_morrison(archivo, vista)

    trabajador = trabajador_cls(datos)
    trabajador.run()

    assert trabajador.error.valores == []
    assert trabajador.exito.valores == [str(archivo)]
    assert trabajador.ejecuciones_originales == 0

    assert archivo.read_bytes().startswith(b"%PDF-")
    assert len(paginas) == 2
    assert (datos["cols_res"], datos["datos_res"]) in tablas

    # Comprueba que se incluya el punto sin inhibidor.
    assert len(puntos) == 1
    np.testing.assert_allclose(
        puntos[0],
        [0.0, 1.0, 5.0, 10.0, 20.0],
    )


def test_pdf_otro_modelo_usa_trabajador_original(monkeypatch):
    """Un modelo distinto de Morrison debe usar el trabajador original."""
    trabajador_cls = instalar_trabajador(monkeypatch)

    trabajador = trabajador_cls({"tipo_modelo": 0})
    trabajador.run()

    assert trabajador.ejecuciones_originales == 1
    assert trabajador.error.valores == []

def test_pdf_morrison_textos_y_tabla_dentro_de_sus_limites(
    tmp_path, monkeypatch
):
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    monkeypatch.setattr(
        morrison, "_detectar_idioma", lambda ventana=None: "es"
    )

    datos = datos_morrison(tmp_path / "limites.pdf", "mm")
    nombre = "v(Inhibidor A, pot.)"
    datos["resultados_cineticos"][0]["name"] = nombre

    datos["cols_res"] = [
        "Condición",
        "Ki_app\n[IC 95%]",
        "v0\n[IC 95%]",
        "IC50\n[IC 95%]",
        "v0/[E]t",
        "[E]t / Ki_app",
        "R²",
        "RMSE",
        "Shapiro (p-val)",
    ]
    datos["datos_res"] = [[
        nombre,
        "0.5377\n[0.07407, 1.001]",
        "97.65\n[92.1, 103.2]",
        "5.538\n[5.074, 6.001]",
        "9.765",
        "18.6",
        "0.9805",
        "5.154",
        "0.041 *",
    ]]

    errores = []
    pdf_original = morrison.PdfPages

    class PdfObservado(pdf_original):
        def savefig(self, fig, *args, **kwargs):
            es_pagina_resultados = any(
                "Interpretación del Régimen" in texto.get_text()
                for texto in fig.texts
            )

            if es_pagina_resultados:
                canvas = FigureCanvasAgg(fig)
                canvas.draw()
                renderer = canvas.get_renderer()

                for texto in fig.texts:
                    caja = texto.get_window_extent(renderer)
                    if caja.x0 < fig.bbox.x0 or caja.x1 > fig.bbox.x1:
                        errores.append(
                            "Texto fuera de la página: "
                            + texto.get_text()[:60]
                        )

                for ax in fig.axes:
                    for tabla in ax.tables:
                        for (fila, col), celda in tabla.get_celld().items():
                            caja = celda.get_window_extent(renderer)
                            texto = celda.get_text().get_window_extent(renderer)

                            if fila == 1 and col == 0:
                                print(
                                    "\nContenido de la celda:",
                                    repr(celda.get_text().get_text()),
                                )
                                print("Ancho de celda:", caja.width)
                                print("Ancho de texto:", texto.width)
                                print(
                                    "Fuente:",
                                    celda.get_text().get_fontname(),
                                    "Tamaño:",
                                    celda.get_text().get_fontsize(),
                                )

                            if (
                                texto.x0 < caja.x0 - 0.5
                                or texto.x1 > caja.x1 + 0.5
                            ):
                                errores.append(
                                    f"Texto fuera de celda ({fila}, {col})"
                                )

            return super().savefig(fig, *args, **kwargs)

    monkeypatch.setattr(morrison, "PdfPages", PdfObservado)
    gestor = SimpleNamespace(ventana=VentanaSimulada())

    morrison.GestorMorrisonKCU._generar_pdf_morrison(gestor, datos)

    assert errores == [], "\n".join(errores)

def test_pdf_residuos_morrison_ordena_linea_con_replicas_al_final(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        morrison, "_detectar_idioma", lambda ventana=None: "es"
    )

    datos = datos_morrison(
        tmp_path / "residuos_ordenados.pdf", "residuos"
    )
    x = np.array([0., 1., 5., 10., 80., 0., 0., 5., 5.])
    v = np.array([100., 90., 45., 24., 1., 95., 105., 40., 50.])

    datos["resultados_cineticos"][0]["S"] = x.copy()
    datos["resultados_cineticos"][0]["v"] = v.copy()

    lineas = []
    plot_original = Axes.plot

    def observar(ejes, *args, **kwargs):
        if kwargs.get("alpha") == 0.35:
            lineas.append((
                np.array(args[0], copy=True),
                np.array(args[1], copy=True),
            ))
        return plot_original(ejes, *args, **kwargs)

    monkeypatch.setattr(Axes, "plot", observar)

    gestor = SimpleNamespace(ventana=VentanaSimulada())
    morrison.GestorMorrisonKCU._generar_pdf_morrison(gestor, datos)

    assert len(lineas) == 1

    orden = np.argsort(x, kind="stable")
    residuos = v - morrison.evaluar_morrison(x, 10., 100., 2.)

    np.testing.assert_array_equal(lineas[0][0], x[orden])
    np.testing.assert_allclose(lineas[0][1], residuos[orden])

    # Dibujar el PDF no debe modificar los datos originales.
    np.testing.assert_array_equal(datos["resultados_cineticos"][0]["S"], x)
    np.testing.assert_array_equal(datos["resultados_cineticos"][0]["v"], v)
def test_pdf_residuos_morrison_ordena_linea_con_replicas_al_final(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        morrison, "_detectar_idioma", lambda ventana=None: "es"
    )

    datos = datos_morrison(
        tmp_path / "residuos_ordenados.pdf", "residuos"
    )
    x = np.array([0., 1., 5., 10., 80., 0., 0., 5., 5.])
    v = np.array([100., 90., 45., 24., 1., 95., 105., 40., 50.])

    datos["resultados_cineticos"][0]["S"] = x.copy()
    datos["resultados_cineticos"][0]["v"] = v.copy()

    lineas = []
    plot_original = Axes.plot

    def observar(ejes, *args, **kwargs):
        if kwargs.get("alpha") == 0.35:
            lineas.append((
                np.array(args[0], copy=True),
                np.array(args[1], copy=True),
            ))
        return plot_original(ejes, *args, **kwargs)

    monkeypatch.setattr(Axes, "plot", observar)

    gestor = SimpleNamespace(ventana=VentanaSimulada())
    morrison.GestorMorrisonKCU._generar_pdf_morrison(gestor, datos)

    assert len(lineas) == 1

    orden = np.argsort(x, kind="stable")
    residuos = v - morrison.evaluar_morrison(x, 10., 100., 2.)

    np.testing.assert_array_equal(lineas[0][0], x[orden])
    np.testing.assert_allclose(lineas[0][1], residuos[orden])

    # Dibujar el PDF no debe modificar los datos originales.
    np.testing.assert_array_equal(datos["resultados_cineticos"][0]["S"], x)
    np.testing.assert_array_equal(datos["resultados_cineticos"][0]["v"], v)