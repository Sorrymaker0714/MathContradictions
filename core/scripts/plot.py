"""Render statistical views using the historical palette and recomputed intervals."""
import sys
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd
import numpy as np
out=Path(sys.argv[1])
ink,gray,blue,grid='#172b3a','#445866','#24638b','#dce2e6'
orange='#B85E21'
mpl.rcParams.update({'font.family':'STIXGeneral','font.size':8,'axes.spines.right':False,'axes.spines.top':False,'axes.labelcolor':ink,'text.color':ink,'axes.edgecolor':gray,'axes.linewidth':.5,'pdf.fonttype':42})
def finish(f,name):
 f.savefig(out/(name+'.pdf'),metadata={'CreationDate':None,'Creator':None,'Producer':None})
 f.savefig(out/(name+'.png'),dpi=320)
 plt.close(f)
for mode in ['FIG3','BASELINES']:
 df=pd.read_csv(out/(mode+'_HIST143.csv'),keep_default_na=False)
 models=list(df.model.unique())
 f,ax=plt.subplots(1,3,sharey=True,figsize=(6.3,2.38))
 f.subplots_adjust(left=.167,right=.985,bottom=.205,top=.755,wspace=.1)
 legend=['No reminder','Weak request','Strong warning'] if mode=='FIG3' else ['No passage','Matched extension']
 func=['Initiating revision','Source repair','Effective recovery'] if mode=='FIG3' else ['No reminder','Weak request','Strong warning']
 colors=[gray,blue,orange]
 handles=[]
 for i,a in enumerate(ax):
  d=df[df.metric==['A','R','Y_process'][i]] if mode=='FIG3' else df[df.reminder==['None','Weak request','Strong warning'][i]]
  a.set_title('('+chr(97+i)+') '+func[i],fontsize=9,fontweight='bold')
  a.axvline(0,lw=.85,color=ink,zorder=0)
  a.grid(axis='x',lw=.38,color=grid);a.set_axisbelow(True)
  for j,t in enumerate(legend):
   u=d[d.reminder==['None','Weak request','Strong warning'][j]] if mode=='FIG3' else d[d.baseline==['no extension','matched'][j]]
   p=u.set_index('model').loc[models]
   xx=p.estimate_pp.to_numpy()
   yy=np.arange(4)[::-1]+(.5*(len(legend)-1)-j)*.223
   h=a.errorbar(xx,yy,xerr=np.array([xx-p.lower95_pp,p.upper95_pp-xx]),fmt='osD'[j],markersize=3.5,mec=colors[j],mfc=colors[j] if j else 'white',color=colors[j],lw=.92,capsize=1.5)
   if i==0:handles.append(h)
  a.set_xlim(min(-24,df.lower95_pp.min()-2),max(39,df.upper95_pp.max()+2));a.set_ylim(-.52,3.52);a.set_xticks([-20,-10,0,10,20,30])
  a.set_yticks(np.arange(4)[::-1],models);a.tick_params(length=2,pad=2)
 f.legend(handles,legend,loc='upper center',frameon=False,ncol=len(handles))
 f.text(.56,.025,'Witness minus matched extension (pp)' if mode=='FIG3' else 'Effective recovery difference (pp)',ha='center')
 finish(f,mode)
f,axes=plt.subplots(1,2,figsize=(6.3,2.26),layout='constrained')
ar=pd.read_csv(Path(__file__).resolve().parents[1]/'labels/exposure.csv')
cnt=ar.strict.eq('YES').groupby(ar.root).sum().value_counts().sort_index()
axes[0].bar(cnt.index,cnt,color=[gray]+[orange]*(len(cnt)-1))
for i,n in cnt.items():axes[0].text(i,n+1,str(n),ha='center')
axes[0].set_ylim(0,cnt.max()*1.13);axes[0].set_xticks(cnt.index);axes[0].set_ylabel('Prefixes');axes[0].set_xlabel('Strict-H observations per prefix')
b=pd.read_csv(out/'boundary_counts.csv').query("qualified==1 and arm!='Same_side'").set_index(['direction','arm'])
for j,key in enumerate(['ON','OFF']):
 for k,arm in enumerate(['Original','Cross']):
  row=b.loc[key,arm];v=100*row['sum']/row['size'];x=3*j+k
  axes[1].bar(x,v,color=[orange,blue][j]);axes[1].text(x,v+2,f'{v:.2f}%',ha='center')
axes[1].set_xticks([0,1,3,4],['Original','Cross']*2);axes[1].set_ylim(0,100);axes[1].set_ylabel('Strict-H (%)');axes[1].set_xlabel('Turning ON                 Turning OFF')
for j,t in enumerate(['Natural exposure','Boundary crossing']):axes[j].set_title(t,fontsize=10)
finish(f,'C1')
