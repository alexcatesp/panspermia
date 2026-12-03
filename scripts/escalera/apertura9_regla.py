"""Parte 9 (pensar gratis): T/E, cerebro y comparación con ap6-quimica, semillas 30-32. Solo observa."""
import glob, json, numpy as np, pyarrow.parquet as pq
R='/mnt/d/Development/panspermia/runs/fase1d/'
def ser(run,s,col='novelty_added'):
    e,v=[],[]
    for f in sorted(glob.glob(f'{R}{run}/s{s}/stats/*.parquet')):
        t=pq.read_table(f,columns=['epoch',col]).to_pydict(); e+=t['epoch']; v+=t[col]
    e=np.array(e); v=np.array(v,float); o=np.argsort(e); return e[o],v[o]
m=lambda e,v,a,z: float(v[(e>a)&(e<=z)].mean())
res={}
for run in ('ap9-neurona-gratis','ap6-quimica'):
    for s in (30,31,32):
        if not glob.glob(f'{R}{run}/s{s}/result.json'): continue
        e,v=ser(run,s); E=m(e,v,100,300); T=m(e,v,1500,2000); eh,vh=ser(run,s,'hidden_mean'); H=m(eh,vh,1500,2000)
        res[(run,s)]=dict(H=H,E=E,T=T,TE=T/E,ext=json.load(open(f'{R}{run}/s{s}/result.json')).get('extinct_at'))
        print(run,s,{k:(round(x,3) if isinstance(x,float) else x) for k,x in res[(run,s)].items()})
r=[res.get(('ap9-neurona-gratis',s)) for s in (30,31,32)]; b=[res.get(('ap6-quimica',s)) for s in (30,31,32)]
# Un mundo extinguido (T sin datos) cuenta como fallo en los criterios 3/3 (regla prerregistrada: no se reintenta).
ok=lambda x: x is not None and np.isfinite(x['T'])
print('abierto (T/E>=0,5 en 3/3):',all(ok(x) and x['TE']>=0.5 for x in r))
p=[(x,y) for x,y in zip(r,b) if ok(x) and ok(y)]
mr=np.median([x['T'] for x,_ in p]); mb=np.median([y['T'] for _,y in p])
print('pares válidos',len(p),'· mediana T gratis',round(mr,2),'control',round(mb,2),'cociente',round(mr/mb,2),'gratis>control en',sum(x['T']>y['T'] for x,y in p),'/3')
print('cerebro >1,5x control en',sum(x['H']>1.5*y['H'] for x,y in p),'/3', [round(x['H']/y['H'],2) for x,y in p])
