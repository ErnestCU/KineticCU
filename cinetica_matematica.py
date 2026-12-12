"""
Módulo de Cinética Enzimática para KineticCU V2.0 (Python)
Modelos: Michaelis-Menten, Hill, Inhibición por Sustrato y Ajuste Global (incluyendo Mixta).
Evaluación estadística avanzada con Shapiro-Wilk y Pesos de Akaike.
"""
import numpy as np
import pandas as pd
from lmfit import Model
from scipy import stats # <-- Añadido para el Test de Shapiro-Wilk

class KineticEngine:
    def __init__(self):
        # 1. Modelos Individuales
        self.mod_mm = Model(self._michaelis_menten)
        self.mod_hill = Model(self._ecuacion_hill)
        self.mod_sub_inh = Model(self._inhibicion_sustrato)

        # 2. Modelos Globales (S e I)
        self.mod_comp = Model(self._modelo_competitivo, independent_vars=["S", "I"])
        self.mod_nocomp = Model(
            self._modelo_no_competitivo, independent_vars=["S", "I"]
        )
        self.mod_acomp = Model(self._modelo_acompetitivo, independent_vars=["S", "I"])
        self.mod_mixta = Model(self._modelo_mixto, independent_vars=["S", "I"])

    # --- ECUACIONES MECANICISTAS ---
    @staticmethod
    def _michaelis_menten(S: np.ndarray, Vmax: float, Km: float) -> np.ndarray:
        return (Vmax * S) / (Km + S + np.finfo(float).eps)

    @staticmethod
    def _ecuacion_hill(
        S: np.ndarray, Vmax: float, K_half: float, n: float
    ) -> np.ndarray:
        return (Vmax * (S**n)) / ((K_half**n) + (S**n) + np.finfo(float).eps)

    @staticmethod
    def _inhibicion_sustrato(
        S: np.ndarray, Vmax: float, Km: float, Ki_s: float
    ) -> np.ndarray:
        return (Vmax * S) / (Km + S + (S**2) / (Ki_s + np.finfo(float).eps))

    @staticmethod
    def _modelo_competitivo(
        S: np.ndarray, I: np.ndarray, Vmax: float, Km: float, Ki: float
    ) -> np.ndarray:
        Km_app = Km * (1.0 + I / (Ki + np.finfo(float).eps))
        return (Vmax * S) / (Km_app + S + np.finfo(float).eps)

    @staticmethod
    def _modelo_no_competitivo(
        S: np.ndarray, I: np.ndarray, Vmax: float, Km: float, Ki: float
    ) -> np.ndarray:
        Vmax_app = Vmax / (1.0 + I / (Ki + np.finfo(float).eps))
        return (Vmax_app * S) / (Km + S + np.finfo(float).eps)

    @staticmethod
    def _modelo_acompetitivo(
        S: np.ndarray, I: np.ndarray, Vmax: float, Km: float, Ki: float
    ) -> np.ndarray:
        factor = 1.0 + I / (Ki + np.finfo(float).eps)
        return (Vmax / factor * S) / (Km / factor + S + np.finfo(float).eps)

    @staticmethod
    def _modelo_mixto(
        S: np.ndarray, I: np.ndarray, Vmax: float, Km: float, Ki_c: float, Ki_u: float
    ) -> np.ndarray:
        denominador = Km * (1.0 + I / (Ki_c + np.finfo(float).eps)) + S * (
            1.0 + I / (Ki_u + np.finfo(float).eps)
        )
        return (Vmax * S) / denominador

    # --- FUNCIÓN MAESTRA DE AJUSTE INDIVIDUAL ---
    def ajustar_curva(
        self,
        S_data: np.ndarray,
        v_data: np.ndarray,
        tipo_modelo: int,
        usar_ponderacion: bool = False,
    ) -> dict:
        if len(S_data) != len(v_data):
            raise ValueError(
                "S_data and v_data must have the same length."
            )
        mascara = (
            (S_data > 0)
            & (v_data > 0)
            & np.isfinite(S_data)
            & np.isfinite(v_data)
        )
        S_limpio, v_limpia = S_data[mascara], v_data[mascara]

        if len(S_limpio) < 3:
            raise ValueError("At least 3 valid data points > 0 are required.")

        vmax_est = np.max(v_limpia)
        km_est = np.median(S_limpio)

        # Límites físicos para evitar divergencias a valores negativos o divisiones por cero
        LIMITE_SEGURO = 1e-10

        if tipo_modelo == 0:
            modelo = self.mod_mm
            params = modelo.make_params(Vmax=vmax_est, Km=km_est)
            params["Vmax"].min = LIMITE_SEGURO
            params["Km"].min = LIMITE_SEGURO
        elif tipo_modelo == 1:
            modelo = self.mod_hill
            params = modelo.make_params(Vmax=vmax_est, K_half=km_est, n=1.5)
            params["Vmax"].min = LIMITE_SEGURO
            params["K_half"].min = LIMITE_SEGURO
            params["n"].min = 0.1
            params["n"].max = 10.0
        elif tipo_modelo == 2:
            modelo = self.mod_sub_inh
            params = modelo.make_params(Vmax=vmax_est, Km=km_est, Ki_s=np.max(S_limpio))
            params["Vmax"].min = LIMITE_SEGURO
            params["Km"].min = LIMITE_SEGURO
            params["Ki_s"].min = LIMITE_SEGURO

        else:
            raise ValueError(
                f"Unsupported individual model: {tipo_modelo!r}. "
                "Supported models are 0, 1 and 2."
            )

        pesos_lmfit = 1.0 / np.clip(v_limpia, 1e-8, None) if usar_ponderacion else None
        resultado = modelo.fit(v_limpia, params, S=S_limpio, weights=pesos_lmfit)

        residuos = np.asarray(resultado.residual)

        if residuos.size > 0 and np.all(residuos == residuos.flat[0]):
            # Sin variación, Shapiro-Wilk no está definido.
            shapiro_p = np.nan
        else:
            try:
                _, shapiro_p = stats.shapiro(residuos)
            except Exception:
                shapiro_p = np.nan

        dic_resultados = {
            "RMSE": np.sqrt(resultado.chisqr / resultado.ndata),
            "Shapiro_p": shapiro_p,
            "Vmax": resultado.params["Vmax"].value,
            "Vmax_err": resultado.params["Vmax"].stderr or 0.0,
        }

        if tipo_modelo == 0:
            dic_resultados.update(
                {
                    "K_name": "Km",
                    "K_val": resultado.params["Km"].value,
                    "K_err": resultado.params["Km"].stderr or 0.0,
                }
            )
        elif tipo_modelo == 1:
            dic_resultados.update(
                {
                    "K_name": "K_half",
                    "K_val": resultado.params["K_half"].value,
                    "K_err": resultado.params["K_half"].stderr or 0.0,
                    "Param3_name": "Hill (n)",
                    "Param3_val": resultado.params["n"].value,
                    "Param3_err": resultado.params["n"].stderr or 0.0,
                }
            )
        elif tipo_modelo == 2:
            dic_resultados.update(
                {
                    "K_name": "Km",
                    "K_val": resultado.params["Km"].value,
                    "K_err": resultado.params["Km"].stderr or 0.0,
                    "Param3_name": "Ki_s",
                    "Param3_val": resultado.params["Ki_s"].value,
                    "Param3_err": resultado.params["Ki_s"].stderr or 0.0,
                }
            )

        return dic_resultados

    # --- FUNCIÓN MAESTRA DE DIAGNÓSTICO GLOBAL ---
    def diagnostico_global_inhibicion(
        self,
        S_global: np.ndarray,
        v_global: np.ndarray,
        I_global: np.ndarray,
        usar_ponderacion: bool = False,
    ) -> list:
        if not (len(S_global) == len(v_global) == len(I_global)):
            raise ValueError(
                "S_global, v_global and I_global must have the same length."
            )
        mascara = (
            (S_global > 0)
            & (v_global > 0)
            & (I_global >= 0)
            & np.isfinite(S_global)
            & np.isfinite(v_global)
            & np.isfinite(I_global)
        )
        S_limpio, v_limpia, I_limpio = (
            S_global[mascara],
            v_global[mascara],
            I_global[mascara],
        )
        n = len(v_limpia)
        if n < 6:
            raise ValueError(
                "Not enough global data points (at least 6 points > 0 are required)."
            )

        v_control = v_limpia[I_limpio == 0]
        S_control = S_limpio[I_limpio == 0]
        vmax_est = np.max(v_control) if len(v_control) > 0 else np.max(v_limpia)
        km_est = np.median(S_control) if len(S_control) > 0 else np.median(S_limpio)
        ki_est = (
            np.median(I_limpio[I_limpio > 0])
            if len(I_limpio[I_limpio > 0]) > 0
            else 1.0
        )

        pesos_lmfit = 1.0 / np.clip(v_limpia, 1e-8, None) if usar_ponderacion else None
        resultados_modelos = []
        LIMITE_SEGURO = 1e-10

        modelos_test = [
            ("Competitive", self.mod_comp, 3),
            ("Non-Competitive", self.mod_nocomp, 3),
            ("Uncompetitive", self.mod_acomp, 3),
            ("Mixed", self.mod_mixta, 4),
        ]

        for nombre, modelo, k in modelos_test:
            if nombre == "Mixed":
                params = modelo.make_params(
                    Vmax=vmax_est, Km=km_est, Ki_c=ki_est, Ki_u=ki_est
                )
                params["Ki_c"].min = LIMITE_SEGURO
                params["Ki_u"].min = LIMITE_SEGURO
            else:
                params = modelo.make_params(Vmax=vmax_est, Km=km_est, Ki=ki_est)
                params["Ki"].min = LIMITE_SEGURO

            params["Vmax"].min = LIMITE_SEGURO
            params["Km"].min = LIMITE_SEGURO

            try:
                res = modelo.fit(
                    v_limpia, params, S=S_limpio, I=I_limpio, weights=pesos_lmfit
                )
                aicc = (
                    res.aic + (2 * k * (k + 1)) / (n - k - 1)
                    if n - k - 1 > 0
                    else np.inf
                )

                if nombre == "Mixed":
                    ki_str = f"Kic={res.params['Ki_c'].value:.3f}, Kiu={res.params['Ki_u'].value:.3f}"
                else:
                    ki_str = f"{res.params['Ki'].value:.4f} ± {res.params['Ki'].stderr or 0.0:.4f}"

                resultados_modelos.append(
                    {
                        "Modelo": nombre,
                        "AICc": aicc,
                        "Vmax": res.params["Vmax"].value,
                        "Km": res.params["Km"].value,
                        "Ki_str": ki_str,
                    }
                )
            except Exception:
                pass

        if resultados_modelos:
            min_aicc = min(r["AICc"] for r in resultados_modelos)
            sum_likelihoods = sum(
                np.exp(-0.5 * (r["AICc"] - min_aicc)) for r in resultados_modelos
            )

            for r in resultados_modelos:
                delta_aicc = r["AICc"] - min_aicc
                likelihood = np.exp(-0.5 * delta_aicc)
                r["Akaike_Weight"] = (likelihood / sum_likelihoods) * 100.0

        resultados_modelos.sort(key=lambda x: x["AICc"])
        return resultados_modelos
