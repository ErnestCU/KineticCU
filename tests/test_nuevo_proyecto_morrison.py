from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import proyectos_kcu as proyectos
import morrison_kcu as morrison


class Celda:
    """Simula una celda de la tabla."""

    def __init__(self, texto):
        self._texto = str(texto)

    def text(self):
        return self._texto


class Tabla:
    """Simula las operaciones de la tabla."""

    def __init__(self, columnas=(), datos=()):
        self.columnas = list(columnas)
        self.datos = [list(fila) for fila in datos]

    def columnCount(self):
        return len(self.columnas)

    def rowCount(self):
        return len(self.datos)

    def horizontalHeaderItem(self, columna):
        return Celda(self.columnas[columna])

    def item(self, fila, columna):
        return Celda(self.datos[fila][columna])

    def blockSignals(self, valor):
        pass

    def clear(self):
        self.columnas = []
        self.datos = []

    def setRowCount(self, cantidad):
        self.datos = [[] for _ in range(cantidad)]

    def setColumnCount(self, cantidad):
        self.columnas = [""] * cantidad
        self.datos = [
            [""] * cantidad
            for _ in self.datos
        ]

    def setHorizontalHeaderLabels(self, columnas):
        self.columnas = list(columnas)

    def setItem(self, fila, columna, celda):
        self.datos[fila][columna] = celda.text()


def gestor_falso(tabla):
    """Prepara un gestor con controles simulados."""

    combo = Mock()
    combo.currentIndex.return_value = 1
    combo.count.return_value = 4
    combo.setCurrentIndex.side_effect = lambda valor: setattr(
        combo.currentIndex,
        "return_value",
        valor,
    )

    casilla = Mock()
    casilla.isChecked.return_value = True
    casilla.setChecked.side_effect = lambda valor: setattr(
        casilla.isChecked,
        "return_value",
        valor,
    )

    texto = Mock()
    texto.text.return_value = "10"
    texto.setText.side_effect = lambda valor: setattr(
        texto.text,
        "return_value",
        valor,
    )

    ventana = SimpleNamespace(
        tabla_datos=tabla,
        combo_modelos=combo,
        chk_ponderacion=casilla,
        input_et=texto,
        resultados_cineticos=[],
        modo_grafico="color",
        grosor_linea=2.0,
        tabla_resultados=Mock(),
        figura=Mock(),
        canvas=Mock(),
        validar_estado_boton_calcular=Mock(),
        alternar_estado_controles=Mock(),
        statusbar=None,
        _proyecto_modificado=True,
    )

    gestor = SimpleNamespace(
        ventana=ventana,
        notas_proyecto="Ensayo de inhibición",
        metadatos_strenda={
            "enzima": "β-galactosidasa",
            "temp": "25",
            "ph": "7",
            "buffer": "fosfato",
        },
        registrar_ruta_reciente=Mock(),
        actualizar_indicadores_estado=Mock(),
        _vista_grafica_actual=lambda: "mm",
    )

    gestor.construir_diccionario_kcu = lambda: (
        proyectos.GestorProyectosKCU.construir_diccionario_kcu(gestor)
    )

    return gestor


class SenalSimulada:
    """Simula una señal de Qt que emite un valor booleano."""

    def __init__(self):
        self.funciones = []

    def connect(self, funcion):
        self.funciones.append(funcion)

    def disconnect(self):
        self.funciones.clear()

    def emit(self, valor):
        for funcion in list(self.funciones):
            funcion(valor)


def complemento_falso(ventana):
    return SimpleNamespace(
        ventana=ventana,
        config_ki_intrinseca={"activa": False},
        _asegurar_item_combo_morrison=Mock(),
        _actualizar_indicadores_modo_morrison=Mock(),
    )


@pytest.mark.parametrize("valor_senal", [False, True])
@pytest.mark.parametrize(
    "confirmar",
    [False, True],
    ids=["cancelar", "continuar"],
)
def test_accion_nuevo_con_gestor(tmp_path, confirmar, valor_senal):
    gestor = gestor_falso(Tabla(["[S]", "v"], [["1", "2"]]))
    v = gestor.ventana

    ruta_original = str(tmp_path / "anterior.kcu")
    gestor.ruta_proyecto_actual = ruta_original
    gestor.confirmar_cambios_sin_guardar = Mock(
        return_value=confirmar,
    )
    gestor.abrir_proyecto_desde_ruta = Mock()
    gestor.accion_nuevo_proyecto = lambda: (
        proyectos.GestorProyectosKCU.accion_nuevo_proyecto(gestor)
    )

    v.gestor_proyectos = gestor
    v.rb_mm = Mock()
    v.btn_calcular = Mock()

    original_ventana = Mock(return_value=True)
    v.nuevo_proyecto = original_ventana

    v.action_nuevo = SimpleNamespace(
        triggered=SenalSimulada(),
    )
    v.action_nuevo.triggered.connect(
        gestor.accion_nuevo_proyecto,
    )

    complemento = complemento_falso(v)

    morrison.GestorMorrisonKCU._integrar_persistencia_proyectos(
        complemento,
    )

    v.action_nuevo.triggered.emit(valor_senal)

    gestor.confirmar_cambios_sin_guardar.assert_called_once_with()
    original_ventana.assert_not_called()

    if not confirmar:
        assert v.tabla_datos.columnas == ["[S]", "v"]
        assert v.tabla_datos.datos == [["1", "2"]]
        assert gestor.ruta_proyecto_actual == ruta_original
        assert gestor.notas_proyecto == "Ensayo de inhibición"
        assert gestor.metadatos_strenda["enzima"] == "β-galactosidasa"
        assert v._proyecto_modificado is True

        complemento._asegurar_item_combo_morrison.assert_not_called()
        complemento._actualizar_indicadores_modo_morrison.assert_not_called()
        v.combo_modelos.setEnabled.assert_not_called()

    else:
        assert v.tabla_datos.columnas == ["c(S)", "v(Control)"]
        assert v.tabla_datos.rowCount() == 1
        assert gestor.ruta_proyecto_actual is None
        assert gestor.notas_proyecto == ""
        assert gestor.metadatos_strenda == {
            "enzima": "",
            "temp": "",
            "ph": "",
            "buffer": "",
        }
        assert v._proyecto_modificado is False

        complemento._asegurar_item_combo_morrison.assert_called_once_with()
        complemento._actualizar_indicadores_modo_morrison.assert_called_once_with()
        v.combo_modelos.setEnabled.assert_called_once_with(True)


@pytest.mark.parametrize("valor_senal", [False, True])
@pytest.mark.parametrize(
    "confirmar",
    [False, True],
    ids=["cancelar", "continuar"],
)
def test_accion_nuevo_sin_gestor(confirmar, valor_senal):
    original = Mock(return_value=confirmar)

    v = SimpleNamespace(
        nuevo_proyecto=original,
        action_nuevo=SimpleNamespace(
            triggered=SenalSimulada(),
        ),
        combo_modelos=Mock(),
    )

    complemento = complemento_falso(v)

    morrison.GestorMorrisonKCU._integrar_persistencia_proyectos(
        complemento,
    )

    v.action_nuevo.triggered.emit(valor_senal)

    original.assert_called_once_with()

    if confirmar:
        complemento._asegurar_item_combo_morrison.assert_called_once_with()
        complemento._actualizar_indicadores_modo_morrison.assert_called_once_with()
        v.combo_modelos.setEnabled.assert_called_once_with(True)
    else:
        complemento._asegurar_item_combo_morrison.assert_not_called()
        complemento._actualizar_indicadores_modo_morrison.assert_not_called()
        v.combo_modelos.setEnabled.assert_not_called()

@pytest.mark.parametrize("caso", ["invalido", "cancelado"])
def test_carga_rechazada_no_cambia_configuracion_morrison(
    tmp_path,
    monkeypatch,
    caso,
):
    import json

    gestor = gestor_falso(
        Tabla(["[I]", "v"], [["1", "55"]])
    )
    v = gestor.ventana
    v.gestor_proyectos = gestor

    gestor.accion_nuevo_proyecto = lambda: True
    gestor.confirmar_cambios_sin_guardar = Mock(
        return_value=False,
    )
    gestor.abrir_proyecto_desde_ruta = lambda ruta, **kw: (
        proyectos.GestorProyectosKCU.abrir_proyecto_desde_ruta(
            gestor,
            ruta,
            **kw,
        )
    )

    monkeypatch.setattr(
        proyectos,
        "QMessageBox",
        SimpleNamespace(critical=Mock()),
    )

    complemento = complemento_falso(v)
    complemento.config_ki_intrinseca = {
        "activa": True,
        "marcador": "original",
    }

    morrison.GestorMorrisonKCU._integrar_persistencia_proyectos(
        complemento,
    )

    ruta = tmp_path / "otro.kcu"
    ruta.write_text(
        json.dumps({
            "columnas": ["[I]", "v"],
            "datos": (
                [123]
                if caso == "invalido"
                else [["2", "3"]]
            ),
            "configuracion": {
                "morrison_ki_config": {
                    "activa": False,
                    "marcador": "nuevo",
                },
            },
        }),
        encoding="utf-8",
    )

    ok = gestor.abrir_proyecto_desde_ruta(
        str(ruta),
        confirmar_sin_guardar=(caso == "cancelado"),
    )

    assert ok is False
    assert v.tabla_datos.datos == [["1", "55"]]
    assert complemento.config_ki_intrinseca == {
        "activa": True,
        "marcador": "original",
    }

@pytest.mark.parametrize("con_config", [True, False])
def test_carga_exitosa_configura_morrison_antes_de_calcular(
    tmp_path,
    monkeypatch,
    con_config,
):
    import json

    gestor = gestor_falso(
        Tabla(["[I]", "v"], [["1", "55"]])
    )
    v = gestor.ventana
    v.gestor_proyectos = gestor

    gestor.accion_nuevo_proyecto = lambda: True
    gestor.abrir_proyecto_desde_ruta = lambda ruta, **kw: (
        proyectos.GestorProyectosKCU.abrir_proyecto_desde_ruta(
            gestor,
            ruta,
            **kw,
        )
    )

    monkeypatch.setattr(proyectos, "QTableWidgetItem", Celda)
    monkeypatch.setattr(
        proyectos,
        "QTimer",
        SimpleNamespace(singleShot=Mock()),
    )
    gestor._asegurar_limpio_tras_carga = Mock()

    v.btn_calcular = Mock()
    v.btn_calcular.isEnabled.return_value = True

    complemento = complemento_falso(v)
    complemento.config_ki_intrinseca = {
        "activa": True,
        "marcador": "original",
    }

    configuraciones_al_confirmar = []

    def confirmar():
        payload = gestor.construir_diccionario_kcu()
        configuraciones_al_confirmar.append(
            payload["configuracion"]["morrison_ki_config"]
        )
        return True

    gestor.confirmar_cambios_sin_guardar = Mock(
        side_effect=confirmar,
    )

    configuraciones_al_calcular = []
    v.ejecutar_calculo = lambda: configuraciones_al_calcular.append(
        dict(complemento.config_ki_intrinseca)
    )

    morrison.GestorMorrisonKCU._integrar_persistencia_proyectos(
        complemento,
    )

    cfg = {"calculado": True}
    if con_config:
        cfg["morrison_ki_config"] = {
            "activa": True,
            "marcador": "nuevo",
        }

    ruta = tmp_path / "valido.kcu"
    ruta.write_text(
        json.dumps({
            "columnas": ["[I]", "v"],
            "datos": [["2", "3"]],
            "configuracion": cfg,
        }),
        encoding="utf-8",
    )

    assert gestor.abrir_proyecto_desde_ruta(str(ruta)) is True

    # Durante la confirmación aún debe estar la configuración anterior.
    assert configuraciones_al_confirmar == [{
        "activa": True,
        "marcador": "original",
    }]

    if con_config:
        esperado = {"activa": True, "marcador": "nuevo"}
    else:
        esperado = {"activa": False, "marcador": "original"}

    # Al recalcular ya debe estar aplicada la configuración del archivo.
    assert configuraciones_al_calcular == [esperado]
    assert complemento.config_ki_intrinseca == esperado
    assert v.tabla_datos.datos == [["2", "3"]]