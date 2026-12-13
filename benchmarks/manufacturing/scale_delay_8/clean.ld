// scale_delay_8: 8 delayed motor stages, 46 elements
OTE(M0) := (XIC(Start) + XIC(M0)) * XIO(Stop) ;
TON(D1, 3, XIC(M0)) ;
OTE(M1) := (XIC(D1) + XIC(M1)) * XIO(Stop) ;
TON(D2, 3, XIC(M1)) ;
OTE(M2) := (XIC(D2) + XIC(M2)) * XIO(Stop) ;
TON(D3, 3, XIC(M2)) ;
OTE(M3) := (XIC(D3) + XIC(M3)) * XIO(Stop) ;
TON(D4, 3, XIC(M3)) ;
OTE(M4) := (XIC(D4) + XIC(M4)) * XIO(Stop) ;
TON(D5, 3, XIC(M4)) ;
OTE(M5) := (XIC(D5) + XIC(M5)) * XIO(Stop) ;
TON(D6, 3, XIC(M5)) ;
OTE(M6) := (XIC(D6) + XIC(M6)) * XIO(Stop) ;
TON(D7, 3, XIC(M6)) ;
OTE(M7) := (XIC(D7) + XIC(M7)) * XIO(Stop) ;
