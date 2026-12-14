(* Tank and pump interlock slice. Source: MarwaneHosni/Automatisierte-Tank-und-Pumpensteuerung (MIT), commit d49f234,
   sps/function_blocks/FB_Safety, FB_Pump, FB_Valve, FB_ModeManager and sps/standard/Standard.st (FB_TON, FB_R_TRIG).
   Port edits: (1) a semicolon after each END_IF, as MatIEC requires; (2) the global clock gSimTimeMs becomes an input
   (NOW of FB_TON, tNow of FB_Pump and FB_Valve); (3) the enum E_Mode becomes the BOOL xAuto in FB_ModeManager.
   The PROGRAM wires the blocks as PLC_PRG.st does; the tank evaluation block FB_TankControl and the state machine
   are not part of the slice, so xSensorError, xCriticalHigh and xCriticalLow are inputs. *)
FUNCTION_BLOCK FB_R_TRIG
VAR_INPUT
    CLK : BOOL;
END_VAR
VAR_OUTPUT
    Q : BOOL;
END_VAR
VAR
    M : BOOL;
END_VAR
    Q := CLK AND NOT M;
    M := CLK;
END_FUNCTION_BLOCK

FUNCTION_BLOCK FB_TON
VAR_INPUT
    NOW : DINT;
    IN : BOOL;
    PT : DINT;          (* Verzoegerung in ms *)
END_VAR
VAR_OUTPUT
    Q  : BOOL;
    ET : DINT;          (* verstrichene Zeit in ms *)
END_VAR
VAR
    tStart   : DINT;
    xRunning : BOOL;
END_VAR
    IF IN THEN
        IF NOT xRunning THEN
            xRunning := TRUE;
            tStart := NOW;
        END_IF;
        ET := NOW - tStart;
        IF ET >= PT THEN
            Q := TRUE;
        END_IF;
    ELSE
        xRunning := FALSE;
        Q := FALSE;
        ET := 0;
    END_IF;
END_FUNCTION_BLOCK

FUNCTION_BLOCK FB_ModeManager
VAR_INPUT
    xModeAuto : BOOL;       (* Wahlschalter *)
    xStartBtn : BOOL;
    xStopBtn  : BOOL;
    xResetBtn : BOOL;
END_VAR
VAR_OUTPUT
    xAuto       : BOOL;
    xRunRequest : BOOL;     (* Laufwunsch, gespeichert *)
    xStartPulse : BOOL;     (* Flanke Start *)
    xStopPulse  : BOOL;     (* Flanke Stop *)
    xResetPulse : BOOL;     (* Flanke Reset *)
END_VAR
VAR
    fbStart : FB_R_TRIG;
    fbStop  : FB_R_TRIG;
    fbReset : FB_R_TRIG;
END_VAR
    fbStart(CLK := xStartBtn);
    fbStop(CLK := xStopBtn);
    fbReset(CLK := xResetBtn);

    xStartPulse := fbStart.Q;
    xStopPulse  := fbStop.Q;
    xResetPulse := fbReset.Q;

    IF xModeAuto THEN
        xAuto := TRUE;
    ELSE
        xAuto := FALSE;
    END_IF;

    (* Laufwunsch speichern *)
    IF xStartPulse THEN
        xRunRequest := TRUE;
    END_IF;
    IF xStopPulse THEN
        xRunRequest := FALSE;
    END_IF;
END_FUNCTION_BLOCK

FUNCTION_BLOCK FB_Safety
VAR_INPUT
    xEStop              : BOOL; (* Not-Aus aktiv *)
    xPumpOverload       : BOOL; (* Motorueberlast *)
    xPumpFeedbackFault  : BOOL; (* Pumpen-Rueckmeldung fehlt *)
    xValveFault         : BOOL; (* Ventilstellungsfehler *)
    xSensorError        : BOOL; (* unplausible Sensorik *)
    xCriticalHigh       : BOOL; (* kritisch hoher Füllstand *)
    xCriticalLow        : BOOL; (* kritisch niedriger Füllstand *)
END_VAR
VAR_OUTPUT
    xSafe        : BOOL;        (* Grundfreigabe (kein Not-Aus) *)
    xPumpEnable  : BOOL;        (* Freigabe Pumpe *)
    xFillEnable  : BOOL;        (* Freigabe Zulaufventil *)
    xDrainEnable : BOOL;        (* Freigabe Ablaufventil *)
    xAnyFault    : BOOL;        (* Sammelstoerung *)
END_VAR
    (* Not-Aus hebt jede Freigabe auf *)
    xSafe := NOT xEStop;

    (* Sammelstoerung (fuehrt in den FAULT-Zustand) *)
    xAnyFault := xPumpOverload OR xPumpFeedbackFault OR xValveFault
                 OR xSensorError OR xCriticalHigh;

    (* Pumpe: keine Freigabe bei Ueberlast/Rueckmeldungsfehler/kritisch niedrig *)
    xPumpEnable  := xSafe AND NOT xPumpOverload AND NOT xPumpFeedbackFault
                    AND NOT xCriticalLow AND NOT xSensorError;

    (* Zulauf: keine Freigabe bei kritisch hoch / Ventilfehler / Sensorfehler *)
    xFillEnable  := xSafe AND NOT xCriticalHigh AND NOT xValveFault
                    AND NOT xSensorError;

    (* Ablauf: nur Grundfreigabe und plausible Sensorik *)
    xDrainEnable := xSafe AND NOT xSensorError;
END_FUNCTION_BLOCK

FUNCTION_BLOCK FB_Pump
VAR_INPUT
    tNow : DINT;
    xCommand    : BOOL;     (* Betrieb angefordert *)
    xEnable     : BOOL;     (* Freigabe (Verriegelung) *)
    xFeedback   : BOOL;     (* Rueckmeldung "Pumpe laeuft" *)
    xOverload   : BOOL;     (* Motorschutz/Fault vom Feld *)
    xReset      : BOOL;     (* Stoerungsreset (Flanke) *)
    tFeedbackMs : DINT;     (* Ueberwachungszeit *)
END_VAR
VAR_OUTPUT
    xRun           : BOOL;  (* Pumpenausgang *)
    xFault         : BOOL;  (* gespeicherte Stoerung *)
    xFeedbackFault : BOOL;  (* Rueckmeldung ausgeblieben *)
    xFeedbackOK    : BOOL;  (* Rueckmeldung plausibel *)
END_VAR
VAR
    fbFeedback : FB_TON;
END_VAR
    (* Reset der gespeicherten Stoerung *)
    IF xReset THEN
        xFault := FALSE;
        xFeedbackFault := FALSE;
    END_IF;

    (* Ueberlast ist eine sofortige, speichernde Stoerung *)
    IF xOverload THEN
        xFault := TRUE;
    END_IF;

    (* Ausgang nur bei Anforderung + Freigabe + keiner Stoerung *)
    xRun := xCommand AND xEnable AND NOT xFault;

    (* Ueberwachung der Lauf-Rueckmeldung *)
    fbFeedback(NOW := tNow, IN := xRun AND NOT xFeedback, PT := tFeedbackMs);
    xFeedbackOK := xRun AND xFeedback;
    IF xRun AND NOT xFeedback AND fbFeedback.Q THEN
        xFeedbackFault := TRUE;
        xFault := TRUE;
        xRun := FALSE;
    END_IF;
END_FUNCTION_BLOCK

FUNCTION_BLOCK FB_Valve
VAR_INPUT
    tNow : DINT;
    xCommand        : BOOL;  (* Offen angefordert *)
    xEnable         : BOOL;  (* Freigabe (Verriegelung) *)
    xFeedbackOpen   : BOOL;  (* Rueckmeldung "offen" *)
    xFeedbackClosed : BOOL;  (* Rueckmeldung "geschlossen" *)
    xReset          : BOOL;  (* Stoerungsreset (Flanke) *)
    tFeedbackMs     : DINT;  (* Ueberwachungszeit *)
END_VAR
VAR_OUTPUT
    xOpen          : BOOL;   (* Ventilausgang *)
    xFault         : BOOL;   (* gespeicherte Stellungsstoerung *)
    xFeedbackOK    : BOOL;   (* Endlage passt zum Befehl *)
END_VAR
VAR
    fbFeedback : FB_TON;
END_VAR
    IF xReset THEN
        xFault := FALSE;
    END_IF;

    xOpen := xCommand AND xEnable AND NOT xFault;

    (* Rueckmeldung pruefen: offen gefordert, aber nicht "offen" gemeldet *)
    fbFeedback(NOW := tNow, IN := xOpen AND NOT xFeedbackOpen, PT := tFeedbackMs);
    xFeedbackOK := (xOpen AND xFeedbackOpen) OR ((NOT xOpen) AND xFeedbackClosed);
    IF xOpen AND NOT xFeedbackOpen AND fbFeedback.Q THEN
        xFault := TRUE;
        xOpen := FALSE;
    END_IF;
END_FUNCTION_BLOCK

PROGRAM tank_interlock_main
  VAR_INPUT
    xEStop : BOOL; xPumpOverload : BOOL; xSensorError : BOOL; xCriticalHigh : BOOL; xCriticalLow : BOOL;
    xModeAuto : BOOL; xStartBtn : BOOL; xStopBtn : BOOL; xResetBtn : BOOL;
    cmdPump : BOOL; cmdFill : BOOL; cmdDrain : BOOL;
    xPumpFeedback : BOOL; xValveFeedbackOpen : BOOL; xValveFeedbackClosed : BOOL;
    xDrainFeedbackOpen : BOOL; xDrainFeedbackClosed : BOOL;
  END_VAR
  VAR_OUTPUT
    yPump : BOOL; yFillValve : BOOL; yDrainValve : BOOL; yPumpFault : BOOL;
  END_VAR
  VAR
    fbMode : FB_ModeManager; fbSafety : FB_Safety; fbPump : FB_Pump; fbFillValve : FB_Valve; fbDrainValve : FB_Valve;
    clk : DINT := 0; xValveFaultAggr : BOOL;
  END_VAR
  clk := clk + 10;
  fbMode(xModeAuto := xModeAuto, xStartBtn := xStartBtn, xStopBtn := xStopBtn, xResetBtn := xResetBtn);
  xValveFaultAggr := fbFillValve.xFault OR fbDrainValve.xFault;
  fbSafety(xEStop := xEStop, xPumpOverload := xPumpOverload, xPumpFeedbackFault := fbPump.xFeedbackFault,
           xValveFault := xValveFaultAggr, xSensorError := xSensorError, xCriticalHigh := xCriticalHigh,
           xCriticalLow := xCriticalLow);
  fbFillValve(tNow := clk, xCommand := cmdFill, xEnable := fbSafety.xFillEnable, xFeedbackOpen := xValveFeedbackOpen,
              xFeedbackClosed := xValveFeedbackClosed, xReset := fbMode.xResetPulse, tFeedbackMs := 5000);
  fbDrainValve(tNow := clk, xCommand := cmdDrain, xEnable := fbSafety.xDrainEnable, xFeedbackOpen := xDrainFeedbackOpen,
               xFeedbackClosed := xDrainFeedbackClosed, xReset := fbMode.xResetPulse, tFeedbackMs := 5000);
  fbPump(tNow := clk, xCommand := cmdPump, xEnable := fbSafety.xPumpEnable, xFeedback := xPumpFeedback,
         xOverload := xPumpOverload, xReset := fbMode.xResetPulse, tFeedbackMs := 3000);
  yFillValve := fbFillValve.xOpen;
  yDrainValve := fbDrainValve.xOpen;
  yPump := fbPump.xRun;
  yPumpFault := fbPump.xFault;
END_PROGRAM
