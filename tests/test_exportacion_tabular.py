import csv

import pandas as pd
import pytest
from openpyxl import load_workbook

import componentes_kcu as componentes


@pytest.fixture
def tablas():
    """Prepara datos conocidos para exportar."""
    metadatos = pd.DataFrame({
        "Campo": ["Modelo", "Tratamiento"],
        "Valor": ["Michaelis-Menten", "OLS"],
    })

    resultados = pd.DataFrame({
        "Condición": ["Control", "Inhibidor, A"],
        "Vmax": [10.5, 8.25],
    })

    datos = pd.DataFrame({
        "[S]": [1.0, 2.0, 4.0],
        "v": [2.5, 4.0, 6.25],
    })

    diagnostico = pd.DataFrame({
        "Modelo": ["Competitivo"],
        "AICc": [12.5],
    })

    return metadatos, resultados, datos, diagnostico


def test_exportar_excel(tmp_path, tablas):
    """Exporta un Excel temporal y comprueba sus hojas y valores."""
    archivo = tmp_path / "reporte.xlsx"

    componentes.escribir_reporte_tabular(
        str(archivo),
        True,
        *tablas,
    )

    libro = load_workbook(
        archivo,
        read_only=True,
        data_only=True,
    )

    try:
        assert libro.sheetnames == [
            "Kinetic_Results",
            "Raw_Data",
            "Inhibition_Diagnostics",
        ]

        hoja_resultados = libro["Kinetic_Results"]

        assert hoja_resultados["A1"].value == "Campo"
        assert hoja_resultados["B2"].value == "Michaelis-Menten"
        assert hoja_resultados["A6"].value == "Condición"
        assert hoja_resultados["A8"].value == "Inhibidor, A"
        assert hoja_resultados["B8"].value == pytest.approx(8.25)

        hoja_datos = libro["Raw_Data"]

        assert hoja_datos["A4"].value == pytest.approx(4.0)
        assert hoja_datos["B4"].value == pytest.approx(6.25)

        hoja_diagnostico = libro["Inhibition_Diagnostics"]
        assert hoja_diagnostico["A2"].value == "Competitivo"

    finally:
        libro.close()


def test_exportar_csv(tmp_path, tablas, monkeypatch):
    """Exporta un CSV temporal y comprueba sus secciones y valores."""
    titulos = {
        "csv_sec_meta": "METADATOS",
        "csv_sec_res": "RESULTADOS",
        "csv_sec_raw": "DATOS",
        "csv_sec_diag": "DIAGNOSTICO",
    }

    # Usamos títulos fijos para que la prueba no dependa del idioma activo.
    monkeypatch.setattr(
        componentes,
        "t",
        lambda clave: titulos[clave],
    )

    archivo = tmp_path / "reporte.csv"

    componentes.escribir_reporte_tabular(
        str(archivo),
        False,
        *tablas,
    )

    with archivo.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as f:
        filas = list(csv.reader(f))

    assert ["METADATOS"] in filas
    assert ["RESULTADOS"] in filas
    assert ["DATOS"] in filas
    assert ["DIAGNOSTICO"] in filas

    assert ["Modelo", "Michaelis-Menten"] in filas
    assert ["Inhibidor, A", "8.25"] in filas
    assert ["4.0", "6.25"] in filas
    assert ["Competitivo", "12.5"] in filas