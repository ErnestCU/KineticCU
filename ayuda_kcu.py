from __future__ import annotations

import html
import re
from typing import Dict, List, Optional

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QKeySequence, QShortcut, QTextCursor
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
)


# =============================================================================
# 1. PALETAS DE TEMA (OSCURO, CLARO SUAVE, SEPIA CÁLIDO)
# =============================================================================
PALETAS_AYUDA: Dict[str, Dict[str, str]] = {
    "oscuro": {
        "ventana_bg": "#1E1E2E",
        "panel_bg": "#181825",
        "visor_bg": "#232436",
        "texto": "#CDD6F4",
        "texto_sec": "#A6ADC8",
        "titulo": "#89B4FA",
        "subtitulo": "#74C7EC",
        "borde": "#313244",
        "seleccion_bg": "#313244",
        "seleccion_fg": "#89B4FA",
        "input_bg": "#181825",
        "badge_bg": "#313244",
        "badge_fg": "#F9E2AF",
        "alerta_bg": "#452732",
        "alerta_fg": "#F38BA8",
        "nota_bg": "#1E2D3D",
        "nota_borde": "#89B4FA",
        "tabla_hdr_bg": "#2B2D42",
        "tabla_alt_bg": "#1E2030",
        "resaltado_bg": "#F9E2AF",
        "resaltado_fg": "#11111B",
        "btn_bg": "#313244",
        "btn_hover": "#45475A",
    },
    "claro": {
        "ventana_bg": "#F5F7FA",
        "panel_bg": "#FFFFFF",
        "visor_bg": "#FFFFFF",
        "texto": "#1F2937",
        "texto_sec": "#4B5563",
        "titulo": "#1D4ED8",
        "subtitulo": "#0369A1",
        "borde": "#D1D5DB",
        "seleccion_bg": "#DBEAFE",
        "seleccion_fg": "#1E40AF",
        "input_bg": "#FFFFFF",
        "badge_bg": "#EEF2FF",
        "badge_fg": "#1E3A8A",
        "alerta_bg": "#FEE2E2",
        "alerta_fg": "#991B1B",
        "nota_bg": "#EFF6FF",
        "nota_borde": "#2563EB",
        "tabla_hdr_bg": "#E5E7EB",
        "tabla_alt_bg": "#F9FAFB",
        "resaltado_bg": "#FEF08A",
        "resaltado_fg": "#111827",
        "btn_bg": "#E5E7EB",
        "btn_hover": "#D1D5DB",
    },
    "sepia": {
        "ventana_bg": "#F4ECD8",
        "panel_bg": "#FBF7EF",
        "visor_bg": "#FCF8F0",
        "texto": "#3B2F2F",
        "texto_sec": "#5C4B3B",
        "titulo": "#7C3F00",
        "subtitulo": "#8C4A08",
        "borde": "#D8C8AE",
        "seleccion_bg": "#EADBC4",
        "seleccion_fg": "#5A2D00",
        "input_bg": "#FFFDF8",
        "badge_bg": "#EFE3CE",
        "badge_fg": "#5A2D00",
        "alerta_bg": "#F6D8D0",
        "alerta_fg": "#8B1E1E",
        "nota_bg": "#F2E6D0",
        "nota_borde": "#9C5A1A",
        "tabla_hdr_bg": "#E6D7BF",
        "tabla_alt_bg": "#F7EFE1",
        "resaltado_bg": "#F3D37A",
        "resaltado_fg": "#2A1E14",
        "btn_bg": "#E6D7BF",
        "btn_hover": "#D8C5A8",
    },
}


# =============================================================================
# 2. DETECTORES NO INVASIVOS DE IDIOMA Y TEMA
# =============================================================================
def detectar_idioma_app(app) -> str:
    """Detecta el idioma activo ('es' o 'en') en KineticCU_App sin acoplamiento rígido."""
    if app is None:
        return "es"

    for attr in ("idioma_actual", "idioma", "_idioma_actual", "_idioma", "lang"):
        val = getattr(app, attr, None)
        if isinstance(val, str) and val.strip():
            v = val.strip().lower()
            if v.startswith("es"):
                return "es"
            if v.startswith("en"):
                return "en"

    for gestor_attr in ("gestor_idiomas", "traductor", "gestor_componentes"):
        gestor = getattr(app, gestor_attr, None)
        if gestor is not None:
            for attr in ("idioma_actual", "idioma", "_idioma"):
                val = getattr(gestor, attr, None)
                if isinstance(val, str) and val.strip():
                    v = val.strip().lower()
                    if v.startswith("es"):
                        return "es"
                    if v.startswith("en"):
                        return "en"

    try:
        menu_archivo = getattr(app, "menuArchivo", None)
        if menu_archivo is not None:
            titulo = menu_archivo.title().replace("&", "").strip().lower()
            if "archivo" in titulo:
                return "es"
            if "file" in titulo:
                return "en"
    except Exception:
        pass

    try:
        btn = getattr(app, "btn_calcular", None)
        if btn is not None:
            txt = btn.text().replace("&", "").strip().lower()
            if "calcular" in txt:
                return "es"
            if "calculate" in txt:
                return "en"
    except Exception:
        pass

    return "es"


def detectar_tema_app(app) -> str:
    """Detecta el tema visual activo ('oscuro', 'claro' o 'sepia') en KineticCU_App."""
    if app is None:
        return "claro"

    candidatos = []
    for attr in ("tema_actual", "_tema_actual", "modo_tema", "tema"):
        val = getattr(app, attr, None)
        if isinstance(val, str):
            candidatos.append(val.lower())

    for gestor_attr in ("gestor_componentes", "gestor_temas", "selector_tema"):
        gestor = getattr(app, gestor_attr, None)
        if gestor is not None:
            for attr in ("tema_actual", "_tema_actual", "tema"):
                val = getattr(gestor, attr, None)
                if isinstance(val, str):
                    candidatos.append(val.lower())

    for texto in candidatos:
        if any(k in texto for k in ("oscuro", "dark", "noche")):
            return "oscuro"
        if any(k in texto for k in ("sepia", "calido", "cálido", "warm")):
            return "sepia"
        if any(k in texto for k in ("claro", "light", "suave")):
            return "claro"

    try:
        qss = (app.styleSheet() or "").lower()
        if any(c in qss for c in ("#1e1e2e", "#181825", "#121212", "#1a1b26", "#0f172a", "#202124")):
            return "oscuro"
        if any(c in qss for c in ("#f4ecd8", "#f5efe6", "#fbf7ef", "#efe6d5", "#fdf6e3")):
            return "sepia"
    except Exception:
        pass

    return "claro"


# =============================================================================
# 3. CONTENIDOS BILINGÜES (ES / EN) — ¿QUÉ ES?, ACERCA DE Y GUÍA DE OPERACIÓN
# =============================================================================
TEXTOS_UI_AYUDA: Dict[str, Dict[str, str]] = {
    "es": {
        "menu_que_es": "¿Qué es KineticCU?",
        "menu_guia": "Procedimiento Operativo (F1)",
        "menu_acerca": "Acerca de KineticCU...",
        "titulo_que_es": "¿Qué es KineticCU v2.0?",
        "titulo_acerca": "Acerca de KineticCU",
        "titulo_guia": "KineticCU v2.0 — Procedimiento Operativo y Manual de Uso",
        "subtitulo_guia": "Consulta interactiva por secciones (ventana no modal: puedes trabajar en la aplicación mientras lees).",
        "placeholder_buscar": "Buscar en el manual (ej. Morrison, réplicas, AICc, Dixon, R², Ctrl+Shift+M)...",
        "btn_limpiar": "Limpiar",
        "btn_cerrar": "Cerrar",
        "item_todo": "0. Guía Completa (Todas las secciones)",
        "sin_resultados": "No se encontraron coincidencias para «{q}».",
        "coincidencias": "{n} sección(es) con coincidencias",
    },
    "en": {
        "menu_que_es": "What is KineticCU?",
        "menu_guia": "Operating Procedure (F1)",
        "menu_acerca": "About KineticCU...",
        "titulo_que_es": "What is KineticCU v2.0?",
        "titulo_acerca": "About KineticCU",
        "titulo_guia": "KineticCU v2.0 — Operating Procedure & User Guide",
        "subtitulo_guia": "Interactive section-by-section reference (non-modal window: keep working while reading).",
        "placeholder_buscar": "Search the guide (e.g., Morrison, replicates, AICc, Dixon, R², Ctrl+Shift+M)...",
        "btn_limpiar": "Clear",
        "btn_cerrar": "Close",
        "item_todo": "0. Complete Guide (All sections)",
        "sin_resultados": "No matches found for “{q}”.",
        "coincidencias": "{n} matching section(s)",
    },
}


HTML_QUE_ES: Dict[str, str] = {
    "es": """
    <h2>KineticCU v2.0 — Análisis Cuantitativo de Cinética Enzimática</h2>
    <p>
      <b>KineticCU v2.0</b> es una plataforma científica de escritorio diseñada para el ajuste
      no lineal riguroso, la cuantificación de incertidumbre experimental y la discriminación
      estadística de mecanismos de inhibición enzimática bajo estándares internacionales de publicación.
    </p>
    <div class="nota">
      A diferencia de las hojas de cálculo convencionales o las linealizaciones clásicas propensas
      a distorsionar el error experimental, KineticCU emplea regresión por <b>Mínimos Cuadrados No Lineales
      (NLLS, Levenberg–Marquardt vía <i>lmfit</i>)</b> con inferencia exacta mediante distribución
      <b><i>t</i> de Student (<i>gl = n − p</i>)</b>, tanto en régimen ordinario (OLS) como ponderado (WLS <code>1/v²</code>).
    </div>
    <h3>Capacidades Científicas Principales</h3>
    <ul>
      <li><b>4 Modelos Cinéticos Individuales:</b> Michaelis-Menten, Ecuación de Hill (alosterismo/cooperatividad),
          Inhibición por Sustrato (Haldane) y <b>Ecuación Cuadrática de Morrison</b> para inhibidores de unión
          fuerte (<i>Tight-Binding</i>, <code>[I]t ≈ [E]t</code>) con cálculo de <i>K<sub>i</sub></i><sup>app</sup>,
          <i>IC</i><sub>50</sub> y conversión opcional a <i>K<sub>i</sub></i> intrínseca.</li>
      <li><b>Parámetros Catalíticos Derivados:</b> Cálculo automático de <i>k</i><sub>cat</sub> y eficiencia
          catalítica (<i>k</i><sub>cat</sub>/<i>K<sub>m</sub></i>) al especificar <code>[E]t</code>.</li>
      <li><b>Réplicas Experimentales e Incertidumbre:</b> Agrupación automática o apilada de réplicas
          (<code>v1, v2, v3…</code>), barras de error configurables (<b>SD</b>, <b>SEM</b>, <b>IC 95%</b> y
          <b>Superplot</b>) y bandas sombreadas de confianza al 95% sobre las curvas ajustadas.</li>
      <li><b>Estadística Completa estilo Publicación:</b> Intervalos de confianza exactos al 95% (<i>t</i>-Student),
          coeficiente de determinación <b><i>R</i>²</b> (OLS y WLS), <b>RMSE</b> y validación de normalidad de
          residuos mediante <b>Shapiro-Wilk</b>.</li>
      <li><b>Diagnóstico Global de Inhibición Multi-Concentración:</b> Ajuste global multivariable simultáneo sobre
          <code>([S], [I]) → v</code> para mecanismos Competitivo, No Competitivo, Acompetitivo y Mixto,
          clasificación probabilística mediante <b>AICc / Pesos de Akaike (%)</b>, estimación de <b><i>IC</i><sub>50</sub>
          (Cheng–Prusoff)</b> y gráficas diagnósticas interactivas de <b>Dixon</b> (<code>1/v vs [I]</code>) y
          <b>Cornish-Bowden</b> (<code>[S]/v vs [I]</code>).</li>
      <li><b>Proyectos Reproducibles y Estándares FAIR:</b> Sesiones nativas <code>.kcu</code> con notas de
          laboratorio, exportación a <b>STRENDA / EnzymeML (<code>.xml</code>)</b>, Excel (<code>.xlsx</code>),
          CSV, reportes PDF de 2 páginas e imágenes de publicación a <b>300 DPI</b>.</li>
      <li><b>Interfaz Adaptativa y Bilingüe:</b> Cambio instantáneo <b>Español / Inglés</b> y 3 temas de confort
          visual (<i>Oscuro</i>, <i>Claro Suave</i> y <i>Sepia Cálido</i>).</li>
    </ul>
    """,
    "en": """
    <h2>KineticCU v2.0 — Quantitative Enzyme Kinetics Analysis</h2>
    <p>
      <b>KineticCU v2.0</b> is a scientific desktop platform engineered for rigorous nonlinear regression,
      experimental uncertainty quantification, and statistical discrimination of enzyme inhibition mechanisms
      under international publication standards.
    </p>
    <div class="nota">
      Unlike legacy spreadsheets or error-distorting linear transformations, KineticCU uses
      <b>Non-Linear Least Squares (NLLS, Levenberg–Marquardt via <i>lmfit</i>)</b> coupled with exact
      <b>Student's <i>t</i> inference (<i>df = n − p</i>)</b> under both Ordinary (OLS) and Weighted
      (WLS <code>1/v²</code>) Least Squares regimes.
    </div>
    <h3>Core Scientific Capabilities</h3>
    <ul>
      <li><b>4 Individual Kinetic Models:</b> Michaelis-Menten, Hill Equation (allostery/cooperativity),
          Substrate Inhibition (Haldane), and the <b>Morrison Quadratic Equation</b> for <i>Tight-Binding</i>
          inhibitors (<code>[I]t ≈ [E]t</code>) with exact <i>K<sub>i</sub></i><sup>app</sup>,
          <i>IC</i><sub>50</sub>, and optional intrinsic <i>K<sub>i</sub></i> conversion.</li>
      <li><b>Derived Catalytic Constants:</b> Automatic computation of <i>k</i><sub>cat</sub> and catalytic
          efficiency (<i>k</i><sub>cat</sub>/<i>K<sub>m</sub></i>) whenever <code>[E]t</code> is provided.</li>
      <li><b>Experimental Replicates &amp; Uncertainty:</b> Automatic or stacked replicate handling
          (<code>v1, v2, v3…</code>), selectable error bars (<b>SD</b>, <b>SEM</b>, <b>95% CI</b>, and
          <b>Superplot</b>), and shaded 95% confidence bands on fitted curves.</li>
      <li><b>Publication-Grade Statistics:</b> Exact Student-<i>t</i> 95% confidence intervals,
          <b><i>R</i>²</b> (both OLS and WLS), <b>RMSE</b>, and residual normality testing via
          <b>Shapiro-Wilk</b>.</li>
      <li><b>Multi-Concentration Global Inhibition Diagnosis:</b> Simultaneous multivariate global fitting across
          <code>([S], [I]) → v</code> for Competitive, Non-Competitive, Uncompetitive, and Mixed mechanisms,
          probabilistic ranking via <b>AICc / Akaike Weights (%)</b>, exact <b>Cheng–Prusoff <i>IC</i><sub>50</sub></b>,
          and interactive <b>Dixon</b> (<code>1/v vs [I]</code>) and <b>Cornish-Bowden</b>
          (<code>[S]/v vs [I]</code>) diagnostic plots.</li>
      <li><b>Reproducible Projects &amp; FAIR Standards:</b> Native <code>.kcu</code> session files with lab
          notes, <b>STRENDA / EnzymeML (<code>.xml</code>)</b> export, Excel (<code>.xlsx</code>), CSV,
          2-page PDF reports, and <b>300 DPI</b> publication figures.</li>
      <li><b>Adaptive Bilingual Workspace:</b> Instant <b>Spanish / English</b> switching and 3 eye-comfort
          visual themes (<i>Dark</i>, <i>Soft Light</i>, and <i>Warm Sepia</i>).</li>
    </ul>
    """,
}


HTML_ACERCA_DE: Dict[str, str] = {
    "es": """
    <h2>KineticCU — Versión 2.0</h2>
    <p><i>Software Avanzado para el Análisis Cuantitativo de Cinética e Inhibición Enzimática</i></p>
    <p>
      <b>Institución:</b> Universidad de Oriente, Santiago de Cuba, Cuba<br>
      <b>Facultad:</b> Facultad de Ingeniería Química y Agronomía<br>
      <b>Edición Python / PyQt6:</b> 2026 &nbsp;|&nbsp; <b>Licencia:</b> GNU GPL v3.0
    </p>
    <h3>Autores</h3>
    <ul>
      <li><b>Ing. Ernesto Rojas Martínez</b> — Autor principal</li>
      <li><b>Dr. C. Henry Bory Prevez</b> — Coautor</li>
      <li><b>MSc. Dunia Rodríguez Heredia</b> — Coautora</li>
      <li><b>MSc. Telvia Arias Lafargue</b> — Coautora</li>
    </ul>
    <div class="nota">
      <b>Soporte y contacto científico:</b> <code>kineticcusoporte@gmail.com</code><br>
      <b>Repositorio oficial:</b> <code>https://github.com/ErnestCU/KineticCU</code>
    </div>
    """,
    "en": """
    <h2>KineticCU — Version 2.0</h2>
    <p><i>Advanced Software for Quantitative Enzyme Kinetics and Inhibition Analysis</i></p>
    <p>
      <b>Institution:</b> Universidad de Oriente, Santiago de Cuba, Cuba<br>
      <b>Faculty:</b> Faculty of Chemical Engineering and Agronomy<br>
      <b>Python / PyQt6 Edition:</b> 2026 &nbsp;|&nbsp; <b>License:</b> GNU GPL v3.0
    </p>
    <h3>Authors</h3>
    <ul>
      <li><b>Eng. Ernesto Rojas Martínez</b> — Lead Author</li>
      <li><b>PhD. Henry Bory Prevez</b> — Co-author</li>
      <li><b>MSc. Dunia Rodríguez Heredia</b> — Co-author</li>
      <li><b>MSc. Telvia Arias Lafargue</b> — Co-author</li>
    </ul>
    <div class="nota">
      <b>Scientific support &amp; contact:</b> <code>kineticcusoporte@gmail.com</code><br>
      <b>Official repository:</b> <code>https://github.com/ErnestCU/KineticCU</code>
    </div>
    """,
}


SECCIONES_GUIA: Dict[str, List[Dict[str, str]]] = {
    "es": [
        {
            "id": "datos",
            "titulo": "1. Ingreso de Datos y Ejemplos",
            "html": """
            <h3>1. Ingreso de Datos, Validación y Datasets de Ejemplo</h3>
            <ul>
              <li><b>Estructura de la Tabla de Datos:</b>
                <ul>
                  <li>En los modelos clásicos (<b>1. Michaelis-Menten</b>, <b>2. Hill</b> y <b>3. Inhibición por Sustrato</b>),
                      la primera columna <code>c(S)</code> contiene las concentraciones de sustrato (requiere al menos
                      <b>3 puntos válidos</b> con <code>[S] &gt; 0</code> y <code>v &gt; 0</code> por condición).</li>
                  <li>En el modelo <b>4. Ecuación de Morrison (Tight-Binding)</b>, la primera columna cambia automáticamente
                      a <code>[I]t</code> (concentración total de inhibidor) y <b>admite <code>[I]t = 0</code></b> para la
                      velocidad control sin inhibidor (<i>v</i><sub>0</sub>), requiriendo al menos 3 puntos con
                      <code>v &gt; 0</code> y al menos un punto con <code>[I]t &gt; 0</code>.</li>
                </ul>
              </li>
              <li><b>Pegado Inteligente desde Excel / Calc (<code>Ctrl+V</code>):</b> Copia cualquier rango tabular y pégalo
                  directamente. Si la primera fila contiene texto no numérico, KineticCU asigna automáticamente los nombres
                  de las columnas. Los formatos decimales europeos (<code>1.234,56</code>), anglosajones (<code>1,234.56</code>)
                  y la notación científica (<code>2.5e-7</code>) se normalizan automáticamente.</li>
              <li><b>Importación y Arrastrar y Soltar (<i>Drag &amp; Drop</i>):</b> Importa hojas <code>.xlsx</code>,
                  <code>.xls</code> o <code>.csv</code> desde <b>Archivo → Importar Datos…</b>, o arrastra directamente
                  archivos <code>.kcu</code>, <code>.xlsx</code> o <code>.csv</code> sobre la ventana principal.</li>
              <li><b>Renombrar Condiciones y Unidades:</b> Haz <b>doble clic</b> sobre cualquier encabezado de velocidad
                  (o usa el menú contextual de <b>clic derecho</b>) para darle un nombre descriptivo con unidades, p. ej.
                  <code>Control [µM/min]</code> o <code>Inhibidor A 10 nM</code>. Todas las leyendas y exportaciones heredan esos nombres.</li>
              <li><b>Datasets Bioquímicos en 1 Clic:</b> En el menú <b>Archivo</b> dispones de conjuntos de datos de ejemplo
                  listos para evaluar de inmediato Michaelis-Menten, Hill, Inhibición por Sustrato, Diagnóstico Global y
                  Morrison (<i>Tight-Binding</i>).</li>
            </ul>
            """,
        },
        {
            "id": "replicas",
            "titulo": "2. Réplicas e Incertidumbre",
            "html": """
            <h3>2. Réplicas Experimentales, Barras de Error y Bandas IC 95%</h3>
            <ul>
              <li><b>Ingreso de Réplicas (<code>v1, v2, v3…</code>):</b> Puedes organizar réplicas técnicas o biológicas
                  nombrando columnas correspondientes a la misma condición experimental (p. ej. sufijos de réplica o
                  mediante la opción de <b>agrupación / apilado de réplicas</b> desde la barra de incertidumbre o el menú
                  contextual de clic derecho).</li>
              <li><b>Modos de Visualización de Error Experimental:</b>
                <ul>
                  <li><b>Media ± SD:</b> Desviación estándar muestral de las réplicas en cada concentración.</li>
                  <li><b>Media ± SEM:</b> Error estándar de la media (<code>SD / √n</code>).</li>
                  <li><b>Media ± IC 95%:</b> Intervalo de confianza experimental basado en <i>t</i> de Student.</li>
                  <li><b>Superplot:</b> Muestra simultáneamente los puntos individuales de cada réplica junto con el trazo promedio.</li>
                </ul>
              </li>
              <li><b>Bandas Sombreadas de Confianza al 95%:</b> Activa las bandas de incertidumbre para visualizar sobre la
                  gráfica la región de confianza al 95% de la curva ajustada (propagación de covarianza con cuantiles exactos
                  <i>t</i>-Student).</li>
              <li><b>Resumen Estadístico de Réplicas:</b> Permite inspeccionar para cada nivel de concentración el número de
                  réplicas (<i>n</i>), media, SD, SEM y coeficiente de variación (<code>%CV</code>).</li>
            </ul>
            """,
        },
        {
            "id": "modelos_clasicos",
            "titulo": "3. Modelos Cinéticos (1 a 3)",
            "html": """
            <h3>3. Modelos Cinéticos de Sustrato (1–3), Ponderación y [E]t</h3>
            <ul>
              <li><b>1. Michaelis-Menten:</b> <code>v = (Vmax · [S]) / (Km + [S])</code>. Estima <i>V</i><sub>max</sub>
                  y <i>K<sub>m</sub></i> para enzimas hiperbólicas sin cooperatividad.</li>
              <li><b>2. Ecuación de Hill (Alostérico):</b> <code>v = (Vmax · [S]ⁿ) / (K₀.₅ⁿ + [S]ⁿ)</code>. Estima
                  <i>V</i><sub>max</sub>, <i>K</i><sub>0.5</sub> y el coeficiente de Hill <i>n</i> (<code>n &gt; 1</code>
                  cooperatividad positiva; <code>n &lt; 1</code> cooperatividad negativa). Si <i>n</i> cae fuera del rango
                  biológico habitual <code>[0.5 – 4.0]</code>, se muestra una advertencia en la gráfica.</li>
              <li><b>3. Inhibición por Sustrato (Haldane):</b>
                  <code>v = (Vmax · [S]) / (Km + [S] + [S]² / Kis)</code>. Modela la caída de velocidad a altas
                  concentraciones de sustrato mediante la constante de disociación inhibitoria <i>K<sub>is</sub></i>.</li>
              <li><b>Ponderación Estadística (OLS vs WLS <code>1/v²</code>):</b>
                <ul>
                  <li><i>Sin marcar (OLS):</i> Asume varianza absoluta constante (homocedasticidad) a lo largo de todo el rango de velocidades.</li>
                  <li><i>Marcada (WLS <code>1/v²</code>):</i> Recomendada cuando el error experimental relativo (%) es aproximadamente proporcional a la velocidad medida (heterocedasticidad).</li>
                </ul>
              </li>
              <li><b>Concentración Total de Enzima <code>[E]t</code> (Opcional en modelos 1–3):</b> Al introducir un valor
                  positivo en las mismas unidades molares que el sustrato/velocidad, KineticCU añade automáticamente las
                  columnas <b><i>k</i><sub>cat</sub></b> (<code>Vmax / [E]t</code>) y <b>Eficiencia Catalítica
                  (<i>k</i><sub>cat</sub>/<i>K</i>)</b> en la tabla de resultados y reportes.</li>
            </ul>
            """,
        },
        {
            "id": "morrison",
            "titulo": "4. Ecuación de Morrison (Tight-Binding)",
            "html": """
            <h3>4. Ecuación Cuadrática de Morrison (Modelo 4 — Inhibidores Tight-Binding)</h3>
            <div class="nota">
              <b>¿Cuándo utilizar Morrison?</b> Cuando el inhibidor es tan potente que <i>K<sub>i</sub></i><sup>app</sup> es
              comparable o inferior a la concentración total de enzima en el ensayo (<code>[E]t / Ki_app ≥ 0.1</code>). En
              este régimen, una fracción significativa del inhibidor queda unida a la enzima (<code>[I]libre ≠ [I]t</code>),
              por lo que los modelos clásicos de estado estacionario dejan de ser válidos.
            </div>
            <ul>
              <li><b>Flujo de Trabajo en Morrison:</b>
                <ol>
                  <li>Selecciona <b>4. Ecuación de Morrison (Tight-Binding)</b> en el selector de modelo.</li>
                  <li>Introduce obligatoriamente la concentración total de enzima activa en el campo resaltado
                      <b><code>[E]t</code></b> (en las mismas unidades de concentración que <code>[I]t</code>, p. ej. nM).
                      Si <code>[E]t</code> está vacío al pulsar <i>Calcular</i>, la aplicación solicitará el valor.</li>
                  <li>Ingresa en la primera columna <b><code>[I]t</code></b> las concentraciones totales de inhibidor
                      (incluyendo <code>0</code> para el control sin inhibidor) y en las columnas siguientes las velocidades
                      medidas para cada inhibidor evaluado.</li>
                  <li>Pulsa <b>Calcular (<code>F5</code>)</b>. Las linealizaciones clásicas de sustrato (LB, EH, HW) se
                      deshabilitan automáticamente por no aplicar a curvas dosis-respuesta frente a <code>[I]t</code>.</li>
                </ol>
              </li>
              <li><b>Parámetros Calculados:</b>
                <ul>
                  <li><b><i>v</i><sub>0</sub> [IC 95%]:</b> Velocidad catalítica en ausencia de inhibidor (<code>[I]t = 0</code>).</li>
                  <li><b><i>K<sub>i</sub></i><sup>app</sup> [IC 95%]:</b> Constante de inhibición aparente obtenida mediante
                      formulación cuadrática numéricamente estable (libre de cancelación catastrófica).</li>
                  <li><b><i>IC</i><sub>50</sub> [IC 95%]:</b> Calculada mediante la relación exacta de unión fuerte
                      <code>IC₅₀ = Ki_app + 0.5 · [E]t</code>.</li>
                  <li><b>Razón <code>[E]t / Ki_app</code>:</b> Indicador del régimen de unión fuerte. En la gráfica se traza
                      una línea vertical punteada en <code>[I]t = [E]t</code> y, para una sola curva con
                      <code>[E]t / Ki_app ≥ 3</code>, la tangente de titulación estequiométrica.</li>
                </ul>
              </li>
              <li><b>Alerta de Titulación Límite (<code>[E]t / Ki_app &gt; 100</code>):</b> Si la concentración de enzima es
                  excesivamente alta respecto a <i>K<sub>i</sub></i><sup>app</sup>, la curva se aproxima a una recta quebrada
                  estequiométrica donde sólo es determinable la concentración activa de enzima, alertando reducir <code>[E]t</code>.</li>
              <li><b>Conversión Opcional a <i>K<sub>i</sub></i> Intrínseca (<code>Ctrl+Shift+M</code> o botón <code>⚙ Ki</code>):</b>
                  Permite especificar el mecanismo de inhibición (<i>Competitivo</i>, <i>No Competitivo</i>,
                  <i>Acompetitivo</i> o <i>Mixto</i>) junto con <code>[S]</code>, <code>Km</code> y el factor <code>α</code>
                  (ecuación generalizada de Cheng–Prusoff <code>Ki = Ki_app / φ</code>), incorporando la columna
                  <b><code>Ki [IC 95%]</code></b> en la tabla de resultados y en todas las exportaciones.</li>
            </ul>
            """,
        },
        {
            "id": "estadistica",
            "titulo": "5. Estadística y Tabla de Resultados",
            "html": """
            <h3>5. Tabla de Resultados e Indicadores Estadísticos</h3>
            <ul>
              <li><b>Intervalos de Confianza al 95% Exactos (<i>t</i> de Student):</b> Cada parámetro se reporta como
                  <code>Valor [Límite inferior, Límite superior]</code> empleando el cuantil exacto
                  <code>t₀.₉₇₅, gl</code> con grados de libertad <code>gl = n − p</code> (<i>n</i> = puntos experimentales
                  válidos, <i>p</i> = número de parámetros ajustados), garantizando concordancia directa con GraphPad Prism.</li>
              <li><b>Coeficiente de Determinación (<i>R</i>²):</b> Evalúa la proporción de varianza explicada por el modelo,
                  calculado en su formulación ordinaria (OLS) o ponderada (WLS <code>1/v²</code>) según la casilla activa.</li>
              <li><b>RMSE (<i>Root Mean Square Error</i>):</b> Desviación estándar de los residuos en las mismas unidades
                  de la velocidad experimental; valores menores indican mayor precisión del ajuste.</li>
              <li><b>Prueba de Normalidad de Shapiro-Wilk (<i>p</i>-val):</b> Contrasta la hipótesis nula de que los residuos
                  provienen de una distribución gaussiana:
                  <ul>
                    <li><code>p ≥ 0.05</code>: Residuos consistentes con normalidad estadística.</li>
                    <li><span class="alerta"><code>p &lt; 0.05 *</code> (resaltado en rojo suave):</span> Desviación
                        significativa de la normalidad; inspecciona la <b>Gráfica de Residuos (<code>Ctrl+2</code>)</b>
                        para descartar valores atípicos o elegir un modelo cinético alternativo.</li>
                  </ul>
              </li>
            </ul>
            """,
        },
        {
            "id": "diagnostico",
            "titulo": "6. Diagnóstico Global de Inhibición (AICc)",
            "html": """
            <h3>6. Diagnóstico Global de Inhibición, Multi-Concentración, Dixon y Cornish-Bowden</h3>
            <p>
              Cuando dispones de una curva <b>Control (<code>[I] = 0</code>, primera columna de velocidad)</b> y una o más
              curvas en presencia de inhibidor frente a <code>[S]</code>, pulsa <b>Diagnóstico de Inhibición (AICc)</b>:
            </p>
            <ul>
              <li><b>Ajuste Global Multi-Concentración Real:</b> Puedes asignar distintas concentraciones de un mismo inhibidor
                  (p. ej. <code>[I] = 0, 5, 12, 25, 50 µM</code>) para ejecutar un único ajuste global simultáneo sobre toda la
                  superficie experimental <code>([S], [I]) → v</code>, o bien diagnosticar varios inhibidores distintos frente
                  al mismo control.</li>
              <li><b>Modelos Evaluados Simultáneamente:</b> Inhibición <b>Competitiva</b>, <b>No Competitiva</b>,
                  <b>Acompetitiva (Uncompetitive)</b> e <b>Inhibición Mixta</b>.</li>
              <li><b>Criterio de Información de Akaike Corregido (AICc) y Pesos de Akaike (%):</b> Penaliza el sobreajuste en
                  muestras pequeñas y expresa en porcentaje la probabilidad relativa de que cada mecanismo sea el verdadero
                  generador de los datos experimentales (<code>ΔAICc</code> y <code>Peso %</code>).</li>
              <li><b>Estimación de <i>IC</i><sub>50</sub> (Cheng–Prusoff):</b> Calcula el valor de <i>IC</i><sub>50</sub> a la
                  concentración de sustrato indicada de acuerdo con las constantes globales ajustadas (<i>K<sub>i</sub></i> y
                  <i>K<sub>i</sub>'</i>).</li>
              <li><b>Gráficas Diagnósticas Interactivas:</b>
                <ul>
                  <li><b>Curvas Globales Ajustadas:</b> Superposición de datos experimentales y predicción global del mecanismo seleccionado.</li>
                  <li><b>Gráfica de Dixon (<code>1/v vs [I]</code>):</b> Rectas a distintas <code>[S]</code> cuya intersección en
                      el segundo cuadrante estima <code>−Ki</code> (competitiva/mixta), mientras que rectas paralelas indican
                      inhibición acompetitiva pura.</li>
                  <li><b>Gráfica de Cornish-Bowden (<code>[S]/v vs [I]</code>):</b> Rectas paralelas en inhibición competitiva
                      pura e intersección en el segundo cuadrante (<code>−Ki'</code>) cuando existe componente acompetitiva o mixta.</li>
                </ul>
              </li>
            </ul>
            """,
        },
        {
            "id": "graficas_ui",
            "titulo": "7. Gráficas, Idioma, Temas e Interfaz",
            "html": """
            <h3>7. Visualización Gráfica, Idioma, Temas de Confort Visual e Interfaz</h3>
            <ul>
              <li><b>5 Modos de Representación Gráfica:</b> Alterna mediante los botones inferiores o atajos rápidos entre
                  la <b>Curva Directa del Modelo (<code>Ctrl+1</code>)</b>, <b>Gráfica de Residuos (<code>Ctrl+2</code>)</b>,
                  <b>Lineweaver-Burk (<code>Ctrl+3</code>)</b>, <b>Eadie-Hofstee (<code>Ctrl+4</code>)</b> y
                  <b>Hanes-Woolf (<code>Ctrl+5</code>)</b>.</li>
              <li><b>Nota sobre Linealizaciones Clásicas:</b> Las rectas trazadas en Lineweaver-Burk, Eadie-Hofstee y
                  Hanes-Woolf se proyectan a partir de los parámetros óptimos obtenidos por regresión no lineal (NLLS),
                  evitando el sesgo estadístico de ajustar rectas sobre variables recíprocas.</li>
              <li><b>Divisor Horizontal Arrastrable y Ventana Maximizable:</b> Arrastra la barra divisoria central para dar
                  más anchura a la tabla de datos o al panel gráfico según tu pantalla.</li>
              <li><b>Selector de Idioma (<code>ES</code> / <code>EN</code>) y 3 Temas Visuales:</b> Alterna en tiempo real
                  entre Español e Inglés y entre los temas <b>Oscuro</b>, <b>Claro Suave</b> y <b>Sepia Cálido</b>. Todas las
                  imágenes copiadas o exportadas se renderizan automáticamente sobre <b>fondo blanco limpio a 300 DPI</b>
                  listo para revistas científicas.</li>
              <li><b>Estética de Publicación y Copia Rápida (<code>Ctrl+Shift+C</code>):</b> En <b>Editar → Configurar Gráfica…</b>
                  elige entre modo <i>Color</i> o <i>Blanco y Negro</i> y ajusta el grosor de línea (<code>1.0 – 3.0 pt</code>).
                  Usa <code>Ctrl+Shift+C</code> (o clic derecho sobre el lienzo) para copiar la figura a 300 DPI al portapapeles.</li>
            </ul>
            """,
        },
        {
            "id": "proyectos_exportacion",
            "titulo": "8. Proyectos (.kcu) y Exportación",
            "html": """
            <h3>8. Gestión de Proyectos (.kcu), Notas de Laboratorio y Exportación FAIR</h3>
            <ul>
              <li><b>Sesiones Nativas <code>.kcu</code>:</b> Guardan íntegramente los datos experimentales, configuración de
                  réplicas, encabezados, modelo cinético, ponderación, <code>[E]t</code>, configuración de <i>K<sub>i</sub></i>
                  en Morrison y las <b>Notas de Laboratorio</b>. Si el proyecto estaba calculado al guardarse, al reabrirlo
                  restaura automáticamente el ajuste y las gráficas.</li>
              <li><b>Guardado Rápido, Recientes y Cuaderno de Notas:</b>
                <ul>
                  <li><b><code>Ctrl+S</code> / <code>Ctrl+Shift+S</code>:</b> Guardar cambios sobre el archivo actual o Guardar como…</li>
                  <li><b><code>Ctrl+Shift+O</code>:</b> Acceso directo a la lista de <b>Proyectos Recientes</b>.</li>
                  <li><b><code>Ctrl+M</code>:</b> Abre las <b>Notas de Laboratorio</b> asociadas al experimento (protocolo, lote
                      enzimático, observaciones, fecha).</li>
                </ul>
              </li>
              <li><b>Formatos de Exportación Científica:</b>
                <ul>
                  <li><b>Excel (<code>.xlsx</code>) y CSV (<code>.csv</code>):</b> Tablas estructuradas con datos crudos,
                      parámetros cinéticos con IC 95% exactos, <i>R</i>², RMSE, Shapiro-Wilk y resultados diagnósticos.</li>
                  <li><b>STRENDA / EnzymeML (<code>.xml</code>):</b> Estándar internacional de enzimología reproducible con
                      metadatos experimentales (identidad de la enzima / código UniProt, temperatura, pH y buffer).</li>
                  <li><b>Reporte PDF de 2 Páginas (300 DPI):</b> Documento completo con tabla experimental, gráfica de alta
                      resolución, tabla estadística de parámetros y diagnóstico global de inhibición (o reporte dedicado de Morrison).</li>
                  <li><b>Imagen de Publicación (300 DPI):</b> Exportación directa en <code>.png</code>, <code>.tiff</code> o
                      <code>.pdf</code> vectorial desde <b>Archivo → Exportar Gráfica…</b>.</li>
                </ul>
              </li>
            </ul>
            """,
        },
        {
            "id": "atajos",
            "titulo": "9. Atajos de Teclado",
            "html": """
            <h3>9. Referencia Rápida de Atajos de Teclado</h3>
            <table>
              <thead>
                <tr><th>Atajo</th><th>Acción</th></tr>
              </thead>
              <tbody>
                <tr><td><code>F1</code></td><td>Abrir este Procedimiento Operativo / Manual de Uso</td></tr>
                <tr><td><code>F5</code></td><td>Ejecutar ajuste no lineal (Calcular)</td></tr>
                <tr><td><code>Ctrl+S</code></td><td>Guardar proyecto actual (<code>.kcu</code>)</td></tr>
                <tr><td><code>Ctrl+Shift+S</code></td><td>Guardar proyecto como… / Exportar datos</td></tr>
                <tr><td><code>Ctrl+Shift+O</code></td><td>Abrir selector de Proyectos Recientes</td></tr>
                <tr><td><code>Ctrl+M</code></td><td>Abrir / editar Notas de Laboratorio del proyecto</td></tr>
                <tr><td><code>Ctrl+Shift+M</code></td><td>Configurar conversión a <i>K<sub>i</sub></i> intrínseca (modelo de Morrison)</td></tr>
                <tr><td><code>Ctrl+Shift+C</code></td><td>Copiar gráfica actual al portapapeles a 300 DPI</td></tr>
                <tr><td><code>Ctrl+Z</code> / <code>Ctrl+Y</code></td><td>Deshacer / Rehacer cambios en tabla y encabezados (hasta 30 pasos)</td></tr>
                <tr><td><code>Ctrl+C</code> / <code>Ctrl+V</code></td><td>Copiar / Pegar rangos de celdas (compatible con Excel y Calc)</td></tr>
                <tr><td><code>Supr</code> / <code>Retroceso</code></td><td>Limpiar celdas seleccionadas (o borrar último dígito en celda única)</td></tr>
                <tr><td><code>Ctrl+1</code></td><td>Vista gráfica: Curva directa del modelo activo (MM / Hill / Sustrato / Morrison)</td></tr>
                <tr><td><code>Ctrl+2</code></td><td>Vista gráfica: Gráfica de Residuos</td></tr>
                <tr><td><code>Ctrl+3</code></td><td>Vista gráfica: Lineweaver-Burk (modelos 1–3)</td></tr>
                <tr><td><code>Ctrl+4</code></td><td>Vista gráfica: Eadie-Hofstee (modelos 1–3)</td></tr>
                <tr><td><code>Ctrl+5</code></td><td>Vista gráfica: Hanes-Woolf (modelos 1–3)</td></tr>
              </tbody>
            </table>
            """,
        },
    ],
    "en": [
        {
            "id": "datos",
            "titulo": "1. Data Entry & Examples",
            "html": """
            <h3>1. Data Entry, Integrity Validation &amp; Built-in Examples</h3>
            <ul>
              <li><b>Data Table Layout:</b>
                <ul>
                  <li>In substrate-based models (<b>1. Michaelis-Menten</b>, <b>2. Hill</b>, and <b>3. Substrate Inhibition</b>),
                      the first column <code>c(S)</code> holds substrate concentrations (requires at least <b>3 valid points</b>
                      with <code>[S] &gt; 0</code> and <code>v &gt; 0</code> per condition).</li>
                  <li>In model <b>4. Morrison Equation (Tight-Binding)</b>, the first column automatically switches to
                      <code>[I]t</code> (total inhibitor concentration) and <b>accepts <code>[I]t = 0</code></b> for the
                      uninhibited control velocity (<i>v</i><sub>0</sub>), requiring at least 3 points with
                      <code>v &gt; 0</code> and at least one point with <code>[I]t &gt; 0</code>.</li>
                </ul>
              </li>
              <li><b>Smart Paste from Excel / Calc (<code>Ctrl+V</code>):</b> Copy any spreadsheet block and paste directly.
                  If the first row contains non-numeric text, KineticCU automatically assigns column headers. European
                  (<code>1.234,56</code>), Anglo-Saxon (<code>1,234.56</code>), and scientific notation (<code>2.5e-7</code>)
                  formats are normalized transparently.</li>
              <li><b>File Import &amp; Drag-and-Drop:</b> Import <code>.xlsx</code>, <code>.xls</code>, or <code>.csv</code>
                  sheets via <b>File → Import Data…</b>, or drag and drop <code>.kcu</code>, <code>.xlsx</code>, or
                  <code>.csv</code> files directly onto the main window.</li>
              <li><b>Renaming Conditions &amp; Units:</b> <b>Double-click</b> any velocity column header (or use the
                  <b>right-click</b> context menu) to embed descriptive names and units, e.g., <code>Control [µM/min]</code>
                  or <code>Inhibitor A 10 nM</code>. Plot legends and exported reports inherit these labels automatically.</li>
              <li><b>1-Click Biochemical Datasets:</b> Open the <b>File</b> menu to load ready-to-run reference datasets for
                  Michaelis-Menten, Hill, Substrate Inhibition, Global Inhibition Diagnosis, and Morrison Tight-Binding.</li>
            </ul>
            """,
        },
        {
            "id": "replicas",
            "titulo": "2. Replicates & Uncertainty",
            "html": """
            <h3>2. Experimental Replicates, Error Bars &amp; 95% CI Bands</h3>
            <ul>
              <li><b>Entering Replicates (<code>v1, v2, v3…</code>):</b> Organize technical or biological replicates by naming
                  columns belonging to the same experimental condition (via replicate suffixes or the <b>replicate stacking /
                  grouping</b> tool in the uncertainty bar or right-click table menu).</li>
              <li><b>Selectable Error Bar Modes:</b>
                <ul>
                  <li><b>Mean ± SD:</b> Sample standard deviation across replicates at each concentration level.</li>
                  <li><b>Mean ± SEM:</b> Standard error of the mean (<code>SD / √n</code>).</li>
                  <li><b>Mean ± 95% CI:</b> Experimental confidence interval using exact Student's <i>t</i> quantiles.</li>
                  <li><b>Superplot:</b> Overlays individual replicate points alongside the condition mean trace.</li>
                </ul>
              </li>
              <li><b>Shaded 95% Confidence Bands:</b> Toggle confidence bands to display the 95% confidence region around each
                  fitted curve (delta-method covariance propagation with exact Student-<i>t</i> quantiles).</li>
              <li><b>Replicate Summary Table:</b> Inspect replicate count (<i>n</i>), mean, SD, SEM, and coefficient of
                  variation (<code>%CV</code>) for every concentration point.</li>
            </ul>
            """,
        },
        {
            "id": "modelos_clasicos",
            "titulo": "3. Kinetic Models (1 to 3)",
            "html": """
            <h3>3. Substrate Kinetic Models (1–3), Weighting &amp; [E]t</h3>
            <ul>
              <li><b>1. Michaelis-Menten:</b> <code>v = (Vmax · [S]) / (Km + [S])</code>. Estimates <i>V</i><sub>max</sub>
                  and <i>K<sub>m</sub></i> for non-cooperative hyperbolic enzymes.</li>
              <li><b>2. Hill Equation (Allosteric):</b> <code>v = (Vmax · [S]ⁿ) / (K₀.₅ⁿ + [S]ⁿ)</code>. Estimates
                  <i>V</i><sub>max</sub>, <i>K</i><sub>0.5</sub>, and Hill coefficient <i>n</i> (<code>n &gt; 1</code> positive
                  cooperativity; <code>n &lt; 1</code> negative cooperativity). An on-plot warning appears if <i>n</i> falls
                  outside the typical biological range <code>[0.5 – 4.0]</code>.</li>
              <li><b>3. Substrate Inhibition (Haldane):</b>
                  <code>v = (Vmax · [S]) / (Km + [S] + [S]² / Kis)</code>. Captures velocity decrease at high substrate
                  concentrations via the inhibitory dissociation constant <i>K<sub>is</sub></i>.</li>
              <li><b>Statistical Weighting (OLS vs WLS <code>1/v²</code>):</b>
                <ul>
                  <li><i>Unchecked (OLS):</i> Assumes constant absolute error variance (homoscedasticity) across velocities.</li>
                  <li><i>Checked (WLS <code>1/v²</code>):</i> Recommended when relative (%) experimental error scales proportionally with velocity (heteroscedasticity).</li>
                </ul>
              </li>
              <li><b>Total Enzyme Concentration <code>[E]t</code> (Optional in models 1–3):</b> Providing a positive value in
                  matching molar units unlocks <b><i>k</i><sub>cat</sub></b> (<code>Vmax / [E]t</code>) and <b>Catalytic
                  Efficiency (<i>k</i><sub>cat</sub>/<i>K</i>)</b> columns across the results table and exported reports.</li>
            </ul>
            """,
        },
        {
            "id": "morrison",
            "titulo": "4. Morrison Equation (Tight-Binding)",
            "html": """
            <h3>4. Morrison Quadratic Equation (Model 4 — Tight-Binding Inhibitors)</h3>
            <div class="nota">
              <b>When should Morrison be used?</b> Whenever an inhibitor is potent enough that <i>K<sub>i</sub></i><sup>app</sup>
              approaches or falls below the total enzyme concentration in the assay (<code>[E]t / Ki_app ≥ 0.1</code>). Significant
              inhibitor depletion occurs upon binding (<code>[I]free ≠ [I]t</code>), invalidating classical steady-state assumptions.
            </div>
            <ul>
              <li><b>Morrison Workflow:</b>
                <ol>
                  <li>Select <b>4. Morrison Equation (Tight-Binding)</b> in the model dropdown.</li>
                  <li>Enter the active total enzyme concentration in the highlighted <b><code>[E]t</code></b> input box (using
                      the same concentration units as <code>[I]t</code>, e.g., nM). If <code>[E]t</code> is blank when clicking
                      <i>Calculate</i>, KineticCU prompts for it automatically.</li>
                  <li>Enter total inhibitor concentrations in the first column <b><code>[I]t</code></b> (including
                      <code>0</code> for uninhibited control velocity) and measured velocities in the adjacent columns.</li>
                  <li>Click <b>Calculate (<code>F5</code>)</b>. Classical substrate linearizations (LB, EH, HW) are disabled
                      automatically while Morrison is active.</li>
                </ol>
              </li>
              <li><b>Reported Parameters:</b>
                <ul>
                  <li><b><i>v</i><sub>0</sub> [95% CI]:</b> Uninhibited catalytic velocity at <code>[I]t = 0</code>.</li>
                  <li><b><i>K<sub>i</sub></i><sup>app</sup> [95% CI]:</b> Apparent inhibition constant fitted via a
                      cancellation-free quadratic formulation.</li>
                  <li><b><i>IC</i><sub>50</sub> [95% CI]:</b> Computed from the exact tight-binding relation
                      <code>IC₅₀ = Ki_app + 0.5 · [E]t</code>.</li>
                  <li><b><code>[E]t / Ki_app</code> Ratio:</b> Tight-binding regime indicator. The plot displays a vertical
                      dashed marker at <code>[I]t = [E]t</code> and, for single curves with <code>[E]t / Ki_app ≥ 3</code>,
                      the stoichiometric titration tangent.</li>
                </ul>
              </li>
              <li><b>Limiting Titration Warning (<code>[E]t / Ki_app &gt; 100</code>):</b> Alerts when enzyme concentration is
                  so high relative to <i>K<sub>i</sub></i><sup>app</sup> that the curve behaves as a stoichiometric titration
                  line (recommend lowering <code>[E]t</code> to resolve <i>K<sub>i</sub></i><sup>app</sup> accurately).</li>
              <li><b>Optional Intrinsic <i>K<sub>i</sub></i> Conversion (<code>Ctrl+Shift+M</code> or <code>⚙ Ki</code> button):</b>
                  Specify the inhibition mechanism (<i>Competitive</i>, <i>Non-Competitive</i>, <i>Uncompetitive</i>, or
                  <i>Mixed</i>) along with <code>[S]</code>, <code>Km</code>, and <code>α</code> (generalized Cheng–Prusoff
                  conversion <code>Ki = Ki_app / φ</code>) to append the <b><code>Ki [95% CI]</code></b> column to the results
                  table and all exports.</li>
            </ul>
            """,
        },
        {
            "id": "estadistica",
            "titulo": "5. Statistics & Results Table",
            "html": """
            <h3>5. Results Table &amp; Statistical Indicators</h3>
            <ul>
              <li><b>Exact Student-<i>t</i> 95% Confidence Intervals:</b> Every parameter is reported as
                  <code>Value [Lower, Upper]</code> using exact Student's <i>t</i> critical values
                  <code>t₀.₉₇₅, df</code> with degrees of freedom <code>df = n − p</code> (<i>n</i> = valid data points,
                  <i>p</i> = fitted parameters), matching GraphPad Prism's nonlinear regression standard.</li>
              <li><b>Coefficient of Determination (<i>R</i>²):</b> Quantifies the fraction of variance explained by the fit,
                  computed under either OLS or weighted WLS (<code>1/v²</code>) to match the active regression setting.</li>
              <li><b>RMSE (<i>Root Mean Square Error</i>):</b> Standard deviation of residuals in experimental velocity units;
                  smaller values indicate tighter agreement.</li>
              <li><b>Shapiro-Wilk Residual Normality Test (<i>p</i>-val):</b> Tests whether residuals follow a Gaussian
                  distribution:
                  <ul>
                    <li><code>p ≥ 0.05</code>: Residuals are statistically consistent with normality.</li>
                    <li><span class="alerta"><code>p &lt; 0.05 *</code> (soft red highlight):</span> Normality is rejected;
                        inspect the <b>Residuals Plot (<code>Ctrl+2</code>)</b> for outliers or systematic model misfit.</li>
                  </ul>
              </li>
            </ul>
            """,
        },
        {
            "id": "diagnostico",
            "titulo": "6. Global Inhibition Diagnosis (AICc)",
            "html": """
            <h3>6. Global Inhibition Diagnosis, Multi-Concentration Fit, Dixon &amp; Cornish-Bowden</h3>
            <p>
              With a <b>Control curve (<code>[I] = 0</code>, first velocity column)</b> and one or more inhibited velocity
              columns measured across <code>[S]</code>, click <b>Inhibition Diagnostics (AICc)</b>:
            </p>
            <ul>
              <li><b>True Multi-Concentration Global Fit:</b> Assign multiple concentrations of the same inhibitor
                  (e.g., <code>[I] = 0, 5, 12, 25, 50 µM</code>) to fit the entire <code>([S], [I]) → v</code> surface
                  simultaneously, or evaluate multiple distinct inhibitors against the shared control.</li>
              <li><b>Simultaneously Evaluated Mechanisms:</b> <b>Competitive</b>, <b>Non-Competitive</b>,
                  <b>Uncompetitive</b>, and <b>Mixed</b> inhibition.</li>
              <li><b>Corrected Akaike Information Criterion (AICc) &amp; Akaike Weights (%):</b> Penalizes over-parameterization
                  at finite sample sizes and ranks mechanisms by their percentage probability (<code>ΔAICc</code> and
                  <code>Weight %</code>) of best representing the dataset.</li>
              <li><b>Cheng–Prusoff <i>IC</i><sub>50</sub> Estimation:</b> Computes exact <i>IC</i><sub>50</sub> at the chosen
                  substrate concentration from the globally fitted <i>K<sub>i</sub></i> and <i>K<sub>i</sub>'</i> constants.</li>
              <li><b>Interactive Diagnostic Plots:</b>
                <ul>
                  <li><b>Global Fitted Curves:</b> Experimental points overlaid with the selected global mechanism surface.</li>
                  <li><b>Dixon Plot (<code>1/v vs [I]</code>):</b> Lines at distinct <code>[S]</code> intersect in the second
                      quadrant at <code>−Ki</code> for competitive/mixed mechanisms, whereas parallel lines indicate pure
                      uncompetitive inhibition.</li>
                  <li><b>Cornish-Bowden Plot (<code>[S]/v vs [I]</code>):</b> Parallel lines indicate pure competitive
                      inhibition, whereas second-quadrant intersection (<code>−Ki'</code>) reveals uncompetitive or mixed components.</li>
                </ul>
              </li>
            </ul>
            """,
        },
        {
            "id": "graficas_ui",
            "titulo": "7. Plots, Language, Themes & UI",
            "html": """
            <h3>7. Plot Views, Language, Eye-Comfort Themes &amp; Workspace Layout</h3>
            <ul>
              <li><b>5 Plot Representations:</b> Switch via radio buttons or keyboard shortcuts between
                  <b>Direct Model Curve (<code>Ctrl+1</code>)</b>, <b>Residuals Plot (<code>Ctrl+2</code>)</b>,
                  <b>Lineweaver-Burk (<code>Ctrl+3</code>)</b>, <b>Eadie-Hofstee (<code>Ctrl+4</code>)</b>, and
                  <b>Hanes-Woolf (<code>Ctrl+5</code>)</b>.</li>
              <li><b>Note on Classical Linearizations:</b> Straight lines in Lineweaver-Burk, Eadie-Hofstee, and Hanes-Woolf
                  are projected directly from the NLLS-fitted parameters rather than ordinary linear regression on distorted
                  reciprocal axes.</li>
              <li><b>Draggable Horizontal Splitter &amp; Maximizable Window:</b> Drag the central divider handle to resize
                  the data table versus the plot/results workspace freely.</li>
              <li><b>Language Switcher (<code>ES</code> / <code>EN</code>) &amp; 3 Visual Themes:</b> Switch instantaneously
                  between Spanish and English and across <b>Dark</b>, <b>Soft Light</b>, and <b>Warm Sepia</b> themes. All
                  copied or exported figures automatically render on a <b>clean white 300 DPI background</b> for journal submission.</li>
              <li><b>Publication Aesthetics &amp; Quick Copy (<code>Ctrl+Shift+C</code>):</b> Open <b>Edit → Plot Settings…</b>
                  to toggle <i>Color</i> vs. <i>Black &amp; White</i> mode and line thickness (<code>1.0 – 3.0 pt</code>).
                  Press <code>Ctrl+Shift+C</code> (or right-click the plot) to copy a 300 DPI figure to the clipboard.</li>
            </ul>
            """,
        },
        {
            "id": "proyectos_exportacion",
            "titulo": "8. Projects (.kcu) & Export",
            "html": """
            <h3>8. Project Management (.kcu), Lab Notes &amp; FAIR Scientific Export</h3>
            <ul>
              <li><b>Native <code>.kcu</code> Sessions:</b> Persist raw data, replicate structure, headers, active kinetic
                  model, weighting state, <code>[E]t</code>, Morrison <i>K<sub>i</sub></i> conversion settings, and
                  <b>Lab Notes</b>. Previously calculated sessions automatically restore all fitted curves and tables on load.</li>
              <li><b>Quick Save, Recent Projects &amp; Lab Notebook:</b>
                <ul>
                  <li><b><code>Ctrl+S</code> / <code>Ctrl+Shift+S</code>:</b> Quick-save current project or Save As…</li>
                  <li><b><code>Ctrl+Shift+O</code>:</b> Open the <b>Recent Projects</b> browser.</li>
                  <li><b><code>Ctrl+M</code>:</b> Open/edit project <b>Lab Notes</b> (assay conditions, enzyme batch, remarks).</li>
                </ul>
              </li>
              <li><b>Scientific Export Formats:</b>
                <ul>
                  <li><b>Excel (<code>.xlsx</code>) &amp; CSV (<code>.csv</code>):</b> Structured workbooks with raw data,
                      kinetic parameters with exact 95% CIs, <i>R</i>², RMSE, Shapiro-Wilk, and global diagnostics.</li>
                  <li><b>STRENDA / EnzymeML (<code>.xml</code>):</b> FAIR-compliant XML packaging kinetic constants alongside
                      mandatory experimental metadata (Enzyme identity / UniProt ID, temperature, pH, and buffer composition).</li>
                  <li><b>2-Page PDF Report (300 DPI):</b> Complete printable report with raw data table, high-resolution plot,
                      statistical results table, and global inhibition diagnosis (or dedicated Morrison report).</li>
                  <li><b>Publication Figure (300 DPI):</b> Export directly as <code>.png</code>, <code>.tiff</code>, or vector
                      <code>.pdf</code> from <b>File → Export Plot…</b>.</li>
                </ul>
              </li>
            </ul>
            """,
        },
        {
            "id": "atajos",
            "titulo": "9. Keyboard Shortcuts",
            "html": """
            <h3>9. Keyboard Shortcuts Quick Reference</h3>
            <table>
              <thead>
                <tr><th>Shortcut</th><th>Action</th></tr>
              </thead>
              <tbody>
                <tr><td><code>F1</code></td><td>Open this Operating Procedure / User Guide</td></tr>
                <tr><td><code>F5</code></td><td>Run nonlinear regression (Calculate)</td></tr>
                <tr><td><code>Ctrl+S</code></td><td>Quick-save active project (<code>.kcu</code>)</td></tr>
                <tr><td><code>Ctrl+Shift+S</code></td><td>Save project as… / Export data</td></tr>
                <tr><td><code>Ctrl+Shift+O</code></td><td>Open Recent Projects dialog</td></tr>
                <tr><td><code>Ctrl+M</code></td><td>Open / edit project Lab Notes</td></tr>
                <tr><td><code>Ctrl+Shift+M</code></td><td>Configure intrinsic <i>K<sub>i</sub></i> conversion (Morrison model)</td></tr>
                <tr><td><code>Ctrl+Shift+C</code></td><td>Copy current plot to clipboard at 300 DPI</td></tr>
                <tr><td><code>Ctrl+Z</code> / <code>Ctrl+Y</code></td><td>Undo / Redo cell and header edits (up to 30 steps)</td></tr>
                <tr><td><code>Ctrl+C</code> / <code>Ctrl+V</code></td><td>Copy / Paste cell blocks (Excel &amp; Calc compatible)</td></tr>
                <tr><td><code>Delete</code> / <code>Backspace</code></td><td>Clear selected cells (or delete last character in single cell)</td></tr>
                <tr><td><code>Ctrl+1</code></td><td>Plot view: Direct curve of active model (MM / Hill / Substrate / Morrison)</td></tr>
                <tr><td><code>Ctrl+2</code></td><td>Plot view: Residuals Plot</td></tr>
                <tr><td><code>Ctrl+3</code></td><td>Plot view: Lineweaver-Burk (models 1–3)</td></tr>
                <tr><td><code>Ctrl+4</code></td><td>Plot view: Eadie-Hofstee (models 1–3)</td></tr>
                <tr><td><code>Ctrl+5</code></td><td>Plot view: Hanes-Woolf (models 1–3)</td></tr>
              </tbody>
            </table>
            """,
        },
    ],
}


# =============================================================================
# 4. GENERADOR DE ESTILOS HTML Y QSS SEGÚN TEMA ACTIVO
# =============================================================================
def construir_css_html(tema: str) -> str:
    p = PALETAS_AYUDA.get(tema, PALETAS_AYUDA["claro"])
    return f"""
    <style>
      body {{
        background-color: {p['visor_bg']};
        color: {p['texto']};
        font-family: 'Segoe UI', 'Inter', 'DejaVu Sans', Arial, sans-serif;
        font-size: 10.5pt;
        line-height: 1.52;
        margin: 10px 14px;
      }}
      h2 {{
        color: {p['titulo']};
        margin-top: 4px;
        margin-bottom: 8px;
        font-size: 14pt;
        border-bottom: 1px solid {p['borde']};
        padding-bottom: 5px;
      }}
      h3 {{
        color: {p['subtitulo']};
        margin-top: 14px;
        margin-bottom: 6px;
        font-size: 12pt;
        border-bottom: 1px solid {p['borde']};
        padding-bottom: 3px;
      }}
      p {{
        margin-top: 4px;
        margin-bottom: 8px;
      }}
      ul, ol {{
        margin-top: 4px;
        margin-bottom: 10px;
        padding-left: 20px;
      }}
      li {{
        margin-bottom: 5px;
      }}
      code {{
        background-color: {p['badge_bg']};
        color: {p['badge_fg']};
        padding: 1px 5px;
        border-radius: 4px;
        font-family: 'Consolas', 'Fira Mono', 'DejaVu Sans Mono', monospace;
        font-size: 9.5pt;
      }}
      .nota {{
        background-color: {p['nota_bg']};
        border-left: 4px solid {p['nota_borde']};
        padding: 8px 12px;
        margin: 8px 0 10px 0;
        border-radius: 4px;
      }}
      .alerta {{
        background-color: {p['alerta_bg']};
        color: {p['alerta_fg']};
        padding: 1px 5px;
        border-radius: 3px;
        font-weight: bold;
      }}
      .resaltado {{
        background-color: {p['resaltado_bg']};
        color: {p['resaltado_fg']};
        font-weight: bold;
        padding: 0 2px;
        border-radius: 2px;
      }}
      table {{
        width: 100%;
        border-collapse: collapse;
        margin-top: 8px;
        margin-bottom: 10px;
      }}
      th {{
        background-color: {p['tabla_hdr_bg']};
        color: {p['texto']};
        text-align: left;
        padding: 6px 8px;
        border: 1px solid {p['borde']};
        font-weight: bold;
      }}
      td {{
        padding: 5px 8px;
        border: 1px solid {p['borde']};
      }}
      hr.sep {{
        border: none;
        border-top: 1px dashed {p['borde']};
        margin: 16px 0;
      }}
    </style>
    """


def construir_qss_dialogo(tema: str) -> str:
    p = PALETAS_AYUDA.get(tema, PALETAS_AYUDA["claro"])
    return f"""
    QDialog {{
        background-color: {p['ventana_bg']};
        color: {p['texto']};
    }}
    QLabel {{
        color: {p['texto']};
    }}
    QLabel#lblSubtituloGuia {{
        color: {p['texto_sec']};
        font-size: 9.5pt;
    }}
    QLineEdit {{
        background-color: {p['input_bg']};
        color: {p['texto']};
        border: 1px solid {p['borde']};
        border-radius: 5px;
        padding: 5px 8px;
        font-size: 10pt;
    }}
    QListWidget {{
        background-color: {p['panel_bg']};
        color: {p['texto']};
        border: 1px solid {p['borde']};
        border-radius: 6px;
        padding: 4px;
        font-size: 10pt;
        outline: none;
    }}
    QListWidget::item {{
        padding: 7px 8px;
        border-radius: 4px;
        margin-bottom: 2px;
    }}
    QListWidget::item:selected {{
        background-color: {p['seleccion_bg']};
        color: {p['seleccion_fg']};
        font-weight: bold;
    }}
    QTextBrowser {{
        background-color: {p['visor_bg']};
        color: {p['texto']};
        border: 1px solid {p['borde']};
        border-radius: 6px;
        padding: 4px;
    }}
    QPushButton {{
        background-color: {p['btn_bg']};
        color: {p['texto']};
        border: 1px solid {p['borde']};
        border-radius: 5px;
        padding: 5px 14px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background-color: {p['btn_hover']};
    }}
    """


def _texto_plano_html(fragmento_html: str) -> str:
    sin_tags = re.sub(r"<[^>]+>", " ", fragmento_html)
    return re.sub(r"\s+", " ", html.unescape(sin_tags)).strip()


def _resaltar_en_html(fragmento_html: str, consulta: str) -> str:
    """Resalta coincidencias fuera de etiquetas HTML preservando entidades válidas."""
    q = consulta.strip()
    if not q:
        return fragmento_html

    patron = re.compile(re.escape(q), re.IGNORECASE)
    partes = re.split(r"(<[^>]+>)", fragmento_html)
    salida: List[str] = []
    for parte in partes:
        if parte.startswith("<") and parte.endswith(">"):
            salida.append(parte)
        else:
            texto_plano = html.unescape(parte)
            ultimo = 0
            trozos: List[str] = []
            for m in patron.finditer(texto_plano):
                trozos.append(html.escape(texto_plano[ultimo : m.start()]))
                trozos.append(
                    f'<span class="resaltado">{html.escape(m.group(0))}</span>'
                )
                ultimo = m.end()
            if trozos:
                trozos.append(html.escape(texto_plano[ultimo:]))
                salida.append("".join(trozos))
            else:
                salida.append(parte)
    return "".join(salida)


def _adaptar_html_qt(cuerpo_html: str, tema: str) -> str:
    """
    Adapta tablas y bloques .nota al subconjunto HTML4/CSS2 de QTextDocument (PyQt6)
    para garantizar bordes nítidos y barras laterales de acento en todos los SO.
    """
    p = PALETAS_AYUDA.get(tema, PALETAS_AYUDA["claro"])
    adaptado = cuerpo_html.replace(
        "<table>",
        (
            f'<table width="100%" border="1" cellspacing="0" cellpadding="6" '
            f'style="border-color:{p["borde"]}; border-style:solid; '
            f'margin-top:8px; margin-bottom:10px;">'
        ),
    )
    adaptado = re.sub(
        r'<div class="nota">(.*?)</div>',
        lambda m: (
            f'<table width="100%" border="0" cellspacing="0" cellpadding="9" '
            f'style="margin-top:8px; margin-bottom:10px;">'
            f'<tr><td width="5" bgcolor="{p["nota_borde"]}"></td>'
            f'<td bgcolor="{p["nota_bg"]}">{m.group(1)}</td></tr></table>'
        ),
        adaptado,
        flags=re.DOTALL,
    )
    return adaptado


# =============================================================================
# 5. DIÁLOGO INFORMATIVO RICO (¿QUÉ ES KINETICCU? / ACERCA DE)
# =============================================================================
class DialogoInfoRicaKCU(QDialog):
    """Diálogo estilizado para '¿Qué es KineticCU?' y 'Acerca de KineticCU...'."""

    def __init__(self, parent, modo: str = "que_es"):
        super().__init__(parent)
        self.app_ref = parent
        self.modo = modo
        self.setWindowFlags(
            self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint
        )
        if modo == "que_es":
            self.resize(680, 520)
            self.setMinimumSize(520, 380)
        else:
            self.resize(540, 390)
            self.setMinimumSize(440, 320)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 12)
        layout.setSpacing(10)

        self.visor = QTextBrowser(self)
        self.visor.setOpenExternalLinks(True)
        layout.addWidget(self.visor, 1)

        fila_btn = QHBoxLayout()
        fila_btn.addStretch(1)
        self.btn_cerrar = QPushButton(self)
        self.btn_cerrar.clicked.connect(self.accept)
        fila_btn.addWidget(self.btn_cerrar)
        fila_btn.addStretch(1)
        layout.addLayout(fila_btn)

        self.refrescar_idioma_y_tema()

    def refrescar_idioma_y_tema(self) -> None:
        idioma = detectar_idioma_app(self.app_ref)
        tema = detectar_tema_app(self.app_ref)
        ui = TEXTOS_UI_AYUDA[idioma]

        self.setStyleSheet(construir_qss_dialogo(tema))
        self.btn_cerrar.setText(ui["btn_cerrar"])

        if self.modo == "que_es":
            self.setWindowTitle(ui["titulo_que_es"])
            cuerpo = HTML_QUE_ES[idioma]
        else:
            self.setWindowTitle(ui["titulo_acerca"])
            cuerpo = HTML_ACERCA_DE[idioma]

        cuerpo_qt = _adaptar_html_qt(cuerpo, tema)
        doc = f"<html><head>{construir_css_html(tema)}</head><body>{cuerpo_qt}</body></html>"
        self.visor.setHtml(doc)


# =============================================================================
# 6. DIÁLOGO INTERACTIVO NO MODAL — PROCEDIMIENTO OPERATIVO / MANUAL DE USO
# =============================================================================
class DialogoGuiaOperacionKCU(QDialog):
    """
    Manual interactivo no modal de KineticCU v2.0 con índice lateral por secciones,
    búsqueda instantánea con resaltado y sincronización automática de idioma y tema.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.app_ref = parent
        self._idioma_renderizado: Optional[str] = None
        self._tema_renderizado: Optional[str] = None
        self._bloqueando_lista = False

        self.setWindowFlags(
            self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.resize(880, 620)
        self.setMinimumSize(640, 440)

        layout_raiz = QVBoxLayout(self)
        layout_raiz.setContentsMargins(14, 12, 14, 12)
        layout_raiz.setSpacing(8)

        # Subtítulo superior
        self.lbl_subtitulo = QLabel(self)
        self.lbl_subtitulo.setObjectName("lblSubtituloGuia")
        self.lbl_subtitulo.setWordWrap(True)
        layout_raiz.addWidget(self.lbl_subtitulo)

        # Barra de búsqueda
        fila_busqueda = QHBoxLayout()
        fila_busqueda.setSpacing(8)
        self.input_buscar = QLineEdit(self)
        self.input_buscar.setClearButtonEnabled(True)
        self.input_buscar.textChanged.connect(self._al_cambiar_busqueda)
        fila_busqueda.addWidget(self.input_buscar, 1)

        self.lbl_estado_busqueda = QLabel(self)
        self.lbl_estado_busqueda.setObjectName("lblSubtituloGuia")
        fila_busqueda.addWidget(self.lbl_estado_busqueda)

        self.btn_limpiar = QPushButton(self)
        self.btn_limpiar.clicked.connect(lambda: self.input_buscar.setText(""))
        fila_busqueda.addWidget(self.btn_limpiar)
        layout_raiz.addLayout(fila_busqueda)

        # Divisor lateral (índice de secciones + visor HTML)
        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.lista_secciones = QListWidget(self.splitter)
        self.lista_secciones.setMinimumWidth(220)
        self.lista_secciones.currentRowChanged.connect(self._al_seleccionar_seccion)

        self.visor = QTextBrowser(self.splitter)
        self.visor.setOpenExternalLinks(True)

        self.splitter.addWidget(self.lista_secciones)
        self.splitter.addWidget(self.visor)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([255, 605])
        layout_raiz.addWidget(self.splitter, 1)

        # Botón inferior Cerrar
        botones = QDialogButtonBox(self)
        self.btn_cerrar = QPushButton(self)
        self.btn_cerrar.clicked.connect(self.close)
        botones.addButton(self.btn_cerrar, QDialogButtonBox.ButtonRole.AcceptRole)
        botones.setCenterButtons(True)
        layout_raiz.addWidget(botones)

        self.refrescar_idioma_y_tema(forzar=True)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() in (
            QEvent.Type.ActivationChange,
            QEvent.Type.LanguageChange,
            QEvent.Type.StyleChange,
        ):
            self.refrescar_idioma_y_tema(forzar=False)

    def refrescar_idioma_y_tema(self, forzar: bool = False) -> None:
        idioma = detectar_idioma_app(self.app_ref)
        tema = detectar_tema_app(self.app_ref)

        if (
            not forzar
            and idioma == self._idioma_renderizado
            and tema == self._tema_renderizado
        ):
            return

        seccion_id_previa = self._obtener_id_seleccionado()
        self._idioma_renderizado = idioma
        self._tema_renderizado = tema

        ui = TEXTOS_UI_AYUDA[idioma]
        self.setWindowTitle(ui["titulo_guia"])
        self.lbl_subtitulo.setText(ui["subtitulo_guia"])
        self.input_buscar.setPlaceholderText(ui["placeholder_buscar"])
        self.btn_limpiar.setText(ui["btn_limpiar"])
        self.btn_cerrar.setText(ui["btn_cerrar"])
        self.setStyleSheet(construir_qss_dialogo(tema))

        self._poblar_lista_secciones(seccion_id_previa)
        self._renderizar_contenido()

    def _obtener_id_seleccionado(self) -> str:
        item = self.lista_secciones.currentItem()
        if item is not None:
            val = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(val, str):
                return val
        return "__all__"

    def _poblar_lista_secciones(self, id_preferido: str = "__all__") -> None:
        idioma = self._idioma_renderizado or "es"
        ui = TEXTOS_UI_AYUDA[idioma]
        consulta = self.input_buscar.text().strip().lower()

        self._bloqueando_lista = True
        self.lista_secciones.clear()

        item_todo = QListWidgetItem(ui["item_todo"])
        item_todo.setData(Qt.ItemDataRole.UserRole, "__all__")
        self.lista_secciones.addItem(item_todo)

        coincidencias = 0
        fila_objetivo = 0

        for seccion in SECCIONES_GUIA[idioma]:
            texto_buscable = (
                seccion["titulo"] + " " + _texto_plano_html(seccion["html"])
            ).lower()
            if consulta and consulta not in texto_buscable:
                continue
            coincidencias += 1
            it = QListWidgetItem(seccion["titulo"])
            it.setData(Qt.ItemDataRole.UserRole, seccion["id"])
            self.lista_secciones.addItem(it)
            if seccion["id"] == id_preferido:
                fila_objetivo = self.lista_secciones.count() - 1

        if consulta:
            self.lbl_estado_busqueda.setText(
                ui["coincidencias"].format(n=coincidencias)
                if coincidencias > 0
                else ""
            )
        else:
            self.lbl_estado_busqueda.setText("")

        self.lista_secciones.setCurrentRow(fila_objetivo)
        self._bloqueando_lista = False

    def _al_cambiar_busqueda(self, _texto: str) -> None:
        id_actual = self._obtener_id_seleccionado()
        self._poblar_lista_secciones(id_actual)
        self._renderizar_contenido()

    def _al_seleccionar_seccion(self, _fila: int) -> None:
        if not self._bloqueando_lista:
            self._renderizar_contenido()

    def _renderizar_contenido(self) -> None:
        idioma = self._idioma_renderizado or "es"
        tema = self._tema_renderizado or "claro"
        ui = TEXTOS_UI_AYUDA[idioma]
        consulta = self.input_buscar.text().strip()
        consulta_lower = consulta.lower()
        sec_id = self._obtener_id_seleccionado()

        secciones = SECCIONES_GUIA[idioma]
        bloques: List[str] = []

        if sec_id == "__all__":
            for sec in secciones:
                if consulta_lower:
                    plano = (sec["titulo"] + " " + _texto_plano_html(sec["html"])).lower()
                    if consulta_lower not in plano:
                        continue
                bloques.append(_resaltar_en_html(sec["html"], consulta))
        else:
            for sec in secciones:
                if sec["id"] == sec_id:
                    bloques.append(_resaltar_en_html(sec["html"], consulta))
                    break

        if not bloques:
            mensaje_vacio = html.escape(ui["sin_resultados"].format(q=consulta))
            cuerpo = f'<div class="nota">{mensaje_vacio}</div>'
        else:
            titulo_doc = html.escape(ui["titulo_guia"])
            cuerpo = f"<h2>{titulo_doc}</h2>" + '<hr class="sep">'.join(bloques)

        cuerpo_qt = _adaptar_html_qt(cuerpo, tema)
        html_doc = f"<html><head>{construir_css_html(tema)}</head><body>{cuerpo_qt}</body></html>"
        self.visor.setHtml(html_doc)
        self.visor.moveCursor(QTextCursor.MoveOperation.Start)


# =============================================================================
# 7. GESTOR PRINCIPAL NO INVASIVO — GestorAyudaKCU
# =============================================================================
class GestorAyudaKCU:
    """
    Conecta los diálogos actualizados de ayuda y documentación a KineticCU_App:
      - Reemplaza y reconecta action_que_es, action_guia_operacion y action_acerca_de.
      - Registra el atajo universal F1 para abrir el Procedimiento Operativo.
      - Sincroniza automáticamente idioma (ES/EN) y tema visual (Oscuro/Claro/Sepia).
    """

    def __init__(self, app):
        self.app = app
        self.dialogo_guia: Optional[DialogoGuiaOperacionKCU] = None

        self._instalar_metodos_y_acciones()
        self._instalar_atajo_f1()
        self._envolver_hooks_idioma_y_tema()
        self.actualizar_textos_menu()

    def _instalar_metodos_y_acciones(self) -> None:
        # Sustituir métodos en la instancia para llamadas directas o programáticas
        self.app.mostrar_que_es = self.mostrar_que_es
        self.app.mostrar_guia_operacion = self.mostrar_guia_operacion
        self.app.mostrar_acerca_de = self.mostrar_acerca_de

        # Reconectar señales QAction (en __init__ estaban enlazadas al método original)
        pares = (
            ("action_que_es", self.mostrar_que_es),
            ("action_guia_operacion", self.mostrar_guia_operacion),
            ("action_acerca_de", self.mostrar_acerca_de),
        )
        for nombre_accion, slot in pares:
            accion = getattr(self.app, nombre_accion, None)
            if accion is not None:
                try:
                    accion.triggered.disconnect()
                except TypeError:
                    pass
                accion.triggered.connect(slot)

    def _instalar_atajo_f1(self) -> None:
        try:
            self._atajo_f1 = QShortcut(QKeySequence("F1"), self.app)
            self._atajo_f1.activated.connect(self.mostrar_guia_operacion)
        except Exception:
            self._atajo_f1 = None

    def _envolver_hooks_idioma_y_tema(self) -> None:
        nombres_hooks = (
            "cambiar_idioma",
            "aplicar_idioma",
            "actualizar_idioma",
            "retraducir_interfaz",
            "traducir_interfaz",
            "aplicar_tema",
            "cambiar_tema",
        )
        objetivos = [self.app]
        for sub_attr in ("gestor_idiomas", "gestor_componentes", "gestor_temas"):
            sub = getattr(self.app, sub_attr, None)
            if sub is not None:
                objetivos.append(sub)

        for obj in objetivos:
            for nombre in nombres_hooks:
                fn_orig = getattr(obj, nombre, None)
                if callable(fn_orig) and not getattr(fn_orig, "_ayuda_kcu_wrapped", False):
                    def _crear_wrapper(orig):
                        def _wrapper(*args, **kwargs):
                            res = orig(*args, **kwargs)
                            self.refrescar_todo()
                            return res
                        _wrapper._ayuda_kcu_wrapped = True
                        return _wrapper

                    try:
                        setattr(obj, nombre, _crear_wrapper(fn_orig))
                    except Exception:
                        pass

        # También escuchar acciones y selectores estándar de idioma/tema si existen
        for acc_nombre in ("actionEnglish", "actionEspa_ol"):
            acc = getattr(self.app, acc_nombre, None)
            if acc is not None:
                try:
                    acc.triggered.connect(lambda _checked=False: self.refrescar_todo())
                except Exception:
                    pass

        for combo_nombre in ("combo_idioma", "selector_idioma", "combo_tema", "selector_tema"):
            cmb = getattr(self.app, combo_nombre, None)
            if cmb is not None and hasattr(cmb, "currentIndexChanged"):
                try:
                    cmb.currentIndexChanged.connect(lambda _idx=0: self.refrescar_todo())
                except Exception:
                    pass

    def actualizar_textos_menu(self) -> None:
        idioma = detectar_idioma_app(self.app)
        ui = TEXTOS_UI_AYUDA[idioma]
        mapa = (
            ("action_que_es", ui["menu_que_es"]),
            ("action_guia_operacion", ui["menu_guia"]),
            ("action_acerca_de", ui["menu_acerca"]),
        )
        for attr, texto in mapa:
            accion = getattr(self.app, attr, None)
            if accion is not None:
                try:
                    accion.setText(texto)
                except Exception:
                    pass

    def refrescar_todo(self) -> None:
        self.actualizar_textos_menu()
        if self.dialogo_guia is not None and self.dialogo_guia.isVisible():
            self.dialogo_guia.refrescar_idioma_y_tema(forzar=True)

    # -------------------------------------------------------------------------
    # Acciones del menú Ayuda / Help
    # -------------------------------------------------------------------------
    def mostrar_que_es(self, *_args) -> None:
        dlg = DialogoInfoRicaKCU(self.app, modo="que_es")
        dlg.exec()

    def mostrar_guia_operacion(self, *_args) -> None:
        if self.dialogo_guia is None:
            self.dialogo_guia = DialogoGuiaOperacionKCU(self.app)
            self.app._dialogo_guia = self.dialogo_guia
        else:
            self.dialogo_guia.refrescar_idioma_y_tema(forzar=True)

        self.dialogo_guia.show()
        self.dialogo_guia.raise_()
        self.dialogo_guia.activateWindow()

    def mostrar_acerca_de(self, *_args) -> None:
        dlg = DialogoInfoRicaKCU(self.app, modo="acerca")
        dlg.exec()