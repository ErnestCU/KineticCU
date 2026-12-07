# Changelog

Todos los cambios relevantes de **KineticCU** se documentan en este archivo.

## [2.1.0] - 2026-11-28
### Añadido
- **Ecuación Cuadrática de Morrison (*Tight-Binding*, Modelo 4):** ajuste libre de cancelación catastrófica para inhibidores potentes (`[I]t ≈ [E]t`), cálculo de `v0`, `Ki_app`, `IC50 = Ki_app + 0.5·[E]t`, razón `[E]t / Ki_app`, marcador estequiométrico, alerta de titulación límite (`[E]t / Ki_app > 100`), conversión opcional a `Ki` intrínseca (`Ctrl+Shift+M`) y exportación completa (`.xlsx`, `.csv`, STRENDA `.xml`, `.pdf` y `.kcu`).
- **Ajuste Global de Inhibición Multi-Concentración:** soporte simultáneo para series de concentraciones `[I] = 0, c1, c2...`, estimación exacta de `IC50` (Cheng–Prusoff) y ventana interactiva con gráficas diagnósticas de **Dixon (`1/v vs [I]`)** y **Cornish-Bowden (`[S]/v vs [I]`)**.
- **Réplicas Experimentales y Bandas de Incertidumbre:** agrupación y apilado de réplicas (`v1, v2, v3...`), barras de error seleccionables (`SD`, `SEM`, `IC 95%` y `Superplot`), resumen estadístico de réplicas y bandas sombreadas de confianza al 95% sobre las curvas ajustadas.
- **Inferencia Estadística Exacta:** intervalos de confianza al 95% mediante distribución *t* de Student exacta (`gl = n - p`) y columna de coeficiente de determinación `R²` (OLS y ponderado WLS `1/v²`) en la tabla de resultados y en todas las exportaciones.
- **Gestión Avanzada de Proyectos (`.kcu` v2.1):** guardado rápido (`Ctrl+S`), guardar como (`Ctrl+Shift+S`), historial de proyectos recientes (`Ctrl+Shift+O`), Notas de Laboratorio (`Ctrl+M`) y carga mediante *Drag & Drop* (`.kcu`, `.xlsx`, `.csv`).
- **Datasets Bioquímicos Integrados en 1 Clic:** ejemplos de referencia listos para ejecutar en Michaelis-Menten, Hill, Inhibición por Sustrato, Diagnóstico Global y Morrison.
- **Interfaz Bilingüe y Confort Visual:** traducción instantánea al 100% Español / Inglés (`ES` / `EN`), 3 temas visuales (*Oscuro*, *Claro Suave* y *Sepia Cálido* con exportación garantizada en fondo blanco a 300 DPI), ventana maximizable, divisor horizontal arrastrable, menús contextuales de clic derecho y copia rápida de gráfica a 300 DPI (`Ctrl+Shift+C`).
- **Manual Interactivo Integrado (`F1`):** actualización completa de *¿Qué es KineticCU?*, *Procedimiento Operativo* (índice navegable por secciones y buscador instantáneo) y *Acerca de KineticCU...* sincronizados con el idioma y tema activos.

## [2.0.0] - 2026-05-27
### Añadido
- Diagnóstico global de inhibición con AICc
- Exportación EnzymeML/STRENDA
- Test de Shapiro-Wilk sobre residuos
- Soporte para archivos .kcu nativos
- Splash screen animado
