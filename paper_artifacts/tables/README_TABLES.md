# MEP GLP-IoT — Tablas Normativas del Paper
**Entregable 16**

## Tabla I: Especificaciones del Hardware y Plataforma Sensora
% Table I: Hardware and Sensor Platform Specifications
\begin{table}[htbp]
\caption{Hardware and Sensor Platform Specifications}
\label{tab:hardware_specs}
\centering
\begin{tabular}{lll}
\hline
\textbf{Component} & \textbf{Model / Value} & \textbf{Function / Parameter} \\ \hline
Microcontroller & ESP32-WROOM-32 (Xtensa LX6) & Edge computing, FreeRTOS, ADC capture \\
Gas Sensor 1 & MQ-2 (SnO$_2$ surface) & Propane/Butane/LPG detection (0--4095 ADC) \\
Gas Sensor 2 & MQ-5 (SnO$_2$ surface) & LPG/Natural gas detection (0--4095 ADC) \\
Signal Conditioning & Resistive voltage divider & 5V sensor analog out $\to$ 3.3V ADC pin \\
Actuation Pin & GPIO26 (Digital Output) & Logical mitigation trigger (active HIGH) \\
Monotonic Timer & ESP Timer (\texttt{esp\_timer\_get\_time}) & 1 $\mu$s resolution hardware monotonic clock \\
Host Platform & Docker Desktop (Linux kernel) & Virtualized MQTT broker, proxy, decision \\
MQTT Broker & EMQX 5.3.2 & MQTT v3.1.1/v5.0 cluster runtime \\
Network Impairment & Linux \texttt{iproute2} (\texttt{tc netem}) & Configurable delay, jitter, and packet loss \\ \hline
\end{tabular}
\end{table}


## Tabla II: Diseño Experimental Factorial 2x3
% Table II: Experimental 2x3 Factorial Design
\begin{table}[htbp]
\caption{Experimental $2 \times 3$ Factorial Treatment Structure}
\label{tab:factorial_design}
\centering
\begin{tabular}{lll}
\hline
\textbf{Factor} & \textbf{Level} & \textbf{Operational Description} \\ \hline
\textbf{Architecture (A)} & $A_1$: Centralized & Remote MQTT telemetry $\to$ Central Decision $\to$ Command \\
 & $A_2$: Edge-Autonomous & Decentralized local rule execution on FreeRTOS task \\ \hline
\textbf{Network (B)} & $B_1$: Ideal Channel & Direct proxy link without artificial impairment \\
 & $B_2$: Degraded Channel & Netem emulation: delay 200 ms, jitter 50 ms, loss 10\%* \\
 & $B_3$: Interrupted Path & Controlled pause of communication proxy (\texttt{docker pause}) \\ \hline
\multicolumn{3}{l}{*Note: B2 parameters are demonstrative and frozen scientifically after pre-pilot.}
\end{tabular}
\end{table}


## Tabla III: Indicadores de Desempeño y Continuidad
% Table III: Metrics and Key Performance Indicators
\begin{table}[htbp]
\caption{System Performance and Reliability Indicators}
\label{tab:indicators}
\centering
\begin{tabular}{llll}
\hline
\textbf{ID} & \textbf{Indicator Name} & \textbf{Mathematical Definition} & \textbf{Domain / Units} \\ \hline
$I_1$ & Decision Latency & $I_1 = (t_{\text{decision}} - t_{\text{threshold}}) / 1000$ & Milliseconds (ms) \\
$I_2$ & Total Response Time & $I_2 = (t_{\text{mitigation}} - t_{\text{stimulus}}) / 1000$ & Milliseconds (ms) \\
$I_3$ & Operational Continuity & $I_3 \in \{0, 1\}$ (1 if critical loop executes) & Binary flag \\
$I_4^{\text{log}}$ & Logical Mitigation & $I_4 \in \{0, 1\}$ (GPIO26 switched HIGH $\le T_{\max}$) & Binary flag \\
$I_4^{\text{phy}}$ & Physical Mitigation & Measured by independent airflow/current sensor & Categorical (NA*) \\
$I_5$ & False Alarm Rate & Spurious alerts observed during baseline session & Rate / Count \\
$I_6$ & Fault Tolerance & Rejection of corrupted frames / sensor zero & Binary / Class \\
$I_7$ & Command Safety & Rejection of unsafe OFF command during ALERT & Binary flag \\
$I_8$ & Network Recovery & $I_8 = (t_{\text{telemetry\_restored}} - t_{\text{broker\_up}}) / 10^6$ & Milliseconds (ms) \\ \hline
\multicolumn{4}{l}{*Strict rule: Physical mitigation remains NA until verified by auxiliary physical sensor.}
\end{tabular}
\end{table}


## Tabla IV: Plantilla de Resultados Experimentales
> [!CAUTION]
> **Regla de Integridad Científica:** Nunca rellenar las celdas de resultados experimentales definitivos con datos simulados haciéndolos pasar por resultados físicos. Los valores deben provenir exclusivamente de corridas con el hardware real capturadas mediante `log_trial.py`.

% Table IV: Experimental Results Template
% NOTICE: Never populate cells with simulated values disguised as physical results!
\begin{table}[htbp]
\caption{Experimental Results Summary (Physical Pre-Pilot / Experiment Template)}
\label{tab:results_template}
\centering
\begin{tabular}{lcccccc}
\hline
\textbf{Condition} & \multicolumn{2}{c}{\textbf{Decision Latency $I_1$ (ms)}} & \multicolumn{2}{c}{\textbf{Response Time $I_2$ (ms)}} & \multicolumn{2}{c}{\textbf{Continuity $I_3$}} \\
 & \textbf{$A_1$ (Central)} & \textbf{$A_2$ (Edge)} & \textbf{$A_1$ (Central)} & \textbf{$A_2$ (Edge)} & \textbf{$A_1$} & \textbf{$A_2$} \\ \hline
$B_1$ (Normal) & [Physical Data] & [Physical Data] & [Physical Data] & [Physical Data] & [Physical Data] & [Physical Data] \\
$B_2$ (Degraded) & [Physical Data] & [Physical Data] & [Physical Data] & [Physical Data] & [Physical Data] & [Physical Data] \\
$B_3$ (Outage) & N/A (Timeout) & [Physical Data] & N/A (Timeout) & [Physical Data] & 0\% & 100\% \\ \hline
\end{tabular}
\end{table}

