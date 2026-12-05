# Runs `abx snapshot` through abx's own CLI (same CDP calls, nothing added) but dumps the AX properties of every
# dialog/alertdialog/modal node first, to see whether Chrome marks native showModal() / non-modal dialogs as `modal`.
import json, sys
import abx.cli as cli
orig = cli.format_snapshot
def dump(nodes, url, title, **kw):
    for nd in nodes:
        role = nd.get("role", {}).get("value")
        props = {p["name"]: p["value"].get("value") for p in nd.get("properties", [])}
        if role in ("dialog", "alertdialog") or props.get("modal"):
            print("AXNODE", url.rsplit("/", 1)[-1], role, json.dumps(nd.get("name", {}).get("value")),
                  "ignored=%s" % nd.get("ignored", False), "props=%s" % json.dumps(props))
    return orig(nodes, url, title, **kw)
cli.format_snapshot = dump
sys.exit(cli.main(sys.argv[1:]))
