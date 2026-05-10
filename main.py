#!/usr/bin/env python3
"""
多模型集合体 - 冲突仲裁 + 错误纠正
Multi-LLM Collector with Conflict Arbitration & Error Correction

核心功能：
1. 多模型并行调用（DeepSeek / Qwen / MiniMax / 豆包）
2. 冲突检测（事实冲突 / 逻辑冲突 / 结论相反）
3. 错误检测（用户错误前提 + 模型顺承错误）
4. 裁判仲裁（统一结论 + 错误纠正 + 可信度评分）
"""
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from config.config import (
    API_KEY_FILE, participate_prompt_template,
    LOG_CONFIG, PROJECT_ROOT
)
from api import load_api_config, get_all_enabled_models, check_api_status
from core import (
    ConflictDetector, ErrorDetector, ModelAnswer,
    create_referee, RefereeResult
)

console = Console()


def setup_logging():
    """初始化日志"""
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_CONFIG["api_log_file"], encoding="utf-8"),
            logging.StreamHandler()
        ]
    )


def print_banner():
    """打印Banner"""
    banner = """
[bold cyan]╔══════════════════════════════════════════════════════════════╗[/bold cyan]
[bold cyan]║        多大模型集合体 · 冲突仲裁 + 错误纠正                    ║[/bold cyan]
[bold cyan]║        Multi-LLM Collector — Conflict Arbitration            ║[/bold cyan]
[bold cyan]╚══════════════════════════════════════════════════════════════╝[/bold cyan]
    """
    console.print(banner)


def check_config():
    """检查配置文件"""
    example_file = PROJECT_ROOT / "config" / "api_key.json.example"
    actual_file = API_KEY_FILE

    if not actual_file.exists():
        if example_file.exists():
            console.print(
                f"[yellow]⚠ 配置文件不存在，已创建模板：{actual_file}[/yellow]\n"
                f"请编辑该文件，填入你的 API 密钥。\n"
            )
            import shutil
            shutil.copy(example_file, actual_file)
            return False
        else:
            console.print(f"[red]✗ 配置文件不存在：{actual_file}[/red]")
            return False

    return True


def cmd_status():
    """查看各模型API状态"""
    try:
        config = load_api_config()
        status = check_api_status(config)

        table = Table(title="API 配置状态")
        table.add_column("模型", style="cyan")
        table.add_column("状态", style="green")

        for model, stat in status.items():
            emoji = "✅" if "已配置" in stat else "❌" if "未" in stat else "⚠️"
            table.add_row(model, f"{emoji} {stat}")

        console.print(table)

        enabled = get_all_enabled_models(config)
        console.print(f"\n✅ 已启用模型: {len(enabled)} 个")
        for name, _ in enabled:
            console.print(f"   • {name}")

    except FileNotFoundError as e:
        console.print(f"[red]✗ {e}[/red]")


def cmd_check(user_question: str):
    """仅检测用户输入中的错误（不调用模型）"""
    error_detector = ErrorDetector()
    errors = error_detector.check_user_input(user_question)

    if not errors:
        console.print("[green]✅ 未检测到已知错误前提[/green]")
    else:
        console.print(f"[yellow]⚠️ 检测到 {len(errors)} 个已知错误前提：[/yellow]")
        for err in errors:
            console.print(f"\n   类别: {err.category}")
            console.print(f"   错误: {err.error_pattern}")
            console.print(f"   正确: {err.correction}")


def cmd_referee_config(config: Dict):
    """配置裁判模型"""
    referee_cfg = config.get("referee", {})
    console.print(f"\n当前裁判配置: {referee_cfg}")
    console.print("\n支持的裁判模型类型: deepseek / qwen / doubao / custom")
    console.print("示例: python main.py set-referee --type qwen --model plus")


def run_arbitration(
    user_question: str,
    supplement: str = "",
    enabled_models: List = None,
    use_referee: bool = True
):
    """
    执行完整仲裁流程
    1. 并行调用所有启用的模型
    2. 冲突检测
    3. 错误检测
    4. 裁判仲裁（可选）
    """
    try:
        config = load_api_config()
    except FileNotFoundError:
        console.print("[red]✗ 配置文件不存在，请先运行 --check-config[/red]")
        return

    # 获取启用的模型
    if enabled_models is None:
        enabled_models = get_all_enabled_models(config)

    if not enabled_models:
        console.print("[red]✗ 没有已启用的模型，请检查 API 配置[/red]")
        return

    console.print(f"\n[cyan]▶ 调用 {len(enabled_models)} 个模型...[/cyan]")
    model_answers: List[ModelAnswer] = []

    # 构建提示词
    prompt = participate_prompt_template.format(
        user_question=user_question,
        supplement=supplement or "无特殊要求"
    )

    # 并行调用所有模型（这里用串行，aiohttp可改为真正并行）
    for model_name, api_instance in enabled_models:
        console.print(f"   调用 {model_name}...", end=" ")
        response = api_instance.get_response(prompt)
        if response["success"]:
            model_answers.append(ModelAnswer(
                model_name=model_name,
                content=response["content"],
                is_valid=True
            ))
            console.print("[green]✓[/green]")
        else:
            model_answers.append(ModelAnswer(
                model_name=model_name,
                content="",
                is_valid=False,
                error_msg=response["error"]
            ))
            console.print(f"[red]✗ {response['error']}[/red]")

    # 冲突检测
    console.print("\n[cyan]▶ 执行冲突检测...[/cyan]")
    conflict_detector = ConflictDetector()
    for ans in model_answers:
        if ans.is_valid:
            conflict_detector.add_answer(ans.model_name, ans.content)

    conflicts = conflict_detector.detect_all()
    conflict_summary = conflict_detector.get_conflict_summary()

    if conflicts:
        console.print(f"   [yellow]⚠️ 检测到 {len(conflicts)} 个冲突[/yellow]")
    else:
        console.print("   [green]✓ 未检测到冲突[/green]")

    # 错误检测
    console.print("\n[cyan]▶ 执行错误检测...[/cyan]")
    error_detector = ErrorDetector()
    error_detector.check_user_input(user_question)

    model_answer_dict = {ans.model_name: ans.content for ans in model_answers if ans.is_valid}
    detected_errors = error_detector.check_model_responses(model_answer_dict, user_question)
    error_report = error_detector.generate_error_report()

    following_error_models = error_detector.get_following_error_models()
    if following_error_models:
        console.print(f"   [yellow]⚠️ 以下模型顺承了用户错误: {', '.join(following_error_models)}[/yellow]")
    else:
        console.print("   [green]✓ 所有模型均正确处理了用户输入[/green]")

    # 裁判仲裁
    if use_referee and enabled_models:
        console.print("\n[cyan]▶ 启动裁判仲裁...[/cyan]")
        referee = create_referee(config)

        result = referee.arbitrate(
            user_question=user_question,
            model_answers=model_answers,
            supplement=supplement,
            conflict_info=conflict_summary,
            error_info=error_report
        )

        # ============ 输出结果 ============
        console.print("\n")
        console.print(Panel.fit(
            "[bold green]【裁判仲裁结果】[/bold green]",
            border_style="cyan"
        ))

        # 最终结论
        console.print(Panel(
            f"[bold white]{result.final_conclusion}[/bold white]",
            title="[bold]统一仲裁结论[/bold]",
            border_style="green",
            expand=False
        ))

        # 冲突点
        if conflicts:
            console.print(Panel(
                conflict_summary,
                title="[bold]冲突分析[/bold]",
                border_style="yellow",
                expand=False
            ))

        # 错误纠正
        if following_error_models:
            console.print(Panel(
                f"[yellow]以下模型顺承了用户错误: {', '.join(following_error_models)}\n[/yellow]"
                + (error_report if error_report else ""),
                title="[bold]错误纠正[/bold]",
                border_style="red",
                expand=False
            ))

        # 各模型评分
        if result.model_scores:
            score_table = Table(title="各模型可信度评分")
            score_table.add_column("模型", style="cyan")
            score_table.add_column("评分", style="green")
            score_table.add_column("评价", style="white")

            for model_name, score in result.model_scores.items():
                eval_text = result.model_evaluations.get(model_name, "")[:30]
                score_table.add_row(model_name, f"{score}/10", eval_text)

            console.print(score_table)

        # 模型回答详情
        console.print("\n[bold cyan]【各模型原始回答】[/bold cyan]")
        for ans in model_answers:
            status_icon = "✅" if ans.is_valid else "❌"
            panel_style = "green" if ans.is_valid else "red"
            console.print(Panel(
                ans.content if ans.is_valid else f"<错误: {ans.error_msg}>",
                title=f"{status_icon} {ans.model_name}",
                border_style=panel_style,
                expand=False
            ))
            console.print()


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="多模型集合体 — 冲突仲裁 + 错误纠正"
    )
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # 状态检查
    subparsers.add_parser("status", help="查看各模型 API 状态")

    # 检查用户输入错误
    check_parser = subparsers.add_parser("check", help="检查用户输入中的错误前提")
    check_parser.add_argument("question", help="用户问题")

    # 执行仲裁
    run_parser = subparsers.add_parser("run", help="执行仲裁流程")
    run_parser.add_argument("question", help="用户问题")
    run_parser.add_argument("-s", "--supplement", default="", help="补充说明")
    run_parser.add_argument("--no-referee", action="store_true", help="跳过裁判仲裁")

    # 交互模式
    subparsers.add_parser("interactive", help="交互模式")

    args = parser.parse_args()

    print_banner()

    if args.command == "status":
        cmd_status()

    elif args.command == "check":
        cmd_check(args.question)

    elif args.command == "run":
        run_arbitration(
            user_question=args.question,
            supplement=args.supplement,
            use_referee=not args.no_referee
        )

    elif args.command == "interactive":
        console.print("[green]进入交互模式，输入 quit 退出[/green]\n")
        while True:
            try:
                question = console.input("[bold cyan]❯[/bold cyan] ")
                if question.lower() in ["quit", "exit", "q"]:
                    break
                if question.strip():
                    run_arbitration(user_question=question)
                    console.print()
            except (KeyboardInterrupt, EOFError):
                break
        console.print("\n[dim]再见[/dim]")

    else:
        # 默认：交互模式
        console.print("[dim]无参数，进入交互模式[/dim]\n")
        cmd_status()
        console.print()
        console.print("[green]输入问题开始仲裁，或输入 quit 退出[/green]\n")
        while True:
            try:
                question = console.input("[bold cyan]❯[/bold cyan] ")
                if question.lower() in ["quit", "exit", "q"]:
                    break
                if question.strip():
                    run_arbitration(user_question=question)
                    console.print()
            except (KeyboardInterrupt, EOFError):
                break
        console.print("\n[dim]再见[/dim]")


if __name__ == "__main__":
    main()
