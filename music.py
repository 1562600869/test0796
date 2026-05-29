#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime

DATA_PATH = os.path.expanduser("~/.music_practice.json")

VALID_INSTRUMENTS = ["钢琴", "小提琴", "吉他", "古筝", "二胡", "笛子", "其他"]
VALID_DIFFICULTIES = ["入门", "简单", "中等", "困难", "专业"]
MIN_BPM = 20
MAX_BPM = 300
MIN_MINUTES = 1


def load_data():
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"pieces": {}}


def save_data(data):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def cmd_add(args):
    name = args.name
    instrument = args.instrument
    difficulty = args.difficulty
    target_bpm = args.target_bpm

    if instrument not in VALID_INSTRUMENTS:
        print(f"错误：乐器必须是以下之一：{'/'.join(VALID_INSTRUMENTS)}")
        sys.exit(1)
    if difficulty not in VALID_DIFFICULTIES:
        print(f"错误：难度必须是以下之一：{'/'.join(VALID_DIFFICULTIES)}")
        sys.exit(1)
    if not (MIN_BPM <= target_bpm <= MAX_BPM):
        print(f"错误：目标BPM必须在{MIN_BPM}到{MAX_BPM}之间")
        sys.exit(1)

    data = load_data()
    if name in data["pieces"]:
        print(f"曲目「{name}」已存在")
        sys.exit(1)

    data["pieces"][name] = {
        "instrument": instrument,
        "difficulty": difficulty,
        "target_bpm": target_bpm,
        "added_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "practices": [],
    }
    save_data(data)
    print(f"✓ 已添加曲目「{name}」")
    print(f"  乐器：{instrument}  难度：{difficulty}  目标BPM：{target_bpm}")


def cmd_practice(args):
    name = args.name
    minutes = args.minutes
    bpm = args.bpm
    section = args.section
    notes = args.notes

    if minutes < MIN_MINUTES:
        print(f"错误：练习时长必须至少为{MIN_MINUTES}分钟")
        sys.exit(1)
    if bpm is not None and not (MIN_BPM <= bpm <= MAX_BPM):
        print(f"错误：BPM必须在{MIN_BPM}到{MAX_BPM}之间")
        sys.exit(1)

    data = load_data()
    if name not in data["pieces"]:
        print(f"错误：曲目「{name}」不存在，请先使用 add 添加")
        sys.exit(1)

    record = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "minutes": minutes,
        "bpm": bpm,
        "section": section,
        "notes": notes,
    }
    data["pieces"][name]["practices"].append(record)
    save_data(data)

    target = data["pieces"][name]["target_bpm"]
    print(f"✓ 已记录练习「{name}」")
    if bpm is not None:
        pct = int(bpm / target * 100) if target else 0
        print(f"  时长：{minutes}分钟  BPM：{bpm}（目标{target}，{pct}%）")
    else:
        print(f"  时长：{minutes}分钟")
    if section:
        print(f"  片段：{section}")
    if notes:
        print(f"  笔记：{notes}")


def cmd_progress(args):
    name = args.name
    data = load_data()
    if name not in data["pieces"]:
        print(f"错误：曲目「{name}」不存在")
        sys.exit(1)

    piece = data["pieces"][name]
    practices = piece["practices"]

    print(f"📖 曲目：{name}")
    print(f"   乐器：{piece['instrument']}  难度：{piece['difficulty']}  目标BPM：{piece['target_bpm']}")
    print(f"   添加时间：{piece['added_at']}")
    print()

    if not practices:
        print("暂无练习记录")
        return

    total_minutes = sum(p["minutes"] for p in practices)
    print(f"📊 练习统计：共{len(practices)}次，总计{total_minutes}分钟")
    print()

    print("📝 练习历史：")
    print("-" * 70)
    for p in practices:
        line = f"  {p['date']}  {p['minutes']:>3}分钟"
        if p["bpm"] is not None:
            line += f"  BPM:{p['bpm']}"
        if p["section"]:
            line += f"  [{p['section']}]"
        if p["notes"]:
            line += f"  {p['notes']}"
        print(line)
    print()

    bpm_records = [(p["date"][:10], p["bpm"]) for p in practices if p["bpm"] is not None]
    if len(bpm_records) >= 2:
        print("📈 BPM进度曲线：")
        draw_ascii_chart(bpm_records, piece["target_bpm"])


def draw_ascii_chart(records, target_bpm):
    dates = [r[0] for r in records]
    bpms = [r[1] for r in records]

    chart_height = 10
    chart_width = 50

    min_bpm = min(bpms)
    max_bpm = max(max(bpms), target_bpm)
    value_range = max_bpm - min_bpm
    if value_range == 0:
        value_range = 1

    cols = []
    step = max(1, len(bpms) // chart_width)
    sampled = bpms[::step]
    sampled_dates = dates[::step]
    for v in sampled:
        cols.append(int((v - min_bpm) / value_range * (chart_height - 1)))

    target_row = chart_height - 1 - int((target_bpm - min_bpm) / value_range * (chart_height - 1))
    target_row = max(0, min(chart_height - 1, target_row))

    grid = [[" " for _ in range(len(cols))] for _ in range(chart_height)]
    for i, row in enumerate(cols):
        grid[chart_height - 1 - row][i] = "●"

    for r in range(chart_height):
        if r == target_row:
            label = f"{max_bpm - int((chart_height - 1 - r) / (chart_height - 1) * value_range):>4}"
            prefix = f"{label} ┤─"
            suffix = "─ ← 目标"
        else:
            val = max_bpm - int((chart_height - 1 - r) / (chart_height - 1) * value_range)
            label = f"{val:>4}"
            prefix = f"{label} ┤"
            suffix = ""
        line = prefix + "".join(grid[r]) + suffix
        print(line)

    bottom = "     └" + "─" * len(cols)
    print(bottom)

    if len(sampled_dates) <= 8:
        date_line = "       " + "  ".join(d[-5:] for d in sampled_dates)
    else:
        shown = sampled_dates[::max(1, len(sampled_dates) // 5)]
        date_line = "       " + "  ".join(d[-5:] for d in shown)
    print(date_line)


def cmd_today(args):
    data = load_data()
    today_str = datetime.now().strftime("%Y-%m-%d")

    results = []
    total_minutes = 0
    for name, piece in data["pieces"].items():
        today_practices = [p for p in piece["practices"] if p["date"].startswith(today_str)]
        if today_practices:
            mins = sum(p["minutes"] for p in today_practices)
            total_minutes += mins
            last_bpm = today_practices[-1].get("bpm")
            results.append((name, len(today_practices), mins, last_bpm, piece["target_bpm"]))

    if not results:
        print("今日还没有练习记录，加油！🎵")
        return

    print(f"📅 今日练习总结（{today_str}）")
    print("=" * 55)
    for name, count, mins, bpm, target in results:
        bpm_info = f"BPM:{bpm}/{target}" if bpm is not None else ""
        print(f"  🎶 {name}")
        print(f"     练习{count}次 / {mins}分钟  {bpm_info}")
    print("-" * 55)
    print(f"  合计：{len(results)}首曲目，{total_minutes}分钟")


def cmd_suggest(args):
    data = load_data()
    if not data["pieces"]:
        print("曲库为空，请先使用 add 添加曲目")
        return

    now = datetime.now()
    suggestions = []
    for name, piece in data["pieces"].items():
        if not piece["practices"]:
            suggestions.append((name, piece, None))
        else:
            last_date_str = piece["practices"][-1]["date"][:10]
            last_date = datetime.strptime(last_date_str, "%Y-%m-%d")
            days_ago = (now - last_date).days
            if days_ago >= 7:
                suggestions.append((name, piece, days_ago))

    if not suggestions:
        print("所有曲目都在7天内练习过，状态不错！🎵")
        print("可以继续巩固，或使用 add 添加新曲目")
        return

    suggestions.sort(key=lambda x: x[2] if x[2] is not None else 999, reverse=True)

    print("💡 推荐今日练习：")
    print("=" * 55)
    for name, piece, days_ago in suggestions:
        if days_ago is None:
            print(f"  🔴 {name}")
            print(f"     从未练习过！乐器：{piece['instrument']}  难度：{piece['difficulty']}")
        else:
            print(f"  🟡 {name}")
            print(f"     已{days_ago}天未练习  乐器：{piece['instrument']}  难度：{piece['difficulty']}")
            if piece["practices"]:
                last = piece["practices"][-1]
                last_bpm = last.get("bpm", "?")
                print(f"     上次BPM：{last_bpm}/{piece['target_bpm']}")


def main():
    parser = argparse.ArgumentParser(description="音乐练习记录工具")
    subparsers = parser.add_subparsers(dest="command")

    p_add = subparsers.add_parser("add", help="添加新曲目")
    p_add.add_argument("name", help="曲目名称")
    p_add.add_argument("--instrument", required=True, help="乐器")
    p_add.add_argument("--difficulty", required=True, help="难度")
    p_add.add_argument("--target-bpm", type=int, required=True, help="目标BPM")

    p_practice = subparsers.add_parser("practice", help="记录练习")
    p_practice.add_argument("name", help="曲目名称")
    p_practice.add_argument("--minutes", type=int, required=True, help="练习时长（分钟）")
    p_practice.add_argument("--bpm", type=int, default=None, help="练习BPM")
    p_practice.add_argument("--section", default="", help="练习片段")
    p_practice.add_argument("--notes", default="", help="练习笔记")

    p_progress = subparsers.add_parser("progress", help="查看练习进度")
    p_progress.add_argument("name", help="曲目名称")

    subparsers.add_parser("today", help="今日练习总结")
    subparsers.add_parser("suggest", help="推荐今日练习")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    commands = {
        "add": cmd_add,
        "practice": cmd_practice,
        "progress": cmd_progress,
        "today": cmd_today,
        "suggest": cmd_suggest,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
