"""Independently check the saved Phase 2 tables. Run after all nine cohorts and check_outliers."""
import csv
import json
import math
from pathlib import Path
from statistics import median, quantiles

ROOT = Path(__file__).resolve().parents[1] / "sims" / "results"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def same(a, b, label):
    check(math.isclose(a, b, abs_tol=1e-7), f"{label}: {a} != {b}")


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf8"))


def check_noise():
    """Verify matched evidence against credits from the archived executable."""
    base = ROOT.parents[1]/"docs/verification"
    screen = read("alignment_window")
    archive = json.loads((base/"prior_alignment_window.json").read_text(encoding="utf8"))
    for case, prior in zip(screen["cases"],archive["cases"],strict=True):
        for field in ("rho","fraction"):
            same(case[field],prior[field],field)
        for day, row in case["accepted_by_day"].items():
            same(row["previous"],prior["accepted_by_day"][day]["current"],day)
            check(row["current_strong"]<=row["previous_strong"]<=row["previous"],day)
            check(row["current_strong"]<=row["current"]<=row["previous"],day)
    def table(path):
        with path.open(encoding="utf8",newline="") as f:
            return list(csv.DictReader(f))
    for study, start in (("noise",17000),("noise_holdout",18000),("screen",None)):
        idx = "index" if start is None else "seed"
        name = "screen_replays" if start is None else study+"_repairs"
        original = table(base/(study+"_baseline.csv"))
        revised = table(ROOT/(name+".csv"))
        seen = set()
        increases, reductions = 0, 0
        for old, row in zip(original,revised,strict=True):
            key = int(row[idx]),float(row["rho"]),float(row["effect"])
            for field in (idx,"rho","effect","actual_kwh"):
                same(float(old[field]),float(row[field]),key)
            check(key not in seen,key)
            seen.add(key)
            before, after, truth = (float(row[k]) for k in ("previous_kwh","credit_kwh","actual_kwh"))
            same(before,float(old["credit_kwh"]),key)
            check(all(math.isfinite(v) and v>=0 for v in [before,after,truth]),key)
            if key[2]==0:
                same(truth,0.,key)
            check(max(0.,after-truth)<=max(0.,before-truth)+1e-7,("increased excess",key))
            increases += after>before+1e-7
            reductions += after<before-1e-7
        if start is None:
            for case in screen["cases"]:
                if case["fraction"]!=0:
                    continue
                nulls = [r for r in revised if float(r["effect"])==0 and float(r["rho"])==case["rho"]]
                same(len(nulls),case["accepted_by_day"]["20"]["previous"],"null coverage")
                same(sum(float(x["credit_kwh"])>0 for x in nulls),
                     case["accepted_by_day"]["20"]["current"],"null decision versus settlement")
        else:
            check(seen=={(seed,rho,drop) for seed in range(start,start+240)
                        for rho in (0.,.5) for drop in (0.,.005,.01,.015,.035,.055)},study)
        print("PASS:",name,len(seen),"paired settlements, no larger excess,",increases,
              "credited more,",reductions,"credited less")


    # Every changed work order in the untouched group has a day-level trace.
    changed = {(int(r["seed"]),float(r["rho"]),float(r["effect"])):r
               for r in table(ROOT/"noise_holdout_repairs.csv")
               if abs(float(r["credit_kwh"])-float(r["previous_kwh"]))>1e-7}
    traces = read("noise_evidence")
    for row in traces["changed"]:
        key = row["seed"],row["rho"],row["effect"]
        case = changed.pop(key)
        same(float(case["credit_kwh"]),row["revised_kwh"],key)
        same(float(case["previous_kwh"]),row["previous_kwh"],key)
        same(float(case["actual_kwh"]),row["actual_kwh"],key)
        days = row["checks"]
        check([d["day"] for d in days]==list(range(1,21)),key)
        amounts = [d["posted_total"] for d in days]
        check(amounts==sorted(amounts),key)
        same(amounts[-1],row["revised_kwh"],key)
        if row["releases"]:
            same(sum(r["kwh_saved"] for r in row["releases"]),
                 row["revised_kwh"]-row["previous_kwh"],key)
            for release in row["releases"]:
                proof = release["evidence"]
                check(0<proof["release_fraction"]<=1 and proof["reconciliation_lag"]<=0,key)
                check(proof["reconciliation_day"]==36 and proof["third_block_drop_kw"]>0,key)
                check(days[17]["posted_total"]<=proof["reconciliation_limit_kw"]*
                      proof["reconciliation_hours"]+1e-7,key)
        else:
            check(row["revised_kwh"] < row["previous_kwh"],key)
    check(not changed,"missing holdout replay")
    print("PASS: holdout traces agree with signed changes and cumulative limits")


def check_matched():
    """Compare to the immediately preceding release, separate from older studies."""
    frozen = ROOT.parents[1]/"docs/verification/matched"

    def table(file):
        with file.open(encoding="utf8", newline="") as f:
            return list(csv.DictReader(f))

    # The original screen’s archived comparison goes back two releases.
    check(read("alignment_window")==json.loads((frozen/"alignment_window.json").read_text(
        encoding="utf8")), "power-only decision counts changed")
    for name in ("noise_repairs.csv","noise_holdout_repairs.csv","screen_replays.csv"):
        check(table(frozen/name)==table(ROOT/name),("power-only change",name))

    delta = {}
    for r in table(frozen/"screen_replays.csv"):
        truth, old, now = (float(r[k]) for k in ("actual_kwh","previous_kwh","credit_kwh"))
        if float(r["rho"])==.5 and abs(now-old)>1e-7:
            delta[(r["index"],r["effect"])] = truth,old,now
    changed = table(ROOT/"correlated_attribution.csv")
    selected = set()
    for r in changed:
        key = r["index"],r["effect"]
        truth,old,now = delta.pop(key)
        for k,v in (("truth_kwh",truth),("old_kwh",old),("protected_kwh",now),
                    ("shortfall_change",max(0.,truth-now)-max(0.,truth-old)),
                    ("excess_change",max(0.,now-truth)-max(0.,old-truth))):
            same(float(r[k]),v,key)
        if now<old:
            selected.add(key)
    check(not delta and len(selected)==98 and len(changed)==101,"historic coverage")
    total = sum(float(r["shortfall_change"]) for r in changed)
    same(round(total,2),1898.16,"historical change")
    alternatives = read("power_only_alternatives")
    nulls = [r for r in alternatives if r["effect"]==0]
    check(len(nulls)==9 and all(r["n"]==10000 for r in nulls),"insufficient null screens")
    for field in ("relaxed_indices","extended_indices"):
        check(any(r[field] for r in nulls),("missing evidence against relaxation",field))
        for r in alternatives:
            check(all(0<=i<r["n"] for i in r[field]),field)
            if r["effect"]>0:
                check(all((str(i),str(r["effect"])) in selected for i in r[field]),field)
    print("PASS: archived power-only replays unchanged. Historic shortfall change",round(total,2),"kWh")

    for name,first,scales in (("production",19000,((.0003,0.),(.01,.5))),
                              ("production_holdout",20000,((.0003,.5),(.003,.5),(.01,.8))),
                              ("production_shocks",None,())):
        prior = table(frozen.parent/"persistence"/(name+("_repairs" if first else "")+".csv"))
        rows = table(ROOT/(name+("_repairs" if first else "")+".csv"))
        if first:
            expected = {(seed,duty,sd,rho,effect) for seed in range(first,first+80)
                        for duty in ("higher","lower","same_mix","out_of_range") for sd,rho in scales
                        for effect in (0.,.005,.01,.015) if duty!="out_of_range" or effect==0}
            fields = ("seed","duty","sd","rho","effect")
        else:
            expected = {(i,e,str(sd)) for i,e in selected for sd in (.0003,.01)}
            fields = ("index","effect","sd")
        for row,old in zip(rows,prior,strict=True):
            key = tuple(row[k] for k in fields)
            check(key==tuple(old[k] for k in fields),key)
            expected.remove((int(key[0]),key[1],*map(float,key[2:])) if first else key)
            truth,before,after = (float(row[k]) for k in ("actual_kwh","previous_kwh","credit_kwh"))
            same(truth,float(old["actual_kwh"]),key)
            same(before,float(old["credit_kwh"]),key)
            check(all(math.isfinite(v) and v>=0 for v in (truth,before,after)),key)
            check(max(0.,after-truth)<=max(0.,before-truth)+1e-7,("added excess",key))
            if float(row["effect"])==0:
                same(truth,0.,key)
                same(after,0.,key)
            # No accepted positive case may rely on an unreplicated raw drop.
            if first:
                check(row["fitted"]=="1" and old["fitted"]=="1",key)
                same(int(row["replicated"]),int(after>0),key)
                same(int(row["rows"]),20*int(after>0),key)
        check(not expected,("incomplete comparison",name))
        print("PASS:",name,len(rows),"paired histories, no larger excess or false payment")
        for sd in sorted({float(r["sd"]) for r in rows}):
            group = [r for r in rows if float(r["sd"])==sd]
            for field in ("previous_kwh","credit_kwh"):
                errors = [float(r[field])-float(r["actual_kwh"]) for r in group]
                print(" ",sd,field,"paid",sum(float(r[field])>0 for r in group),
                      "excess",round(sum(max(0,v) for v in errors),2),
                      "shortfall",round(sum(max(0,-v) for v in errors),2))


def check_uncertainty():
    """Do not allow a lower aggregate to hide any increase on one order."""
    base = ROOT.parents[1]/"docs/verification/uncertainty"

    def table(path):
        with path.open(encoding="utf8", newline="") as f:
            return list(csv.DictReader(f))

    def compare_rows(old, now, fields, columns):
        seen = set()
        for a,b in zip(old,now,strict=True):
            key = tuple(a[k] for k in fields)
            check(key not in seen and key==tuple(b[k] for k in fields),key)
            seen.add(key)
            previous = float(a["credit_kwh"])
            truth = float(a["actual_kwh"])
            same(previous,float(b["previous_kwh"]),key)
            same(truth,float(b["actual_kwh"]),key)
            for field in columns:
                previous = float(a[field])
                current = float(b[field])
                check(all(math.isfinite(v) and v>=0 for v in (previous,truth,current)),key)
                check(max(0.,current-truth)<=max(0.,previous-truth)+1e-7,
                      ("more excess",key,field))

    def summarize(rows, total, field):
        credit = [float(r[field]) for r in rows]
        truth = [float(r["actual_kwh"]) for r in rows]
        excess = [max(0.,v-t) for v,t in zip(credit,truth,strict=True)]
        print(" ",field,"paid",sum(v>0 for v in credit),"false",
              sum(v>0 and t==0 for v,t in zip(credit,truth,strict=True)),
              "over",sum(x>1e-7 for x in excess),"excess",round(sum(excess),4),
              "shortfall",round(total-sum(credit)+sum(excess),4))

    for name in ("stress","stress_holdout","stress_fresh"):
        totals = read("uncertainty_"+name)
        rows = table(ROOT/("uncertainty_"+name+".csv"))
        compare_rows(table(base.parent/"persistence"/("uncertainty_"+name+".csv")),rows,
                     ("rho","duty","sd","effect","index"),("credit_kwh",))
        groups = {(r["rho"],r["duty"],r["sd"],r["effect"]):r for r in totals}
        check(len(groups)==len(totals)==48,name)
        for r in rows:
            k = float(r["rho"]),r["duty"],float(r["sd"]),float(r["effect"])
            check(0<=int(r["index"])<groups[k]["n"],k)
            groups[k]["eligible"] -= 1
            if not k[-1]:
                same(float(r["actual_kwh"]),0,k)
        for rho in (0.,.5,.8,.95):
            for duty in ("low","high","mixed"):
                for sd,effect in ((.01,0.),(.01,.005),(.01,.015),(.003,.01)):
                    g = groups[rho,duty,sd,effect]
                    same(g["n"],500 if effect else 10000,name)
                    same(g["eligible"],0,"all candidate orders accounted for")
                    check((g["actual_kwh"]>0)==bool(effect),name)
        print("PASS:",name,sum(r["n"] for r in totals),"screens,",len(rows),
              "candidate pairs, no larger individual excess")
        for field in ("previous_kwh","credit_kwh"):
            summarize(rows,sum(g["actual_kwh"] for g in totals),field)

    rows = table(ROOT/"meter_drift.csv")
    check(len(rows)==640,"drift coverage")
    compare_rows(table(base.parent/"persistence/meter_drift.csv"),rows,("seed","apparent_kw","bias_kw"),
                 ("credit_kwh","unconfigured_kwh"))
    observed = {}
    for r in rows:
        key = (int(r["seed"]),float(r["apparent_kw"]))
        truth = (key[1]+float(r["bias_kw"]))*280
        same(float(r["actual_kwh"]),truth,key)
        amount = float(r["credit_kwh"])
        same(observed.setdefault(key,amount),amount,key)
        check(amount<=max(0.,key[1]-.10)*280+1e-7,key)
    check(len(observed)==240,"missing drift pair")
    print("PASS: 640 bias scenarios, identical observations yield identical amounts")
    for field in ("previous_kwh","unconfigured_kwh","credit_kwh"):
        summarize(rows,sum(float(r["actual_kwh"]) for r in rows),field)

    attr = table(base/"correlated_attribution.csv")
    check(attr==table(ROOT/"correlated_attribution.csv"),"historical amounts changed")
    studies = table(ROOT/"measurement_history.csv")
    source = {(r["index"],r["effect"]) for r in attr if float(r["old_kwh"])>float(r["protected_kwh"])}
    for r in studies:
        source.remove((r["index"],r["effect"]))
        check(float(r["adjusted_se_kw"])>=float(r["independent_se_kw"])-1e-9,r)
        for size,field in ((18,"pre_effective"),(20,"post_effective")):
            rho = max(0.,float(r["lag_one"]))
            weight = sum(rho**abs(i-j) for i in range(size) for j in range(size))
            same(float(r[field]),size*size/weight,field)
    check(not source and len(studies)==98,"measurement history")
    print("PASS: 98 historical uncertainty estimates and unchanged attribution")


def check_persistence():
    """Compare every revised amount against the last version on identical inputs."""
    base = ROOT.parents[1]/"docs/verification/persistence"

    def table(file):
        with file.open(encoding="utf8",newline="") as f:
            return list(csv.DictReader(f))

    def identity(r):
        return int(r["seed"]),float(r["rho"]),r["duty"],float(r["effect"]),int(r["index"])

    expected = {}
    extended = set()
    for suffix,seed in (("",20261224),("_holdout",20261225),("_fresh",20270103)):
        for row in table(ROOT/("uncertainty_stress"+suffix+".csv")):
            key = identity(dict(row,seed=seed))
            if seed!=20270103 and float(row["sd"])==.01:
                extended.add(key)
            if float(row["effect"])==0.:
                same(float(row["credit_kwh"]),0.,key)
            if abs(float(row["credit_kwh"])-float(row["previous_kwh"]))>1e-7:
                expected[key]=row
    nulls=0
    for t in table(ROOT/"payment_changes.csv"):
        key=identity(t)
        row=expected.pop(key)
        for k in ("previous_kwh","credit_kwh","actual_kwh"):
            same(float(t[k]),float(row[k]),key)
        a,b,truth=(float(t[k]) for k in ("previous_kwh","credit_kwh","actual_kwh"))
        check(b<=a and t["reason"]=="persistent",key)
        same(float(t["excess_change"]),max(0.,b-truth)-max(0.,a-truth),key)
        same(float(t["missed_change"]),max(0.,truth-b)-max(0.,truth-a),key)
        ratio=float(t["fraction_step"])/float(t["fraction_rms"])
        same(float(t["movement_ratio"]),ratio,key)
        check(ratio<=4+1e-7,key)
        if truth==0 and key[0]!=20270103:
            nulls+=1
    check(not expected and nulls==11,"untraced changes")
    print("PASS: all short-history changes traced, 11 previous false payments now zero")
    for name,filename in (("history","repair_history.csv"),("extended","extended.csv")):
        old=table(base/(name+".csv"))
        now=table(ROOT/filename)
        keys = extended.copy() if name=="extended" else {
            (s,rho,e) for s in range(31000,31160) for rho in (0.,.5,.8,.95) for e in (0.,.005,.015)}
        def order(r):
            if name=="extended":
                return identity(r)
            return (int(r["seed"]),float(r["rho"]),float(r["effect"]))
        for a,b in zip(old,now,strict=True):
            key=order(a)
            check(key==order(b),key)
            keys.remove(key)
            truth=float(a["actual_kwh"])
            same(truth,float(b["actual_kwh"]),key)
            before,after=float(a["credit_kwh"]),float(b["credit_kwh"])
            same(before,float(b["previous_kwh"]),key)
            same(float(a["day20_kwh"]),float(b["previous_day20"]),key)
            check(all(math.isfinite(v) and v>=0 for v in (before,after,truth)),key)
            check(float(b["day20_kwh"])<=float(a["day20_kwh"])+1e-7,key)
            check(max(0.,after-truth)<=max(0.,before-truth)+1e-7,("larger excess",key))
            if not float(b["effect"]):
                same(truth,0.,key)
                same(after,0.,key)
            if int(b["deferred"]):
                check(0<int(b["rows"])<=120 and after>0 and float(b["day20_kwh"])==0.,key)
        check(not keys,name)
        print("PASS:",name,len(now),"paired 120-day comparisons, no increased individual excess")
        for effect in (0.,.005,.015):
            g=[r for r in now if float(r["effect"])==effect]
            for col in ("previous_kwh","credit_kwh"):
                errors=[float(r[col])-float(r["actual_kwh"]) for r in g]
                print(" ",effect,col,"paid",sum(float(r[col])>0 for r in g),
                      "excess",round(sum(max(0.,v) for v in errors),3),
                      "shortfall",round(sum(max(0.,-v) for v in errors),3))


def check_paired():
    """Rebuild the signed comparison directly from frozen and current totals."""
    with (ROOT.parents[1] / "docs/verification/matched/factory.csv").open(encoding="utf8", newline="") as f:
        original = {(int(r["seed"]), r["case"]): r for r in csv.DictReader(f)}
    with (ROOT / "paired.csv").open(encoding="utf8", newline="") as f:
        details = {(int(r["seed"]), r["case"]): r for r in csv.DictReader(f)}
    summary = read("paired")
    check(len(original) == 1080 and len(details) == 720, "paired coverage")
    results = {"previous": [], "prior_check": [], "regression": [], "prior_holdout": [], "prior_duration": [], "fresh": []}
    for name in ("sim_b", "sim_b_2000", "sim_b_3000", "sim_b_7000", "sim_b_8000", "sim_b_9000", "sim_b_10000", "sim_b_11000", "sim_b_15000"):
        for row in read(name)["factories"]:
            key = row["seed"], row["case"]
            old = original.pop(key)
            same(row["production_fits"],0,("unexpected production-linked factory order",key))
            for k in ("true_kwh", "cf_post_kwh", "comp_true_kwh", "staff_actions", "acknowledgements",
                      "alerts", "idle_cards", "acted", "units_ratio"):
                same(float(old[k]), row[k], (key, k))
            if row["case"] == "control":
                same(float(old["ledger_kwh"]), 0, key)
                continue
            rec = details.pop(key)
            same(row["comp_ledger_kwh"], float(old["comp_ledger_kwh"]), key)
            transfer = row["by_cause"].get("repair",0.)-float(old["repair"])
            same(transfer, float(rec["repair_transfer_kwh"]), key)
            if abs(transfer) > 1e-7:
                same(transfer, float(old["alignment_fix"])-row["by_cause"]["alignment_fix"], key)
            same(row["ledger_kwh"]-float(old["ledger_kwh"]),
                 sum(row["by_cause"].get(k,0.)-float(old[k]) for k in ("after_shift","alignment_fix","repair")), key)
            for k in ("after_shift", "alignment_fix", "break_idle"):
                truth = row["process_true_kwh"][k]
                same(float(old[k])-truth, float(rec[f"before_{k}_bias_kwh"]), (key,k))
                same(row["by_cause"].get(k,0.)-truth, float(rec[f"after_{k}_bias_kwh"]), (key,k))
            check(row["shorter_caps"]+row["longer_caps"] <= row["supported_stops"], key)
            for version, data in (("before", old), ("after", row)):
                e = float(data["ledger_kwh"]) - row["true_kwh"]
                b = float(data["comp_ledger_kwh"]) - row["comp_true_kwh"]
                same(e, float(rec[version + "_error_kwh"]), key)
                same(100*e/row["true_kwh"], float(rec[version + "_error_pct"]), key)
                same(b, float(rec[version + "_compressor_bias_kwh"]), key)
            results[{"sim_b_7000": "prior_check", "sim_b_8000": "prior_check", "sim_b_9000": "regression", "sim_b_10000": "prior_holdout", "sim_b_11000": "prior_duration", "sim_b_15000": "fresh"}.get(name, "previous")].append(rec)
    check(not original and not details, "unmatched cases")
    results["historical_cases"] = results["previous"] + results["prior_check"] + results["regression"] + results["prior_holdout"] + results["prior_duration"]
    results["all"] = results["historical_cases"] + results["fresh"]
    results["original_over"] = [r for r in results["previous"] if float(r["before_error_kwh"]) > 0]
    check(len(results["original_over"]) == 22, "archived starting count")
    with (ROOT / "original_over.csv").open(encoding="utf8", newline="") as f:
        extracted = list(csv.DictReader(f))
    check(sorted(extracted, key=lambda r: (r["seed"],r["case"])) ==
          sorted(results["original_over"], key=lambda r: (r["seed"],r["case"])), "22-case register")
    historical = ROOT.parents[1] / "docs/verification/matched/paired.csv"
    with historical.open(encoding="utf8",newline="") as f:
        legacy = {(int(x["seed"]),x["case"]):x for x in csv.DictReader(f)}
    with (ROOT / "threshold_review.csv").open(encoding="utf8",newline="") as f:
        review = {(int(x["seed"]),x["case"]):x for x in csv.DictReader(f)}
    check(len(review)==720, "three-release review")
    for r in results["all"]:
        k = int(r["seed"]),r["case"]
        for metric in ("error_pct","error_kwh","after_shift_bias_kwh","alignment_fix_bias_kwh","compressor_bias_kwh"):
            same(float(legacy[k]["before_"+metric]), float(review[k]["historical_"+metric]), k)
            same(float(legacy[k]["after_"+metric]), float(review[k]["before_"+metric]), k)
            for prefix in ("before_", "after_"):
                same(float(review[k][prefix+metric]), float(r[prefix+metric]), k)
    original = [r for (seed,case),r in review.items() if seed<4000]
    for version,count,amount in (("historical",3,278.9),("before",3,278.9)):
        same(sum(float(r[version+"_error_pct"])>1 for r in original),count,version)
        same(round(sum(max(0.,float(r[version+"_error_kwh"])) for r in original),1),amount,version)
    check(len(legacy) == 720, "historical coverage")
    for k, r in review.items():
        if k[0] in (2015,7015):
            check(float(r["after_after_shift_bias_kwh"]) <= float(r["before_after_shift_bias_kwh"])+1e-7 and
                  float(r["before_after_shift_bias_kwh"]) <= float(r["historical_after_shift_bias_kwh"])+1e-7,
                  f"unresolved upper tail {k}")
    for scope, records in results.items():
        same(len(records), summary[scope]["n"], scope)
        if scope != "original_over":
            grouped = summary[scope]["paired_intervals"]
            same(grouped["seeds"] * 2, len(records), scope)
            for key, name in (("mean_error_pct", "mean_error_pp"), ("mean_abs_pct","mean_abs_error_pp"),
                              ("mean_error_kwh", "mean_error_kwh"), ("over_count", "over_rate_pp")):
                change = summary[scope]["after"][key]-summary[scope]["before"][key]
                same(grouped[name]["change"], change * (100/len(records) if key == "over_count" else 1.), name)
        for version in ("before", "after"):
            s = summary[scope][version]
            errors = [float(r[version + "_error_pct"]) for r in records]
            biases = [float(r[version + "_compressor_bias_kwh"]) for r in records]
            same(min(errors), s["min_signed_pct"], scope)
            same(sum(errors)/len(records), s["mean_error_pct"], scope)
            kwh = [float(r[version + "_error_kwh"]) for r in records]
            same(sum(kwh)/len(records), s["mean_error_kwh"], scope)
            same(sum(abs(e) for e in kwh)/len(records), s["mae_kwh"], scope)
            same(sum(max(0., e) for e in kwh), s["total_over_kwh"], scope)
            same(sum(max(0., -e) for e in kwh), s["total_under_kwh"], scope)
            same(sum(e > 0 for e in errors), s["over_count"], scope)
            same(sum(e > 1 for e in errors), s["over_1pct"], scope)
            same(sum(e > 2 for e in errors), s["over_2pct"], scope)
            same(max(0, max(errors)), s["max_over"], scope)
            same(quantiles(list(map(abs, errors)), n=10, method="inclusive")[8], s["p90"], scope)
            same(sum(biases)/len(records), s["compressor_bias_kwh"], scope)
            same(sum(map(abs, biases))/len(records), s["compressor_mae_kwh"], scope)
            for cause in ("alignment_fix", "after_shift"):
                offsets = [float(r[version+"_"+cause+"_bias_kwh"]) for r in records]
                same(sum(map(abs,offsets))/len(records), s[cause+"_mae_kwh"], scope)
                same(sum(max(0.,x) for x in offsets), s[cause+"_excess_kwh"], scope)
                same(sum(max(0.,-x) for x in offsets), s[cause+"_shortfall_kwh"], scope)
    # Verify gross over-credit per case before pooling errors. Check each
    # direction separately so offsets cannot hide a shift into excess.
    for rec in results["all"]:
        key = rec["seed"], rec["case"]
        for label in ("after_shift_bias_kwh", "alignment_fix_bias_kwh", "error_kwh"):
            check(max(0.,float(rec["after_"+label])) <= max(0.,float(rec["before_"+label]))+1e-6,
                  f"larger over-credit {label} {key}")
    for scope in ("historical_cases", "fresh", "all"):
        old, new = (summary[scope][tag] for tag in ("before", "after"))
        for k in ("over_1pct", "over_count", "max_over", "total_over_kwh"):
            check(new[k] <= old[k]+1e-7, f"{scope} increased {k}")
    print("PASS: 1080 matched runs, 720 signed comparisons, no increase in factory or shift subtotal excess")
    commissioning = read("commissioning")
    import statistics
    records = commissioning["observations"]
    seen = set(int(x["seed"]) for x in results["all"])
    seeds = {x["seed"] for x in records}
    check(len(seeds)==len(records)==40 and not (seeds & seen), "commissioning seed overlap")
    drops = [1-x["after_kw"]/x["before_kw"] for x in records]
    blower = next(a for a in json.loads((ROOT.parents[1]/"config/site.example.json").read_text(
        encoding="utf8"))["assets"] if a["id"]=="B1")
    ref = blower["alignment_reference"]
    same(len(seeds), ref["repairs"], "reference sample size")
    same(round(statistics.mean(drops), 6), ref["fraction"], "reference mean")
    same(round(statistics.stdev(drops), 6), ref["sd"], "reference spread")
    print("PASS: independent commissioning seeds and meter-derived alignment profile")
    profile = json.loads((ROOT.parents[1]/"kaan/demo_overruns.json").read_text(encoding="utf8"))
    from collections import Counter
    counts = Counter(str(t) for r in records for t in r["completed_min"])
    check(counts==profile["minutes"]==commissioning["profile"]["durations"], "duration profile")
    site = json.loads((ROOT.parents[1]/"config/site.example.json").read_text(encoding="utf8"))
    check(site["overrun_profile"] == dict(profile, allow_restoration=True), "site duration profile")
    with (ROOT.parents[1]/"docs/verification/matched/repairs.csv").open(encoding="utf8", newline="") as f:
        baseline = {(int(r["seed"]),float(r["fraction"])):r for r in csv.DictReader(f)}
    check(len(baseline)==1440, "incomplete repair archive")
    tiny = read("alignment_small")
    check([(r["first_seed"],r["fraction"]) for r in tiny] ==
          [(start,drop) for start in (13000,14000,16000) for drop in (.005,.01)], "small-effect coverage")
    for study, first in (("alignment_sensitivity",13000), ("alignment_holdout",14000),
                         ("alignment_fresh",16000)):
        stress = read(study)
        check([case["fraction"] for case in stress] == [0.,.015,.035,.055], "alignment stress coverage")
        for case in stress + [r for r in tiny if r["first_seed"] == first]:
            same(case["n"],80,"alignment stress sample size")
            same(case["first_seed"],first,"stress cohort")
            check(len(case["errors_kwh"]) == len(case["actual_kwh"]) == 80, study)
            check(case["columns"] == ["previous","local","with_reference"], study)
            for flag, values in zip(case["columns"], zip(*case["errors_kwh"])):
                row = case[flag]
                same(sum(e>1e-7 for e in values),row["over"],flag)
                same(sum(x+y>1e-7 for x,y in zip(case["actual_kwh"],values)),row["credited"],flag)
                same(statistics.mean(max(0.,e) for e in values),row["mean_excess_kwh"],flag)
                same(statistics.mean(max(0.,-e) for e in values),row["mean_shortfall_kwh"],flag)
                same(statistics.mean(map(abs,values)),row["mae_kwh"],flag)
            for seed, (before, local, after), truth in zip(range(first,first+80), case["errors_kwh"],case["actual_kwh"]):
                key = seed, case["fraction"]
                old = baseline.pop(key)
                same(float(old["actual_kwh"]),truth,key)
                same(float(old["previous_kwh"]),truth+before,key)
                check(max(0.,after)<=max(0.,before)+1e-7,(key,"greater excess"))
                if key == (14070,0.):
                    same(before,0.,key)
                    same(after,0.,key)
            if case["fraction"] == 0:
                print(study, "ineffective work orders credited (before, after)",
                      case["previous"]["over"], case["with_reference"]["over"])
    check(not baseline,"unmatched repair history")
    print("PASS: 1440 repair comparisons including 240 ineffective actions and independent input profiles")
    for seed in [1010,1026,2002,2015,2017,2038,3023,3029,7015,9026,9032,9034]:
        trace = json.loads((ROOT.parents[1]/f"docs/verification/case_{seed}.json").read_text(encoding="utf8"))
        record = next(r for r in results["all"] if int(r["seed"]) == seed and r["case"] == trace["case"])
        same(trace["ledger_error_pct"], float(record["after_error_pct"]), seed)
        same(trace["alignment_error_kwh"], float(record["after_alignment_fix_bias_kwh"]), seed)
        same(trace["shift_error_kwh"], float(record["after_after_shift_bias_kwh"]), seed)
        check(any("confirmed_day" in row for row in trace["repairs"]), "missing confirmation trace")
        for stop in trace["stop_evidence"]:
            check(14*1440 <= stop["meter_saw_stop"] < 42*1440, "trace outside study window")
            if "duration_ceiling_min" in stop:
                elapsed = stop["meter_saw_stop"] - stop["alert_raised"] + 2
                survivors = [int(t)-elapsed for t,n in counts.items() if int(t)>elapsed for _ in range(n)]
                same(statistics.mean(survivors),stop["duration_ceiling_min"],"independent duration ceiling")
                same(len(survivors),stop["profile_survivors"],"conditional count")
                same(min(stop["before_ceiling_min"], stop["duration_ceiling_min"]),stop["adjusted_min"],"cap")
    print("PASS: 12 case replays and independent stop duration checks")
    changes = {(int(r["seed"]),r["case"]):
               float(r["after_after_shift_bias_kwh"])-float(r["before_after_shift_bias_kwh"])
               for r in results["all"]}
    changed = {k:v for k,v in changes.items() if abs(v)>1e-6}
    with (ROOT.parents[1]/"docs/verification/archived_stops.csv").open(encoding="utf8",newline="") as f:
        archived_stops = {(int(r["seed"]),r["case"],r["asset"],int(r["meter_saw_stop"])):r
                          for r in csv.DictReader(f)}
    for row in read("duration_recovery"):
        key = row["seed"], row["case"]
        delta = 0.
        for stop in row["changes"]:
            elapsed = stop["meter_saw_stop"] - stop["alert_raised"] + 2
            survivors = [int(t)-elapsed for t,n in counts.items() if int(t)>elapsed for _ in range(n)]
            same(len(survivors),stop["profile_survivors"],key)
            check(len(survivors)>=30 and stop["samples"]>=8, key)
            check(elapsed < stop["typical_total_min"] <= stop["median_total_min"],key)
            check(stop["local_p90_min"] <= 2*stop["median_total_min"], key)
            point, before = stop["remaining_point_min"], stop["before_restore_min"]
            se, independent = stop["sample_se_min"], statistics.mean(survivors)
            same(independent,stop["profile_mean_min"],key)
            check(point < independent <= stop["local_p90_min"]-elapsed, key)
            combined = math.sqrt(se**2 + statistics.variance(survivors)/len(survivors))
            same(combined, stop["combined_se_min"], key)
            restore = min(se, point-before, max(0.,independent-point-2.5*combined))
            same(restore,stop["restored_min"],key)
            same(before+restore,stop["adjusted_min"],key)
            same(min(round(before),stop["minutes"]),stop["previous_minutes"],key)
            check(stop["minutes"]<=round(stop["adjusted_min"]),key)
            kw = stop.get("reference_kw",stop["kw"])
            previous = archived_stops[(*key,stop["asset"],stop["meter_saw_stop"])]
            same(float(previous["minutes"]),stop["previous_minutes"],key)
            same(float(previous["kwh"]),stop["previous_kwh"],key)
            # Exported kW has six decimals, while kWh has nine.
            for prefix in ("previous_", ""):
                minutes = stop[prefix+"minutes"]
                check(abs(kw*minutes/60-stop[prefix+"kwh"]) <= 5e-7*minutes/60+1e-9,key)
            delta += stop["kwh"]-stop["previous_kwh"]
        same(delta,changed.pop(key),key)
    check(not changed, "missing duration recovery evidence")
    print("PASS: archived rows, reference, bounds and minutes for every changed duration subtotal")
    events = [s for run in read("duration_recovery") for s in run["changes"]
              if s["previous_minutes"] != s["minutes"]]
    for flag in ("previous_kwh","kwh"):
        errors = [s[flag]-s["unassisted_kwh"] for s in events]
        print(len(events), "changed stops",flag,"excess",round(sum(max(0.,e) for e in errors),3),
              "shortfall",round(sum(max(0.,-e) for e in errors),3))
    screen = read("alignment_window")
    check(screen["paired_histories"] == 10000, "screen sample size")
    check([(r["rho"],r["fraction"]) for r in screen["cases"]] ==
          [(rho,drop) for rho in (0.,.5) for drop in (0.,.005,.01,.015,.035,.055)], "screen coverage")
    for r in screen["cases"]:
        decisions = r["accepted_by_day"]
        for flag in ("previous","current"):
            seq = [decisions[str(day)][flag] for day in (9,14,18,20)]
            check(0<=min(seq) and max(seq)<=10000 and seq==sorted(seq), "non-cumulative screen")
        check(all(x["current"]<=x["previous"] for x in decisions.values()), "increased confirmations")
    print("PASS: full-window decision counts, independent and persistent daily noise")
    model = read("duration_sampling")
    same(model["histories"],5000,"sampling history count")
    check([(r["size"],r["scale"]) for r in model["cases"]] ==
          [(s,k) for s in (20,50) for k in (.75,1.,1.25)], "sampling coverage")
    for row in model["cases"]:
        times = [max(1,round(int(t)*row["scale"])) for t,n in counts.items() for _ in range(n)]
        expected = statistics.mean(t for t in times if t>model["elapsed"])-model["elapsed"]
        same(expected,row["target"],"conditional mean")
        same(len(row["minutes"]),row["changed"],"duration changes")
        check(all(a<b for a,b in row["minutes"]), "unexpected duration decrease")
        for col,flag in enumerate(("previous","current")):
            same(sum(max(0.,x[col]-expected) for x in row["minutes"]),row[flag]["excess"],flag)
            same(sum(max(0.,expected-x[col]) for x in row["minutes"]),row[flag]["shortfall"],flag)
    print("PASS: sampling comparisons include mismatched duration profiles")
    history = json.loads((ROOT.parents[1]/"docs/verification/repair_14070.json").read_text(encoding="utf8"))
    check(history["seed"]==14070 and history["posted"]==0., "ineffective action replay")
    pre = history["pre_kw"]
    check([r["day"] for r in history["checks"]] == list(range(5,19)), "missing decision day")
    for item in history["checks"]:
        day = item["day"]
        post = history["post_kw"][:day]
        delta = statistics.mean(pre)-statistics.mean(post)
        same(delta,item["drop_kw"],day)
        v,w = statistics.variance(pre),statistics.variance(post)
        same(delta/math.sqrt(v/len(pre)+w/day),item["original_ratio"],day)
        same(delta/math.sqrt(v/len(pre)+(max(v,w) if day<10 else w)/day),item["adjusted_ratio"],day)
        check(not item["limited"] and not item["confirmed"], ("incorrect confirmation",day))
    print("PASS: daily evidence for work order 14070")




def main():
    seen = set()
    failed = {}
    for filename, seed in [("sim_b", 1000), ("sim_b_2000", 2000), ("sim_b_3000", 3000), ("sim_b_7000", 7000), ("sim_b_8000", 8000), ("sim_b_9000", 9000), ("sim_b_10000", 10000), ("sim_b_11000", 11000), ("sim_b_15000", 15000)]:
        data = read(filename)
        summary = data["summary"]
        check(len(data["factories"]) == 120 and summary["seed_start"] == seed, filename)
        for case, c in summary["cases"].items():
            rows = [row for row in data["factories"] if row["case"] == case]
            check(sorted(row["seed"] for row in rows) == list(range(seed, seed + 40)), "seed coverage")
            errors, savings = [], []
            for row in rows:
                key = row["seed"], case
                check(key not in seen and row["chain_ok"], key)
                seen.add(key)
                same(sum(row["idle_by_kind"].values()), row["alerts"], key)
                same(sum(row["cards_by_kind"].values()), row["idle_cards"], key)
                check(0 <= row["idle_cards"] <= row["alerts"], key)
                check(0 <= row["trim_fixed_kwh"] <= row["by_cause"].get("leak_repair", 0) + 1e-6, key)
                truth = row["true_kwh"]
                same(sum(row["by_cause"].values()), row["ledger_kwh"], key)
                if case == "control":
                    for k in ("acted", "staff_actions", "acknowledgements", "scheduled", "measures",
                              "ledger_rows", "ledger_kwh", "ledger_rupees", "true_kwh"):
                        same(row[k], 0, (key, k))
                    continue
                check(truth > 0, key)
                savings.append(100 * truth / row["cf_post_kwh"])
                errors.append(100 * abs(row["ledger_kwh"] - truth) / truth)
                if errors[-1] > 10:
                    failed[key] = (truth, row["ledger_kwh"])
            same(median(row["idle_cards"] for row in rows), c["idle_cards_median"], case)
            if case == "control":
                print(filename, "40 controls clean")
                continue
            same(sum(abs(r["comp_true_kwh"] - r["comp_ledger_kwh"]) for r in rows) / len(rows),
                 c["compressor_mae_kwh"], case)
            same(median(savings), c["energy_per_unit_fall_pct"]["median"], case)
            for label, values in (("ledger_error_pct", errors), ("before_after_sec_error_pct", [
                    100 * abs(r["sec_est_kwh"] / r["true_kwh"] - 1) for r in rows]),
                    ("before_after_raw_error_pct", [100 * abs(r["raw_est_kwh"] / r["true_kwh"] - 1) for r in rows])):
                same(median(values), c[label]["median"], label)
                same(quantiles(values, n=10, method="inclusive")[8], c[label]["p90"], label)
            same(sum(e <= 10 for e in errors), c["ledger_error_pct"]["within_10"], case)
            print(filename, case, "40 seeds, energy percentages and all three error tables agree")
    check(len(seen) == 1080, "incomplete study")
    traces = {}
    with (ROOT / "outliers.csv").open(encoding="utf8", newline="") as f:
        for r in csv.DictReader(f):
            k = int(r["seed"]), r["case"]
            pair = traces.setdefault(k, [0., 0.])
            pair[0] += float(r["true_kwh"])
            pair[1] += float(r["ledger_kwh"])
    check(traces.keys() == failed.keys(), "outlier coverage")
    for key in traces:
        for actual, expected in zip(traces[key], failed[key]):
            same(actual, expected, key)
    print(len(traces), "outlier replays reconcile to both original totals")
    check_paired()
    check_noise()
    check_matched()
    check_uncertainty()
    check_persistence()
    stress = read("compressor_no_change")
    for study in (stress, stress["without_output"]):
        check(len(study["sites"]) == 120, "negative-control sample size")
        for k in ("eligible_days", "credited_days", "false_kwh"):
            same(sum(r[k] for r in study["sites"]), study["summary"][k], k)
        same(study["summary"]["credited_days"], 0, "false repair credit")
    print("PASS: unchanged compressors with and without production counts")
    a = read("sim_a")
    g = a["gateway"]
    groups = [g["healthy"], *g["faults"]]
    same(sum(r["captures"] for r in groups), a["n_recordings"], "sample size")
    for r in groups:
        check((r["groups"], r["ungrouped"]) == divmod(r["captures"], g["required_hits"]), "group size")
        check(0 <= r["alerts"] <= r["groups"] and r["alerts"] * g["required_hits"] <= r["packet_hits"], "hit count")
    for c in read("impact")["result"]["cases"].values():
        same(c["energy_only_net_rs"], c["energy_rs"] - c["subscription_rs"], "annual value")
    check(read("battery")["firmware"]["years"] is None, "unmeasured board life")
    print("PASS: sample accounting, financial arithmetic and unmeasured battery status")


if __name__ == "__main__":
    main()
