"""CLI: python -m virality analyze <video|url> [--title ...] [--platform shorts]
       python -m virality analyze a.mp4 b.mp4 c.mp4   # variant tournament, ranked
       python -m virality analyze --script script.txt --title ...  # pre-render gate
"""
import argparse, json, os, sys
from .pipeline import analyze, to_markdown, to_dashboard

def main(argv=None):
    p = argparse.ArgumentParser(prog="virality", description="One-pipeline virality analyzer")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze")
    a.add_argument("targets", nargs="*", help="video file(s) or URL(s); 2+ = tournament")
    a.add_argument("--title", default=""); a.add_argument("--description", default="")
    a.add_argument("--thumbnail", default=""); a.add_argument("--thumb-text", default="")
    a.add_argument("--transcript", default="", help="SRT/VTT/TXT transcript")
    a.add_argument("--script", default="", help="score a script before rendering")
    a.add_argument("--platform", default="shorts",
                   choices=["shorts", "tiktok", "reels", "youtube"])
    a.add_argument("--retention-csv", default="")
    a.add_argument("--arabic-garbled", action="store_true",
                   help="hard veto: garbled Arabic voice/text")
    a.add_argument("--out", default="", help="output dir for report.md/json/dashboard/contact sheet")
    args = p.parse_args(argv)
    targets = args.targets or [args.script]
    if not targets or not targets[0]:
        p.error("give a video file/URL or --script")
    results = []
    for t in targets:
        r = analyze(t, title=args.title, description=args.description,
                    thumbnail=args.thumbnail, thumb_text=args.thumb_text,
                    transcript=args.transcript, script=args.script if not args.targets else "",
                    platform=args.platform, retention=args.retention_csv,
                    arabic_garbled=args.arabic_garbled, outdir=args.out)
        results.append(r)
        print(to_markdown(r))
    if len(results) > 1:
        ranked = sorted(results, key=lambda r: -r["score"])
        print("## Tournament ranking (hook first on ties)")
        for i, r in enumerate(ranked, 1):
            print(f"{i}. {r['target']} — {r['score']}/100 "
                  f"(hook {r['hook_score_0_100']}, peak {r['peak_second']}s) {r['verdict']}")
    if args.out:
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, "report.json"), "w") as f:
            json.dump(results if len(results) > 1 else results[0], f, indent=2, ensure_ascii=False)
        with open(os.path.join(args.out, "report.md"), "w") as f:
            f.write("\n---\n".join(to_markdown(r) for r in results))
        with open(os.path.join(args.out, "dashboard.html"), "w") as f:
            f.write(to_dashboard(results[0]))
        print(f"Wrote {args.out}/report.md, report.json, dashboard.html")
    # exit code as gate: 0 pass, 2 fix, 3 reject
    worst = min(r["score"] for r in results)
    return 0 if worst >= 75 and not args.arabic_garbled else (2 if worst >= 60 else 3)

if __name__ == "__main__":
    sys.exit(main())
