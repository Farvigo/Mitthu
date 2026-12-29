import os, json, subprocess, time, statistics, hashlib, sys
from jiwer import wer, cer
from indic_transliteration.sanscript import transliterate, DEVANAGARI, IAST

def to_latin(s):
    if any('\u0900' <= c <= '\u097f' for c in s):
        try: return transliterate(s, DEVANAGARI, IAST)
        except Exception: return s
    return s

import sys as _sys
ROOT="/home/cmj/projects/mitthu"
DATA=os.environ.get("SPEECH_DATA", os.path.join(ROOT,"benchmarks/voice_data"))
OUT=os.environ.get("SPEECH_OUT", os.path.join(ROOT,"benchmarks/speech_results"))
os.makedirs(OUT, exist_ok=True)
WHISPER="/home/cmj/Tools/whisper.cpp/build/bin/whisper-cli"
MODELS={
  "en_base_en": "/home/cmj/Tools/whisper.cpp/models/ggml-base.en.bin",
  "en_small_q5": "/home/cmj/Tools/whisper.cpp/models/ggml-small-q5_1.bin",
  "hi_base_q5": "/home/cmj/.local/share/mitthu/models/ggml-base-q5_1.bin",
  "hi_small_q5": "/home/cmj/Tools/whisper.cpp/models/ggml-small-q5_1.bin",
}
manifest=json.load(open(os.path.join(DATA,"manifest.json")))

def audio_dur(path):
    try:
        r=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nk=1:nw=1",path],capture_output=True,text=True)
        return float(r.stdout.strip())
    except Exception:
        return 0.0

def lev_norm(s):
    # simple normalization for WER/CER (jiwer handles)
    return s.strip()

def norm_text(s):
    return " ".join(s.split())

def run_config(lang, cfg, rows, n_per_lang=30):
    model=MODELS[cfg]
    results=[]
    for r in rows[:n_per_lang]:
        audio=os.path.join(DATA,r["path"])
        ref=r["text"]
        jf=os.path.join(OUT, f"{cfg}_{r['id']}.json")
        t0=time.perf_counter()
        langflag="en" if lang=="en" else "hi"
        pr=subprocess.run(["/usr/bin/time","-v",WHISPER,"-m",model,"-f",audio,"-l",langflag,"-nt","-np","-oj","-of",jf[:-5]],capture_output=True,text=True)
        wall=time.perf_counter()-t0
        err=pr.stderr
        peak=0; user=0; sys_=0
        for line in err.splitlines():
            if "Maximum resident set size" in line:
                try: peak=int(line.split(":")[-1].strip())
                except: pass
            if line.strip().startswith("User time"):
                try: user=float(line.split(":")[-1].strip().split()[0])
                except: pass
            if line.strip().startswith("System time"):
                try: sys_=float(line.split(":")[-1].strip().split()[0])
                except: pass
        hyp=""
        if os.path.exists(jf[:-5]+".json"):
            try:
                d=json.load(open(jf[:-5]+".json"))
                hyp=" ".join(seg.get("text","") for seg in d.get("transcription",[]))
            except Exception as e:
                hyp=""
        dur=audio_dur(audio)
        # peak RSS & time from time -v not available here; use resource? run separate with time later
        refn=to_latin(norm_text(ref)); hypn=to_latin(norm_text(hyp))
        w=wer(refn, hypn) if ref.strip() else 0.0
        c=cer(refn, hypn) if ref.strip() else 0.0
        results.append({"id":r["id"],"lang":lang,"cfg":cfg,"ref":ref,"hyp":hyp,"wer":w,"cer":c,"audio_dur":dur,"wall":wall,"rtf": wall/dur if dur else 0,"empty":len(hyp.strip())==0,"peak_rss_kb":peak,"user_s":user,"sys_s":sys_})
        print(f"{cfg} {r['id']} WER={w:.3f} CER={c:.3f} RTF={wall/dur:.2f}" if dur else f"{cfg} {r['id']} WER={w:.3f}", flush=True)
    return results

def main():
    n=int(sys.argv[1]) if len(sys.argv)>1 else 30
    allres=[]
    for lang in ["en","hi"]:
        rows=manifest[lang]
        cfgs=["en_base_en","en_small_q5"] if lang=="en" else ["hi_base_q5","hi_small_q5"]
        for cfg in cfgs:
            allres.extend(run_config(lang,cfg,rows,n))
    json.dump(allres, open(os.path.join(OUT,"per_sample.json"),"w"), ensure_ascii=False, indent=2)
    # aggregate
    agg={}
    for r in allres:
        key=(r["lang"],r["cfg"])
        agg.setdefault(key,[]).append(r)
    summary={}
    for key,rs in agg.items():
        summary[f"{key[0]}|{key[1]}"]={
          "n":len(rs),
          "mean_wer":round(statistics.mean(x["wer"] for x in rs),4),
          "mean_cer":round(statistics.mean(x["cer"] for x in rs),4),
          "mean_rtf":round(statistics.mean(x["rtf"] for x in rs),4),
          "mean_wall_ms":round(statistics.mean(x["wall"] for x in rs)*1000,2),
          "p95_wall_ms":round(sorted(x["wall"] for x in rs)[int(0.95*(len(rs)-1))]*1000,2),
          "empty_count":sum(1 for x in rs if x["empty"]),
          "mean_peak_rss_mb":round(statistics.mean(x["peak_rss_kb"] for x in rs)/1024,1) if any(x["peak_rss_kb"] for x in rs) else None,
          "mean_cpu_user_s":round(statistics.mean(x["user_s"] for x in rs),3),
          "mean_cpu_sys_s":round(statistics.mean(x["sys_s"] for x in rs),3),
        }
    json.dump(summary, open(os.path.join(OUT,"summary.json"),"w"), indent=2)
    print(json.dumps(summary, indent=2))

if __name__=="__main__":
    main()
