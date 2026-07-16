# OpenKB Forge

OpenKB Forge is a personal, experimental automation framework built on
[OpenKB](https://github.com/VectifyAI/OpenKB). I developed this framework idea
while building a knowledge-base Q&A assistant for a company, and this repository
publishes only the generic framework idea and its independent implementation.
It turns a pair of files -- an original source and a reviewed UTF-8 Markdown
transcription -- into an OpenKB knowledge base with stable document IDs,
auditable source metadata, query rewriting, fallback retrieval, deterministic
citations, a REST API, and a small operator UI.

This is a personal open-source project. It is not a company project and is not
affiliated with, sponsored by, endorsed by, or published on behalf of any
company. It contains no company documents, datasets, endpoints, credentials,
business rules, or deliverables. Discussion and contributions are welcome.

中文说明：这是我在为公司建立知识库问答助手的过程中，围绕 OpenKB 写下的一个
个人实验性框架。本仓库只发布通用框架思路及其独立实现，不是公司项目，不代表、
不隶属于、也不受任何公司背书；不包含任何公司的文档、数据、接口、凭据、业务规则
或交付物。欢迎讨论。

OpenKB Forge contains no knowledge documents. User uploads and generated wiki
files live under the configured runtime data directory, which is excluded from
source control.

## What it adds to OpenKB

- Non-interactive project creation and paired-file ingestion.
- Stable `DOC-00001` identifiers and content-hash deduplication.
- Provider adapters for standard OpenAI and custom OpenAI-compatible endpoints.
- A LiteLLM adapter for other providers supported by LiteLLM.
- Deterministic rewrite rules before an optional constrained LLM rewrite.
- Original-question fallback when a rewrite produces no document citation.
- A source registry and a deterministic `Sources` table.
- FastAPI endpoints, background build jobs, CLI commands, and a web UI.

OpenKB remains responsible for document compilation, summaries, concepts,
entities, PageIndex integration, and agent-based retrieval.

## Source links are a data contract

If answers must contain a clickable link to the original source, the uploaded
Markdown **must contain that original URL**. Uploading a PDF or another binary
file does not allow OpenKB Forge to infer the webpage, document-management URL,
or intranet route from which the file came.

The recommended format is YAML frontmatter:

```markdown
---
title: "Remote Work Policy"
source_label: "Policy portal"
source_url: "https://example.com/policies/remote-work"
---

# Remote Work Policy
...
```

This explicit Markdown form is also supported:

```markdown
Source: [Policy portal](https://example.com/policies/remote-work)
```

The pipeline extracts the URL before OpenKB compilation and stores it in the
project's `source_references.json`. During question answering, the model only
names the `DOC` IDs it used. OpenKB Forge then builds the final source table from
that registry, so the model never invents or rewrites source URLs.

When the Markdown has no original URL, ingestion still succeeds, but the source
status is `missing_url` and the answer cannot provide a direct original-source
link. The uploaded filename remains visible for auditing.

中文说明：如果希望回答末尾直接出现原始文件或内网页面的链接，扫描或
OCR 生成的 Markdown 中必须保留原始 URL。只上传 PDF 和正文 Markdown，
但 Markdown 中没有原链接时，框架只能显示 `missing_url`，不能可靠推断链接。

## Quick start

Python 3.11 or newer is required. OpenKB is installed as a normal dependency.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp config.example.yaml config.yaml
```

On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item config.example.yaml config.yaml
```

Configure the model through environment variables:

```bash
export KB_LLM_BASE_URL="https://api.openai.com/v1"
export KB_LLM_MODEL="your-model-name"
export KB_LLM_API_KEY="your-api-key"
```

Then start the API and operator UI:

```bash
kbforge serve --host 127.0.0.1 --port 18080
```

Open `http://127.0.0.1:18080/`, create a project, and upload the two files.

## Provider configuration

### Standard OpenAI or OpenAI-compatible server

```yaml
provider:
  type: openai_compatible
  model: ${KB_LLM_MODEL}
  base_url: ${KB_LLM_BASE_URL}
  api_key_env: KB_LLM_API_KEY
  extra_headers: {}
  environment: {}
```

This same adapter works with many company gateways and local servers. Set the
custom base URL, model name, optional headers, and any environment variables
required by that deployment. No company-specific endpoint is built in.

An API key may be inserted directly for local experimentation:

```yaml
provider:
  type: openai_compatible
  model: example-model
  base_url: http://127.0.0.1:1234/v1
  api_key: local-development-key
```

Do not commit direct keys. Environment variables or a deployment secret manager
are the recommended production mechanism.

### Other LiteLLM providers

```yaml
provider:
  type: litellm
  model: provider/model-name
  api_key_env: KB_LLM_API_KEY
  environment: {}
```

The `LLMProvider` abstract class is the extension point for a server that needs
custom authentication, request signing, TLS handling, or a nonstandard API.

## CLI workflow

```bash
kbforge create-project handbook
kbforge add handbook \
  --source examples/synthetic/remote-work-policy.txt \
  --markdown examples/synthetic/remote-work-policy.md
kbforge query handbook "How many remote days are allowed?"
```

Local deterministic rewrite rules can be placed at:

```text
data/projects/<project-id>/rewrite_rules.yaml
```

Use `rewrite_rules.example.yaml` as the schema. Rules run before the LLM and are
appropriate for stable product names, abbreviations, or common internal wording.

## REST API

```text
GET  /health
GET  /v1/provider/health
POST /v1/projects
GET  /v1/projects/{project_id}/status
POST /v1/projects/{project_id}/documents
GET  /v1/projects/{project_id}/jobs/{job_id}
POST /v1/projects/{project_id}/chat
```

Document upload uses multipart fields `source_file`, `markdown_file`, and the
optional `title`. The endpoint returns a job ID immediately; poll the job route
until its state is `added`, `skipped`, or `failed`.

## Runtime data layout

```text
data/projects/<project-id>/
  uploads/source/       original files, kept private
  uploads/markdown/     reviewed Markdown, kept private
  staging/              DOC-prefixed OpenKB input
  jobs/                 persistent build status
  manifest.json         hashes used for deduplication
  kb/                   generated OpenKB knowledge base
    validation/source_references.json
```

Do not publish this directory. For containers, mount it as a private volume.

## Docker

```bash
cp config.example.yaml config.yaml
docker compose up --build
```

Set `KB_LLM_BASE_URL`, `KB_LLM_MODEL`, and `KB_LLM_API_KEY` in the shell or a
local `.env` file that is never committed.

## Security and project status

This is an early MVP. It intentionally does not include authentication or
tenant isolation. Put it behind an authenticated gateway before exposing it on
a network. Uploaded files may contain confidential material and must be stored
on access-controlled volumes.

See [SECURITY.md](SECURITY.md) for deployment boundaries. All repository
fixtures are fictional and use `example.com`; real knowledge bases are not part
of this project.

## Upstream and license

OpenKB Forge is an independent derivative integration, not an official Vectify
AI project. OpenKB is Copyright 2026 Vectify AI and is distributed under the
Apache License 2.0. OpenKB Forge uses the same license for straightforward
redistribution and attribution. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

