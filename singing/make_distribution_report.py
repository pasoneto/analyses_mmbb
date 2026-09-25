import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
import pandas as pd, numpy as np, os, datetime

PROC="/Users/pdealcan/Documents/data/processed/"
OUT="/private/tmp/claude-502/-Users-pdealcan-Documents-code-mmbb/74ff4905-f09b-40e2-b7d7-ecdb18dd897c/scratchpad/singing_feature_distributions.pdf"

f=pd.read_csv(PROC+"final_features/singing.csv")
b=pd.read_csv(PROC+"stage2/singing.csv").drop_duplicates("subject_dir")
f["block"]=f.sub_item.str.extract(r"^(singletone|toneseq|famsong_memory|famsong_along|novsong)_")
f["metric"]=[s.replace(bl+"_","",1) for s,bl in zip(f.sub_item,f.block)]
cond=b.groupby("userID").agg(lang=("lang","first"),voice=("voice_type","first"),rng=("vocal_range","first"))
f=f.join(cond,on="userID")

B=["singletone","toneseq","famsong_memory","famsong_along","novsong"]
BSHORT={"singletone":"Single tones","toneseq":"Tone seqs","famsong_memory":"Fam. (memory)",
        "famsong_along":"Fam. (along)","novsong":"Novel song"}
BL={"singletone":"Single tones","toneseq":"Tone sequences","famsong_memory":"Familiar song\n(from memory)",
    "famsong_along":"Familiar song\n(singing along)","novsong":"Novel song"}
INK="#1a1f1d"; INK2="#5a6360"; INK3="#8a938f"; TEAL="#0f6b5c"; TEALF="#0f6b5c26"; AMBER="#a1560a"; GRID="#e4e8e6"
C1,C2,C3="#2a78d6","#eb6834","#1baf7a"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.edgecolor":GRID,
    "axes.labelcolor":INK2,"text.color":INK,"xtick.color":INK2,"ytick.color":INK2,
    "axes.linewidth":.7,"xtick.major.width":.7,"ytick.major.width":0,"figure.dpi":200})

METRICS=[
 ("pitch_error_weighted","semitones","Amplitude-weighted mean absolute error; no note segmentation, no drift removal.",None),
 ("pitch_error_weighted_detrend","semitones","As above, with a linear trend removed.",None),
 ("pitch_error_note","semitones","Median pitch per note, then mean absolute error.",None),
 ("pitch_error_note_detrend","semitones","Per-note, detrended. Usual first choice for melodic accuracy.",
  "Single tones: 0 by construction (detrending one segment)."),
 ("interval_error","semitones","Mean absolute deviation of sung intervals from the model's. Key-invariant.",
  "Single tones: measures drift within one sustained note, not a melodic interval. Not comparable."),
 ("parsons_distance","count","Melodic contour mismatches (up / down / same).",
  "Single tones: only 3 distinct values; no contour exists in one note."),
 ("tuning_accuracy","0-1, higher better","Weighted mean resultant vector length. Template-free.",None),
 ("key_deviation","semitones (signed)","Where the rendition sat vs the model. Positive = sharp.",None),
 ("rhythmerror","0-1","Fraction of DTW alignment steps that stalled.",
  "Single tones: identically 0 for all 435 sessions. No rhythm in one note."),
 ("rhythmerror_singalong","0-1","As above, computed without trimming silence.",
  "Single tones: identically 0, same reason."),
 ("rhythmerror_delay","seconds","Lag behind the model. Positive = participant late.",
  "Tone sequences: biased until the stimulus-timing fix is enabled."),
 ("n_notes_scored","notes","Notes surviving thresholding and outlier removal. Coverage, not performance.",None),
]

def vals(met,bl):
    v=f[(f.metric==met)&(f.block==bl)].score.replace([np.inf,-np.inf],np.nan).dropna().values.astype(float)
    return v

def draw_metric(ax,axt,met,unit,desc,caveat):
    data=[vals(met,bl) for bl in B]
    allv=np.concatenate([d for d in data if len(d)])
    lo,hi=np.quantile(allv,.02),np.quantile(allv,.98)
    if hi<=lo: hi=lo+1
    pad=(hi-lo)*.06; lo-=pad; hi+=pad
    ys=np.arange(len(B))[::-1]
    for y,d,bl in zip(ys,data,B):
        if len(d)==0: continue
        const=np.nanstd(d)==0
        if const:
            ax.plot([d[0]],[y],"o",ms=5,color=AMBER,zorder=5)
            ax.text(d[0]+(hi-lo)*.02,y,f"all = {d[0]:g}",va="center",fontsize=7,color=AMBER)
            continue
        q1,med,q3=np.quantile(d,[.25,.5,.75]); p5,p95=np.quantile(d,[.05,.95])
        # density ridge
        c=np.clip(d,lo,hi); h,e=np.histogram(c,bins=36,range=(lo,hi))
        if h.max()>0:
            ax.fill_between((e[:-1]+e[1:])/2, y-0.02, y-0.02+h/h.max()*0.30,
                            color=TEAL,alpha=.14,lw=0,zorder=1)
        ax.plot([p5,p95],[y,y],color=TEAL,lw=1.1,alpha=.65,zorder=3,solid_capstyle="round")
        ax.add_patch(Rectangle((q1,y-.115),max(q3-q1,(hi-lo)*.002),.23,
                     facecolor=TEALF,edgecolor=TEAL,lw=.8,zorder=4))
        ax.plot([med,med],[y-.145,y+.145],color=TEAL,lw=2.0,zorder=5,solid_capstyle="round")
    ax.set_yticks(ys); ax.set_yticklabels([BL[x] for x in B],fontsize=7.5,color=INK)
    ax.set_ylim(-.55,len(B)-.45); ax.set_xlim(lo,hi)
    if lo<0<hi: ax.axvline(0,color=INK3,lw=.7,ls=(0,(2,3)),zorder=0)
    ax.grid(axis="x",color=GRID,lw=.6,zorder=0); ax.set_axisbelow(True)
    for sp in ("top","right","left"): ax.spines[sp].set_visible(False)
    ax.tick_params(axis="x",labelsize=7,length=2.5); ax.tick_params(axis="y",length=0)
    ax.set_xlabel(unit,fontsize=7,color=INK3,labelpad=2)
    ax.set_title(met,fontsize=9.5,fontweight="bold",loc="left",color=INK,pad=20)
    ax.text(0,1.025,desc,transform=ax.transAxes,fontsize=6.8,color=INK2,va="bottom")
    # stats table -- drawn as text rather than table(), which collided at this width
    axt.axis("off")
    cols=[("task",0.00,"l"),("n",0.32,"r"),("people",0.45,"r"),
          ("median",0.605,"r"),("IQR",0.805,"r"),("5-95%",1.00,"r")]
    yh=0.95
    for name,x,al in cols:
        axt.text(x,yh,name,transform=axt.transAxes,fontsize=6.0,color=INK3,
                 fontweight="bold",ha=("left" if al=="l" else "right"),va="center")
    axt.plot([0,1],[yh-.055,yh-.055],transform=axt.transAxes,color=GRID,lw=.7,clip_on=False)
    for k,bl in enumerate(B):
        y=yh-0.135-k*0.155
        d=vals(met,bl)
        if k%2==1:
            axt.add_patch(Rectangle((-0.02,y-0.062),1.04,0.124,transform=axt.transAxes,
                          facecolor="#f6f8f7",edgecolor="none",zorder=0,clip_on=False))
        axt.text(0.00,y,BSHORT[bl],transform=axt.transAxes,fontsize=6.2,
                 color=INK,ha="left",va="center")
        if len(d)==0:
            continue
        q1,med,q3=np.quantile(d,[.25,.5,.75]); p5,p95=np.quantile(d,[.05,.95])
        pp=f[(f.metric==met)&(f.block==bl)].userID.nunique()
        # detrending a single segment leaves values like 4e-18; print those as the zero
        # they are, rather than as scientific notation that overflows the column
        g=lambda v: "0" if abs(v)<1e-9 else f"{v:.3g}"
        h=lambda v: "0" if abs(v)<1e-9 else f"{v:.2g}"
        for txt,x in [(f"{len(d)}",0.32),(f"{pp}",0.45),(g(med),0.605),
                      (f"{h(q1)} \u2013 {h(q3)}",0.805),(f"{h(p5)} \u2013 {h(p95)}",1.00)]:
            axt.text(x,y,txt,transform=axt.transAxes,fontsize=6.0,color=INK,ha="right",va="center")
    if caveat:
        import textwrap
        axt.text(0,-0.02,"\n".join(textwrap.wrap("! "+caveat,58)),transform=axt.transAxes,
                 fontsize=6.2,color=AMBER,va="top",linespacing=1.4)

pages=[]
with PdfPages(OUT) as pdf:
    # ---------- page 1: coverage ----------
    fig=plt.figure(figsize=(8.27,11.69))
    fig.subplots_adjust(left=.09,right=.95,top=.93,bottom=.06)
    fig.text(.09,.962,"Singing battery — feature distributions",fontsize=17,fontweight="bold",color=INK)
    fig.text(.09,.944,f"MMBB · {f.userID.nunique()} participants · "
             f"{pd.read_csv(PROC+'final_features/singing_trial.csv',usecols=['session']).session.nunique()} scored sessions · "
             f"generated {datetime.date.today().isoformat()}",fontsize=8.5,color=INK2)
    fig.add_artist(plt.Line2D([.09,.95],[.935,.935],color=INK,lw=1.2))

    ax=fig.add_axes([.205,.70,.285,.20])
    cb=[(bl,f[f.block==bl].userID.nunique(),f[(f.block==bl)&(f.metric=='tuning_accuracy')].shape[0]) for bl in B]
    ys=np.arange(len(B))[::-1]
    ax.barh(ys,[c[1] for c in cb],height=.55,color=TEAL,zorder=3)
    for y,c in zip(ys,cb):
        ax.text(c[1]+4,y,f"{c[1]}",va="center",fontsize=7.5,color=INK,fontweight="bold")
    ax.set_yticks(ys); ax.set_yticklabels([BL[c[0]] for c in cb],fontsize=7.5)
    ax.set_xlim(0,max(c[1] for c in cb)*1.16); ax.grid(axis="x",color=GRID,lw=.6); ax.set_axisbelow(True)
    for sp in ("top","right","left"): ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y",length=0); ax.tick_params(axis="x",labelsize=7)
    ax.set_title("Participants reaching each task",fontsize=9,fontweight="bold",loc="left",pad=8,color=INK)

    ax2=fig.add_axes([.575,.70,.375,.20]); ax2.axis("off")
    rows=[[BL[c[0]].replace("\n"," "),str(c[1]),str(c[2])] for c in cb]
    t=ax2.table(cellText=rows,colLabels=["task","people","sessions"],loc="upper left",
                cellLoc="right",colWidths=[.52,.24,.24])
    t.auto_set_font_size(False); t.set_fontsize(7); t.scale(1,1.5)
    for (r,c),cell in t.get_celld().items():
        cell.set_edgecolor("none"); cell.get_text().set_color(INK if r>0 else INK3)
        if c==0: cell.set_text_props(ha="left")
        if r==0: cell.set_text_props(fontweight="bold",fontsize=6.6); cell.visible_edges="B"; cell.set_edgecolor(GRID); cell.set_linewidth(.7)
        elif r%2==0: cell.set_facecolor("#f6f8f7")
    ax2.set_title("Coverage",fontsize=9,fontweight="bold",loc="left",pad=8,color=INK)

    p=f.drop_duplicates("userID")
    specs=[("Language of the song sung","lang",C1),("Voice type chosen","voice",C2),("Vocal range chosen","rng",C3)]
    for i,(title,col,color) in enumerate(specs):
        a=fig.add_axes([.155+i*.29,.50,.19,.14])
        vc=p[col].fillna("unknown").value_counts()
        yy=np.arange(len(vc))[::-1]
        a.barh(yy,vc.values,height=.5,color=color,zorder=3)
        for y,(lv,n) in zip(yy,vc.items()):
            a.text(n+max(vc)*.03,y,str(n),va="center",fontsize=7.5,color=INK,fontweight="bold")
        a.set_yticks(yy); a.set_yticklabels(vc.index,fontsize=7.5)
        a.set_xlim(0,max(vc)*1.25); a.grid(axis="x",color=GRID,lw=.6); a.set_axisbelow(True)
        for sp in ("top","right","left"): a.spines[sp].set_visible(False)
        a.tick_params(axis="y",length=0); a.tick_params(axis="x",labelsize=6.5)
        a.set_title(title,fontsize=8,fontweight="bold",loc="left",pad=6,color=INK)

    notes=(
"Reading the plots\n"
"    Whiskers span the 5th–95th percentile, the box is the interquartile range, the heavy line is the median,\n"
"    and the pale shape behind each row is the distribution. The x-axis is shared across the five tasks within\n"
"    a measure, never between measures, and is clipped to the 2nd–98th percentile so the bulk stays legible;\n"
"    full minimum and maximum are in the CSV, not tabulated here.\n\n"
"Sessions, not people\n"
"    Each box counts scored sessions. Most participants did the battery once, a few several times, so session\n"
"    counts exceed participant counts. Both are given in every table. This matches how the other batteries\n"
"    store their features.\n\n"
"Coverage falls with task length\n"
"    The battery runs tones first and songs last, so a session that ended early has tones but no song. This is\n"
"    why the single-tone block has the most participants and the songs the fewest — not attrition in analysis.\n\n"
"Single tones are a different kind of trial\n"
"    Four measures collapse or change meaning there; each is flagged on its own panel. Two are exactly zero\n"
"    for all 435 sessions, one is zero by construction, and interval_error silently measures drift within one\n"
"    sustained note rather than a melodic interval. Do not pool that measure across tasks.\n\n"
"Five ids are placeholders, not people\n"
"    'lukilapsi' (a study name entered as a participant id), 'ID', 'BU', 'BUS' and 'xxx' together carry about a\n"
"    tenth of the rows, each pooling an unknown number of real participants. They remain in these figures.\n"
"    Short numeric ids such as 519 are genuine — the lukilapsi, m0 and m12 studies use them.")
    fig.text(.09,.435,notes,fontsize=7.4,color=INK2,va="top",linespacing=1.5)
    pdf.savefig(fig); plt.close(fig)

    # ---------- metric pages: 3 per page ----------
    for i in range(0,len(METRICS),3):
        chunk=METRICS[i:i+3]
        fig=plt.figure(figsize=(8.27,11.69))
        fig.text(.09,.963,"Singing battery — feature distributions",fontsize=10,color=INK3)
        fig.text(.95,.963,f"{i//3+2} / {(len(METRICS)+2)//3+1}",fontsize=10,color=INK3,ha="right")
        fig.add_artist(plt.Line2D([.09,.95],[.955,.955],color=GRID,lw=.8))
        for j,(met,unit,desc,cav) in enumerate(chunk):
            top=.885-j*.305
            ax =fig.add_axes([.175,top-.155,.365,.155])
            axt=fig.add_axes([.605,top-.155,.355,.155])
            draw_metric(ax,axt,met,unit,desc,cav)
        pdf.savefig(fig); plt.close(fig)

    d=pdf.infodict(); d["Title"]="Singing battery — feature distributions"
    d["Subject"]="MMBB singing sub-battery: 12 measures across 5 task blocks"
print("wrote",OUT,os.path.getsize(OUT),"bytes")
