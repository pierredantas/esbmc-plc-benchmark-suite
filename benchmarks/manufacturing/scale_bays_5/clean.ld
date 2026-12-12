// scale_bays_5: 5 interlocked bays, 35 elements
OTE(Run0) := (XIC(Start0) + XIC(Run0)) * XIO(Stop0) * XIO(EStop) * XIO(Run1) * XIO(Run4) ;
OTE(Run1) := (XIC(Start1) + XIC(Run1)) * XIO(Stop1) * XIO(EStop) * XIO(Run2) * XIO(Run0) ;
OTE(Run2) := (XIC(Start2) + XIC(Run2)) * XIO(Stop2) * XIO(EStop) * XIO(Run3) * XIO(Run1) ;
OTE(Run3) := (XIC(Start3) + XIC(Run3)) * XIO(Stop3) * XIO(EStop) * XIO(Run4) * XIO(Run2) ;
OTE(Run4) := (XIC(Start4) + XIC(Run4)) * XIO(Stop4) * XIO(EStop) * XIO(Run0) * XIO(Run3) ;
