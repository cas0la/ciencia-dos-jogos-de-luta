import subprocess, json, os, sys, time
os.chdir('v9')
GL=[[("Eu vejo...",-20,-8),("dentro da mente dele!",0,24),("E vejo uma palestra...",-10,-4),("sobre jogos de luta!",4,28)],
    [("Chega!",-4,30),("A partir de agora,",8,6),("esta apresentação pertence à",4,-6),("FOXHOUND!",-12,18),("Ha, ha, ha, ha!",10,34)]]
MA=[[("Frame data?",-6,26),("Você ia explicar que um soco fraco sai em quatro frames...",6,-4),("Numa festa!",-4,30),("Fascinante.",-25,-10)],
    [("Hitbox! Hurtbox! Pushbox!",8,24),("Três caixinhas invisíveis...",-12,-8),("Você ia desenhar todas,",4,4),("não ia?",-18,34)],
    [("Ia contar que o combo nasceu de um bug do Street Fighter dois.",8,2),("Eu vi.",-12,-10),("Eu bocejei!",-20,26)],
    [("Eu li o seu memory card!",0,22),("Centenas de horas no modo treino,",6,0),("batendo num boneco que não revida!",-6,20),("Ha, ha, ha!",8,34)]]
BASE=-4
FXC=("[0]asetrate=24000*0.97,aresample=44100,atempo=1.03,asplit=3[a][b][c];"
     "[a]afftfilt=real='hypot(re,im)*sin(0)':imag='hypot(re,im)*cos(0)':win_size=512:overlap=0.75,volume=0.15[r];"
     "[b]asetrate=44100*0.8,aresample=44100,atempo=1.25,volume=0.22[low];"
     "[c]acrusher=bits=10:mix=0.2,aexciter=amount=2:drive=6,volume=1.0[d];[d][r][low]amix=inputs=3:normalize=0,aecho=0.8:0.5:55|140:0.22|0.12,"
     "highpass=f=80,lowpass=f=8500,alimiter=limit=0.95[o]")
TRIM="silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
def run(a): subprocess.run(a,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
def sil(name,sec): run(['ffmpeg','-y','-f','lavfi','-t',f'{sec:.3f}','-i','anullsrc=r=44100:cl=stereo','-c:a','pcm_s16le',name]); return name
run(['ffmpeg','-y','-f','lavfi','-t','0.15','-i','anullsrc=r=24000:cl=mono','-c:a','pcm_s16le','g15.wav'])
def line(tag,segs):
    parts=[]
    for j,(t,r,p) in enumerate(segs,1):
        mp=f'{tag}s{j}.mp3'
        for _ in range(6):
            subprocess.run([sys.executable,'-I','-m','edge_tts','--voice','en-US-AndrewMultilingualNeural',f'--rate={r+12:+d}%',f'--pitch={p+BASE:+d}Hz','--text',t,'--write-media',mp],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if os.path.exists(mp) and os.path.getsize(mp)>500: break
            time.sleep(1.5)
        else: raise SystemExit('falhou: '+t)
        w=f'{tag}s{j}.wav'; run(['ffmpeg','-y','-i',mp,'-af',TRIM+(',volume=1.7' if p>=24 else ''),'-ar','24000','-ac','1','-c:a','pcm_s16le',w]); parts+=[w,'g15.wav']
    open(f'{tag}.txt','w').write(''.join(f"file '{x}'\n" for x in parts[:-1]))
    run(['ffmpeg','-y','-f','concat','-safe','0','-i',f'{tag}.txt','-c:a','pcm_s16le',f'{tag}_raw.wav'])
    run(['ffmpeg','-y','-i',f'{tag}_raw.wav','-filter_complex',FXC,'-map','[o]','-ac','2','-ar','44100',f'{tag}.wav']); return f'{tag}.wav'
def assemble(out,items,lufs=-14):
    # items: list of (start_time or None, wav); None = logo depois com GAP
    seq=[]; t=0; tim=[]
    for st,w in items:
        if st is not None and st>t: seq.append(sil(f'pad{len(seq)}.wav',st-t)); t=st
        d=dur(w); tim.append((round(t,2),round(t+d,2))); seq.append(w); t+=d
    seq.append(sil(f'pad{len(seq)}.wav',0.4)); t+=0.4
    open(out+'.txt','w').write(''.join(f"file '{x}'\n" for x in seq))
    run(['ffmpeg','-y','-f','concat','-safe','0','-i',out+'.txt','-af',f'loudnorm=I={lufs}:TP=-1:LRA=11','-ar','44100','-c:a','pcm_s16le',out+'.wav'])
    return tim,round(t,2)
g=[line(f'g{i}',s) for i,s in enumerate(GL,1)]
g1=dur(g[0]); s2=max(11.0,6.0+g1+0.6)
gt,gT=assemble('glitch',[(6.0,g[0]),(s2,g[1])],lufs=-11)
m=[line(f'm{i}',s) for i,s in enumerate(MA,1)]
items=[(0.3,m[0])]
for w in m[1:]: items.append((None,sil(f'gap{len(items)}.wav',1.2))); items.append((None,w))
mt,mT=assemble('mantis',items)
mt=[x for k,x in enumerate(mt) if k%2==0]
json.dump({'glitch':gt,'glitch_total':gT,'mantis':mt,'mantis_total':mT},open('tim.json','w'))
print('glitch',gt,gT); print('mantis',mt,mT)
