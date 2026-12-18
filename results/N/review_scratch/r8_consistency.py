# N4 review: document-vs-file consistency checks (N2 rho by plant, stiff-limit counts, EMT pass flags, timestamps, literature count, undisclosed files)
import csv, json, glob, os, sys, datetime as dt, collections
RN = sys.argv[1]; BKK = dt.timedelta(hours=7)
t = lambda f: (dt.datetime.utcfromtimestamp(os.path.getmtime(f)) + BKK).strftime("%m-%d %H:%M:%S")
print("N2 rho(D11) median by plant (N1 A/B/C/D):")
for x in csv.DictReader(open(f"{RN}/N2_Model_Fidelity_Results.csv")):
    if x["design"].startswith("N1") and x["model"] in ("L", "C01", "C05", "LCL_p"): print(f"   {x['design']:24s} {x['model']:6s} rho {float(x['rho_D11']):.4f} wellposed {x['hold_n_wellposed']:>3s}/192 stable {x['hold_n_stable']:>3s}/192")
R = list(csv.DictReader(open(f"{RN}/N1_All_Runs.csv"))); W = list(csv.DictReader(open(f"{RN}/N1_wellposedness.csv")))
print(f"stiff-limit ill-posed: audit file {sum(float(x['rho_stiff']) > 1 for x in W)}/{len(W)}; all runs {sum(float(x['rho_stiff']) > 1 for x in R)}/{len(R)}; max rho_sup feasible {max(float(x['rho_sup']) for x in R if float(x['violation']) == 0):.4f}")
print("EMT coded flags:", [(x["design"][-8:], x["case"], x["classification"], "class_pass=" + x["class_pass"], "peak_dP=" + x["peak_dP"][:5]) for x in csv.DictReader(open(f"{RN}/N3_EMT_cases.csv")) if x["case"] in ("L3", "L4")])
print("dq large-signal:", [(x["design"][-8:], x["case"], x["dq_alive"], x["dq_peak_dP"][:5]) for x in csv.DictReader(open(f"{RN}/N3_dq_largesignal.csv"))])
print("timestamps (Bangkok mtime):")
for f in ["N0_Frozen_Protocol.json", "runs/N1_SF_ALL_P30A_DE_s3001.json", "N3_declaration.json", "N3_EMT_cases.csv", "N3_dq_largesignal.csv", "N3ssdc_EMT_cases.csv", "N2partial_Model_Fidelity_Results.csv", "N2probe_Model_Fidelity_Results.csv", "runs/N1PH_SF_ALL_P30A_NM-fromCMA_SSDCbest_K0_s0.json", "N1_posthoc_band_tests.json", "N1_primary_endpoint.json"]:
    print(f"   {f:55s} {t(RN + '/' + f)}")
for f in ["N0_pilot.py", "N1_analyze.py", "N1_run.py", "N1_objective.py", "N3_run.py", "N3_dq_largesignal.py", "N1_posthoc_band.py", "N1_nm.py", "N1_verify.py"]:
    print(f"   src/{f:51s} {t(RN + '/../../src/' + f)}")
r = json.load(open(f"{RN}/runs/N1_SF_ALL_P30A_DE_s3001.json")); s = dt.datetime.utcfromtimestamp(os.path.getmtime(f"{RN}/runs/N1_SF_ALL_P30A_DE_s3001.json")) + BKK - dt.timedelta(seconds=r["wall_s"] + r.get("post_wall_s", 0))
print("first run start (end - wall):", s.strftime("%m-%d %H:%M:%S"))
L = list(csv.DictReader(open(f"{RN}/N3_Verified_Literature_Matrix.csv"))); print("literature matrix:", len(L), collections.Counter(x["phase_added"] for x in L), collections.Counter(x["verification_status"][:20] for x in L))
docs = " ".join(open(f).read() for f in glob.glob(f"{RN}/../../docs/N/*.md")); print("N2probe mentioned in docs:", "probe" in docs, "| N3ssdc in change log:", "N3ssdc" in open(f"{RN}/../../docs/N/N0_Change_Log.md").read())
