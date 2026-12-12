// scale_sequence_7: 7 staged sequencer, 34 elements
OTE(S0) := (XIC(Start) + XIC(S0)) * XIO(Reset) ;
OTE(S1) := (XIC(S0) * XIC(Adv1) + XIC(S1)) * XIO(Reset) ;
OTE(S2) := (XIC(S1) * XIC(Adv2) + XIC(S2)) * XIO(Reset) ;
OTE(S3) := (XIC(S2) * XIC(Adv3) + XIC(S3)) * XIO(Reset) ;
OTE(S4) := (XIC(S3) * XIC(Adv4) + XIC(S4)) * XIO(Reset) ;
OTE(S5) := (XIC(S4) * XIC(Adv5) + XIC(S5)) * XIO(Reset) ;
OTE(S6) := (XIC(S5) * XIC(Adv6) + XIC(S6)) * XIO(Reset) ;
