# Contributing

Do not submit real company documents, scanned files, knowledge-base outputs,
private URLs, credentials, or model transcripts. Tests and examples must use
newly written fictional content and reserved domains such as `example.com`.

Before opening a pull request:

```bash
python -m pytest
python scripts/check_public_repo.py
```

Provider integrations should implement `kbforge.providers.base.LLMProvider` and
must not hard-code credentials, organization names, or private endpoints.

