from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import proyectos_kcu as proyectos
import morrison_kcu as morrison


def preparar_gestores(
    monkeypatch,
    ruta,
    filtro,
    seleccionado,
    resultado_activo,
):
    """Prepara gestores y diálogos simulados, sin abrir ventanas."""
    dialogo = SimpleNamespace(
        getSaveFileName=lambda *args, **kwargs: (str(ruta), filtro)
    )
    monkeypatch.setattr(proyectos, "QFileDialog", dialogo)

    exportador_anterior = Mock(
        side_effect=lambda: dialogo.getSaveFileName()
    )
    guardado_kcu = Mock()

    gestor_proyectos = SimpleNamespace(
        _orig_exportar_proyecto=exportador_anterior,
        _escribir_kcu_en_disco=guardado_kcu,
    )

    ventana = SimpleNamespace(
        gestor_proyectos=gestor_proyectos,
        motor_cinetico=SimpleNamespace(ajustar_curva=Mock()),
        btn_calcular=SimpleNamespace(
            clicked=SimpleNamespace(
                disconnect=Mock(),
                connect=Mock(),
            )
        ),
        exportar_proyecto_kcu=Mock(),
    )

    exportador_morrison = Mock(
        side_effect=lambda: dialogo.getSaveFileName()
    )

    gestor_morrison = SimpleNamespace(
        ventana=ventana,
        INDICE_MORRISON=3,
        es_modo_morrison_seleccionado=lambda: seleccionado,
        es_resultado_morrison_activo=lambda: resultado_activo,
        _exportar_proyecto_modo_morrison=exportador_morrison,
        _orig_exportar_kcu=ventana.exportar_proyecto_kcu,
        _orig_dibujar_lb=Mock(),
        _orig_dibujar_eh=Mock(),
        _orig_dibujar_hw=Mock(),
    )

    morrison.GestorMorrisonKCU._instalar_hooks_motor_y_ui(
        gestor_morrison
    )

    return (
        gestor_proyectos,
        exportador_anterior,
        exportador_morrison,
        guardado_kcu,
    )


@pytest.mark.parametrize("extension", ["xlsx", "csv", "xml"])
@pytest.mark.parametrize(
    "seleccionado, resultado_activo",
    [(True, False), (False, True)],
)
def test_guardar_como_elige_exportador_morrison(
    tmp_path,
    monkeypatch,
    extension,
    seleccionado,
    resultado_activo,
):
    """Guardar como debe dirigirse al exportador de Morrison."""
    ruta = tmp_path / f"reporte.{extension}"

    gp, anterior, exportador, guardado = preparar_gestores(
        monkeypatch,
        ruta,
        f"Archivo (*.{extension})",
        seleccionado,
        resultado_activo,
    )

    proyectos.GestorProyectosKCU.guardar_como_o_exportar(gp)

    exportador.assert_called_once_with()
    anterior.assert_not_called()
    guardado.assert_not_called()


def test_guardar_como_modelos_clasicos_mantiene_exportador_previo(
    tmp_path,
    monkeypatch,
):
    """Los modelos clásicos deben conservar su exportador anterior."""
    gp, anterior, exportador, guardado = preparar_gestores(
        monkeypatch,
        tmp_path / "reporte.xlsx",
        "Excel (*.xlsx)",
        False,
        False,
    )

    proyectos.GestorProyectosKCU.guardar_como_o_exportar(gp)

    anterior.assert_called_once_with()
    exportador.assert_not_called()
    guardado.assert_not_called()


def test_guardar_como_kcu_usa_guardado_de_proyectos(
    tmp_path,
    monkeypatch,
):
    """Un archivo .kcu debe pasar por el guardado de proyectos."""
    ruta = tmp_path / "proyecto.kcu"

    gp, anterior, exportador, guardado = preparar_gestores(
        monkeypatch,
        ruta,
        "KineticCU Project (*.kcu)",
        True,
        False,
    )

    proyectos.GestorProyectosKCU.guardar_como_o_exportar(gp)

    exportador.assert_called_once_with()
    anterior.assert_not_called()
    guardado.assert_called_once_with(str(ruta))