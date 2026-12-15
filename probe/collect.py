"""Merge the per runner probe reports into one report and print it.

Reads artifacts/<name>/probe-report.json, writes merged/
probe-report.json and merged/probe-report.md, and prints the merged
report so the run log carries it too."""

import json
import os
import sys


def main(artifacts_dir, merged_dir):
    os.makedirs(merged_dir, exist_ok=True)
    merged = {}
    for name in sorted(os.listdir(artifacts_dir)):
        path = os.path.join(artifacts_dir, name, "probe-report.json")
        if not os.path.exists(path):
            merged[name] = {"error": "no probe-report.json in the artifact"}
            continue
        with open(path, encoding="utf-8") as handle:
            merged[name] = json.load(handle)
    with open(os.path.join(merged_dir, "probe-report.json"), "w",
              encoding="utf-8") as handle:
        json.dump(merged, handle, ensure_ascii=False, indent=1)

    lines = ["# Probe report: the OS page raster and the OCR", ""]
    for name, report in merged.items():
        records = report.get("records") if isinstance(report, dict) else None
        lines.append("## %s" % name)
        if not records:
            lines.append("no records")
            lines.append("")
            continue
        for record in records:
            kind = record.get("kind")
            if kind == "raster":
                lines.append(
                    "- raster %s page %s ok=%s sha_equal=%s px=%s %s"
                    % (record.get("method"), record.get("page"),
                       record.get("ok"), record.get("sha_equal"),
                       record.get("px"),
                       ("error: " + record["error"][:160])
                       if record.get("error") else ""))
            elif kind == "ocr":
                text = (record.get("text_first") or "").replace("\n", " / ")
                lines.append(
                    "- ocr %s page %s langs=%s ok=%s equal=%s text=%r %s"
                    % (record.get("method"), record.get("page"),
                       record.get("langs"), record.get("ok"),
                       record.get("equal"), text[:80],
                       ("error: " + record["error"][:160])
                       if record.get("error") else ""))
            else:
                blob = json.dumps(record, ensure_ascii=False)
                lines.append("- %s %s" % (kind, blob[:280]))
        lines.append("")
    report_md = "\n".join(lines)
    with open(os.path.join(merged_dir, "probe-report.md"), "w",
              encoding="utf-8") as handle:
        handle.write(report_md + "\n")
    print(report_md)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "artifacts",
         sys.argv[2] if len(sys.argv) > 2 else "merged")
