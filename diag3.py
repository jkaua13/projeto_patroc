import math, numpy as np
from core import unidade2_calculos as u2

z0,zg,zl,T=50,50,150,1e-6
r=u2.simular_transitorio(z0,zg,zl,T,1,"degrau",tempo_final_s=6e-6)
t=r.tempo
dt=t[1]-t[0]
print("dt us:",dt*1e6)
for k in [99,100,101,199,200,201,249,250,251]:
    print(k, round(t[k]*1e6,3), "vin=%.4f"%r.tensao_entrada[k], "vl=%.4f"%r.tensao_carga[k])
