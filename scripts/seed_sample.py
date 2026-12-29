"""Create a demo knowledge base and ingest the sample DemoDesk documents.

Requires a running API server and a valid OPENAI_API_KEY (or other configured provider).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT / "data" / "sample"
BASE_URL = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000")
API_KEY = os.getenv("API_KEY", "change-me-to-a-long-random-secret")
TENANT_ID = os.getenv("DEFAULT_TENANT_ID", "demo")


def headers() -> dict[str, str]:
    return {"X-API-Key": API_KEY, "X-Tenant-Id": TENANT_ID}


def main() -> int:
    with httpx.Client(base_url=BASE_URL, timeout=120.0) as client:
        health = client.get("/api/v1/health")
        health.raise_for_status()

        created = client.post(
            "/api/v1/knowledge-bases",
            headers=headers(),
            json={
                "name": "DemoDesk Help Center",
                "description": "Sample SaaS knowledge base for product, billing, and security.",
            },
        )
        created.raise_for_status()
        knowledge_base = created.json()
        kb_id = knowledge_base["id"]
        print(f"Created knowledge base: {knowledge_base['name']} ({kb_id})")

        for path in sorted(SAMPLE_DIR.glob("*.md")):
            with path.open("rb") as handle:
                response = client.post(
                    f"/api/v1/knowledge-bases/{kb_id}/documents",
                    headers=headers(),
                    files={"file": (path.name, handle, "text/markdown")},
                )
            response.raise_for_status()
            document = response.json()
            print(f"Indexed {document['filename']} ({document['chunk_count']} chunks)")

        print("Seed complete. Open the web UI and ask: What is the Enterprise uptime SLA?")
        return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except httpx.HTTPError as exc:
        print(f"Seed failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
