# Semantics questionnaire

A 14-item questionnaire for PLC practitioners on the execution rules behind the timer, counter, latch, and overflow cases: seven items ask for the outputs of standard blocks
(TON, TOF, TP, CTD, CTU, SR and RS, R_TRIG and F_TRIG) on fixed input sequences at a scan time of 10 ms, and seven ask how a PLC executes a scan.
`SEMANTICS_QUESTIONNAIRE.pdf` holds the questions and `ANSWER_SHEET.xlsx` the answer sheet (tabs Answers and About you).

Status on 2026-11-29: prepared, not yet answered. The answer key is withheld until the answers are in, so that it cannot influence them; it comes from running the MatIEC function blocks
(`evidence/replay/fb_oracle.c`, `fb_oracle_output.txt`) and from an independent implementation of the IEC definitions. Answers will be added to this folder, one file per practitioner.
