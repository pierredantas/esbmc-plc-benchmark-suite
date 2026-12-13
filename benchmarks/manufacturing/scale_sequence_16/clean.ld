// scale_sequence_16: 16 staged sequencer, 79 elements
OTE(S0) := (XIC(Start) + XIC(S0)) * XIO(Reset) ;
OTE(S1) := (XIC(S0) * XIC(Adv1) + XIC(S1)) * XIO(Reset) ;
OTE(S2) := (XIC(S1) * XIC(Adv2) + XIC(S2)) * XIO(Reset) ;
OTE(S3) := (XIC(S2) * XIC(Adv3) + XIC(S3)) * XIO(Reset) ;
OTE(S4) := (XIC(S3) * XIC(Adv4) + XIC(S4)) * XIO(Reset) ;
OTE(S5) := (XIC(S4) * XIC(Adv5) + XIC(S5)) * XIO(Reset) ;
OTE(S6) := (XIC(S5) * XIC(Adv6) + XIC(S6)) * XIO(Reset) ;
OTE(S7) := (XIC(S6) * XIC(Adv7) + XIC(S7)) * XIO(Reset) ;
OTE(S8) := (XIC(S7) * XIC(Adv8) + XIC(S8)) * XIO(Reset) ;
OTE(S9) := (XIC(S8) * XIC(Adv9) + XIC(S9)) * XIO(Reset) ;
OTE(S10) := (XIC(S9) * XIC(Adv10) + XIC(S10)) * XIO(Reset) ;
OTE(S11) := (XIC(S10) * XIC(Adv11) + XIC(S11)) * XIO(Reset) ;
OTE(S12) := (XIC(S11) * XIC(Adv12) + XIC(S12)) * XIO(Reset) ;
OTE(S13) := (XIC(S12) * XIC(Adv13) + XIC(S13)) * XIO(Reset) ;
OTE(S14) := (XIC(S13) * XIC(Adv14) + XIC(S14)) * XIO(Reset) ;
OTE(S15) := (XIC(S14) * XIC(Adv15) + XIC(S15)) * XIO(Reset) ;
