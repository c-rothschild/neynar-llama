# neynar_rag_agent.py
# ------------------------------------------------------------
# Quickstart:
#   1) python -m venv .venv && source .venv/bin/activate   # (or .venv\Scripts\activate on Windows)
#   2) pip install -U "llama-index>=0.10.40" "llama-index-llms-openai>=0.1.22" \
#         "llama-index-embeddings-openai>=0.1.10" "llama-index-readers-web>=0.1.16" \
#         "beautifulsoup4>=4.12" "requests>=2.31" "tenacity>=8.2"
#   3) export OPENAI_API_KEY=...                            # set your key (or use .env)
#   4) python neynar_rag_agent.py ingest                   # builds ./storage with a vector index
#   5) python neynar_rag_agent.py chat                     # chat + tools (vibecode)
#
# Optional (for vibecoding Next.js):
#   - Requires Node 18+ and npm. The tools call `npx create-next-app` and `npm i @neynar/nodejs-sdk`.
#
# Notes:
# - This is a compact MVP. You can plug in another LLM/embedding easily if you prefer.
# - The “validator” here checks required Frame meta tags on a URL (quick smoke-test).
# ------------------------------------------------------------

import os
import sys
import argparse
import subprocess
import json
from pathlib import Path
from typing import List, Optional, Dict
import asyncio

import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from llama_index.core import (
    Settings,
    StorageContext,
    Document,
)


# Newer API (preferred)
try:
    from llama_index.core import load_index_from_storage as LI_load_index_from_storage
except Exception:
    LI_load_index_from_storage = None  # type: ignore


from llama_index.core.node_parser import SentenceSplitter
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding
# from llama_index.readers.web import SimpleWebPageReader

try:
    from llama_index.readers.web import SimpleWebPageReader
    _HAVE_LI_WEB = True
except Exception:
    SimpleWebPageReader = None  # type: ignore
    _HAVE_LI_WEB = False
from llama_index.core.tools import FunctionTool, QueryEngineTool
from llama_index.core.agent import ReActAgent

from llama_index.core import (
    Settings,
    VectorStoreIndex,
    StorageContext,
    Document,
    load_index_from_storage,
)

import dotenv
dotenv.load_dotenv()

# ---------- Config ----------

PERSIST_DIR = os.environ.get("NEYNAR_RAG_PERSIST", "./storage")

DOC_URLS: List[str] = [
    # Neynar docs (feel free to add/remove as needed)
    "https://docs.neynar.com/docs/getting-started",            # Quickstart
    "https://docs.neynar.com/docs/api-reference/overview",     # API overview
    "https://docs.neynar.com/docs/siwn/overview",              # SIWN overview
    "https://docs.neynar.com/docs/webhooks/overview",          # Webhooks overview
    "https://docs.neynar.com/docs/nodejs-sdk/overview",        # Node SDK v2 overview

    # Frames spec / developer docs (source of truth for required meta tags)
    "https://docs.farcaster.xyz/reference/frames/spec",        # Frames spec
    "https://docs.farcaster.xyz/reference/frames",             # Frames reference/guide
]

# OpenAI defaults (swap models if you like)
DEFAULT_CHAT_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")
DEFAULT_EMBED_MODEL = os.environ.get("EMBED_MODEL", "text-embedding-3-small")

# ---------- LLM/Embedding setup ----------

def configure_llama_index() -> None:
    """Set global LlamaIndex settings."""
    Settings.llm = OpenAI(model=DEFAULT_CHAT_MODEL, temperature=0.2)
    Settings.embed_model = OpenAIEmbedding(model=DEFAULT_EMBED_MODEL)
    # Reasonable default splitter for web docs
    Settings.node_parser = SentenceSplitter(chunk_size=900, chunk_overlap=120)

# ---------- Ingestion ----------

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def _load_urls(urls: List[str]) -> List[Document]:
    # Prefer LlamaIndex's reader if present
    if _HAVE_LI_WEB:
        try:
            # Modern signature (no verify_ssl kw)
            reader = SimpleWebPageReader(html_to_text=True)
            return reader.load_data(urls)
        except TypeError:
            # Older/newer variants: try with no kwargs
            reader = SimpleWebPageReader()
            return reader.load_data(urls)

    # Fallback: requests + BeautifulSoup
    docs: List[Document] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; NeynarVibeBot/1.0; +https://example.com)"
    }
    for url in urls:
        r = requests.get(url, headers=headers, timeout=20)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        # Strip noisy tags
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()

        title = (soup.title.string.strip() if soup.title and soup.title.string else "")
        text = soup.get_text(separator="\n", strip=True)
        docs.append(
            Document(
                text=f"# {title}\n\n{text}",
                metadata={"source": url, "url": url, "title": title},
            )
        )
    return docs
def build_or_refresh_index(persist_dir: str = PERSIST_DIR) -> None:
    """Scrape docs, chunk, index, and persist locally."""
    print(f"[ingest] Loading {len(DOC_URLS)} pages…")
    docs = _load_urls(DOC_URLS)
    print(f"[ingest] Loaded {len(docs)} docs. Building index…")

    storage_context = StorageContext.from_defaults()
    index = VectorStoreIndex.from_documents(docs, storage_context=storage_context)

    Path(persist_dir).mkdir(parents=True, exist_ok=True)
    index.storage_context.persist(persist_dir=persist_dir)
    print(f"[ingest] Done. Index persisted to {persist_dir}")

def load_index(persist_dir: str = PERSIST_DIR):
    if not Path(persist_dir).exists():
        raise RuntimeError(f"No index at {persist_dir}. Run `ingest` first.")

    storage_context = StorageContext.from_defaults(persist_dir=persist_dir)

    # Prefer the modern API if available
    if LI_load_index_from_storage is not None:
        print("[chat] loading with load_index_from_storage()")
        return LI_load_index_from_storage(storage_context)

    # Fallback for older versions
    if VectorStoreIndex is not None and hasattr(VectorStoreIndex, "from_storage"):
        print("[chat] loading with VectorStoreIndex.from_storage()")
        return VectorStoreIndex.from_storage(storage_context)  # type: ignore

    # Nothing matched → ask user to update
    raise RuntimeError(
        "No supported index loader found. Try upgrading LlamaIndex:\n"
        "  uv pip install -U llama-index"
    )
# ---------- Vibecode tools (filesystem + Node) ----------

def _run(cmd: List[str], cwd: Optional[str] = None, timeout: int = 600) -> str:
    """Run a shell command (allow-listed), return combined stdout/stderr."""
    print(f"[tool/run] {' '.join(cmd)} (cwd={cwd or os.getcwd()})")
    completed = subprocess.run(
        cmd, cwd=cwd, timeout=timeout, capture_output=True, text=True
    )
    out = completed.stdout + "\n" + completed.stderr
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{out}")
    return out

def tool_create_next_app(project_name: str = "fc-app", pkg_manager: str = "npm") -> str:
    """
    Create a TypeScript Next.js app using create-next-app.
    - Requires Node 18+ and npm (or pnpm/yarn). Uses --yes for noninteractive.
    """
    cmd = [
        "npx", "create-next-app@latest", project_name, "--ts",
        "--eslint", "--app", "--src-dir", "--import-alias", "@/*", "--yes",
    ]
    if pkg_manager in ("npm", "pnpm", "yarn"):
        cmd += ["--use-" + pkg_manager]
    out = _run(cmd, cwd=os.getcwd(), timeout=1200)
    return f"Created Next.js app at ./{project_name}\n{out}"

def tool_install_neynar_sdk(project_dir: str = "./fc-app") -> str:
    """
    Install Neynar Node.js SDK v2 into the Next.js project.
    """
    pkg_json = Path(project_dir) / "package.json"
    if not pkg_json.exists():
        raise FileNotFoundError(f"{pkg_json} not found. Did you run create-next-app?")
    out = _run(["npm", "i", "@neynar/nodejs-sdk"], cwd=project_dir, timeout=600)
    return f"Installed @neynar/nodejs-sdk in {project_dir}\n{out}"

def tool_add_neynar_client(project_dir: str = "./fc-app") -> str:
    """
    Add a minimal Neynar client helper at src/lib/neynar.ts (server-side).
    Expects NEYNAR_API_KEY in environment at runtime.
    """
    target = Path(project_dir) / "src" / "lib"
    target.mkdir(parents=True, exist_ok=True)
    ts = """// src/lib/neynar.ts
import { NeynarAPIClient } from "@neynar/nodejs-sdk";
export function getNeynarClient() {
  const apiKey = process.env.NEYNAR_API_KEY;
  if (!apiKey) throw new Error("NEYNAR_API_KEY is not set");
  return new NeynarAPIClient({ apiKey });
}
"""
    (target / "neynar.ts").write_text(ts, encoding="utf-8")
    return f"Wrote {target/'neynar.ts'}"

def tool_add_basic_frame_route(project_dir: str = "./fc-app", base_url_env: str = "NEXT_PUBLIC_BASE_URL") -> str:
    """
    Create a simple Frame endpoint at app/frame/route.ts that exposes required meta tags.
    Also wires a POST handler stub (button press).
    """
    app_dir = Path(project_dir) / "app" / "frame"
    app_dir.mkdir(parents=True, exist_ok=True)
    route_ts = f"""// app/frame/route.ts
export const dynamic = "force-dynamic";

function html(baseUrl: string) {{
  return `<!doctype html>
<html>
<head>
  <meta property="og:title" content="Hello, Farcaster Frame" />
  <meta property="og:image" content="${{baseUrl}}/frame-og.png" />
  <meta name="fc:frame" content="vNext" />
  <meta name="fc:frame:button:1" content="Say GM" />
  <meta name="fc:frame:post_url" content="${{baseUrl}}/frame" />
</head>
<body>
  <p>Frame bootstrap page</p>
</body>
</html>`;
}}

export async function GET() {{
  const baseUrl = process.env.{base_url_env};
  if (!baseUrl) {{
    return new Response("Set {base_url_env} env var", {{ status: 500 }});
  }}
  return new Response(html(baseUrl), {{
    headers: {{ "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" }},
  }});
}}

export async function POST(req: Request) {{
  // Handle a button press; echo a new frame response or queue a cast, etc.
  // You can read the frame payload here if needed:
  // const body = await req.json().catch(() => null);
  return new Response("ok");
}}
"""
    (app_dir / "route.ts").write_text(route_ts, encoding="utf-8")

    # Drop a placeholder image referenced by og:image
    public_dir = Path(project_dir) / "public"
    public_dir.mkdir(parents=True, exist_ok=True)
    (public_dir / "frame-og.png").write_bytes(b"\x89PNG\r\n\x1a\n")  # tiny PNG header as placeholder
    return f"Created {app_dir/'route.ts'} and placeholder {public_dir/'frame-og.png'}"

def tool_write_env_example(project_dir: str = "./fc-app") -> str:
    """
    Write .env.example with NEYNAR_API_KEY and NEXT_PUBLIC_BASE_URL placeholders.
    """
    env = """# Copy to .env.local and fill values
NEYNAR_API_KEY=YOUR_NEYNAR_API_KEY
NEXT_PUBLIC_BASE_URL=http://localhost:3000
"""
    (Path(project_dir) / ".env.example").write_text(env, encoding="utf-8")
    return f"Wrote {project_dir}/.env.example"

def tool_validate_frame_meta(url: str) -> str:
    """
    Fetch a URL and validate minimal Frames meta tags exist.
    Required: fc:frame, fc:frame:post_url, at least one fc:frame:button:*
    """
    r = requests.get(url, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    def has(name: str) -> bool:
        return bool(soup.find("meta", attrs={"name": name}) or soup.find("meta", attrs={"property": name}))

    required = ["fc:frame", "fc:frame:post_url"]
    missing = [k for k in required if not has(k)]
    buttons = [m for m in soup.find_all("meta") if m.get("name", "").startswith("fc:frame:button:")]
    report = {
        "url": url,
        "ok": len(missing) == 0 and len(buttons) > 0,
        "missing": missing,
        "buttons_found": len(buttons),
        "notes": "This is a lightweight check; use a full validator for production."
    }
    return json.dumps(report, indent=2)

# ---------- Agent assembly ----------

def make_tools(project_dir_default: str = "./fc-app") -> List[FunctionTool]:
    return [
        FunctionTool.from_defaults(fn=tool_create_next_app, name="create_next_app",
                                   description="Create a TypeScript Next.js app with create-next-app"),
        FunctionTool.from_defaults(fn=tool_install_neynar_sdk, name="install_neynar_sdk",
                                   description="Install @neynar/nodejs-sdk in a Next.js project"),
        FunctionTool.from_defaults(fn=tool_add_neynar_client, name="add_neynar_client",
                                   description="Write src/lib/neynar.ts helper (server-side Neynar client)"),
        FunctionTool.from_defaults(fn=tool_add_basic_frame_route, name="add_basic_frame_route",
                                   description="Add a minimal Frame route with required meta tags"),
        FunctionTool.from_defaults(fn=tool_write_env_example, name="write_env_example",
                                   description="Create .env.example with NEYNAR_API_KEY and NEXT_PUBLIC_BASE_URL"),
        FunctionTool.from_defaults(fn=tool_validate_frame_meta, name="validate_frame_meta",
                                   description="Validate that a URL has required Frames meta tags"),
    ]

AGENT_SYSTEM_PROMPT = """You are a helpful Farcaster + Neynar coding assistant.
Use retrieval for doc-accurate answers. When the user asks to scaffold or modify a project,
use the tools to create a Next.js app, install @neynar/nodejs-sdk, add a basic Frame route,
and write an .env.example. After generating, remind the user how to run the app (npm run dev).
Prefer SIWN and server-side SDK usage for writes; never request private keys.
When asked to verify a frame page, use validate_frame_meta.
"""

def make_agent(index: VectorStoreIndex) -> ReActAgent:
    query_engine = index.as_query_engine(similarity_top_k=6)
    retrieval_tool = QueryEngineTool.from_defaults(
        query_engine=query_engine,
        name="neynar_docs",
        description="Answer questions strictly from Neynar + Frames documentation."
    )
    tools = [retrieval_tool] + make_tools()
    agent = ReActAgent(
        tools=tools,
        system_prompt=AGENT_SYSTEM_PROMPT,
        verbose=True,
    )
    return agent

# ---------- CLI ----------

def do_ingest():
    configure_llama_index()
    build_or_refresh_index(PERSIST_DIR)

async def do_chat():
    configure_llama_index()
    index = load_index(PERSIST_DIR)
    agent = make_agent(index)
    print("\n[chat] Neynar RAG + Vibecode Agent. Type 'exit' to quit.\n")
    while True:
        try:
            user = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nbye")
            break
        if not user:
            continue
        if user.lower() in {"exit", "quit"}:
            print("bye")
            break
        try:
            # For step-by-step chat
            response = await agent.run(user)
            print("\nassistant>", response.response.content.strip(), "\n")
            # If you want to see cited source nodes:
            if hasattr(response, "source_nodes") and response.source_nodes:
                print("[sources]")
                for i, n in enumerate(response.source_nodes[:4], 1):
                    meta = n.metadata or {}
                    src = meta.get("source") or meta.get("url") or "(unknown)"
                    print(f"  {i}. {src}")
                print()
        except Exception as e:
            print(f"[error] {e}\n")

def main():
    parser = argparse.ArgumentParser(description="Neynar RAG + Vibecode Agent")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("ingest", help="Scrape + index docs")
    sub.add_parser("chat", help="Chat with RAG + tools")

    args = parser.parse_args()
    if args.cmd == "ingest":
        do_ingest()
    elif args.cmd == "chat":
        asyncio.run(do_chat())
    else:
        parser.print_help()

if __name__ == "__main__":
    main()