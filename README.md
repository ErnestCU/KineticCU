<div align="center">

# KineticCU V2.1.0
![KineticCU](20260527_044745.jpg)
![KineticCU](20260527_043134.JPG)

**Software de Análisis Cuantitativo de Cinética e Inhibición Enzimática**  
**Quantitative Enzyme Kinetics & Inhibition Analysis Software**

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/UI-PyQt6-green.svg)](https://pypi.org/project/PyQt6/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)]()

*Desarrollado en la Universidad de Oriente de Santiago de Cuba*  
*Developed at the Universidad de Oriente de Santiago de Cuba*  
*Facultad de Ingeniería Química y Agronomía*

</div>

---

## 📥 Descarga / Download

> ⚠️ No requiere instalación de Python. El instalador incluye todo lo necesario.  
> ⚠️ No Python installation required. The installer includes everything needed.

| Sistema Operativo / OS | Descarga / Download |
|---|---|
| 🪟 **Windows** | [KineticCU-Windows.exe](../../releases/latest/download/KineticCU-Windows.exe) |
| 🐧 **Linux** | [KineticCU-Linux](../../releases/latest/download/KineticCU-Linux) |
| 🍎 **macOS** | [KineticCU-Mac.zip](../../releases/latest/download/KineticCU-Mac.zip) |

---

## 🇪🇸 Descripción

**KineticCU V2.0** es una aplicación científica de escritorio multiplataforma y 100% bilingüe (**Español / Inglés**) para el análisis cuantitativo de cinética enzimática mediante **Mínimos Cuadrados No Lineales (NLLS)**, cuantificación de incertidumbre experimental con réplicas, estudio de inhibidores de unión fuerte (*tight-binding*) y discriminación probabilística de mecanismos de inhibición, con exportación bajo estándares internacionales **FAIR (STRENDA / EnzymeML)**.

### Modelos cinéticos soportados

**Cinética frente a sustrato (`[S]` vs `v`):**
- **Michaelis-Menten** ($V_{\max}$, $K_m$)
- **Ecuación de Hill** ($V_{\max}$, $K_{0.5}$, coeficiente de cooperatividad $n$, con alerta biológica fuera de $[0.5, 4.0]$)
- **Inhibición por Sustrato — Haldane** ($V_{\max}$, $K_m$, $K_{is}$)
- Cálculo automático de **$k_{\text{cat}}$** y **eficiencia catalítica ($k_{\text{cat}}/K_m$)** al indicar la concentración total de enzima `[E]t`

**Inhibidores de unión fuerte (`[I]t` vs `v`, régimen $[I]_t \approx [E]_t$):**
- **Ecuación Cuadrática de Morrison (*Tight-Binding*)**: formulación numéricamente estable libre de cancelación catastrófica para determinar **$v_0$**, **$K_i^{\text{app}}$**, **$IC_{50} = K_i^{\text{app}} + 0.5[E]_t$**, razón diagnóstica **`[E]t / Ki_app`** (con alerta de titulación límite cuando $[E]_t / K_i^{\text{app}} > 100$) y conversión opcional a **$K_i$ intrínseca** mediante ecuaciones generalizadas de Cheng–Prusoff (*Competitivo, No Competitivo, Acompetitivo y Mixto*)

**Diagnóstico Global de Inhibición (`([S], [I]) → v`):**
- **Inhibición Competitiva**
- **Inhibición No Competitiva**
- **Inhibición Acompetitiva (*Uncompetitive*)**
- **Inhibición Mixta**

### Características principales

**🔬 Ajuste Global Multi-Concentración, AICc y Gráficas de Dixon / Cornish-Bowden**  
Realiza ajustes globales multivariables simultáneos sobre familias completas de concentraciones de inhibidor (`[I] = 0, c1, c2, ...`), ordenando los mecanismos mediante el **Criterio de Información de Akaike Corregido (AICc)** y **Pesos de Akaike (%)**. Incluye estimación exacta de **$IC_{50}$ (Cheng–Prusoff)** y una ventana visual interactiva con curvas globales ajustadas y gráficas diagnósticas de **Dixon ($1/v$ vs $[I]$)** y **Cornish-Bowden ($[S]/v$ vs $[I]$)**.

**📐 Inferencia Estadística Exacta y Réplicas Experimentales**  
Todos los parámetros cinéticos reportan **intervalos de confianza al 95% exactos** calculados con cuantiles de la distribución **$t$ de Student ($gl = n - p$)**, coeficiente de determinación **$R^2$** (tanto en régimen ordinario **OLS** como ponderado **WLS `1/v²`**), **RMSE** y prueba de normalidad de residuos de **Shapiro-Wilk**. Permite trabajar con réplicas experimentales (`v1, v2, v3...`), barras de error seleccionables (**SD**, **SEM**, **IC 95%** y **Superplot**) y bandas sombreadas de confianza al 95% sobre las curvas ajustadas.

**📋 Cumplimiento de estándares internacionales (STRENDA / EnzymeML) y Exportación a 300 DPI**  
Genera archivos XML compatibles con **EnzymeML** bajo las directrices **STRENDA** (asociando identidad de la enzima/UniProt, temperatura, pH y composición del buffer), libros estructurados **Excel (`.xlsx`)**, **CSV**, reportes **PDF de 2 páginas a 300 DPI** e imágenes de calidad de publicación (`.png`, `.tiff`, `.pdf` vectorial o copia directa al portapapeles con `Ctrl+Shift+C`).

**🖥️ Espacio de Trabajo Bilingüe, Temas de Confort Visual y Sesiones `.kcu`**  
Cambio instantáneo **Español / Inglés**, 3 temas visuales (*Oscuro*, *Claro Suave* y *Sepia Cálido*, preservando siempre fondo blanco limpio en exportaciones científicas), divisor horizontal redimensionable, datasets bioquímicos integrados en 1 clic, manual interactivo con buscador (`F1`) y sesiones nativas **`.kcu`** con **Notas de Laboratorio (`Ctrl+M`)**, historial de proyectos recientes (`Ctrl+Shift+O`) y soporte *Drag & Drop*.

### Flujo básico de uso

1. **Cargar o ingresar datos:** escribe manualmente, pega desde Excel/Calc (`Ctrl+V`, con detección automática de encabezados y separadores decimales), arrastra un archivo `.xlsx` / `.csv` / `.kcu` a la ventana o carga un **dataset de ejemplo en 1 clic** desde el menú `Archivo`.
2. **Elegir modelo y opciones:** selecciona uno de los **4 modelos cinéticos** (en los modelos 1–3 la primera columna es `c(S)` con `[S] > 0`; en **Morrison** cambia a `[I]t` aceptando `[I]t = 0` y requiere `[E]t`), activa ponderación `1/v²` si el error relativo es proporcional a la velocidad y pulsa **Calcular (`F5`)**.
3. **Inspeccionar resultados y gráficas:** revisa parámetros, IC 95%, $R^2$, RMSE y Shapiro-Wilk; alterna entre las 5 vistas gráficas (`Ctrl+1` a `Ctrl+5`), configura barras de error / bandas IC 95% o ejecuta el **Diagnóstico Global de Inhibición (AICc)** (curvas globales, Dixon y Cornish-Bowden).
4. **Guardar y exportar:** guarda la sesión reproducible `.kcu` (`Ctrl+S`), documenta el experimento en **Notas de Laboratorio (`Ctrl+M`)** y exporta resultados a `.xlsx`, `.csv`, STRENDA `.xml`, reporte `.pdf` o figura a 300 DPI.

### Formatos soportados y atajos esenciales

| Formato | Uso | Descripción |
|---|---|---|
| `.kcu` | Entrada / Salida | Proyecto nativo JSON (datos, réplicas, modelo, `[E]t`, configuración $K_i$ de Morrison y notas de laboratorio) |
| `.xlsx` / `.xls` | Entrada / Salida | Importación de hojas de cálculo (también por *Drag & Drop*) y exportación completa de reportes tabulares |
| `.csv` | Entrada / Salida | Datos tabulares en texto plano y exportación de resultados |
| `.xml` | Salida | Estándar **STRENDA / EnzymeML** con metadatos experimentales FAIR |
| `.pdf` / `.png` / `.tiff` | Salida | Reporte integral de 2 páginas y figuras de publicación a **300 DPI** |

| Atajo | Función |
|---|---|
| `F1` | Abrir Procedimiento Operativo / Manual interactivo |
| `F5` | Ejecutar ajuste no lineal (Calcular) |
| `Ctrl+S` / `Ctrl+Shift+S` | Guardar proyecto `.kcu` / Guardar como o exportar |
| `Ctrl+Shift+O` | Abrir Proyectos Recientes |
| `Ctrl+M` | Abrir / editar Notas de Laboratorio |
| `Ctrl+Shift+M` | Configurar conversión a $K_i$ intrínseca (modelo de Morrison) |
| `Ctrl+Shift+C` | Copiar gráfica actual al portapapeles a 300 DPI |
| `Ctrl+Z` / `Ctrl+Y` | Deshacer / Rehacer cambios en tabla y encabezados |
| `Ctrl+1` … `Ctrl+5` | Cambiar vista: 1=Curva directa, 2=Residuos, 3=LB, 4=EH, 5=HW |

---

## 🇬🇧 Description

**KineticCU V2.0** is a cross-platform, 100% bilingual (**Spanish / English**) scientific desktop application for quantitative enzyme kinetics via **Non-Linear Least Squares (NLLS)** regression, replicate-aware uncertainty quantification, *tight-binding* inhibitor characterization, and probabilistic mechanism discrimination, featuring **FAIR-compliant (STRENDA / EnzymeML)** scientific exports.

### Supported Kinetic Models

**Substrate kinetics (`[S]` vs `v`):**
- **Michaelis-Menten** ($V_{\max}$, $K_m$)
- **Hill Equation** ($V_{\max}$, $K_{0.5}$, cooperativity coefficient $n$, with biological range warning outside $[0.5, 4.0]$)
- **Substrate Inhibition — Haldane** ($V_{\max}$, $K_m$, $K_{is}$)
- Automatic computation of **$k_{\text{cat}}$** and **catalytic efficiency ($k_{\text{cat}}/K_m$)** when total enzyme concentration `[E]t` is specified

**Tight-binding inhibitors (`[I]t` vs `v`, $[I]_t \approx [E]_t$ regime):**
- **Morrison Quadratic Equation (*Tight-Binding*)**: cancellation-free quadratic formulation yielding **$v_0$**, **$K_i^{\text{app}}$**, **$IC_{50} = K_i^{\text{app}} + 0.5[E]_t$**, diagnostic **`[E]t / Ki_app`** ratio (with limiting stoichiometric titration alert when $[E]_t / K_i^{\text{app}} > 100$), and optional conversion to **intrinsic $K_i$** via generalized Cheng–Prusoff equations (*Competitive, Non-Competitive, Uncompetitive, and Mixed*)

**Global Inhibition Diagnosis (`([S], [I]) → v`):**
- **Competitive Inhibition**
- **Non-Competitive Inhibition**
- **Uncompetitive Inhibition**
- **Mixed Inhibition**

### Key Features

**🔬 Multi-Concentration Global Fit, AICc & Dixon / Cornish-Bowden Plots**  
Performs simultaneous multivariate global regression across multi-concentration inhibitor series (`[I] = 0, c1, c2, ...`), ranking candidate mechanisms via **Corrected Akaike Information Criterion (AICc)** and **Akaike Weights (%)**. Includes exact **Cheng–Prusoff $IC_{50}$** calculation and an interactive visual diagnostic window featuring global fitted curves, **Dixon ($1/v$ vs $[I]$)** plots, and **Cornish-Bowden ($[S]/v$ vs $[I]$)** plots.

**📐 Exact Statistical Inference & Experimental Replicates**  
Reports **exact 95% confidence intervals** computed from **Student's $t$ distribution ($df = n - p$)**, **$R^2$** under both Ordinary (**OLS**) and Weighted (**WLS `1/v²`**) Least Squares, **RMSE**, and **Shapiro-Wilk** residual normality testing. Supports experimental replicates (`v1, v2, v3...`), selectable error bars (**SD**, **SEM**, **95% CI**, and **Superplot**), and shaded 95% confidence bands on fitted curves.

**📋 International Standards (STRENDA / EnzymeML) & 300 DPI Publishing**  
Generates **EnzymeML**-compatible XML files following **STRENDA** guidelines (linking enzyme identity/UniProt ID, temperature, pH, and buffer composition), structured **Excel (`.xlsx`)** workbooks, **CSV**, **2-page 300 DPI PDF reports**, and publication figures (`.png`, `.tiff`, vector `.pdf`, or instant 300 DPI clipboard copy via `Ctrl+Shift+C`).

**🖥️ Bilingual Workspace, Eye-Comfort Themes & `.kcu` Sessions**  
Real-time **Spanish / English** switching, 3 eye-comfort themes (*Dark*, *Soft Light*, and *Warm Sepia*, while always rendering exported figures on clean white backgrounds), draggable horizontal workspace splitter, 1-click built-in biochemical datasets, searchable interactive user manual (`F1`), and native **`.kcu`** sessions with **Lab Notes (`Ctrl+M`)**, recent projects (`Ctrl+Shift+O`), and *Drag & Drop*.

### Quick Workflow

1. **Load or enter data:** type directly, paste from Excel/Calc (`Ctrl+V`, auto-detecting headers and European/Anglo decimal separators), drag & drop `.xlsx` / `.csv` / `.kcu` files onto the window, or load a **1-click built-in dataset** from the `File` menu.
2. **Select model & options:** choose among the **4 kinetic models** (models 1–3 use `c(S)` with `[S] > 0`; **Morrison** switches column 1 to `[I]t` accepting `[I]t = 0` and requires `[E]t`), enable `1/v²` weighting when relative error scales with velocity, and press **Calculate (`F5`)**.
3. **Inspect results & plots:** review fitted constants, exact 95% CIs, $R^2$, RMSE, and Shapiro-Wilk p-values; toggle across the 5 plot views (`Ctrl+1` to `Ctrl+5`), display replicate error bars / 95% CI bands, or launch **Global Inhibition Diagnostics (AICc)** (global curves, Dixon, and Cornish-Bowden plots).
4. **Save & export:** save reproducible `.kcu` sessions (`Ctrl+S`), record protocol details in **Lab Notes (`Ctrl+M`)**, and export to `.xlsx`, `.csv`, STRENDA `.xml`, 2-page `.pdf`, or 300 DPI images.

### Supported Formats & Essential Shortcuts

| Format | Direction | Description |
|---|---|---|
| `.kcu` | Input / Output | Native JSON project (raw data, replicates, model, `[E]t`, Morrison $K_i$ config, and lab notes) |
| `.xlsx` / `.xls` | Input / Output | Spreadsheet import (including *Drag & Drop*) and structured multi-sheet report export |
| `.csv` | Input / Output | Plain-text tabular data import and results export |
| `.xml` | Output | **STRENDA / EnzymeML** FAIR standard with experimental metadata |
| `.pdf` / `.png` / `.tiff` | Output | 2-page comprehensive PDF report and **300 DPI** publication figures |

| Shortcut | Action |
|---|---|
| `F1` | Open searchable Operating Procedure / User Guide |
| `F5` | Run nonlinear regression (Calculate) |
| `Ctrl+S` / `Ctrl+Shift+S` | Quick-save `.kcu` project / Save As or export |
| `Ctrl+Shift+O` | Open Recent Projects browser |
| `Ctrl+M` | Open / edit project Lab Notes |
| `Ctrl+Shift+M` | Configure intrinsic $K_i$ conversion (Morrison model) |
| `Ctrl+Shift+C` | Copy current plot to clipboard at 300 DPI |
| `Ctrl+Z` / `Ctrl+Y` | Undo / Redo table cell and header changes |
| `Ctrl+1` … `Ctrl+5` | Switch plot view: 1=Direct curve, 2=Residuals, 3=LB, 4=EH, 5=HW |

---

## 🛠️ Instalación / Installation

### Windows
1. Descarga `KineticCU-Windows.exe` / Download `KineticCU-Windows.exe`
2. Ejecuta el archivo / Run the file
3. Si Windows muestra una advertencia de SmartScreen, haz clic en "Más información" → "Ejecutar de todas formas" / If Windows shows a SmartScreen warning, click "More info" → "Run anyway"

### Linux
```bash
# Dar permisos de ejecución / Grant execution permissions
chmod +x KineticCU-Linux

# Ejecutar / Run
./KineticCU-Linux
```

### macOS
1. Descarga y descomprime `KineticCU-Mac.zip` / Download and unzip `KineticCU-Mac.zip`
2. Si macOS bloquea la app por ser de un desarrollador no identificado / If macOS blocks the app:
```bash
xattr -cr KineticCU.app
```
3. Ejecuta `KineticCU.app` / Run `KineticCU.app`

---

## 📦 Dependencias / Dependencies

> Solo para desarrolladores. Los instaladores ya incluyen todo. / For developers only. Installers already include everything.

```
PyQt6
numpy
pandas
matplotlib
lmfit
scipy
openpyxl
```

```bash
pip install -r requirements.txt
python splash_kineticcu.py
```

---

## 👥 Autores / Authors

| Nombre / Name | Rol / Role | Institución / Institution |
|---|---|---|
| **Ernesto Rojas Martínez** | Autor principal / Lead Author | Universidad de Oriente, Santiago de Cuba |
| **Dr. C. Henry Bory Prevez** | Coautor / Co-author | Universidad de Oriente, Santiago de Cuba |
| **MSc. Dunia Rodríguez Heredia** | Coautora / Co-author | Universidad de Oriente, Santiago de Cuba |
| **MSc. Telvia Arias Lafargue** | Coautora / Co-author | Universidad de Oriente, Santiago de Cuba |

**Facultad de Ingeniería Química y Agronomía**  
**Universidad de Oriente, Santiago de Cuba, Cuba**

---

## 📧 Contacto / Contact

Para reportar errores, sugerencias o consultas científicas:  
For bug reports, suggestions, or scientific inquiries:

📬 **kineticcusoporte@gmail.com**

---

## 📄 Licencia / License

Este proyecto está bajo la Licencia **GNU GPL v3.0**. Cualquier trabajo derivado debe mantener
el mismo código abierto, público y gratuito. Consulta el archivo [LICENSE](LICENSE) para más detalles.

This project is licensed under the **GNU GPL v3.0**. Any derivative work must remain
open source, public, and free. See the [LICENSE](LICENSE) file for details.

---

## 📚 Cita / Citation

Si utilizas KineticCU en tu investigación, por favor cita este software:  
If you use KineticCU in your research, please cite this software:

```
Rojas Martínez, E., Bory Prevez, H., Rodríguez Heredia, D., & Arias Lafargue, T. (2026).
KineticCU V2.0: Software de análisis de cinética e inhibición enzimática mediante regresión no lineal,
ecuación de Morrison, diagnóstico global AICc y exportación EnzymeML/STRENDA.
Universidad de Oriente, Santiago de Cuba.
https://github.com/ErnestCU/KineticCU
```

> 📌 Una vez publicado el artículo científico asociado, esta sección será actualizada con la referencia completa y el DOI.  
> 📌 Once the associated scientific article is published, this section will be updated with the full reference and DOI.

---

<div align="center">

*Desarrollado en la Universidad de Oriente de Santiago de Cuba*  
*Developed at the Universidad de Oriente in Santiago de Cuba*

</div>
