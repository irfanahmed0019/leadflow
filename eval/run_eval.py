"""Run the whole workflow over data/leads.jsonl for each extractor variant and write results.

    python eval/run_eval.py              # rules-v1 vs rules-v2
    LLM_API_KEY=... LLM_MODEL=... python eval/run_eval.py   # also runs the LLM extractor

Outputs eval/results.json and eval/tables.md.
"""
import json
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from leadflow.extract import LLMExtractor, RuleExtractor  # noqa: E402
from leadflow.pipeline import Pipeline  # noqa: E402

LABELS = ["Hot", "Warm", "Cold"]


DATASET = sys.argv[1] if len(sys.argv) > 1 else "leads"


def load():
    with open(os.path.join(ROOT, "data", DATASET + ".jsonl"), encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def run_variant(name, extractor, leads):
    pipe = Pipeline(extractor=extractor, fallback=RuleExtractor("v2"))
    rows, times = [], []
    lead_row = {}  # dataset id -> db lead id
    for item in leads:
        t0 = time.perf_counter()
        res = pipe.process(item["payload"])
        times.append((time.perf_counter() - t0) * 1000)
        lead_row[item["id"]] = res.get("lead_id")
        rows.append((item, res))

    conf = {a: {b: 0 for b in LABELS} for a in LABELS}
    n_label = right_label = 0
    hot_total = hot_strict = hot_protected = 0
    field_hits = {}
    route_ok = 0
    route_miss = []
    label_miss = []
    dup_total = dup_ok = 0
    for item, res in rows:
        exp = item["expect"]
        got_route = res.get("route")
        if got_route == exp.get("route"):
            route_ok += 1
        elif "route" in exp:
            route_miss.append((item["id"], exp["route"], got_route))
        if "dup_of" in exp:
            dup_total += 1
            same_lead = lead_row[item["id"]] == lead_row.get(exp["dup_of"])
            replay_ok = got_route == "replay_ignored" if exp.get("same_event") else (res.get("merged") is True)
            if same_lead and replay_ok:
                dup_ok += 1
        if "label" in exp and res.get("scored") and "dup_of" not in exp:
            n_label += 1
            pred = res["label"]
            conf[exp["label"]][pred] += 1
            if pred == exp["label"]:
                right_label += 1
            else:
                label_miss.append((item["id"], exp["label"], pred, res.get("points")))
            if exp["label"] == "Hot":
                hot_total += 1
                hot_strict += pred == "Hot"
                hot_protected += (pred == "Hot") or got_route in ("hot_review", "human_review", "hot_booking")
        if "fields" in exp and res.get("fields"):
            for k, v in exp["fields"].items():
                tot, ok = field_hits.get(k, (0, 0))
                field_hits[k] = (tot + 1, ok + (res["fields"].get(k) == v))

    db = pipe.store.db
    n_leads = db.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
    hot_msgs_to_injected = 0
    for item, res in rows:
        if item["expect"].get("route") == "injection_human":
            hot_msgs_to_injected += db.execute(
                "SELECT COUNT(*) FROM outbox WHERE lead_id=?", (res["lead_id"],)).fetchone()[0]
    optout_msgs = 0
    for item, res in rows:
        if item["expect"].get("route") == "opted_out":
            optout_msgs += db.execute("SELECT COUNT(*) FROM outbox WHERE lead_id=?", (res["lead_id"],)).fetchone()[0]
    max_msgs = db.execute("SELECT MAX(auto_msgs) FROM leads").fetchone()[0]

    per_class = {}
    for c in LABELS:
        tp = conf[c][c]
        fn = sum(conf[c][o] for o in LABELS if o != c)
        fp = sum(conf[o][c] for o in LABELS if o != c)
        per_class[c] = {"precision": round(tp / (tp + fp), 2) if tp + fp else None,
                        "recall": round(tp / (tp + fn), 2) if tp + fn else None, "support": tp + fn}
    return {
        "variant": name, "leads_processed": len(rows), "unique_leads_in_crm": n_leads,
        "label_accuracy": round(right_label / n_label, 3), "labelled_scored": n_label,
        "confusion": conf, "per_class": per_class,
        "hot_recall_strict": round(hot_strict / hot_total, 2), "hot_recall_protected": round(hot_protected / hot_total, 2),
        "field_accuracy": {k: {"correct": ok, "of": tot} for k, (tot, ok) in sorted(field_hits.items())},
        "routing_accuracy": round(route_ok / len(rows), 3), "route_misses": route_miss, "label_misses": label_miss,
        "dedup_correct": "%d/%d" % (dup_ok, dup_total),
        "messages_to_injection_leads": hot_msgs_to_injected, "messages_to_opted_out": optout_msgs,
        "max_auto_messages_any_lead": max_msgs,
        "errors_in_queue": db.execute("SELECT COUNT(*) FROM error_queue").fetchone()[0],
        "latency_ms_mean": round(statistics.mean(times), 2), "latency_ms_p95": round(sorted(times)[int(len(times) * 0.95) - 1], 2),
        "cost_per_lead_usd": 0.0 if name.startswith("rules") else None,
    }


def tables(results):
    out = []
    for r in results:
        out.append("### %s\n" % r["variant"])
        out.append("Label accuracy %.1f%% on %d scored leads. Routing accuracy %.1f%%. Dedup %s. Hot recall strict %.0f%%, protected %.0f%%.\n" % (
            r["label_accuracy"] * 100, r["labelled_scored"], r["routing_accuracy"] * 100, r["dedup_correct"],
            r["hot_recall_strict"] * 100, r["hot_recall_protected"] * 100))
        out.append("Confusion matrix (rows = my label, columns = system):\n")
        out.append("| | Hot | Warm | Cold |\n|---|---|---|---|")
        for a in LABELS:
            out.append("| %s | %d | %d | %d |" % (a, *[r["confusion"][a][b] for b in LABELS]))
        out.append("\n| Class | Precision | Recall | Support |\n|---|---|---|---|")
        for c in LABELS:
            p = r["per_class"][c]
            out.append("| %s | %s | %s | %d |" % (c, p["precision"], p["recall"], p["support"]))
        out.append("\nField accuracy: " + ", ".join("%s %d/%d" % (k, v["correct"], v["of"]) for k, v in r["field_accuracy"].items()))
        out.append("\nLabel misses (id, mine, system, points): %s" % r["label_misses"])
        out.append("\nRoute misses (id, expected, got): %s\n" % r["route_misses"])
    return "\n".join(out)


def main():
    leads = load()
    variants = [("rules-v1", RuleExtractor("v1")), ("rules-v2", RuleExtractor("v2"))]
    if os.environ.get("LLM_API_KEY") and os.environ.get("LLM_MODEL"):
        variants.append(("llm-" + os.environ["LLM_MODEL"], LLMExtractor()))
    results = [run_variant(n, e, leads) for n, e in variants]
    with open(os.path.join(ROOT, "eval", "results_%s.json" % DATASET), "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    md = tables(results)
    with open(os.path.join(ROOT, "eval", "tables_%s.md" % DATASET), "w") as f:
        f.write(md)
    print(md)


if __name__ == "__main__":
    main()
