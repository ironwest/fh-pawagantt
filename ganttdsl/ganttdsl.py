#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "python-pptx",
#   "python-dateutil",
# ]
# ///

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Gantt DSL / JSON から PowerPoint ガントチャートを生成する"
    )
    ap.add_argument(
        "input", nargs="?",
        help="入力ファイル (.gantt または .json)。--stdin 使用時は不要。",
    )
    ap.add_argument("-o", "--output", default="output.pptx", help="出力 pptx ファイル名")
    ap.add_argument("--dump-json", action="store_true", help="中間 JSON を stdout に出力して終了")
    ap.add_argument("--stdin", action="store_true", help="JSON を stdin から読み込む")
    args = ap.parse_args()

    import schema as sc
    import generator as gen

    # --- データ読み込み ---
    if args.stdin:
        try:
            data = json.loads(sys.stdin.read())
        except json.JSONDecodeError as e:
            print(f"エラー: stdin の JSON パースに失敗: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.input:
        path = Path(args.input)
        if not path.exists():
            print(f"エラー: ファイルが見つかりません: {args.input}", file=sys.stderr)
            sys.exit(1)

        text = path.read_text(encoding="utf-8")

        if path.suffix == ".json":
            try:
                data = json.loads(text)
            except json.JSONDecodeError as e:
                print(f"エラー: JSON パースに失敗: {e}", file=sys.stderr)
                sys.exit(1)
        else:
            # .gantt またはその他はDSLとして処理
            import parser as ps
            data = ps.parse(text)

    else:
        ap.print_help()
        sys.exit(1)

    # --- デフォルト補完・バリデーション ---
    data = sc.apply_defaults(data)
    if not sc.validate(data):
        sys.exit(1)

    # --- 出力 ---
    if args.dump_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    gen.generate(data, args.output)
    print(f"✓ {args.output} を生成しました", file=sys.stderr)


if __name__ == "__main__":
    main()
