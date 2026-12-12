from types import SimpleNamespace
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from componentes_kcu import escribir_xml_strenda
from estadistica_kcu import (
    calcular_estadisticos_prism,
    GestorEstadisticaKCU,
)


@pytest.fixture
def condicion():
    """Prepara un resultado cinético con estadísticas conocidas."""
    datos = {
        "name": "Control & ácido",
        "S": np.array([1.0, 2.0, 3.0, 4.0, 5.0]),
        "v": np.array([3.0, 5.0, 5.0, 8.0, 9.0]),
        "Vmax": 10.0,
        "Vmax_err": 1.0,
        "K_name": "Km",
        "K_val": 2.0,
        "K_err": 0.2,
        "RMSE": 0.25,
        "Shapiro_p": 0.5,
    }

    return calcular_estadisticos_prism(
        datos,
        tipo_modelo=0,
    )


def generar_xml(archivo, condicion):
    """Crea el XML y aplica la actualización estadística."""
    metadatos = {
        "enzima": "β-galactosidasa & enzima",
        "temp": "25",
        "ph": "7",
        "buffer": "fosfato",
    }

    escribir_xml_strenda(
        str(archivo),
        metadatos,
        "Michaelis-Menten",
        "OLS",
        [condicion],
        0,
        False,
    )

    ventana = SimpleNamespace(
        resultados_cineticos=[condicion],
    )
    gestor = SimpleNamespace(ventana=ventana)

    GestorEstadisticaKCU._actualizar_xml_strenda_prism(
        gestor,
        str(archivo),
    )

    return ET.parse(archivo).getroot()


def test_xml_conserva_datos_y_estadisticas(tmp_path, condicion):
    """Comprueba metadatos, resultados, intervalos y datos experimentales."""
    raiz = generar_xml(
        tmp_path / "resultado.xml",
        condicion,
    )

    assert raiz.tag == "EnzymeML"

    enzima = raiz.find("ExperimentalConditions/Enzyme")
    assert enzima.get("identity") == "β-galactosidasa & enzima"

    resultado = raiz.find("KineticParameters/Condition")
    assert resultado.get("name") == "Control & ácido"

    vmax = resultado.find("Parameter[@name='Vmax']")
    km = resultado.find("Parameter[@name='Km']")

    assert float(vmax.get("value")) == pytest.approx(10.0)

    # El XML guarda estos valores con cuatro decimales.
    assert float(vmax.get("lowerCI")) == pytest.approx(
        condicion["Vmax_ci95"][0],
        abs=0.00005,
    )
    assert float(vmax.get("upperCI")) == pytest.approx(
        condicion["Vmax_ci95"][1],
        abs=0.00005,
    )

    assert float(km.get("lowerCI")) == pytest.approx(
        condicion["K_ci95"][0],
        abs=0.00005,
    )
    assert float(km.get("upperCI")) == pytest.approx(
        condicion["K_ci95"][1],
        abs=0.00005,
    )

    gl = resultado.find("GoodnessOfFit[@metric='df']")
    assert gl.get("value") == "3"

    r2 = resultado.find("GoodnessOfFit[@metric='R2']")
    assert float(r2.get("value")) == pytest.approx(
        condicion["R2"],
        abs=0.00005,
    )

    puntos = raiz.findall("ExperimentalData/DataSet/DataPoint")
    assert len(puntos) == 5
    assert float(puntos[-1].get("S")) == 5.0
    assert float(puntos[-1].get("v")) == 9.0


def test_xml_intervalos_no_disponibles(tmp_path, condicion):
    """Si no hay error estándar válido, el XML debe indicar N/A."""
    condicion["Vmax_err"] = 0.0
    condicion["K_err"] = 0.0

    calcular_estadisticos_prism(
        condicion,
        tipo_modelo=0,
    )

    raiz = generar_xml(
        tmp_path / "sin_intervalos.xml",
        condicion,
    )

    resultado = raiz.find("KineticParameters/Condition")

    for nombre in ("Vmax", "Km"):
        parametro = resultado.find(
            f"Parameter[@name='{nombre}']"
        )
        assert parametro.get("lowerCI") == "N/A"
        assert parametro.get("upperCI") == "N/A"