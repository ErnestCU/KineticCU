import re
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QTextBrowser,
    QPushButton,
    QLabel,
    QSplitter,
)


CATALOGO_EJEMPLOS = [
    {
        "id": "inh_competitiva",
        "titulo_es": "1. Inhibición Competitiva (Succinato DH + Malonato)",
        "titulo_en": "1. Competitive Inhibition (Succinate DH + Malonate)",
        "columnas_es": ["c(S)", "v(Control)", "v(Malonato 15 µM)", "v(Malonato 45 µM)"],
        "columnas_en": ["c(S)", "v(Control)", "v(Malonate 15 µM)", "v(Malonate 45 µM)"],
        "datos": [
            [5.0, 11.41, 5.77, 2.91],
            [10.0, 22.18, 12.16, 6.15],
            [20.0, 37.51, 22.16, 11.45],
            [40.0, 56.47, 36.09, 20.99],
            [75.0, 74.10, 55.38, 36.13],
            [125.0, 89.13, 69.77, 49.73],
            [200.0, 97.78, 83.30, 63.50],
            [350.0, 105.97, 95.12, 79.41],
            [500.0, 110.27, 101.53, 88.24],
        ],
        "modelo_idx": 0,
        "ponderacion": False,
        "et_texto": "0.05",
        "concentraciones_inh": {
            "v(Malonato 15 µM)": 15.0,
            "v(Malonate 15 µM)": 15.0,
            "v(Malonato 45 µM)": 45.0,
            "v(Malonate 45 µM)": 45.0,
        },
        "ficha_es": """
            <h3 style="margin-top:0;">Inhibición Competitiva Dosis-Respuesta</h3>
            <p><b>Sistema bioquímico:</b> Succinato deshidrogenasa frente a concentraciones crecientes de malonato
            (0, 15 y 45 µM), análogo estructural clásico del succinato.</p>
            <p><b>Parámetros de referencia:</b> <i>V</i><sub>max</sub> ≈ 120, <i>K</i><sub>m</sub> ≈ 45 µM,
            <i>K</i><sub>i</sub> ≈ 15 µM, [<i>E</i><sub>t</sub>] = 0.05 µM.</p>
            <p><b>¿Qué explorar en KineticCU?</b></p>
            <ul>
                <li>Observe en la tabla inferior cómo <b><i>K</i><sub>m</sub> aparente aumenta</b> (≈ 45 → 90 → 180)
                    mientras <b><i>V</i><sub>max</sub> permanece constante</b> (≈ 120).</li>
                <li>Presione <b>Ctrl+3</b> (Lineweaver-Burk) para observar las tres rectas intersectando sobre el eje vertical (1/<i>V</i><sub>max</sub>).</li>
                <li>Pulse <b>«Diagnosticar Inhibición»</b>: las concentraciones [I] = 15 y 45 ya vienen prellenadas y el criterio AICc confirmará el modelo <b>Competitivo</b> (> 82% de peso de Akaike).</li>
            </ul>
        """,
        "ficha_en": """
            <h3 style="margin-top:0;">Dose-Response Competitive Inhibition</h3>
            <p><b>Biochemical system:</b> Succinate dehydrogenase assayed against increasing malonate concentrations
            (0, 15, and 45 µM), the classic structural analog of succinate.</p>
            <p><b>Reference parameters:</b> <i>V</i><sub>max</sub> ≈ 120, <i>K</i><sub>m</sub> ≈ 45 µM,
            <i>K</i><sub>i</sub> ≈ 15 µM, [<i>E</i><sub>t</sub>] = 0.05 µM.</p>
            <p><b>What to explore in KineticCU:</b></p>
            <ul>
                <li>Notice in the results table how <b>apparent <i>K</i><sub>m</sub> increases</b> (≈ 45 → 90 → 180)
                    while <b><i>V</i><sub>max</sub> remains unchanged</b> (≈ 120).</li>
                <li>Press <b>Ctrl+3</b> (Lineweaver-Burk) to see all three lines intersecting cleanly on the vertical axis (1/<i>V</i><sub>max</sub>).</li>
                <li>Click <b>'Diagnose Inhibition'</b>: inhibitor concentrations [I] = 15 and 45 are pre-filled and AICc will confirm <b>Competitive</b> inhibition (> 82% Akaike weight).</li>
            </ul>
        """,
    },
    {
        "id": "panel_4_mecanismos",
        "titulo_es": "2. Panel de 4 Mecanismos de Inhibición (Demostración AICc)",
        "titulo_en": "2. Four Inhibition Mechanisms Panel (AICc Benchmark)",
        "columnas_es": [
            "c(S)",
            "v(Control)",
            "v(Comp 30 µM)",
            "v(NoComp 25 µM)",
            "v(Acomp 30 µM)",
            "v(Mixta 30 µM)",
        ],
        "columnas_en": [
            "c(S)",
            "v(Control)",
            "v(Comp 30 µM)",
            "v(NonComp 25 µM)",
            "v(Uncomp 30 µM)",
            "v(Mixed 30 µM)",
        ],
        "datos": [
            [5.0, 11.41, 3.95, 5.54, 10.57, 3.33],
            [10.0, 22.18, 8.11, 11.05, 17.43, 6.41],
            [20.0, 37.51, 14.94, 18.75, 25.73, 11.78],
            [40.0, 56.47, 26.60, 27.53, 33.10, 19.67],
            [75.0, 74.10, 43.69, 38.20, 38.57, 29.86],
            [125.0, 89.13, 58.24, 44.12, 41.25, 38.77],
            [200.0, 97.78, 71.98, 49.44, 44.74, 48.70],
            [350.0, 105.97, 86.76, 52.88, 45.19, 56.29],
            [500.0, 110.27, 94.49, 54.91, 46.05, 60.94],
        ],
        "modelo_idx": 0,
        "ponderacion": False,
        "et_texto": "0.10",
        "concentraciones_inh": {
            "v(Comp 30 µM)": 30.0,
            "v(NoComp 25 µM)": 25.0,
            "v(NonComp 25 µM)": 25.0,
            "v(Acomp 30 µM)": 30.0,
            "v(Uncomp 30 µM)": 30.0,
            "v(Mixta 30 µM)": 30.0,
            "v(Mixed 30 µM)": 30.0,
        },
        "ficha_es": """
            <h3 style="margin-top:0;">Cribado Comparativo de los 4 Mecanismos Clásicos</h3>
            <p><b>Sistema bioquímico:</b> Ensayo paralelo de cuatro moduladores distintos frente a un mismo Control basal
            (<i>V</i><sub>max</sub> = 120, <i>K</i><sub>m</sub> = 45 µM).</p>
            <p><b>Parámetros verdaderos simulados:</b></p>
            <ul>
                <li><b>Comp (30 µM):</b> Competitivo puro (<i>K</i><sub>i</sub> = 15 µM).</li>
                <li><b>NoComp (25 µM):</b> No competitivo puro (<i>K</i><sub>i</sub> = 25 µM).</li>
                <li><b>Acomp (30 µM):</b> Acompetitivo puro (<i>K</i><sub>i</sub> = 20 µM; líneas paralelas en Lineweaver-Burk).</li>
                <li><b>Mixta (30 µM):</b> Inhibición mixta asimétrica (<i>K</i><sub>ic</sub> = 10 µM, <i>K</i><sub>iu</sub> = 50 µM).</li>
            </ul>
            <p><b>¿Qué explorar en KineticCU?</b> Pulse directamente <b>«Diagnosticar Inhibición»</b> y confirme en un solo paso cómo el motor estadístico AICc clasifica correctamente cada uno de los cuatro mecanismos.</p>
        """,
        "ficha_en": """
            <h3 style="margin-top:0;">Comparative Screening of All 4 Classic Mechanisms</h3>
            <p><b>Biochemical system:</b> Parallel screening of four distinct inhibitors against a shared uninhibited Control
            (<i>V</i><sub>max</sub> = 120, <i>K</i><sub>m</sub> = 45 µM).</p>
            <p><b>Simulated ground-truth parameters:</b></p>
            <ul>
                <li><b>Comp (30 µM):</b> Pure Competitive (<i>K</i><sub>i</sub> = 15 µM).</li>
                <li><b>NonComp (25 µM):</b> Pure Non-Competitive (<i>K</i><sub>i</sub> = 25 µM).</li>
                <li><b>Uncomp (30 µM):</b> Pure Uncompetitive (<i>K</i><sub>i</sub> = 20 µM; parallel lines in Lineweaver-Burk).</li>
                <li><b>Mixed (30 µM):</b> Asymmetric Mixed inhibition (<i>K</i><sub>ic</sub> = 10 µM, <i>K</i><sub>iu</sub> = 50 µM).</li>
            </ul>
            <p><b>What to explore in KineticCU:</b> Click <b>'Diagnose Inhibition'</b> right away to watch the global AICc engine accurately classify all four mechanisms in a single run.</p>
        """,
    },
    {
        "id": "cooperatividad_hill",
        "titulo_es": "3. Cooperatividad Alostérica de Hill (PFK-1: Control, +AMP, +ATP)",
        "titulo_en": "3. Allosteric Hill Cooperativity (PFK-1: Control, +AMP, +ATP)",
        "columnas_es": ["c(S)", "v(Control Basal)", "v(+AMP Activador)", "v(+ATP Efector)"],
        "columnas_en": ["c(S)", "v(Basal Control)", "v(+AMP Activator)", "v(+ATP Effector)"],
        "datos": [
            [25.0, 6.26, 41.00, 0.77],
            [35.0, 12.84, 53.35, 2.34],
            [50.0, 24.59, 64.45, 6.05],
            [70.0, 41.76, 73.71, 14.04],
            [95.0, 59.91, 81.47, 27.18],
            [125.0, 73.38, 86.79, 44.42],
            [165.0, 85.02, 90.10, 63.22],
            [220.0, 91.56, 93.85, 79.38],
            [310.0, 95.86, 95.60, 91.15],
            [450.0, 98.98, 96.93, 97.15],
        ],
        "modelo_idx": 1,
        "ponderacion": False,
        "et_texto": "0.02",
        "concentraciones_inh": {},
        "ficha_es": """
            <h3 style="margin-top:0;">Transición Alostérica R ↔ T (Ecuación de Hill)</h3>
            <p><b>Sistema bioquímico:</b> Fosfofructoquinasa-1 (PFK-1) frente a fructosa-6-fosfato, modulada por efectores alostéricos fisiológicos.</p>
            <p><b>Parámetros de referencia (<i>V</i><sub>max</sub> ≈ 100):</b></p>
            <ul>
                <li><b>+AMP Activador (Estado R):</b> <i>K</i><sub>0.5</sub> ≈ 32 µM, <i>n</i> ≈ 1.35 (respuesta cuasi-hiperbólica de alta afinidad).</li>
                <li><b>Control Basal:</b> <i>K</i><sub>0.5</sub> ≈ 80 µM, <i>n</i> ≈ 2.35 (cooperatividad positiva sigmoidea).</li>
                <li><b>+ATP Efector (Estado T):</b> <i>K</i><sub>0.5</sub> ≈ 135 µM, <i>n</i> ≈ 2.80 (fuerte desplazamiento sigmoideo a la derecha).</li>
            </ul>
            <p><b>¿Qué explorar en KineticCU?</b> Cambie temporalmente el selector de modelo a <i>Michaelis-Menten</i> y abra la <b>Gráfica de Residuales (Ctrl+2)</b>: verá un patrón sistemático en «S» y alertas de normalidad Shapiro-Wilk (<i>p</i> &lt; 0.05 *) que desaparecen al volver al modelo de <b>Hill</b>.</p>
        """,
        "ficha_en": """
            <h3 style="margin-top:0;">Allosteric R ↔ T Transition (Hill Equation)</h3>
            <p><b>Biochemical system:</b> Phosphofructokinase-1 (PFK-1) titrated with fructose-6-phosphate in the presence of physiological allosteric effectors.</p>
            <p><b>Reference parameters (<i>V</i><sub>max</sub> ≈ 100):</b></p>
            <ul>
                <li><b>+AMP Activator (R-state):</b> <i>K</i><sub>0.5</sub> ≈ 32 µM, <i>n</i> ≈ 1.35 (high-affinity quasi-hyperbolic curve).</li>
                <li><b>Basal Control:</b> <i>K</i><sub>0.5</sub> ≈ 80 µM, <i>n</i> ≈ 2.35 (sigmoidal positive cooperativity).</li>
                <li><b>+ATP Effector (T-state):</b> <i>K</i><sub>0.5</sub> ≈ 135 µM, <i>n</i> ≈ 2.80 (strong rightward sigmoidal shift).</li>
            </ul>
            <p><b>What to explore in KineticCU:</b> Temporarily switch the model dropdown to <i>Michaelis-Menten</i> and inspect the <b>Residuals Plot (Ctrl+2)</b>: you will see systematic wave-like residuals and Shapiro-Wilk normality alerts (<i>p</i> &lt; 0.05 *) that vanish once <b>Hill</b> is selected.</p>
        """,
    },
    {
        "id": "inhibicion_sustrato",
        "titulo_es": "4. Inhibición por Exceso de Sustrato (AChE Silvestre vs Mutante W286A)",
        "titulo_en": "4. Substrate Inhibition (Wild-Type AChE vs W286A Mutant)",
        "columnas_es": ["c(S)", "v(AChE Silvestre)", "v(Mutante W286A)"],
        "columnas_en": ["c(S)", "v(WT AChE)", "v(W286A Mutant)"],
        "datos": [
            [5.0, 25.39, 18.82],
            [12.0, 49.08, 38.35],
            [25.0, 72.11, 59.59],
            [50.0, 90.33, 81.30],
            [100.0, 96.68, 95.74],
            [200.0, 85.26, 97.70],
            [350.0, 68.27, 92.23],
            [600.0, 51.67, 79.65],
            [1000.0, 36.22, 63.50],
            [1500.0, 25.61, 50.49],
        ],
        "modelo_idx": 2,
        "ponderacion": False,
        "et_texto": "0.01",
        "concentraciones_inh": {},
        "ficha_es": """
            <h3 style="margin-top:0;">Inhibición por Sustrato de Haldane (Sitio Periférico)</h3>
            <p><b>Sistema bioquímico:</b> Hidrólisis catalizada por acetilcolinesterasa (AChE) comparando la enzima silvestre frente a la mutación puntual W286A en el sitio aniónico periférico.</p>
            <p><b>Parámetros de referencia:</b></p>
            <ul>
                <li><b>AChE Silvestre:</b> <i>V</i><sub>max</sub> ≈ 150, <i>K</i><sub>m</sub> ≈ 25 µM, <i>K</i><sub>i,s</sub> ≈ 320 µM (caída pronunciada a altas [S]).</li>
                <li><b>Mutante W286A:</b> <i>V</i><sub>max</sub> ≈ 135, <i>K</i><sub>m</sub> ≈ 30 µM, <i>K</i><sub>i,s</sub> ≈ 900 µM (atenuación de la inhibición por exceso de sustrato).</li>
            </ul>
            <p><b>¿Qué explorar en KineticCU?</b> Observe el perfil en campana característico cuando se forma el complejo ternario improductivo <i>SES</i> y cómo el parámetro <i>K</i><sub>i,s</sub> cuantifica la pérdida de afinidad inhibitoria en el mutante.</p>
        """,
        "ficha_en": """
            <h3 style="margin-top:0;">Haldane Substrate Inhibition (Peripheral Anionic Site)</h3>
            <p><b>Biochemical system:</b> Acetylcholinesterase (AChE) catalysis comparing the wild-type enzyme against the peripheral anionic site mutant W286A.</p>
            <p><b>Reference parameters:</b></p>
            <ul>
                <li><b>WT AChE:</b> <i>V</i><sub>max</sub> ≈ 150, <i>K</i><sub>m</sub> ≈ 25 µM, <i>K</i><sub>i,s</sub> ≈ 320 µM (pronounced velocity drop at high [S]).</li>
                <li><b>W286A Mutant:</b> <i>V</i><sub>max</sub> ≈ 135, <i>K</i><sub>m</sub> ≈ 30 µM, <i>K</i><sub>i,s</sub> ≈ 900 µM (attenuated substrate inhibition).</li>
            </ul>
            <p><b>What to explore in KineticCU:</b> Observe the classic bell-shaped profile arising from unproductive <i>SES</i> complex formation and how <i>K</i><sub>i,s</sub> quantifies the ~3-fold relief of substrate inhibition in W286A.</p>
        """,
    },
    {
        "id": "heterocedasticidad_wls",
        "titulo_es": "5. Error Proporcional y Ponderación WLS 1/v² (OLS vs WLS)",
        "titulo_en": "5. Proportional Error & WLS 1/v² Weighting (OLS vs WLS)",
        "columnas_es": ["c(S)", "v(Réplica A)", "v(Réplica B)"],
        "columnas_en": ["c(S)", "v(Replicate A)", "v(Replicate B)"],
        "datos": [
            [2.0, 19.78, 18.56],
            [5.0, 40.83, 42.37],
            [10.0, 64.07, 66.23],
            [20.0, 91.22, 94.08],
            [40.0, 125.45, 121.63],
            [80.0, 158.96, 153.76],
            [160.0, 178.93, 178.93],
            [320.0, 184.32, 184.32],
            [640.0, 205.41, 210.96],
            [1000.0, 203.73, 203.73],
        ],
        "modelo_idx": 0,
        "ponderacion": True,
        "et_texto": "0.04",
        "concentraciones_inh": {},
        "ficha_es": """
            <h3 style="margin-top:0;">Heterocedasticidad Experimental: ¿Cuándo activar WLS (1/v²)?</h3>
            <p><b>Sistema bioquímico:</b> Cinética hiperbólica medida en un rango amplio de 3 órdenes de magnitud (2 a 1000 µM) con error relativo constante (~6.5% CV), típico de ensayos espectrofotométricos y fluorimétricos.</p>
            <p><b>Parámetros verdaderos exactos:</b> <b><i>K</i><sub>m</sub> = 20.0 µM</b>, <b><i>V</i><sub>max</sub> = 200.0</b>.</p>
            <p><b>¿Qué explorar en KineticCU?</b></p>
            <ul>
                <li>Este ejemplo activa automáticamente la casilla <b>Ponderación WLS (1/v²)</b>: observe que recupera con precisión <b><i>K</i><sub>m</sub> ≈ 20.0 µM</b> en ambas réplicas.</li>
                <li>Desmarque la casilla <b>Ponderación WLS</b> para pasar a mínimos cuadrados ordinarios (OLS): verá cómo el ruido absoluto en [S] altas sesga <i>K</i><sub>m</sub> hasta <b>≈ 24.0–24.4 µM (+22% de error)</b>.</li>
            </ul>
        """,
        "ficha_en": """
            <h3 style="margin-top:0;">Experimental Heteroscedasticity: Why Use WLS (1/v²)?</h3>
            <p><b>Biochemical system:</b> Hyperbolic kinetics spanning nearly 3 orders of magnitude (2 to 1000 µM) with constant relative error (~6.5% CV), typical of spectrophotometric and fluorimetric assays.</p>
            <p><b>Exact ground-truth parameters:</b> <b><i>K</i><sub>m</sub> = 20.0 µM</b>, <b><i>V</i><sub>max</sub> = 200.0</b>.</p>
            <p><b>What to explore in KineticCU:</b></p>
            <ul>
                <li>This dataset automatically checks <b>WLS Weighting (1/v²)</b>: notice how it accurately recovers <b><i>K</i><sub>m</sub> ≈ 20.0 µM</b> across both replicates.</li>
                <li>Uncheck <b>WLS Weighting</b> to switch to ordinary least squares (OLS): high-[S] absolute variance pulls <i>K</i><sub>m</sub> up to <b>≈ 24.0–24.4 µM (+22% bias)</b>.</li>
            </ul>
        """,
    },
]


def obtener_ejemplo_por_id(ejemplo_id: str):
    for ej in CATALOGO_EJEMPLOS:
        if ej["id"] == ejemplo_id:
            return ej
    return None


def extraer_concentracion_sugerida(nombre_col: str, mapa_conocido: dict = None):
    """Devuelve la concentración [I] sugerida según metadatos del ejemplo o el propio encabezado."""
    if not nombre_col:
        return None
    limpio = nombre_col.strip()
    if mapa_conocido and limpio in mapa_conocido:
        return mapa_conocido[limpio]

    m = re.search(r"(?<![A-Za-z])(\d+(?:[.,]\d+)?)\s*(?:[uµnmp]?M\b)", limpio)
    if m:
        try:
            val = float(m.group(1).replace(",", "."))
            if val > 0:
                return val
        except ValueError:
            pass
    return None


class DialogoCatalogoEjemplos(QDialog):
    """Catálogo interactivo con ficha bioquímica y carga directa en 1 clic."""

    def __init__(self, es_es: bool, paleta: dict, es_oscuro: bool, parent=None):
        super().__init__(parent)
        self._es_es = es_es
        self._pal = paleta
        self._es_oscuro = es_oscuro
        self._ejemplo_elegido = None

        self.setWindowTitle(
            "Catálogo de Ejemplos Cinéticos" if es_es else "Kinetic Examples Catalog"
        )
        self.resize(780, 470)
        self.setMinimumSize(640, 380)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        lbl_intro = QLabel(
            "Seleccione un conjunto de datos curado para explorar modelos, gráficas y diagnósticos estadísticos:"
            if es_es
            else "Select a curated dataset to explore kinetic models, plots, and statistical diagnostics:"
        )
        lbl_intro.setWordWrap(True)
        layout.addWidget(lbl_intro)

        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.setChildrenCollapsible(False)

        self.lista = QListWidget(splitter)
        self.lista.setStyleSheet(
            f"""
            QListWidget {{
                background-color: {paleta['panel_bg']};
                color: {paleta['text']};
                border: 1px solid {paleta['border']};
                border-radius: 6px;
                padding: 4px;
                font-size: 9.8pt;
            }}
            QListWidget::item {{
                padding: 8px 8px;
                border-radius: 4px;
            }}
            QListWidget::item:selected {{
                background-color: {paleta['sel_bg']};
                color: {paleta['sel_text']};
                font-weight: 600;
            }}
            """
        )

        for ej in CATALOGO_EJEMPLOS:
            item = QListWidgetItem(ej["titulo_es"] if es_es else ej["titulo_en"])
            item.setData(Qt.ItemDataRole.UserRole, ej["id"])
            self.lista.addItem(item)

        self.visor_ficha = QTextBrowser(splitter)
        self.visor_ficha.setOpenExternalLinks(False)
        self.visor_ficha.setStyleSheet(
            f"""
            QTextBrowser {{
                background-color: {paleta['panel_bg']};
                color: {paleta['text']};
                border: 1px solid {paleta['border']};
                border-radius: 6px;
                padding: 10px;
                font-size: 10pt;
            }}
            """
        )

        splitter.addWidget(self.lista)
        splitter.addWidget(self.visor_ficha)
        splitter.setStretchFactor(0, 42)
        splitter.setStretchFactor(1, 58)
        splitter.setSizes([310, 440])
        layout.addWidget(splitter, 1)

        fila_btn = QHBoxLayout()
        fila_btn.addStretch()

        btn_cancelar = QPushButton("Cancelar" if es_es else "Cancel", self)
        btn_cancelar.clicked.connect(self.reject)

        self.btn_cargar = QPushButton(
            "Cargar y Calcular Ejemplo" if es_es else "Load & Calculate Example", self
        )
        self.btn_cargar.setObjectName("btn_calcular")
        self.btn_cargar.setDefault(True)
        self.btn_cargar.clicked.connect(self._aceptar_actual)

        fila_btn.addWidget(btn_cancelar)
        fila_btn.addWidget(self.btn_cargar)
        layout.addLayout(fila_btn)

        self.lista.currentRowChanged.connect(self._actualizar_ficha)
        self.lista.itemDoubleClicked.connect(lambda _it: self._aceptar_actual())
        self.lista.setCurrentRow(0)

    def showEvent(self, event):
        super().showEvent(event)
        try:
            from app_principal import aplicar_barra_titulo_windows
            aplicar_barra_titulo_windows(self, self._es_oscuro)
        except Exception:
            pass

    def _actualizar_ficha(self, idx: int):
        if not (0 <= idx < len(CATALOGO_EJEMPLOS)):
            return
        ej = CATALOGO_EJEMPLOS[idx]
        n_filas = len(ej["datos"])
        n_curvas = len(ej["columnas_es"]) - 1
        modelos_es = ["Michaelis-Menten", "Hill (Cooperatividad)", "Inhibición por Sustrato"]
        modelos_en = ["Michaelis-Menten", "Hill (Cooperativity)", "Substrate Inhibition"]
        nom_mod = (modelos_es if self._es_es else modelos_en)[ej["modelo_idx"]]
        wls_txt = ("Sí (1/v²)" if ej["ponderacion"] else "No (OLS)") if self._es_es else ("Yes (1/v²)" if ej["ponderacion"] else "No (OLS)")

        resumen = (
            f"<p style='color:{self._pal['text_muted']}; font-size:9.2pt; margin-bottom:8px;'>"
            f"<b>{'Modelo' if self._es_es else 'Model'}:</b> {nom_mod} &nbsp;|&nbsp; "
            f"<b>{'Curvas' if self._es_es else 'Curves'}:</b> {n_curvas} ({n_filas} {'puntos' if self._es_es else 'points'}) &nbsp;|&nbsp; "
            f"<b>WLS:</b> {wls_txt} &nbsp;|&nbsp; <b>[Et]:</b> {ej['et_texto']}</p><hr>"
        )
        cuerpo = ej["ficha_es"] if self._es_es else ej["ficha_en"]
        self.visor_ficha.setHtml(resumen + cuerpo)

    def _aceptar_actual(self):
        item = self.lista.currentItem()
        if item is not None:
            self._ejemplo_elegido = item.data(Qt.ItemDataRole.UserRole)
            self.accept()

    def obtener_id_seleccionado(self):
        return self._ejemplo_elegido