# -*- coding: utf-8 -*-
"""
Módulo nativo bilingüe (Inglés / Español) para KineticCU v2.0.
Cada clave almacena la tupla: (Texto en Inglés, Texto en Español).
"""

from PyQt6.QtCore import QSettings, QLocale
from PyQt6.QtWidgets import QMessageBox, QDialogButtonBox


GUIA_EN = """
<h3>--- QUICK START GUIDE (KineticCU v2.0) ---</h3>

<b>1. DATA ENTRY &amp; VALIDATION:</b><br>
- <i>Manual Entry:</i> Enter substrate concentrations [S] in the first column and initial velocities (v) in the remaining columns (one per condition/inhibitor).<br>
- <i>Paste from Excel (Ctrl+V):</i> Copy a block from any spreadsheet and paste it directly into the table.
  Column headers are automatically detected if the first row contains non-numeric text, and both European (1.234,56)
  and Anglo-Saxon (1,234.56) decimal formats are normalized automatically.<br>
- <i>Import File:</i> Go to File → "Import Data (Excel/CSV)..." to load full datasets with strict
  integrity validation (letters, emojis, and negative numbers are rejected automatically).<br><br>

<b>2. KEYBOARD SHORTCUTS:</b><br>
- <b>Ctrl+Z</b> — Undo last change (up to 30 steps; restores both cell data and column headers atomically).<br>
- <b>Ctrl+Y</b> — Redo an undone change.<br>
- <b>F5</b> — Run calculation (equivalent to clicking Calculate).<br>
- <b>Ctrl+1</b> to <b>Ctrl+5</b> — Switch graph views instantaneously.<br>
- <b>Delete / Backspace</b> — Clear selected cell(s) or last character.<br>
- <b>Ctrl+C / Ctrl+V</b> — Copy and paste Excel-compatible cell ranges.<br><br>

<b>3. CUSTOMIZATION (Units &amp; Names):</b><br>
- <b>Double-click</b> on any column header (e.g., 'v(Inhibitor 1)') to rename it and include your units
  (e.g., 'Aspirin [µM/min]'). Plots and all exported reports inherit these labels.<br>
- Enter Total Enzyme Concentration <b>[E]t</b> (optional) to unlock <b>kcat</b> (= Vmax / [E]t) and
  <b>kcat/K</b> (Catalytic Efficiency).<br><br>

<b>4. ANALYSIS &amp; VISUALIZATION:</b><br>
- Analytical tools remain locked until valid data (≥ 3 points with S &gt; 0 and v &gt; 0) is detected.<br>
- Click <b>"Calculate"</b> (or press <b>F5</b>) to fit the selected kinetic model via Non-Linear Least Squares (NLLS).<br>
- Use the <b>Model Selector</b> to switch between Michaelis-Menten, Hill (Allosteric), or Substrate Inhibition.<br>
- Go to <b>Edit → "Plot Settings..."</b> to configure Color vs. Black &amp; White publication mode and line thickness.<br><br>

<b>5. RESULTS TABLE — STATISTICAL INDICATORS:</b><br>
- Parameters are shown with <b>95% Confidence Intervals</b> [lower, upper], <b>RMSE</b>, and <b>Shapiro-Wilk (p-val)</b>.<br>
- Values marked with <b>*</b> and highlighted in <span style="background-color:#FFC8C8;">red</span> indicate
  p &lt; 0.05 (normality of residuals rejected).<br><br>

<b>6. ADVANCED DIAGNOSTICS &amp; EXPORT:</b><br>
- Click <b>"Inhibition Diagnostics (AICc)"</b> to run a multivariable Global Fit across Competitive, Non-Competitive,
  Uncompetitive, and Mixed mechanisms ranked by <b>Akaike Weights</b>.<br>
- Use <b>File → "Save / Export..."</b> for native sessions (<b>.kcu</b>), <b>Excel (.xlsx)</b>, <b>CSV</b>, or FAIR
  <b>STRENDA/EnzymeML (.xml)</b>, plus 2-page <b>PDF Reports</b> and <b>300 DPI</b> images.
"""

GUIA_ES = """
<h3>--- GUÍA RÁPIDA DE OPERACIÓN (KineticCU v2.0) ---</h3>

<b>1. ENTRADA Y VALIDACIÓN DE DATOS:</b><br>
- <i>Entrada Manual:</i> Ingrese las concentraciones de sustrato [S] en la primera columna y las velocidades iniciales (v) en las columnas siguientes (una por condición o inhibidor).<br>
- <i>Pegado desde Excel (Ctrl+V):</i> Copie un bloque desde cualquier hoja de cálculo y péguelo directamente en la tabla.
  El programa detecta automáticamente los encabezados si la primera fila contiene texto y normaliza de forma transparente
  tanto el formato decimal europeo (1.234,56) como el anglosajón (1,234.56).<br>
- <i>Importar Archivo:</i> Vaya a Archivo → "Importar Datos (Excel/CSV)..." para cargar matrices completas con validación
  estricta de integridad (letras, emojis y números negativos se rechazan automáticamente).<br><br>

<b>2. ATAJOS DE TECLADO:</b><br>
- <b>Ctrl+Z</b> — Deshacer el último cambio (hasta 30 pasos; restaura datos y encabezados de forma atómica).<br>
- <b>Ctrl+Y</b> — Rehacer un cambio deshecho.<br>
- <b>F5</b> — Ejecutar cálculo (equivalente al botón Calcular).<br>
- <b>Ctrl+1</b> a <b>Ctrl+5</b> — Cambiar instantáneamente entre las 5 vistas gráficas.<br>
- <b>Supr / Retroceso</b> — Borrar celdas seleccionadas o el último carácter.<br>
- <b>Ctrl+C / Ctrl+V</b> — Copiar y pegar rangos compatibles con Excel.<br><br>

<b>3. PERSONALIZACIÓN (Unidades y Nombres):</b><br>
- Haga <b>doble clic</b> sobre cualquier encabezado de columna (ej., 'v(Inhibidor 1)') para renombrarlo e incluir sus unidades
  (ej., 'Aspirina [µM/min]'). Las gráficas y todos los reportes exportados heredan estas etiquetas.<br>
- Ingrese la Concentración Total de Enzima <b>[E]t</b> (opcional) para desbloquear las columnas <b>kcat</b> (= Vmax / [E]t)
  y <b>kcat/K</b> (Eficiencia Catalítica).<br><br>

<b>4. ANÁLISIS Y VISUALIZACIÓN:</b><br>
- Las herramientas analíticas permanecen bloqueadas hasta detectar datos válidos (≥ 3 puntos con S &gt; 0 y v &gt; 0).<br>
- Presione <b>"Calcular"</b> (o <b>F5</b>) para ajustar el modelo seleccionado mediante Mínimos Cuadrados No Lineales (NLLS).<br>
- Use el <b>Selector de Modelo</b> para alternar entre Michaelis-Menten, Ecuación de Hill (Alosterismo) o Inhibición por Sustrato.<br>
- Vaya a <b>Edición → "Configuración de Gráfica..."</b> para elegir modo Color o Blanco y Negro de publicación y grosor de línea.<br><br>

<b>5. TABLA DE RESULTADOS — INDICADORES ESTADÍSTICOS:</b><br>
- Cada condición muestra sus parámetros con <b>Intervalos de Confianza al 95% (IC 95%)</b>, <b>RMSE</b> y <b>Shapiro-Wilk (valor p)</b>.<br>
- Los valores marcados con <b>*</b> y fondo <span style="background-color:#FFC8C8;">rojo claro</span> indican
  p &lt; 0.05 (se rechaza la normalidad de los residuos).<br><br>

<b>6. DIAGNÓSTICO AVANZADO Y EXPORTACIÓN:</b><br>
- Presione <b>"Diagnóstico de Inhibición (AICc)"</b> para ejecutar un Ajuste Global multivariable entre los mecanismos
  Competitivo, No Competitivo, Acompetitivo y Mixto, clasificados por probabilidad mediante <b>Pesos de Akaike</b>.<br>
- En el menú <b>Archivo</b> puede guardar sesiones nativas (<b>.kcu</b>), exportar a <b>Excel (.xlsx)</b>, <b>CSV</b> o
  <b>STRENDA/EnzymeML (.xml)</b>, además de generar <b>Reportes PDF</b> de 2 páginas e imágenes a <b>300 DPI</b>.
"""

QUE_ES_EN = (
    "<b>KineticCU v2.0 (Python Edition)</b> is a professional-grade software designed for the "
    "rigorous statistical analysis of experimental enzymatic kinetics data.<br><br>"
    "Unlike legacy calculators, KineticCU employs robust Non-Linear Least Squares (NLLS) regression "
    "powered by <i>lmfit</i> as the gold standard for calculating Km and Vmax, while also providing "
    "classical linearizations for visual inspection.<br><br>"
    "<b>Key Next-Gen Features:</b><br>"
    "• Automatic Inhibition Diagnostics via Multivariable Global Fitting.<br>"
    "• Model selection using <b>Akaike Information Criterion (AICc)</b> and Probability Weights.<br>"
    "• Goodness-of-fit validation via <b>Shapiro-Wilk normality testing</b> on residuals.<br>"
    "• Strict Data Integrity constraints (blocking negative/invalid values).<br>"
    "• Calculation of <i>kcat</i> and Catalytic Efficiency (kcat/Km).<br>"
    "• Exportation to <b>STRENDA/EnzymeML (.xml)</b> standard and 300 DPI images.<br>"
    "• Complete Session state saving and restoration."
)

QUE_ES_ES = (
    "<b>KineticCU v2.0 (Edición Python)</b> es un software de grado profesional diseñado para el "
    "análisis estadístico riguroso de datos experimentales de cinética enzimática.<br><br>"
    "A diferencia de las calculadoras clásicas, KineticCU emplea regresión robusta por Mínimos Cuadrados "
    "No Lineales (NLLS) impulsada por <i>lmfit</i> como estándar de oro para calcular Km y Vmax, "
    "ofreciendo además las linealizaciones clásicas para inspección visual.<br><br>"
    "<b>Características de Nueva Generación:</b><br>"
    "• Diagnóstico Automático de Inhibición mediante Ajuste Global Multivariable.<br>"
    "• Selección de modelos con el <b>Criterio de Información de Akaike corregido (AICc)</b> y Pesos de Probabilidad.<br>"
    "• Validación de bondad de ajuste con la <b>prueba de normalidad de Shapiro-Wilk</b> sobre los residuos.<br>"
    "• Restricciones estrictas de integridad de datos (bloqueo de valores negativos o inválidos).<br>"
    "• Cálculo de <i>kcat</i> y Eficiencia Catalítica (kcat/Km).<br>"
    "• Exportación al estándar <b>STRENDA/EnzymeML (.xml)</b> e imágenes a 300 DPI.<br>"
    "• Guardado y restauración completa del estado de sesión (<b>.kcu</b>)."
)

ACERCA_EN = (
    "<h3>KineticCU Version 2.0</h3>"
    "<i>Advanced Software for Enzymatic Kinetic Analysis</i><br>"
    "<b>Migrated to Python:</b> April 2026<br><br>"
    "<b>Authors:</b><br>-------------<br>"
    "• Ing. Ernesto Rojas Martínez<br>"
    "• Dr. C. Henry Bory Prevez<br>"
    "• MSc. Dunia Rodriguez Heredia<br>"
    "• MSc. Telvia Arias Lafargue<br>"
)

ACERCA_ES = (
    "<h3>KineticCU Versión 2.0</h3>"
    "<i>Software Avanzado para el Análisis de Cinética Enzimática</i><br>"
    "<b>Migrado a Python:</b> Abril 2026<br><br>"
    "<b>Autores:</b><br>-------------<br>"
    "• Ing. Ernesto Rojas Martínez<br>"
    "• Dr. C. Henry Bory Prevez<br>"
    "• MSc. Dunia Rodriguez Heredia<br>"
    "• MSc. Telvia Arias Lafargue<br>"
)


# Diccionario unificado: clave -> (Inglés, Español)
TEXTOS = {
    # Ventana y menús
    "win_title": ("KineticCU v2.0 - Advanced Enzymatic Kinetics", "KineticCU v2.0 - Cinética Enzimática Avanzada"),
    "menu_file": ("File", "Archivo"),
    "menu_edit": ("Edit", "Edición"),
    "menu_lang": ("Language", "Idioma"),
    "menu_help": ("Help", "Ayuda"),
    "act_new": ("New Project", "Nuevo Proyecto"),
    "act_open": ("Open Project...", "Abrir Proyecto..."),
    "act_import": ("Import Data (Excel/CSV)...", "Importar Datos (Excel/CSV)..."),
    "act_save": ("Save / Export...", "Guardar / Exportar..."),
    "act_export_plot": ("Export Plot (300 DPI)...", "Exportar Gráfica (300 DPI)..."),
    "act_export_pdf": ("Generate PDF Report...", "Generar Reporte PDF..."),
    "act_plot_settings": ("Plot Settings...", "Configuración de Gráfica..."),
    "act_what_is": ("What is KineticCU?", "¿Qué es KineticCU?"),
    "act_guide": ("Operating Procedure", "Manual de Operación"),
    "act_about": ("About KineticCU...", "Acerca de KineticCU..."),

    # Panel izquierdo y tablas
    "lbl_data_table": ("Data Table", "Tabla de Datos"),
    "btn_add_row": ("Add Row", "Añadir Fila"),
    "btn_add_inh": ("Add Inhibitor", "Añadir Inhibidor"),
    "btn_calc": ("Calculate", "Calcular"),
    "btn_calculating": ("Calculating...", "Calculando..."),
    "ph_et": ("Total Enzyme [E]t (Optional)", "Enzima Total [E]t (Opcional)"),
    "chk_wls": ("Use WLS Relative Weighting", "Usar Ponderación Relativa WLS"),
    "mod_0": ("1. Michaelis-Menten", "1. Michaelis-Menten"),
    "mod_1": ("2. Hill Equation (Allosteric)", "2. Ecuación de Hill (Alosterismo)"),
    "mod_2": ("3. Substrate Inhibition", "3. Inhibición por Sustrato"),
    "btn_diag": ("Inhibition Diagnostics (AICc)", "Diagnóstico de Inhibición (AICc)"),
    "inh_col_prefix": ("Inhibitor", "Inhibidor"),
    "col_condition": ("Condition", "Condición"),
    "ci_95": ("95% CI", "IC 95%"),
    "col_shapiro": ("Shapiro (p-val)", "Shapiro (valor p)"),
    "init_res_headers": (
        ["Condition", "Vmax", "95% CI (Vmax)", "Km", "95% CI (Km)", "RMSE"],
        ["Condición", "Vmax", "IC 95% (Vmax)", "Km", "IC 95% (Km)", "RMSE"],
    ),
    "row_failed": ("Failed / Insufficient points", "Falló / Puntos insuficientes"),

    # Panel derecho (GroupBoxes y RadioButtons)
    "gb_rigorous": ("Rigorous Diagnostics", "Diagnóstico Riguroso"),
    "gb_legacy": ("Legacy Linearizations", "Linealizaciones Clásicas"),
    "rb_mm": ("Michaelis-Menten", "Michaelis-Menten"),
    "rb_residuals": ("Residuals Plot", "Gráfico de Residuos"),
    "rb_lb": ("Lineweaver-Burk", "Lineweaver-Burk"),
    "rb_eh": ("Eadie-Hofstee", "Eadie-Hofstee"),
    "rb_hw": ("Hanes-Woolf", "Hanes-Woolf"),

    # Gráficas Matplotlib
    "plot_no_curves": ("No valid fitting curves available.", "No hay curvas de ajuste válidas disponibles."),
    "plot_title_mm": ("Michaelis-Menten Plot", "Gráfica de Michaelis-Menten"),
    "plot_title_hill": ("Allosteric (Hill) Plot", "Gráfica Alostérica (Hill)"),
    "plot_title_subinh": ("Substrate Inhibition Plot", "Gráfica de Inhibición por Sustrato"),
    "plot_title_res": ("Residuals Plot (v_exp - v_calc)", "Gráfica de Residuos (v_exp - v_calc)"),
    "plot_title_lb": ("Lineweaver-Burk Plot", "Gráfica de Lineweaver-Burk"),
    "plot_title_eh": ("Eadie-Hofstee Plot", "Gráfica de Eadie-Hofstee"),
    "plot_title_hw": ("Hanes-Woolf Plot", "Gráfica de Hanes-Woolf"),
    "axis_s": ("Substrate Concentration [S]", "Concentración de Sustrato [S]"),
    "axis_v0": ("Initial Velocity (v0)", "Velocidad Inicial (v0)"),
    "axis_res": ("Residual", "Residuo"),
    "warn_hill": (
        "Warning: Hill coeff. (n={n:.2f}) for '{name}' outside typical biological range [0.5 - 4.0].",
        "Advertencia: Coef. de Hill (n={n:.2f}) en '{name}' fuera del rango biológico típico [0.5 - 4.0].",
    ),
    "warn_lb": (
        "Warning: Heteroscedastic distortion. For visual inspection only.",
        "Advertencia: Distorsión heterocedástica. Solo para inspección visual.",
    ),
    "warn_eh": (
        "Warning: Correlated axes bias. For visual inspection only.",
        "Advertencia: Sesgo por ejes correlacionados. Solo para inspección visual.",
    ),
    "warn_hw": (
        "Warning: Data compression at high [S]. For visual inspection only.",
        "Advertencia: Compresión de datos a [S] altas. Solo para inspección visual.",
    ),

    # Botones de diálogos
    "btn_ok": ("OK", "Aceptar"),
    "btn_cancel": ("Cancel", "Cancelar"),
    "btn_yes": ("Yes", "Sí"),
    "btn_no": ("No", "No"),
    "btn_save": ("Save", "Guardar"),
    "btn_discard": ("Discard", "Descartar"),

    # Diálogo STRENDA
    "strenda_title": ("STRENDA Guidelines - Experiment Metadata", "Guía STRENDA - Metadatos del Experimento"),
    "strenda_enzyme": ("Enzyme Identity:", "Identidad de la Enzima:"),
    "strenda_temp": ("Temperature:", "Temperatura:"),
    "strenda_ph": ("pH Value:", "Valor de pH:"),
    "strenda_buffer": ("Buffer Composition:", "Composición del Tampón (Buffer):"),
    "strenda_def_enz": ("e.g., Hexokinase (UniProt: P04806)", "ej., Hexoquinasa (UniProt: P04806)"),

    # Diálogo Concentraciones
    "inh_dlg_title": ("Inhibitor Concentrations", "Concentraciones de Inhibidores"),
    "inh_dlg_header": ("Specify the concentrations for detected inhibitors:", "Especifique las concentraciones para los inhibidores detectados:"),
    "inh_dlg_row": ("Concentration for '{name}':", "Concentración para '{name}':"),
    "inh_err_title": ("Data Entry Error", "Error de Entrada"),
    "inh_err_msg": (
        "Please enter a valid positive numerical value for the concentration of '{name}'.",
        "Por favor ingrese un valor numérico positivo válido para la concentración de '{name}'.",
    ),

    # Diálogo Configuración de Gráfica
    "cfg_title": ("Plot Settings (Publication Quality)", "Configuración de Gráfica (Calidad de Publicación)"),
    "cfg_color_mode": ("Color Mode:", "Modo de Color:"),
    "cfg_thickness": ("Line Thickness:", "Grosor de Línea:"),
    "cfg_opt_color": ("Color (Presentations)", "Color (Presentaciones)"),
    "cfg_opt_bw": ("Black and White (Publications)", "Blanco y Negro (Publicaciones)"),

    # Diagnóstico Global AICc y Mecanismos
    "mech_Competitive": ("Competitive", "Competitiva"),
    "mech_Non-Competitive": ("Non-Competitive", "No Competitiva"),
    "mech_Uncompetitive": ("Uncompetitive", "Acompetitiva"),
    "mech_Mixed": ("Mixed", "Mixta"),
    "diag_missing_title": ("Missing Data", "Faltan Datos"),
    "diag_missing_msg": ("You must process at least one Control and one Inhibitor.", "Debe procesar al menos una condición Control y un Inhibidor."),
    "diag_done_title": ("Clinical Diagnostics", "Diagnóstico Clínico de Inhibición"),
    "diag_err_title": ("Fatal Error", "Error Crítico"),
    "diag_err_msg": ("Diagnostics failed critically:\n{err}", "El diagnóstico falló críticamente:\n{err}"),
    "diag_header": ("🏆 ADVANCED INHIBITION DIAGNOSTICS", "🏆 DIAGNÓSTICO AVANZADO DE INHIBICIÓN"),
    "diag_analyzed": ("► Analyzed Inhibitor: {name}", "► Inhibidor Analizado: {name}"),
    "diag_most_prob": ("   Most Probable Mechanism: {mech} (Probability: {prob:.1f}%)", "   Mecanismo Más Probable: {mech} (Probabilidad: {prob:.1f}%)"),
    "diag_ki": ("   Ki Constant(s): {ki}", "   Constante(s) Ki: {ki}"),
    "diag_globals": ("   Global Vmax: {vmax:.4f} | Global Km: {km:.4f}", "   Vmax Global: {vmax:.4f} | Km Global: {km:.4f}"),
    "diag_stats": ("   Statistics: {peso}\n   Akaike Summary -> {aic}", "   Estadística: {peso}\n   Resumen Akaike -> {aic}"),
    "diag_math_err": ("► Inhibitor: {name}\n   Mathematical Error: {err}", "► Inhibidor: {name}\n   Error Matemático: {err}"),

    # Cálculo y validación
    "et_invalid_title": ("Invalid Value", "Valor Inválido"),
    "et_invalid_msg": ("Total enzyme concentration [E]t must be greater than zero.", "La concentración total de enzima [E]t debe ser mayor que cero."),
    "tbl_alert_title": ("Table Population Alert", "Alerta en Tabla de Resultados"),
    "tbl_alert_msg": (
        "The parameters table could not be populated entirely due to an error:\n{err}\n\nUI controls have been unlocked.",
        "La tabla de parámetros no pudo poblarse por completo debido a un error:\n{err}\n\nLos controles han sido desbloqueados.",
    ),
    "calc_err_title": ("Calculation Error", "Error de Cálculo"),
    "calc_err_msg": ("The regression failed:\n{err}", "La regresión falló:\n{err}"),

    # Guardar / Exportar
    "save_dlg_title": ("Save / Export", "Guardar / Exportar"),
    "save_filters": (
        "KineticCU Project (*.kcu);;Excel Workbook (*.xlsx);;Comma Separated Values (*.csv);;EnzymeML / STRENDA (*.xml)",
        "Proyecto KineticCU (*.kcu);;Libro de Excel (*.xlsx);;Valores Separados por Comas (*.csv);;EnzymeML / STRENDA (*.xml)",
    ),
    "kcu_saved_title": ("Saved", "Guardado"),
    "kcu_saved_msg": (".kcu Project saved successfully (Data and Session State).", "Proyecto .kcu guardado exitosamente (Datos y Estado de Sesión)."),
    "no_res_title": ("Insufficient Data", "Datos Insuficientes"),
    "no_res_msg": ("No calculated results to export. Press 'Calculate' first.", "No hay resultados calculados para exportar. Presione 'Calcular' primero."),
    "mod_name_0": ("Michaelis-Menten", "Michaelis-Menten"),
    "mod_name_1": ("Hill Equation (Allosteric)", "Ecuación de Hill (Alosterismo)"),
    "mod_name_2": ("Substrate Inhibition", "Inhibición por Sustrato"),
    "treat_wls": ("Weighted Least Squares (WLS, 1/v²)", "Mínimos Cuadrados Ponderados (WLS, 1/v²)"),
    "treat_ols": ("Ordinary Least Squares (OLS)", "Mínimos Cuadrados Ordinarios (OLS)"),
    "not_provided": ("Not provided", "No especificado"),
    "xml_ok_title": ("STRENDA Export", "Exportación STRENDA"),
    "xml_ok_msg": ("EnzymeML file successfully generated at:\n{path}", "Archivo EnzymeML generado exitosamente en:\n{path}"),
    "meta_col_1": ("STRENDA METADATA", "METADATOS STRENDA"),
    "meta_col_2": ("DESCRIPTION", "DESCRIPCIÓN"),
    "meta_rows": (
        ["Biological Model", "Statistical Treatment", "Enzyme Concentration [E]t"],
        ["Modelo Biológico", "Tratamiento Estadístico", "Concentración de Enzima [E]t"],
    ),
    "ask_diag_export_title": ("Export Diagnostics", "Exportar Diagnóstico"),
    "ask_diag_export_msg": (
        "Do you want to calculate and include Global Inhibition Diagnostics in the Excel/CSV?",
        "¿Desea calcular e incluir el Diagnóstico Global de Inhibición en el archivo Excel/CSV?",
    ),
    "ask_inh_val_title": ("Inhibitor", "Inhibidor"),
    "ask_inh_val_msg": ("Enter [I] for '{name}':", "Ingrese [I] para '{name}':"),
    "diag_df_cols": (
        ["Inhibitor", "[I]", "Probable Mechanism", "AICc Probability", "Ki Constants", "Global Vmax", "Global Km"],
        ["Inhibidor", "[I]", "Mecanismo Probable", "Probabilidad AICc", "Constantes Ki", "Vmax Global", "Km Global"],
    ),
    "math_error_short": ("Math Error", "Error Matemático"),
    "xlsx_ok_title": ("Export Successful", "Exportación Exitosa"),
    "xlsx_ok_msg": ("Excel report exported to:\n{path}", "Reporte de Excel exportado en:\n{path}"),
    "csv_ok_msg": ("Exported flat CSV report:\n{path}", "Reporte CSV exportado en:\n{path}"),
    "csv_sec_meta": ("--- STRENDA METADATA ---", "--- METADATOS STRENDA ---"),
    "csv_sec_res": ("--- KINETIC RESULTS ---", "--- RESULTADOS CINÉTICOS ---"),
    "csv_sec_raw": ("--- EXPERIMENTAL DATA (RAW DATA) ---", "--- DATOS EXPERIMENTALES (CRUDOS) ---"),
    "csv_sec_diag": ("--- GLOBAL INHIBITION DIAGNOSTICS ---", "--- DIAGNÓSTICO GLOBAL DE INHIBICIÓN ---"),
    "file_locked_title": ("File Locked", "Archivo en Uso"),
    "file_locked_msg": (
        "The file is currently open in Excel or another program.\nPlease close it and try exporting again.",
        "El archivo está abierto actualmente en Excel u otro programa.\nPor favor ciérrelo e intente exportar nuevamente.",
    ),
    "export_err_title": ("Export Error", "Error de Exportación"),
    "export_err_msg": ("Could not save the file.\n{err}", "No se pudo guardar el archivo.\n{err}"),

    # Importar Excel / CSV
    "imp_dlg_title": ("Import Experimental Data", "Importar Datos Experimentales"),
    "imp_filters": ("Data Files (*.xlsx *.xls *.csv)", "Archivos de Datos (*.xlsx *.xls *.csv)"),
    "imp_confirm_title": ("Confirm Import", "Confirmar Importación"),
    "imp_confirm_msg": ("Importing new data will clear the current table. Do you wish to continue?", "Importar nuevos datos borrará la tabla actual. ¿Desea continuar?"),
    "imp_fmt_title": ("Format Error", "Error de Formato"),
    "imp_fmt_msg": ("The file must have at least 2 columns: Concentration [S] and Velocity [v].", "El archivo debe tener al menos 2 columnas: Concentración [S] y Velocidad [v]."),
    "imp_nan_title": ("Invalid Data Detected", "Datos Inválidos Detectados"),
    "imp_nan_msg": (
        "The file contains non-numeric characters (letters, symbols or emojis).\n\nPlease review your file and remove any text from the data area (except column headers) and try again.",
        "El archivo contiene caracteres no numéricos (letras, símbolos o emojis).\n\nPor favor revise su archivo y elimine cualquier texto del área de datos (excepto encabezados) e intente de nuevo.",
    ),
    "imp_neg_title": ("Negative Data Detected", "Datos Negativos Detectados"),
    "imp_neg_msg": (
        "The file contains negative numbers.\n\nKinetic parameters (Substrate and Velocity) cannot be less than zero. Please correct your file and try again.",
        "El archivo contiene números negativos.\n\nLos parámetros cinéticos (Sustrato y Velocidad) no pueden ser menores que cero. Por favor corrija su archivo e intente de nuevo.",
    ),
    "imp_ok_title": ("Import Successful", "Importación Exitosa"),
    "imp_ok_msg": ("Loaded {rows} rows and {cols} columns of 100% valid data.", "Se cargaron {rows} filas y {cols} columnas de datos 100% válidos."),
    "imp_zero_note": (
        "\n\n⚠ Note: {n} row(s) contain zero values and will be automatically excluded from curve fitting (fitting requires S > 0 and v > 0).",
        "\n\n⚠ Nota: {n} fila(s) contienen valores iguales a cero y serán excluidas automáticamente del ajuste (se requiere S > 0 y v > 0).",
    ),
    "imp_err_title": ("Import Error", "Error de Importación"),
    "imp_err_msg": ("Could not read the file. Details:\n{err}", "No se pudo leer el archivo. Detalles:\n{err}"),

    # Exportar imagen 300 DPI
    "img_dlg_title": ("Export Plot (Publication Quality)", "Exportar Gráfica (Calidad de Publicación)"),
    "img_filters": ("TIFF High-Res (*.tiff *.tif);;PNG Image (*.png);;PDF Vector (*.pdf)", "TIFF Alta Resolución (*.tiff *.tif);;Imagen PNG (*.png);;Vector PDF (*.pdf)"),
    "img_ok_title": ("Success", "Éxito"),
    "img_ok_msg": ("Plot exported at 300 DPI to:\n{path}", "Gráfica exportada a 300 DPI en:\n{path}"),
    "img_err_title": ("Error", "Error"),
    "img_err_msg": ("Image could not be exported:\n{err}", "No se pudo exportar la imagen:\n{err}"),

    # Nuevo proyecto / Abrir .kcu / Salir
    "new_title": ("New Project", "Nuevo Proyecto"),
    "new_msg": ("Are you sure you want to start a new analysis?\nUnsaved data will be lost.", "¿Está seguro de que desea iniciar un nuevo análisis?\nLos datos no guardados se perderán."),
    "open_confirm_title": ("Open Project", "Abrir Proyecto"),
    "open_confirm_msg": ("Do you want to open a saved project?\nCurrent data on screen will be replaced.", "¿Desea abrir un proyecto guardado?\nLos datos actuales en pantalla serán reemplazados."),
    "open_dlg_title": ("Open KineticCU Project", "Abrir Proyecto KineticCU"),
    "open_filters": ("KineticCU Project (*.kcu)", "Proyecto KineticCU (*.kcu)"),
    "open_restored_title": ("Session Restored", "Sesión Restaurada"),
    "open_restored_msg": ("Project loaded and calculations restored successfully.", "Proyecto cargado y cálculos restaurados exitosamente."),
    "open_loaded_title": ("Project Loaded", "Proyecto Cargado"),
    "open_loaded_msg": ("Data loaded successfully.\nPress 'Calculate' to analyze.", "Datos cargados exitosamente.\nPresione 'Calcular' para analizar."),
    "open_err_title": ("Read Error", "Error de Lectura"),
    "open_err_msg": ("The file is corrupted or is not a valid project.\nDetails: {err}", "El archivo está dañado o no es un proyecto válido.\nDetalles: {err}"),
    "exit_title": ("Exit KineticCU", "Salir de KineticCU"),
    "exit_msg": ("The project has unsaved changes.\nDo you want to save before exiting?", "El proyecto tiene cambios sin guardar.\n¿Desea guardarlos antes de salir?"),

    # Renombrar columna
    "ren_prot_title": ("Protected Column", "Columna Protegida"),
    "ren_prot_msg": ("The Substrate Concentration column 'c(S)' is fixed.", "La columna de Concentración de Sustrato 'c(S)' es fija."),
    "ren_dlg_title": ("Rename Experimental Condition", "Renombrar Condición Experimental"),
    "ren_dlg_msg": ("Enter the condition name (e.g., 'Aspirin 5mM', 'pH 8.0'):", "Ingrese el nombre de la condición (ej., 'Aspirina 5mM', 'pH 8.0'):"),
    "ren_empty_title": ("Invalid Name", "Nombre Inválido"),
    "ren_empty_msg": ("The condition name cannot be empty.", "El nombre de la condición no puede estar vacío."),
    "ren_dup_title": ("Duplicate Name", "Nombre Duplicado"),
    "ren_dup_msg": ("The name '{name}' already exists in another column. Please use unique names.", "El nombre '{name}' ya existe en otra columna. Por favor use nombres únicos."),
    "ren_ok_title": ("Name Updated", "Nombre Actualizado"),
    "ren_ok_msg": ("Column name changed successfully.\n► Click 'Calculate' to update plot legends and reports.", "Nombre de columna actualizado exitosamente.\n► Presione 'Calcular' para actualizar leyendas y reportes."),

    # Reporte PDF
    "pdf_no_data_title": ("Report Error", "Error de Reporte"),
    "pdf_no_data_msg": ("Please load data and calculate before creating a report.", "Por favor cargue datos y presione 'Calcular' antes de generar un reporte."),
    "pdf_save_title": ("Save PDF Report As...", "Guardar Reporte PDF como..."),
    "pdf_filters": ("PDF Report (*.pdf)", "Reporte PDF (*.pdf)"),
    "pdf_ask_diag_title": ("Inhibition Diagnostics", "Diagnóstico de Inhibición"),
    "pdf_ask_diag_msg": ("Do you want to run and include Global Inhibition Diagnostics in this PDF?", "¿Desea ejecutar e incluir el Diagnóstico Global de Inhibición en este PDF?"),
    "pdf_done_title": ("Report Complete", "Reporte Completado"),
    "pdf_done_msg": ("2-Page PDF Report generated successfully in:\n{path}", "Reporte PDF de 2 páginas generado exitosamente en:\n{path}"),
    "pdf_err_msg": ("Error generating PDF:\n{err}", "Error al generar el PDF:\n{err}"),
    "pdf_main_title": ("KineticCU v2.0 - Kinetic Analysis Report", "KineticCU v2.0 - Reporte de Análisis Cinético"),
    "pdf_generated_on": ("Generated on: {date}", "Generado el: {date}"),
    "pdf_raw_title": ("Experimental Raw Data", "Datos Experimentales Crudos"),
    "pdf_et_line": ("Experimental Condition -> Total Enzyme [E]t: {et}", "Condición Experimental -> Enzima Total [E]t: {et}"),
    "pdf_res_ylabel": ("Residuals", "Residuos"),
    "pdf_sec1": ("1. Kinetic Parameters (Individual NLLS Regression)", "1. Parámetros Cinéticos (Regresión No Lineal Individual NLLS)"),
    "pdf_model_used": ("Biological Model Used: {model}", "Modelo Biológico Empleado: {model}"),
    "pdf_stat_treat": ("Statistical Treatment: {treat}", "Tratamiento Estadístico: {treat}"),
    "pdf_sec2_full": ("2. Global Inhibition Diagnostics (AICc Multi-variable Fit)", "2. Diagnóstico Global de Inhibición (Ajuste Multivariable AICc)"),
    "pdf_sec2_short": ("2. Global Inhibition Diagnostics", "2. Diagnóstico Global de Inhibición"),
    "pdf_no_diag": ("No inhibitors analyzed or diagnostics skipped by user.", "No se analizaron inhibidores o el diagnóstico fue omitido por el usuario."),
    "pdf_diag_item": (
        "► Inhibitor: {name} (Concentration [I] = {val})\n  Most Probable Mechanism: {mech} (Akaike Probability: {prob:.1f}%)\n  Constants: {ki}\n  Global Vmax: {vmax:.4f} | Global Km: {km:.4f}\n\n",
        "► Inhibidor: {name} (Concentración [I] = {val})\n  Mecanismo Más Probable: {mech} (Probabilidad Akaike: {prob:.1f}%)\n  Constantes: {ki}\n  Vmax Global: {vmax:.4f} | Km Global: {km:.4f}\n\n",
    ),
    "pdf_diag_err": ("► Inhibitor: {name} -> Math Error: {err}\n\n", "► Inhibidor: {name} -> Error Matemático: {err}\n\n"),

    # Ayuda, Guía y Acerca de
    "what_is_title": ("About: Enzymatic Kinetic Module", "Acerca de: Módulo de Cinética Enzimática"),
    "what_is_html": (QUE_ES_EN, QUE_ES_ES),
    "about_title": ("About KineticCU", "Acerca de KineticCU"),
    "about_html": (ACERCA_EN, ACERCA_ES),
    "guide_win_title": ("Enzymatic Kinetic Module: Operating Procedure", "Módulo de Cinética Enzimática: Manual de Operación"),
    "guide_html": (GUIA_EN, GUIA_ES),
}


class GestorIdioma:
    """Gestiona el idioma activo ('en' o 'es') y guarda la elección en el sistema."""

    _idioma = None
    _settings = QSettings("UniversidadOriente", "KineticCU")

    @classmethod
    def idioma_actual(cls) -> str:
        if cls._idioma is None:
            cls.cargar_preferencia()
        return cls._idioma

    @classmethod
    def cargar_preferencia(cls) -> str:
        guardado = cls._settings.value("idioma", None)
        if guardado in ("en", "es"):
            cls._idioma = guardado
        else:
            loc = QLocale.system().name().lower()
            cls._idioma = "es" if loc.startswith("es") else "en"
            cls._settings.setValue("idioma", cls._idioma)
        return cls._idioma

    @classmethod
    def establecer(cls, codigo: str):
        if codigo in ("en", "es"):
            cls._idioma = codigo
            cls._settings.setValue("idioma", codigo)

    @classmethod
    def t(cls, clave: str, **kwargs):
        idx = 1 if cls.idioma_actual() == "es" else 0
        par = TEXTOS.get(clave)
        if par is None:
            return clave
        val = par[idx]
        if isinstance(val, str) and kwargs:
            return val.format(**kwargs)
        return val


t = GestorIdioma.t


def traducir_mecanismo(nombre_interno: str) -> str:
    """Traduce el nombre interno del mecanismo sin alterar cinetica_matematica.py."""
    clave = f"mech_{nombre_interno}"
    return t(clave) if clave in TEXTOS else nombre_interno


def traducir_botones_dialogo(button_box: QDialogButtonBox):
    """Aplica textos localizados (OK/Aceptar, Cancel/Cancelar) a un QDialogButtonBox."""
    btn_ok = button_box.button(QDialogButtonBox.StandardButton.Ok)
    if btn_ok:
        btn_ok.setText(t("btn_ok"))
    btn_cancel = button_box.button(QDialogButtonBox.StandardButton.Cancel)
    if btn_cancel:
        btn_cancel.setText(t("btn_cancel"))


def pregunta_si_no(parent, titulo: str, mensaje: str) -> bool:
    """Muestra un cuadro Sí/No (Yes/No) con los botones traducidos al idioma activo."""
    msg = QMessageBox(parent)
    msg.setIcon(QMessageBox.Icon.Question)
    msg.setWindowTitle(titulo)
    msg.setText(mensaje)
    btn_si = msg.addButton(t("btn_yes"), QMessageBox.ButtonRole.YesRole)
    msg.addButton(t("btn_no"), QMessageBox.ButtonRole.NoRole)
    msg.setDefaultButton(btn_si)
    msg.exec()
    return msg.clickedButton() == btn_si
