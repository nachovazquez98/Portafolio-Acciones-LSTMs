# Diccionario de variables

Variables explicativas disponibles. Cada mercado excluye las familias sin contribución marginal fuera de muestra (pestaña *Validación empírica* del panel o `stockcast ablation`). Todas se construyen exclusivamente con información disponible al cierre de cada fecha.

## Banco central y divisa del área del activo

| Código | Nombre | Definición |
|---|---|---|
| `oa_carry` | Diferencial de tasas frente a la Fed | Tasa de política del país menos la de la Reserva Federal, en puntos porcentuales (Koijen et al., 2018). |
| `oa_carry_chg90` | Variación del diferencial de tasas | Cambio a 90 días del diferencial frente a la Fed, en pb. |
| `oa_carry_rank` | Diferencial de tasas relativo | Percentil del diferencial frente a la Fed entre los activos del mercado en la fecha. |
| `oa_cb_chg30` | Tasa del banco central propio, variación a 30 días | Variación en puntos base de la tasa de política del país del activo (BIS). |
| `oa_cb_chg90` | Tasa del banco central propio, variación a 90 días | Fase de alzas o recortes del banco central del país del activo (BIS). |
| `oa_fx_ret21` | Divisa propia frente al dólar, 1 mes | Apreciación logarítmica de la divisa del país frente al dólar en ~21 días hábiles. |
| `oa_fx_ret63` | Divisa propia frente al dólar, 3 meses | Apreciación logarítmica de la divisa del país frente al dólar en ~63 días hábiles. |

## Estrés e incertidumbre

| Código | Nombre | Definición |
|---|---|---|
| `f_BAA10Y` | Diferencial corporativo Baa − Tesoro 10 años (estrés crediticio): nivel | Valor actual de «Diferencial corporativo Baa − Tesoro 10 años (estrés crediticio)» (FRED, serie BAA10Y). Más alto = más estrés crediticio (inversionistas exigen más premio por riesgo) |
| `f_BAA10Y_chg30` | Diferencial corporativo Baa − Tesoro 10 años (estrés crediticio): cambio 30 d | Cambio en 30 días de «Diferencial corporativo Baa − Tesoro 10 años (estrés crediticio)» (FRED, serie BAA10Y). |
| `f_DFII10_chg30` | Tasa real 10 años (TIPS): cambio 30 d | Cambio en 30 días de «Tasa real 10 años (TIPS)» (FRED, serie DFII10). |
| `f_DGS10_chg30` | Tasa del Tesoro a 10 años: cambio 30 d | Cambio en 30 días de «Tasa del Tesoro a 10 años» (FRED, serie DGS10). |
| `f_DGS1_chg30` | Tasa del Tesoro a 1 año: cambio 30 d | Cambio en 30 días de «Tasa del Tesoro a 1 año» (FRED, serie DGS1). |
| `f_DGS2_chg30` | Tasa del Tesoro a 2 años: cambio 30 d | Cambio en 30 días de «Tasa del Tesoro a 2 años» (FRED, serie DGS2). |
| `f_DGS30_chg30` | Tasa del Tesoro a 30 años: cambio 30 d | Cambio en 30 días de «Tasa del Tesoro a 30 años» (FRED, serie DGS30). |
| `f_DGS3MO_chg30` | Tasa del Tesoro a 3 meses: cambio 30 d | Cambio en 30 días de «Tasa del Tesoro a 3 meses» (FRED, serie DGS3MO). |
| `f_DGS5_chg30` | Tasa del Tesoro a 5 años: cambio 30 d | Cambio en 30 días de «Tasa del Tesoro a 5 años» (FRED, serie DGS5). |
| `f_NFCI_chg30` | Índice de condiciones financieras (Reserva Federal de Chicago): cambio 30 d | Cambio en 30 días de «Índice de condiciones financieras (Reserva Federal de Chicago)» (FRED, serie NFCI). |
| `f_STLFSI4_chg30` | Índice de estrés financiero (Reserva Federal de San Luis): cambio 30 d | Cambio en 30 días de «Índice de estrés financiero (Reserva Federal de San Luis)» (FRED, serie STLFSI4). |
| `f_T10Y2Y_chg30` | Pendiente curva Tesoro 10a-2a: cambio 30 d | Cambio en 30 días de «Pendiente curva Tesoro 10a-2a» (FRED, serie T10Y2Y). |
| `f_T10YIE_chg30` | Inflación implícita a 10 años (breakeven): cambio 30 d | Cambio en 30 días de «Inflación implícita a 10 años (breakeven)» (FRED, serie T10YIE). |
| `f_USEPUINDXD` | Índice de incertidumbre de política económica (EE. UU.): nivel | Valor actual de «Índice de incertidumbre de política económica (EE. UU.)» (FRED, serie USEPUINDXD). Promedio de 30 días; más alto = más incertidumbre de política económica |
| `f_USEPUINDXD_chg30` | Índice de incertidumbre de política económica (EE. UU.): cambio 30 d | Cambio en 30 días de «Índice de incertidumbre de política económica (EE. UU.)» (FRED, serie USEPUINDXD). |
| `f_curvature` | Curvatura de la curva (2×5a − 1a − 30a) | Grado de curvatura de la estructura de plazos; resume expectativas de política a mediano plazo (Litterman y Scheinkman, 1991). |
| `f_curvature_chg30` | Curvatura de la curva (2×5a − 1a − 30a): cambio 30 d | Grado de curvatura de la estructura de plazos; resume expectativas de política a mediano plazo (Litterman y Scheinkman, 1991). Cambio en 30 días. |
| `f_slope_10y3m` | Pendiente de la curva (10 años − 3 meses) | Diferencia entre tasas largas y cortas: anticipa la prima por plazo (Fama y Bliss, 1987). |
| `f_slope_10y3m_chg30` | Pendiente de la curva (10 años − 3 meses): cambio 30 d | Diferencia entre tasas largas y cortas: anticipa la prima por plazo (Fama y Bliss, 1987). Cambio en 30 días. |

## Fundamentales punto en el tiempo

| Código | Nombre | Definición |
|---|---|---|
| `fa_da_gp` | Depreciación y amortización / utilidad bruta | Último 10-K presentado a la SEC. Menor = menor intensidad de capital (Jiménez-Preciado et al., 2022). |
| `fa_debt_ni` | Deuda de largo plazo / utilidad neta | Último 10-K presentado a la SEC (fecha de presentación). Menor = mayor ventaja competitiva (Jiménez-Preciado et al., 2022). |
| `fa_ni_neg` | Utilidad neta negativa | 1 si el último ejercicio reportado tuvo pérdida neta. |

## Liquidez y volumen

| Código | Nombre | Definición |
|---|---|---|
| `lq_amihud21` | Iliquidez de Amihud | Logaritmo del promedio de |rendimiento| / monto operado en 21 días (Amihud, 2002). |
| `lq_amihud21_rank` | Iliquidez relativa | Percentil de la iliquidez de Amihud entre las emisoras del mercado. |
| `lq_cs21` | Diferencial de compra-venta estimado | Estimador de máximos y mínimos de Corwin y Schultz (2012), promedio de 21 días. |
| `lq_dv21` | Monto operado | Logaritmo de la mediana de precio × volumen en 21 días. |
| `lq_dv21_rank` | Liquidez relativa | Percentil del monto operado entre las emisoras del mercado en la fecha. |
| `lq_turn_chg` | Cambio de actividad | Volumen medio de 21 días frente al de 126 días, en logaritmo (Datar, Naik y Radcliffe, 1998). |

## Mercado y macro

| Código | Nombre | Definición |
|---|---|---|
| `m_ACWI_ret21` | ACWI: retorno 1 mes | Retorno logarítmico de ACWI en los últimos 30 días naturales. |
| `m_ACWI_ret5` | ACWI: retorno 1 semana | Retorno logarítmico de ACWI en los últimos 7 días naturales. |
| `m_AOR_ret21` | AOR: retorno 1 mes | Retorno logarítmico de AOR en los últimos 30 días naturales. |
| `m_AOR_ret5` | AOR: retorno 1 semana | Retorno logarítmico de AOR en los últimos 7 días naturales. |
| `m_BVSP_ret21` | Bovespa (Brasil): retorno 1 mes | Retorno logarítmico de Bovespa (Brasil) en los últimos 30 días naturales. |
| `m_BVSP_ret5` | Bovespa (Brasil): retorno 1 semana | Retorno logarítmico de Bovespa (Brasil) en los últimos 7 días naturales. |
| `m_CLF_ret21` | Petróleo WTI: retorno 1 mes | Retorno logarítmico de Petróleo WTI en los últimos 30 días naturales. |
| `m_CLF_ret5` | Petróleo WTI: retorno 1 semana | Retorno logarítmico de Petróleo WTI en los últimos 7 días naturales. |
| `m_DXYNYB_ret21` | Índice del dólar (DXY): retorno 1 mes | Retorno logarítmico de Índice del dólar (DXY) en los últimos 30 días naturales. |
| `m_DXYNYB_ret5` | Índice del dólar (DXY): retorno 1 semana | Retorno logarítmico de Índice del dólar (DXY) en los últimos 7 días naturales. |
| `m_EURUSDX_ret21` | Tipo de cambio EUR/USD: retorno 1 mes | Retorno logarítmico de Tipo de cambio EUR/USD en los últimos 30 días naturales. |
| `m_EURUSDX_ret5` | Tipo de cambio EUR/USD: retorno 1 semana | Retorno logarítmico de Tipo de cambio EUR/USD en los últimos 7 días naturales. |
| `m_EWW_ret21` | ETF de México (EWW): retorno 1 mes | Retorno logarítmico de ETF de México (EWW) en los últimos 30 días naturales. |
| `m_EWW_ret5` | ETF de México (EWW): retorno 1 semana | Retorno logarítmico de ETF de México (EWW) en los últimos 7 días naturales. |
| `m_FTSE_ret21` | FTSE 100 (Reino Unido): retorno 1 mes | Retorno logarítmico de FTSE 100 (Reino Unido) en los últimos 30 días naturales. |
| `m_FTSE_ret5` | FTSE 100 (Reino Unido): retorno 1 semana | Retorno logarítmico de FTSE 100 (Reino Unido) en los últimos 7 días naturales. |
| `m_GBPUSDX_ret21` | Tipo de cambio GBP/USD: retorno 1 mes | Retorno logarítmico de Tipo de cambio GBP/USD en los últimos 30 días naturales. |
| `m_GBPUSDX_ret5` | Tipo de cambio GBP/USD: retorno 1 semana | Retorno logarítmico de Tipo de cambio GBP/USD en los últimos 7 días naturales. |
| `m_GCF_ret21` | Oro: retorno 1 mes | Retorno logarítmico de Oro en los últimos 30 días naturales. |
| `m_GCF_ret5` | Oro: retorno 1 semana | Retorno logarítmico de Oro en los últimos 7 días naturales. |
| `m_GDAXI_ret21` | DAX (Alemania): retorno 1 mes | Retorno logarítmico de DAX (Alemania) en los últimos 30 días naturales. |
| `m_GDAXI_ret5` | DAX (Alemania): retorno 1 semana | Retorno logarítmico de DAX (Alemania) en los últimos 7 días naturales. |
| `m_GSPC_ret21` | S&P 500: retorno 1 mes | Retorno logarítmico de S&P 500 en los últimos 30 días naturales. |
| `m_GSPC_ret5` | S&P 500: retorno 1 semana | Retorno logarítmico de S&P 500 en los últimos 7 días naturales. |
| `m_HSI_ret21` | Hang Seng (Hong Kong): retorno 1 mes | Retorno logarítmico de Hang Seng (Hong Kong) en los últimos 30 días naturales. |
| `m_HSI_ret5` | Hang Seng (Hong Kong): retorno 1 semana | Retorno logarítmico de Hang Seng (Hong Kong) en los últimos 7 días naturales. |
| `m_IEF_ret21` | IEF: retorno 1 mes | Retorno logarítmico de IEF en los últimos 30 días naturales. |
| `m_IEF_ret5` | IEF: retorno 1 semana | Retorno logarítmico de IEF en los últimos 7 días naturales. |
| `m_JPYX_ret21` | Tipo de cambio USD/JPY: retorno 1 mes | Retorno logarítmico de Tipo de cambio USD/JPY en los últimos 30 días naturales. |
| `m_JPYX_ret5` | Tipo de cambio USD/JPY: retorno 1 semana | Retorno logarítmico de Tipo de cambio USD/JPY en los últimos 7 días naturales. |
| `m_MOVE_ret21` | MOVE (volatilidad esperada de bonos del Tesoro): retorno 1 mes | Retorno logarítmico de MOVE (volatilidad esperada de bonos del Tesoro) en los últimos 30 días naturales. |
| `m_MOVE_ret5` | MOVE (volatilidad esperada de bonos del Tesoro): retorno 1 semana | Retorno logarítmico de MOVE (volatilidad esperada de bonos del Tesoro) en los últimos 7 días naturales. |
| `m_MXNX_ret21` | Tipo de cambio USD/MXN: retorno 1 mes | Retorno logarítmico de Tipo de cambio USD/MXN en los últimos 30 días naturales. |
| `m_MXNX_ret5` | Tipo de cambio USD/MXN: retorno 1 semana | Retorno logarítmico de Tipo de cambio USD/MXN en los últimos 7 días naturales. |
| `m_MXX_ret21` | IPC (Bolsa Mexicana): retorno 1 mes | Retorno logarítmico de IPC (Bolsa Mexicana) en los últimos 30 días naturales. |
| `m_MXX_ret5` | IPC (Bolsa Mexicana): retorno 1 semana | Retorno logarítmico de IPC (Bolsa Mexicana) en los últimos 7 días naturales. |
| `m_N225_ret21` | Nikkei 225 (Japón): retorno 1 mes | Retorno logarítmico de Nikkei 225 (Japón) en los últimos 30 días naturales. |
| `m_N225_ret5` | Nikkei 225 (Japón): retorno 1 semana | Retorno logarítmico de Nikkei 225 (Japón) en los últimos 7 días naturales. |
| `m_NAFTRACISHRSMX_ret21` | NAFTRACISHRSMX: retorno 1 mes | Retorno logarítmico de NAFTRACISHRSMX en los últimos 30 días naturales. |
| `m_NAFTRACISHRSMX_ret5` | NAFTRACISHRSMX: retorno 1 semana | Retorno logarítmico de NAFTRACISHRSMX en los últimos 7 días naturales. |
| `m_NDX_ret21` | Nasdaq-100: retorno 1 mes | Retorno logarítmico de Nasdaq-100 en los últimos 30 días naturales. |
| `m_NDX_ret5` | Nasdaq-100: retorno 1 semana | Retorno logarítmico de Nasdaq-100 en los últimos 7 días naturales. |
| `m_OVX_ret21` | OVX: retorno 1 mes | Retorno logarítmico de OVX en los últimos 30 días naturales. |
| `m_OVX_ret5` | OVX: retorno 1 semana | Retorno logarítmico de OVX en los últimos 7 días naturales. |
| `m_SKEW_ret21` | SKEW: retorno 1 mes | Retorno logarítmico de SKEW en los últimos 30 días naturales. |
| `m_SKEW_ret5` | SKEW: retorno 1 semana | Retorno logarítmico de SKEW en los últimos 7 días naturales. |
| `m_STOXX50E_ret21` | Euro Stoxx 50: retorno 1 mes | Retorno logarítmico de Euro Stoxx 50 en los últimos 30 días naturales. |
| `m_STOXX50E_ret5` | Euro Stoxx 50: retorno 1 semana | Retorno logarítmico de Euro Stoxx 50 en los últimos 7 días naturales. |
| `m_TIP_ret21` | Bonos ligados a inflación (ETF TIP): retorno 1 mes | Retorno logarítmico de Bonos ligados a inflación (ETF TIP) en los últimos 30 días naturales. |
| `m_TIP_ret5` | Bonos ligados a inflación (ETF TIP): retorno 1 semana | Retorno logarítmico de Bonos ligados a inflación (ETF TIP) en los últimos 7 días naturales. |
| `m_TNX` | Tasa del Tesoro de EE. UU. a 10 años: nivel | Valor actual de Tasa del Tesoro de EE. UU. a 10 años. |
| `m_TNX_chg21` | Tasa del Tesoro de EE. UU. a 10 años: cambio 1 mes | Cambio en puntos de Tasa del Tesoro de EE. UU. a 10 años en los últimos 30 días naturales. |
| `m_VIX` | VIX (volatilidad esperada del S&P 500): nivel | Valor actual de VIX (volatilidad esperada del S&P 500). |
| `m_VIX3M_ret21` | VIX3M: retorno 1 mes | Retorno logarítmico de VIX3M en los últimos 30 días naturales. |
| `m_VIX3M_ret5` | VIX3M: retorno 1 semana | Retorno logarítmico de VIX3M en los últimos 7 días naturales. |
| `m_VIX_chg21` | VIX (volatilidad esperada del S&P 500): cambio 1 mes | Cambio en puntos de VIX (volatilidad esperada del S&P 500) en los últimos 30 días naturales. |
| `m_VVIX_ret21` | VVIX: retorno 1 mes | Retorno logarítmico de VVIX en los últimos 30 días naturales. |
| `m_VVIX_ret5` | VVIX: retorno 1 semana | Retorno logarítmico de VVIX en los últimos 7 días naturales. |
| `m_VXN_ret21` | VXN: retorno 1 mes | Retorno logarítmico de VXN en los últimos 30 días naturales. |
| `m_VXN_ret5` | VXN: retorno 1 semana | Retorno logarítmico de VXN en los últimos 7 días naturales. |

## Sorpresa de utilidades y días desde el reporte

| Código | Nombre | Definición |
|---|---|---|
| `er_days` | Días desde el reporte | Días transcurridos desde la presentación del último reporte a la SEC. |
| `er_sue` | Sorpresa de utilidades estandarizada | Cambio de la utilidad por acción frente al mismo trimestre del año anterior, entre la desviación de los 8 cambios previos (Bernard y Thomas, 1989). |

## Tasas de bancos centrales

| Código | Nombre | Definición |
|---|---|---|
| `cb_AR_chg90` | Banco Central de la República Argentina: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central de la República Argentina en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_AU_chg90` | Banco de la Reserva de Australia: cambio de tasa 90 d | Cambio de la tasa de política de Banco de la Reserva de Australia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_BR_chg90` | Banco Central do Brasil: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central do Brasil en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_CA_chg90` | Banco de Canadá: cambio de tasa 90 d | Cambio de la tasa de política de Banco de Canadá en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_CH_chg90` | Banco Nacional Suizo: cambio de tasa 90 d | Cambio de la tasa de política de Banco Nacional Suizo en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_CL_chg90` | Banco Central de Chile: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central de Chile en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_CN_chg90` | Banco Popular de China: cambio de tasa 90 d | Cambio de la tasa de política de Banco Popular de China en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_CO_chg90` | Banco de la República (Colombia): cambio de tasa 90 d | Cambio de la tasa de política de Banco de la República (Colombia) en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_CZ_chg90` | Banco Nacional Checo: cambio de tasa 90 d | Cambio de la tasa de política de Banco Nacional Checo en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_DK_chg90` | Danmarks Nationalbank: cambio de tasa 90 d | Cambio de la tasa de política de Danmarks Nationalbank en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_GB_chg90` | Banco de Inglaterra: cambio de tasa 90 d | Cambio de la tasa de política de Banco de Inglaterra en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_GR_chg90` | GR: cambio de tasa 90 d | Cambio de la tasa de política de GR en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_HK_chg90` | Autoridad Monetaria de Hong Kong: cambio de tasa 90 d | Cambio de la tasa de política de Autoridad Monetaria de Hong Kong en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_HR_chg90` | Banco Nacional de Croacia: cambio de tasa 90 d | Cambio de la tasa de política de Banco Nacional de Croacia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_HU_chg90` | Banco Nacional de Hungría: cambio de tasa 90 d | Cambio de la tasa de política de Banco Nacional de Hungría en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_ID_chg90` | Banco de Indonesia: cambio de tasa 90 d | Cambio de la tasa de política de Banco de Indonesia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_IL_chg90` | Banco de Israel: cambio de tasa 90 d | Cambio de la tasa de política de Banco de Israel en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_IN_chg90` | Banco de la Reserva de India: cambio de tasa 90 d | Cambio de la tasa de política de Banco de la Reserva de India en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_IS_chg90` | Banco Central de Islandia: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central de Islandia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_JP_chg90` | Banco de Japón: cambio de tasa 90 d | Cambio de la tasa de política de Banco de Japón en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_KR_chg90` | Banco de Corea: cambio de tasa 90 d | Cambio de la tasa de política de Banco de Corea en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_KW_chg90` | Banco Central de Kuwait: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central de Kuwait en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_MA_chg90` | MA: cambio de tasa 90 d | Cambio de la tasa de política de MA en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_MK_chg90` | Banco Nacional de Macedonia del Norte: cambio de tasa 90 d | Cambio de la tasa de política de Banco Nacional de Macedonia del Norte en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_MX_chg90` | Banco de México: cambio de tasa 90 d | Cambio de la tasa de política de Banco de México en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_MY_chg90` | Banco Negara Malasia: cambio de tasa 90 d | Cambio de la tasa de política de Banco Negara Malasia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_NO_chg90` | Norges Bank: cambio de tasa 90 d | Cambio de la tasa de política de Norges Bank en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_NZ_chg90` | Banco de la Reserva de Nueva Zelanda: cambio de tasa 90 d | Cambio de la tasa de política de Banco de la Reserva de Nueva Zelanda en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_PE_chg90` | Banco Central de Reserva del Perú: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central de Reserva del Perú en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_PH_chg90` | Bangko Sentral ng Pilipinas: cambio de tasa 90 d | Cambio de la tasa de política de Bangko Sentral ng Pilipinas en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_PL_chg90` | Banco Nacional de Polonia: cambio de tasa 90 d | Cambio de la tasa de política de Banco Nacional de Polonia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_RO_chg90` | Banco Nacional de Rumanía: cambio de tasa 90 d | Cambio de la tasa de política de Banco Nacional de Rumanía en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_RS_chg90` | Banco Nacional de Serbia: cambio de tasa 90 d | Cambio de la tasa de política de Banco Nacional de Serbia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_RU_chg90` | Banco de Rusia: cambio de tasa 90 d | Cambio de la tasa de política de Banco de Rusia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_SA_chg90` | Banco Central de Arabia Saudita: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central de Arabia Saudita en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_SE_chg90` | Riksbank (Suecia): cambio de tasa 90 d | Cambio de la tasa de política de Riksbank (Suecia) en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_TH_chg90` | Banco de Tailandia: cambio de tasa 90 d | Cambio de la tasa de política de Banco de Tailandia en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_TR_chg90` | Banco Central de Turquía: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central de Turquía en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_US_chg30` | Reserva Federal (EE. UU.): cambio de tasa 30 d | Cambio de la tasa de política de Reserva Federal (EE. UU.) en 30 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_US_chg90` | Reserva Federal (EE. UU.): cambio de tasa 90 d | Cambio de la tasa de política de Reserva Federal (EE. UU.) en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_XM_chg90` | Banco Central Europeo: cambio de tasa 90 d | Cambio de la tasa de política de Banco Central Europeo en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_ZA_chg90` | Banco de la Reserva de Sudáfrica: cambio de tasa 90 d | Cambio de la tasa de política de Banco de la Reserva de Sudáfrica en 90 días, en puntos base. Negativo = recortes (política más laxa), positivo = alzas. |
| `cb_breadth` | Ciclo monetario global | (Bancos centrales que recortaron − los que subieron) / total, en 90 días. +1 = todos recortando, -1 = todos subiendo. |
| `cb_spread_GB_US` | Diferencial de tasas: Banco de Inglaterra − Fed | Tasa de Banco de Inglaterra menos la de la Fed (puntos porcentuales). Afecta tipo de cambio y flujos de capital. |
| `cb_spread_JP_US` | Diferencial de tasas: Banco de Japón − Fed | Tasa de Banco de Japón menos la de la Fed (puntos porcentuales). Afecta tipo de cambio y flujos de capital. |
| `cb_spread_MX_US` | Diferencial de tasas: Banco de México − Fed | Tasa de Banco de México menos la de la Fed (puntos porcentuales). Afecta tipo de cambio y flujos de capital. |
| `cb_spread_XM_US` | Diferencial de tasas: Banco Central Europeo − Fed | Tasa de Banco Central Europeo menos la de la Fed (puntos porcentuales). Afecta tipo de cambio y flujos de capital. |

## Técnicos de la emisora

| Código | Nombre | Definición |
|---|---|---|
| `atr_pct` | Rango verdadero promedio (%) | ATR de 14 días dividido entre el precio: tamaño típico del movimiento diario. |
| `bb_pos` | Posición en Bandas de Bollinger | Posición del precio dentro de las bandas de 20 días: -1 = banda inferior, 0 = media, +1 = superior. |
| `dist_52w_high` | Distancia al máximo de 52 semanas | Precio / máximo del último año − 1. 0 = en máximos. |
| `macd_hist` | Histograma MACD | MACD (EMA 12 − EMA 26) menos su señal de 9 días, dividido entre el precio. Mide si el impulso de corto plazo se acelera o se frena. |
| `rel_ret_21` | Momentum relativo 21 días | Retorno de 21 días de la acción menos el promedio de todas las acciones del mercado ese día. Positivo: desempeño superior al promedio del universo. |
| `rel_ret_63` | Momentum relativo 63 días | Retorno de 63 días de la acción menos el promedio de todas las acciones del mercado ese día. Positivo: desempeño superior al promedio del universo. |
| `ret_1` | Retorno de 1 día | Cambio porcentual (logarítmico) del precio respecto al cierre anterior. |
| `ret_126` | Momentum 126 días | Retorno logarítmico de la acción en los últimos 126 días hábiles (~6.0 meses). |
| `ret_21` | Momentum 21 días | Retorno logarítmico de la acción en los últimos 21 días hábiles (~1.0 meses). |
| `ret_5` | Momentum 5 días | Retorno logarítmico de la acción en los últimos 5 días hábiles (~0.2 meses). |
| `ret_63` | Momentum 63 días | Retorno logarítmico de la acción en los últimos 63 días hábiles (~3.0 meses). |
| `rsi_14` | RSI 14 días | Índice de fuerza relativa (0–100). > 70 sobrecompra, < 30 sobreventa. |
| `sma200_ratio` | Distancia a la media de 200 días | Precio / media móvil de 200 días − 1. Tendencia de largo plazo (~10 meses). |
| `sma50_ratio` | Distancia a la media de 50 días | Precio / media móvil de 50 días − 1. Positivo: cotiza por encima de su tendencia de ~2 meses. |
| `stoch_k` | Estocástico %K | Posición del cierre dentro del rango máximo-mínimo de 14 días (0–100). |
| `vol_21` | Volatilidad 21 días | Desviación estándar anualizada de los retornos diarios de los últimos 21 días. |
| `vol_5` | Volatilidad 5 días | Desviación estándar anualizada de los retornos diarios de los últimos 5 días. |
| `vol_63` | Volatilidad 63 días | Desviación estándar anualizada de los retornos diarios de los últimos 63 días. |
| `vol_ratio` | Volatilidad reciente vs. trimestral | Volatilidad de 5 días dividida entre la de 63 días. > 1: volatilidad reciente superior a la habitual. |
| `volume_z` | Volumen anormal | Volumen de hoy en desviaciones estándar respecto a su promedio de 20 días. |
