import argparse


from . import config, report, runner, sizing


def main():
    config.load_env()
    p = argparse.ArgumentParser(prog="ms_lab", description="Model selection lab")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="show use cases and candidate models")
    r = sub.add_parser("run", help="run a use case against models")
    r.add_argument("--uc", required=True); r.add_argument("--models", nargs="+", required=True)
    r.add_argument("--repeats", type=int, default=1); r.add_argument("--limit", type=int)
    rep = sub.add_parser("report", help="build scorecard"); rep.add_argument("--uc", required=True)
    s = sub.add_parser("sizing", help="estimate GPU memory for an open-weight model")
    s.add_argument("--params-b", type=float, required=True); s.add_argument("--bits", type=int, default=16)
    s.add_argument("--context", type=int, default=8192); s.add_argument("--batch", type=int, default=1)
    a = p.parse_args()

    if a.cmd == "list":
        for k, v in config.use_cases().items():
            print(f"{k}: {v['title']}")
        print()
        for k, v in config.models().items():
            print(f"{k:<16} tier={v['tier']:<18} hosting={v['hosting']}")
    elif a.cmd == "run":
        print(f"Running {a.uc} ...")
        runner.run(a.uc, a.models, a.repeats, a.limit)
    elif a.cmd == "report":
        print(report.render(a.uc))
    elif a.cmd == "sizing":
        print(sizing.estimate_gb(a.params_b, a.bits, a.context, batch=a.batch))


main()
