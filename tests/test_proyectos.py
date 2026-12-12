import json
import pytest
from types import SimpleNamespace
from unittest.mock import Mock

import proyectos_kcu as proyectos


class Celda:
    """Simula una celda de la tabla."""

    def __init__(self, texto):
        self._texto = str(texto)

    def text(self):
        return self._texto


class Tabla:
    """Simula las operaciones de tabla usadas al guardar y cargar."""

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
    """Prepara un gestor con controles simulados, sin crear una ventana."""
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


def test_guardar_y_restaurar_proyecto(tmp_path, monkeypatch):
    """Guarda un proyecto temporal y comprueba los datos restaurados."""
    monkeypatch.setattr(proyectos, "QTableWidgetItem", Celda)

    archivo = tmp_path / "ensayo.kcu"

    original = gestor_falso(
        Tabla(
            ["[S]", "v"],
            [["1", "2"], ["2", "4"], ["", ""]],
        )
    )

    guardado_correcto = (
        proyectos.GestorProyectosKCU._escribir_kcu_en_disco(
            original,
            str(archivo),
        )
    )
    assert guardado_correcto is True

    guardado = json.loads(archivo.read_text(encoding="utf-8"))

    assert guardado["columnas"] == ["[S]", "v"]
    assert guardado["datos"] == [["1", "2"], ["2", "4"], ["", ""]]
    assert guardado["notas_proyecto"] == "Ensayo de inhibición"
    assert guardado["metadatos_strenda"]["enzima"] == "β-galactosidasa"

    # Crear un segundo gestor con datos diferentes y cargar el archivo.
    destino = gestor_falso(
        Tabla(["otro", "dato"], [["9", "9"]])
    )
    destino.notas_proyecto = ""
    destino.ventana.combo_modelos.currentIndex.return_value = 0
    destino.ventana.chk_ponderacion.isChecked.return_value = False
    destino.ventana.input_et.text.return_value = ""

    carga_correcta = (
        proyectos.GestorProyectosKCU.abrir_proyecto_desde_ruta(
            destino,
            str(archivo),
            confirmar_sin_guardar=False,
        )
    )
    assert carga_correcta is True

    restaurado = destino.construir_diccionario_kcu()

    assert restaurado["columnas"] == guardado["columnas"]
    assert restaurado["datos"] == guardado["datos"]
    assert restaurado["notas_proyecto"] == guardado["notas_proyecto"]
    assert restaurado["metadatos_strenda"] == guardado["metadatos_strenda"]

    for clave in ("modelo_idx", "ponderacion", "et_texto"):
        assert (
            restaurado["configuracion"][clave]
            == guardado["configuracion"][clave]
        )

    assert destino.ventana._proyecto_modificado is False


def test_archivo_invalido_no_sobrescribe_la_tabla(tmp_path, monkeypatch):
    """Un JSON inválido debe rechazarse sin reemplazar la tabla existente."""
    mensajes = SimpleNamespace(critical=Mock())
    monkeypatch.setattr(proyectos, "QMessageBox", mensajes)

    archivo = tmp_path / "invalido.kcu"
    archivo.write_text("{ archivo no valido", encoding="utf-8")

    gestor = gestor_falso(
        Tabla(["[S]", "v"], [["1", "2"]])
    )

    carga_correcta = (
        proyectos.GestorProyectosKCU.abrir_proyecto_desde_ruta(
            gestor,
            str(archivo),
            confirmar_sin_guardar=False,
        )
    )

    assert carga_correcta is False
    assert gestor.ventana.tabla_datos.datos == [["1", "2"]]

@pytest.mark.parametrize(
    "problema",
    [
        "fila_invalida",
        "modelo_invalido",
        "metadatos_invalidos",
        "configuracion_invalida",
    ],
)
def test_estructura_invalida_no_modifica_proyecto_actual(
    tmp_path, monkeypatch, problema
):
    monkeypatch.setattr(proyectos, "QTableWidgetItem", Celda)

    mensajes = SimpleNamespace(critical=Mock())
    monkeypatch.setattr(proyectos, "QMessageBox", mensajes)

    gestor = gestor_falso(
        Tabla(["[S]", "v"], [["1", "2"], ["3", "4"]])
    )
    gestor.ruta_proyecto_actual = str(tmp_path / "original.kcu")

    # Estado que debe conservarse si el archivo no se puede abrir.
    columnas_antes = list(gestor.ventana.tabla_datos.columnas)
    datos_antes = [
        fila.copy() for fila in gestor.ventana.tabla_datos.datos
    ]
    modelo_antes = gestor.ventana.combo_modelos.currentIndex()
    ponderacion_antes = gestor.ventana.chk_ponderacion.isChecked()
    et_antes = gestor.ventana.input_et.text()
    notas_antes = gestor.notas_proyecto
    metadatos_antes = dict(gestor.metadatos_strenda)
    ruta_antes = gestor.ruta_proyecto_actual

    # JSON válido con contenido diferente al proyecto actual.
    proyecto = {
        "columnas": ["Concentración nueva", "Velocidad nueva"],
        "datos": [["10", "20"], ["30", "40"]],
        "configuracion": {
            "modelo_idx": 0,
            "ponderacion": False,
            "et_texto": "5",
            "calculado": False,
        },
        "notas_proyecto": "Notas distintas",
        "metadatos_strenda": {"enzima": "Otra enzima"},
    }

    if problema == "fila_invalida":
        proyecto["datos"][1] = 42
    elif problema == "modelo_invalido":
        proyecto["configuracion"]["modelo_idx"] = "no es un número"
    elif problema == "metadatos_invalidos":
        proyecto["metadatos_strenda"] = "no es un objeto"
    else:
        proyecto["configuracion"] = "no es un objeto"

    archivo = tmp_path / "estructura_invalida.kcu"
    archivo.write_text(
        json.dumps(proyecto),
        encoding="utf-8",
    )

    exito = proyectos.GestorProyectosKCU.abrir_proyecto_desde_ruta(
        gestor,
        str(archivo),
        confirmar_sin_guardar=False,
    )

    assert exito is False
    mensajes.critical.assert_called_once()

    assert gestor.ventana.tabla_datos.columnas == columnas_antes
    assert gestor.ventana.tabla_datos.datos == datos_antes
    assert gestor.ventana.combo_modelos.currentIndex() == modelo_antes
    assert gestor.ventana.chk_ponderacion.isChecked() == ponderacion_antes
    assert gestor.ventana.input_et.text() == et_antes
    assert gestor.notas_proyecto == notas_antes
    assert gestor.metadatos_strenda == metadatos_antes
    assert gestor.ruta_proyecto_actual == ruta_antes
    assert gestor.ventana._proyecto_modificado is True

def test_guardado_fallido_no_destruye_archivo_existente(
    tmp_path, monkeypatch
):
    # El archivo existe solo en una carpeta temporal de pytest.
    archivo = tmp_path / "proyecto_original.kcu"
    texto_original = (
        '{"columnas": ["[S]", "v"], "datos": [["1", "2"]]}'
    )
    archivo.write_text(texto_original, encoding="utf-8")
    contenido_original = archivo.read_bytes()

    gestor = gestor_falso(
        Tabla(["[S]", "v"], [["1", "2"], ["3", "4"]])
    )
    gestor.ruta_proyecto_actual = str(archivo)
    gestor.ventana._proyecto_modificado = True

    mensajes = SimpleNamespace(critical=Mock())
    monkeypatch.setattr(proyectos, "QMessageBox", mensajes)

    def escribir_y_fallar(datos, salida, **kwargs):
        salida.write('{"proyecto_incompleto":')
        raise OSError("Error de escritura simulado")

    monkeypatch.setattr(proyectos.json, "dump", escribir_y_fallar)

    exito = proyectos.GestorProyectosKCU._escribir_kcu_en_disco(
        gestor, str(archivo)
    )

    assert exito is False
    mensajes.critical.assert_called_once()
    assert archivo.read_bytes() == contenido_original
    assert gestor.ruta_proyecto_actual == str(archivo)
    assert gestor.ventana._proyecto_modificado is True
    gestor.registrar_ruta_reciente.assert_not_called()

def test_fallo_al_reemplazar_conserva_original_y_limpia_temporal(
    tmp_path, monkeypatch
):
    archivo = tmp_path / "original.kcu"
    archivo.write_text(
        '{"columnas": ["s", "v"], "datos": []}',
        encoding="utf-8",
    )
    contenido_original = archivo.read_bytes()

    gestor = gestor_falso(
        Tabla(["s", "v"], [["1", "2"]])
    )
    gestor.ruta_proyecto_actual = str(archivo)
    gestor.ventana._proyecto_modificado = True

    mensajes = SimpleNamespace(critical=Mock())
    monkeypatch.setattr(proyectos, "QMessageBox", mensajes)

    def fallo_reemplazo(origen, destino):
        raise PermissionError("Reemplazo denegado en prueba")

    monkeypatch.setattr(proyectos.os, "replace", fallo_reemplazo)

    exito = proyectos.GestorProyectosKCU._escribir_kcu_en_disco(
        gestor, str(archivo)
    )

    assert exito is False
    mensajes.critical.assert_called_once()
    assert archivo.read_bytes() == contenido_original
    assert gestor.ruta_proyecto_actual == str(archivo)
    assert gestor.ventana._proyecto_modificado is True
    gestor.registrar_ruta_reciente.assert_not_called()

    # No debe quedar el archivo temporal en esta carpeta.
    assert sorted(p.name for p in tmp_path.iterdir()) == ["original.kcu"]

@pytest.mark.parametrize(
    "problema",
    ["fila_invalida", "modelo_invalido", "metadatos_invalidos"],
)
def test_estructura_invalida_no_modifica_proyecto_actual(
    tmp_path, monkeypatch, problema
):
    monkeypatch.setattr(proyectos, "QTableWidgetItem", Celda)

    mensajes = SimpleNamespace(critical=Mock())
    monkeypatch.setattr(proyectos, "QMessageBox", mensajes)

    gestor = gestor_falso(
        Tabla(["[S]", "v"], [["1", "2"], ["3", "4"]])
    )
    gestor.ruta_proyecto_actual = str(tmp_path / "original.kcu")

    # Estado que debe conservarse si el archivo no se puede abrir.
    columnas_antes = list(gestor.ventana.tabla_datos.columnas)
    datos_antes = [
        fila.copy() for fila in gestor.ventana.tabla_datos.datos
    ]
    modelo_antes = gestor.ventana.combo_modelos.currentIndex()
    ponderacion_antes = gestor.ventana.chk_ponderacion.isChecked()
    et_antes = gestor.ventana.input_et.text()
    notas_antes = gestor.notas_proyecto
    metadatos_antes = dict(gestor.metadatos_strenda)
    ruta_antes = gestor.ruta_proyecto_actual

    # JSON válido con contenido diferente al proyecto actual.
    proyecto = {
        "columnas": ["Concentración nueva", "Velocidad nueva"],
        "datos": [["10", "20"], ["30", "40"]],
        "configuracion": {
            "modelo_idx": 0,
            "ponderacion": False,
            "et_texto": "5",
            "calculado": False,
        },
        "notas_proyecto": "Notas distintas",
        "metadatos_strenda": {"enzima": "Otra enzima"},
    }

    if problema == "fila_invalida":
        proyecto["datos"][1] = 42
    elif problema == "modelo_invalido":
        proyecto["configuracion"]["modelo_idx"] = "no es un número"
    else:
        proyecto["metadatos_strenda"] = "no es un objeto"

    archivo = tmp_path / "estructura_invalida.kcu"
    archivo.write_text(
        json.dumps(proyecto),
        encoding="utf-8",
    )

    exito = proyectos.GestorProyectosKCU.abrir_proyecto_desde_ruta(
        gestor,
        str(archivo),
        confirmar_sin_guardar=False,
    )

    assert exito is False
    mensajes.critical.assert_called_once()

    assert gestor.ventana.tabla_datos.columnas == columnas_antes
    assert gestor.ventana.tabla_datos.datos == datos_antes
    assert gestor.ventana.combo_modelos.currentIndex() == modelo_antes
    assert gestor.ventana.chk_ponderacion.isChecked() == ponderacion_antes
    assert gestor.ventana.input_et.text() == et_antes
    assert gestor.notas_proyecto == notas_antes
    assert gestor.metadatos_strenda == metadatos_antes
    assert gestor.ruta_proyecto_actual == ruta_antes
    assert gestor.ventana._proyecto_modificado is True