import sys, os, time, statistics, json, importlib.util, importlib.machinery
sys.path.insert(0, '/home/cmj/projects/mitthu/src/bin')
path='/home/cmj/projects/mitthu/src/bin/dictate-engine'
loader=importlib.machinery.SourceFileLoader('te', path)
spec=importlib.util.spec_from_loader(loader.name, loader)
eng=importlib.util.module_from_spec(spec)
loader.exec_module(eng)

def original(raw):
    t = eng.clean_whisper_text(raw)
    t = eng.run_deva2roman(t)
    t = eng.apply_replacements(t, {})
    return t.strip()

def modified(raw):
    return eng.postprocess_basic(raw, {})

examples = [
("Um, I want to go now, mmm.", "I want to go now."),
("Uh, can you send the report today?", "can you send the report today?"),
("Like, I think we should proceed.", "I think we should proceed."),
("So, basically, the plan is ready.", "basically, the plan is ready."),
("Well, I guess that works.", "I guess that works."),
("Theek hai, kal meeting hai.", "Theek hai, kal meeting hai."),
("Bhai, yeh kaam aaj kar do.", "Bhai, yeh kaam aaj kar do."),
("Nahi, main nahi aaunga kal.", "Nahi, main nahi aaunga kal."),
("Acha, toh phir kal milte hain.", "Acha, toh phir kal milte hain."),
("Haan ji, bilkul sahi hai.", "Haan ji, bilkul sahi hai."),
("I want to go to, no, I mean stay here.", "I want to go to, no, I mean stay here."),
("The price is fifty, actually sixty rupees.", "The price is fifty, actually sixty rupees."),
("Send it to John, wait, to Jane instead.", "Send it to John, wait, to Jane instead."),
("git commit -m fix bug then push origin main", "git commit -m fix bug then push origin main"),
("npm install express and run npm start", "npm install express and run npm start"),
("function calculateTotal(items) { return items.reduce(...) }", "function calculateTotal(items) { return items.reduce(...) }"),
("The API endpoint is /api/v1/users", "The API endpoint is /api/v1/users"),
("Use python script.py with flag --verbose", "Use python script.py with flag --verbose"),
("Email me at test@example.com", "Email me at test@example.com"),
("Visit https://example.com/path/to/page", "Visit https://example.com/path/to/page"),
("Open /home/user/documents/file.txt", "Open /home/user/documents/file.txt"),
("Config at ~/.config/mitthu/settings.env", "Config at ~/.config/mitthu/settings.env"),
("Amount is $1,234.56 on 2024-12-25", "Amount is $1,234.56 on 2024-12-25"),
("Price: ₹500 and €20", "Price: ₹500 and €20"),
("Meeting at 10:30 AM on Jan 5", "Meeting at 10:30 AM on Jan 5"),
("Call John at 5pm tomorrow", "Call John at 5pm tomorrow"),
("Invoice number 42 total 99.99", "Invoice number 42 total 99.99"),
("Don't do that, it's wrong", "Don't do that, it's wrong"),
("I said no, not yes", "I said no, not yes"),
("Never share your password", "Never share your password"),
("This is not correct", "This is not correct"),
("I was thinking that maybe we could schedule the meeting for next week sometime in the afternoon if everyone is available", "I was thinking that maybe we could schedule the meeting for next week sometime in the afternoon if everyone is available"),
("The thing is that we need to finish this before the deadline which is Friday", "The thing is that we need to finish this before the deadline which is Friday"),
("[music] Hello [noise] world", "Hello world"),
("(inaudible) testing one two three", "testing one two three"),
("Um, uh, hmm, ok let's go", "ok let's go"),
("git status then git diff", "git status then git diff"),
("docker build -t myapp .", "docker build -t myapp ."),
("kubectl get pods -n default", "kubectl get pods -n default"),
("SELECT * FROM users WHERE id = 1", "SELECT * FROM users WHERE id = 1"),
("Rahul and Priya are coming", "Rahul and Priya are coming"),
("Meeting with Dr. Sharma at 3pm", "Meeting with Dr. Sharma at 3pm"),
("Contact support@company.org", "Contact support@company.org"),
("Please update the README.md file", "Please update the README.md file"),
("Run tests with pytest -v", "Run tests with pytest -v"),
("The server is running on port 8080", "The server is running on port 8080"),
("Deploy to production only after review", "Deploy to production only after review"),
]
base = list(examples)
i = 0
while len(examples) < 100:
    inp, exp = base[i % len(base)]
    examples.append((inp, exp))
    i += 1

orig_lat=[]; mod_lat=[]; orig_ok=0; mod_ok=0
regressions=[]
for inp, exp in examples:
    t0=time.perf_counter(); o=original(inp); dt=(time.perf_counter()-t0)*1000; orig_lat.append(dt)
    t0=time.perf_counter(); m=modified(inp); dt2=(time.perf_counter()-t0)*1000; mod_lat.append(dt2)
    if o==exp: orig_ok+=1
    if m==exp: mod_ok+=1
    if o==exp and m!=exp:
        regressions.append({"input":inp,"expected":exp,"original":o,"modified":m})

def pct(x): return round(100.0*x/len(examples),2)
def stats(lat):
    s=sorted(lat)
    return {"avg_ms": round(statistics.mean(lat),4), "p95_ms": round(s[int(0.95*len(s))-1],4), "min_ms": round(min(lat),4), "max_ms": round(max(lat),4)}

res = {
  "total_examples": len(examples),
  "original_accuracy_pct": pct(orig_ok),
  "modified_accuracy_pct": pct(mod_ok),
  "original_correct": orig_ok,
  "modified_correct": mod_ok,
  "original_latency": stats(orig_lat),
  "modified_latency": stats(mod_lat),
  "regressions_new": regressions,
  "num_regressions": len(regressions),
}
json.dump(res, open('/home/cmj/projects/mitthu/benchmarks/text_processing_benchmark_results.json','w'), indent=2)
print(json.dumps(res, indent=2))
