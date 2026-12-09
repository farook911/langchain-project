#!/usr/bin/env python3
"""
CLI entrypoint for the Autonomous Support Investigation Agent.

Commands:
  investigate   Investigate a new support ticket
  resume        Resume a paused ticket (after clarification)
  show          Show a stored case result
  demo          Run a demo showing all major flows
"""
import json
import sys
import uuid

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import print as rprint

app = typer.Typer(help="DCKAP Autonomous Support Investigation Agent")
console = Console()

# Shared graph instance (lazy)
_graph = None


def get_graph():
    global _graph
    if _graph is None:
        from src.graph import compile_graph
        _graph = compile_graph()
    return _graph


def _thread_config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def _print_result(result: dict) -> None:
    console.print()
    console.print(Panel.fit("[bold green]Investigation Complete[/bold green]", border_style="green"))

    t = Table(show_header=True, header_style="bold cyan")
    t.add_column("Field", style="bold")
    t.add_column("Value")

    cls = result.get("classification", {})
    t.add_row("Ticket ID", result.get("ticket_id", "N/A"))
    t.add_row("Queue", cls.get("queue", ""))
    t.add_row("Type", cls.get("type", ""))
    t.add_row("Priority", cls.get("priority", ""))
    t.add_row("Tags", ", ".join(cls.get("tags", [])))
    t.add_row("Confidence", f"{result.get('confidence', 0):.0%}")
    esc = result.get("escalation", {})
    t.add_row("Escalation", "YES — " + esc.get("reason", "") if esc.get("required") else "No")
    console.print(t)

    if result.get("evidence"):
        console.print(f"\n[bold]Evidence:[/bold] {', '.join(str(e) for e in result['evidence'])}")

    if result.get("analysis"):
        console.print(Panel(result["analysis"], title="[bold]Analysis[/bold]", border_style="yellow"))

    if result.get("resolution"):
        console.print(Panel(result["resolution"], title="[bold]Resolution[/bold]", border_style="green"))

    scores = result.get("evaluation_scores", {})
    if scores:
        console.print(f"\n[dim]Eval scores: {json.dumps(scores)}[/dim]")


@app.command()
def investigate(
    subject: str = typer.Option(..., "--subject", "-s", help="Ticket subject"),
    body: str = typer.Option(..., "--body", "-b", help="Ticket body/description"),
    customer_id: str = typer.Option("customer_001", "--customer", "-c", help="Customer ID"),
    ticket_id: str = typer.Option(None, "--ticket-id", help="Ticket ID (auto-generated if omitted)"),
    output_json: bool = typer.Option(False, "--json", help="Output raw JSON"),
):
    """Investigate a new support ticket."""
    tid = ticket_id or str(uuid.uuid4())[:8]
    thread_id = f"thread_{tid}"

    ticket = {
        "ticket_id": tid,
        "customer_id": customer_id,
        "subject": subject,
        "body": body,
    }

    console.print(f"\n[bold blue]Investigating ticket [cyan]{tid}[/cyan]...[/bold blue]")

    graph = get_graph()
    config = _thread_config(thread_id)

    final_state = None
    for event in graph.stream({"ticket": ticket, "thread_id": thread_id}, config=config):
        node_name = list(event.keys())[0] if event else ""
        if node_name and node_name != "__interrupt__":
            console.print(f"  [dim]→ {node_name}[/dim]")

        if "__interrupt__" in event:
            interrupt_data = event["__interrupt__"][0].value
            question = interrupt_data.get("clarification_question", "Please provide more details.")
            console.print(f"\n[bold yellow]Clarification needed:[/bold yellow]")
            console.print(Panel(question, border_style="yellow"))
            console.print(f"[dim]To resume: python cli.py resume --thread-id {thread_id} --answer 'your answer'[/dim]")
            return

    # Get final state
    final_state = graph.get_state(config).values
    from src.graph import build_output
    result = build_output(final_state)

    if output_json:
        print(json.dumps(result, indent=2))
    else:
        _print_result(result)


@app.command()
def resume(
    thread_id: str = typer.Option(..., "--thread-id", help="Thread ID of the paused ticket"),
    answer: str = typer.Option(..., "--answer", "-a", help="Your answer to the clarification question"),
    output_json: bool = typer.Option(False, "--json", help="Output raw JSON"),
):
    """Resume a ticket paused for clarification."""
    console.print(f"\n[bold blue]Resuming thread [cyan]{thread_id}[/cyan]...[/bold blue]")

    graph = get_graph()
    config = _thread_config(thread_id)

    from langgraph.types import Command
    for event in graph.stream(Command(resume=answer), config=config):
        node_name = list(event.keys())[0] if event else ""
        if node_name and node_name != "__interrupt__":
            console.print(f"  [dim]→ {node_name}[/dim]")

    final_state = graph.get_state(config).values
    from src.graph import build_output
    result = build_output(final_state)

    if output_json:
        print(json.dumps(result, indent=2))
    else:
        _print_result(result)


@app.command()
def show(
    ticket_id: str = typer.Argument(..., help="Ticket ID to look up"),
):
    """Show a stored case result from the database."""
    from src.memory.long_term import get_case, init_db
    init_db()
    case = get_case(ticket_id)
    if not case:
        console.print(f"[red]Ticket {ticket_id} not found.[/red]")
        raise typer.Exit(1)
    rprint(case)


@app.command()
def demo():
    """Run a demonstration covering all major agent flows."""
    console.print(Panel.fit(
        "[bold]DCKAP Support Agent Demo[/bold]\n"
        "Covers: normal resolution · clarification+resume · long-term memory reuse · "
        "retrieval of newly resolved case",
        border_style="blue",
    ))

    # --- Flow 1: Normal resolution ---
    console.print("\n[bold cyan]═══ Flow 1: Normal Resolution ═══[/bold cyan]")
    _run_demo_ticket(
        subject="Cannot login to my account",
        body="I'm getting 'Invalid credentials' when trying to log in. I haven't changed my password.",
        customer_id="demo_customer_1",
    )

    # --- Flow 2: Clarification + resume ---
    console.print("\n[bold cyan]═══ Flow 2: Clarification + Resume ═══[/bold cyan]")
    tid = str(uuid.uuid4())[:8]
    thread_id = f"thread_{tid}"
    ticket = {
        "ticket_id": tid,
        "customer_id": "demo_customer_2",
        "subject": "Order issue",
        "body": "There's a problem with my order.",
        "thread_id": thread_id,
    }
    graph = get_graph()
    config = _thread_config(thread_id)
    interrupted = False
    for event in graph.stream({"ticket": ticket, "thread_id": thread_id}, config=config):
        if "__interrupt__" in event:
            q = event["__interrupt__"][0].value.get("clarification_question", "")
            console.print(f"  [yellow]Agent asked:[/yellow] {q}")
            console.print("  [green]User answers:[/green] My order #12345 hasn't arrived after 10 days.")
            interrupted = True
            break

    if interrupted:
        from langgraph.types import Command
        for event in graph.stream(Command(resume="My order #12345 hasn't arrived after 10 days."), config=config):
            pass
        final_state = graph.get_state(config).values
        from src.graph import build_output
        result = build_output(final_state)
        console.print(f"  Resolution confidence: [green]{result.get('confidence', 0):.0%}[/green]")

    # --- Flow 3: Long-term memory reuse ---
    console.print("\n[bold cyan]═══ Flow 3: Long-term Memory Reuse ═══[/bold cyan]")
    console.print("  Sending a second ticket from demo_customer_1 (repeat issue detection)...")
    _run_demo_ticket(
        subject="Still cannot login",
        body="The login issue is back again. Same error as before.",
        customer_id="demo_customer_1",
    )

    # --- Flow 4: Retrieval of newly resolved case ---
    console.print("\n[bold cyan]═══ Flow 4: New Resolved Case Retrieved ═══[/bold cyan]")
    console.print("  Sending a ticket similar to Flow 1 (should retrieve the newly resolved case)...")
    _run_demo_ticket(
        subject="Login not working, invalid credentials error",
        body="I keep getting 'Invalid credentials' on login. This is urgent.",
        customer_id="demo_customer_3",
    )

    console.print(Panel.fit("[bold green]Demo complete![/bold green]", border_style="green"))


def _run_demo_ticket(subject: str, body: str, customer_id: str) -> None:
    tid = str(uuid.uuid4())[:8]
    thread_id = f"thread_{tid}"
    ticket = {
        "ticket_id": tid,
        "customer_id": customer_id,
        "subject": subject,
        "body": body,
    }
    graph = get_graph()
    config = _thread_config(thread_id)

    for event in graph.stream({"ticket": ticket, "thread_id": thread_id}, config=config):
        node_name = list(event.keys())[0] if event else ""
        if node_name and node_name not in ("__interrupt__", ""):
            console.print(f"    [dim]→ {node_name}[/dim]")

    final_state = graph.get_state(config).values
    from src.graph import build_output
    result = build_output(final_state)
    console.print(
        f"  Ticket [cyan]{tid}[/cyan]: "
        f"[green]{result['classification'].get('priority', '')}[/green] | "
        f"confidence [green]{result.get('confidence', 0):.0%}[/green] | "
        f"escalation: {result['escalation']['required']}"
    )


if __name__ == "__main__":
    app()
