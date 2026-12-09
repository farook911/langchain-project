#!/usr/bin/env python3
"""
Ingest and index the Tobi-Bueck/customer-support-tickets dataset into ChromaDB and SQLite.

Usage:
    python scripts/ingest.py [--limit N] [--batch-size 100]
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import argparse
import uuid
from pathlib import Path

from datasets import load_dataset
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn

from src.config import DATA_DIR, HISTORICAL_COLLECTION
from src.rag.vectorstore import get_chroma_client, get_embeddings
from src.memory.long_term import init_db

console = Console()


def parse_args():
    p = argparse.ArgumentParser(description="Ingest customer-support-tickets dataset")
    p.add_argument("--limit", type=int, default=None, help="Max tickets to ingest (default: all)")
    p.add_argument("--batch-size", type=int, default=100, help="Batch size for indexing")
    p.add_argument("--skip-existing", action="store_true", help="Skip if collection already populated")
    return p.parse_args()


def build_text(record: dict) -> str:
    parts = [
        record.get("subject") or "",
        record.get("body") or "",
        record.get("tags") or "",
    ]
    return " ".join(filter(None, parts)).strip()


def build_metadata(record: dict, idx: int) -> dict:
    return {
        "ticket_id": str(record.get("id") or idx),
        "subject": str(record.get("subject") or "")[:500],
        "queue": str(record.get("queue") or ""),
        "type": str(record.get("type") or ""),
        "priority": str(record.get("priority") or ""),
        "tags": str(record.get("tags") or ""),
        "resolution": str(record.get("answer") or "")[:1000],
        "source": "historical",
    }


def main():
    args = parse_args()
    Path(DATA_DIR).mkdir(parents=True, exist_ok=True)

    console.print("[bold blue]Initializing database...[/bold blue]")
    init_db()

    console.print("[bold blue]Loading dataset from Hugging Face...[/bold blue]")
    dataset = load_dataset("Tobi-Bueck/customer-support-tickets", split="train")
    console.print(f"  Dataset size: [green]{len(dataset)}[/green] records")

    # Filter English only (body field language)
    console.print("[bold blue]Filtering English records...[/bold blue]")
    records = [r for r in dataset if r.get("body")]
    if args.limit:
        records = records[: args.limit]
    console.print(f"  Using [green]{len(records)}[/green] records")

    client = get_chroma_client()
    embeddings = get_embeddings()

    # Check existing
    try:
        col = client.get_collection(HISTORICAL_COLLECTION)
        existing_count = col.count()
        if args.skip_existing and existing_count > 0:
            console.print(f"[yellow]Collection already has {existing_count} docs. Skipping.[/yellow]")
            return
        if existing_count > 0:
            console.print(f"[yellow]Dropping existing collection ({existing_count} docs)...[/yellow]")
            client.delete_collection(HISTORICAL_COLLECTION)
    except Exception:
        pass

    col = client.get_or_create_collection(
        HISTORICAL_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )

    batch_size = args.batch_size
    total_batches = (len(records) + batch_size - 1) // batch_size

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total} batches"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Indexing tickets...", total=total_batches)

        for batch_idx in range(total_batches):
            batch = records[batch_idx * batch_size : (batch_idx + 1) * batch_size]
            texts = [build_text(r) for r in batch]
            metadatas = [build_metadata(r, batch_idx * batch_size + i) for i, r in enumerate(batch)]
            ids = [f"hist_{m['ticket_id']}_{uuid.uuid4().hex[:6]}" for m in metadatas]

            vecs = embeddings.embed_documents(texts)

            col.add(
                embeddings=vecs,
                documents=texts,
                metadatas=metadatas,
                ids=ids,
            )
            progress.advance(task)

    final_count = col.count()
    console.print(f"\n[bold green]Done! Indexed {final_count} tickets into ChromaDB.[/bold green]")
    console.print(f"Collection: [cyan]{HISTORICAL_COLLECTION}[/cyan]")


if __name__ == "__main__":
    main()
