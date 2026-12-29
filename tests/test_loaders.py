from pathlib import Path

from app.rag.loaders import load_document


def test_load_markdown(tmp_path: Path):
    path = tmp_path / "overview.md"
    path.write_text("# Title\n\nDemoDesk supports SAML SSO on Enterprise.", encoding="utf-8")
    documents = load_document(path, "doc-1", "overview.md")
    assert len(documents) == 1
    assert "SAML SSO" in documents[0].page_content
    assert documents[0].metadata["filename"] == "overview.md"


def test_load_html_strips_scripts(tmp_path: Path):
    path = tmp_path / "page.html"
    path.write_text(
        "<html><body><h1>SLA</h1><script>alert(1)</script><p>99.9% uptime</p></body></html>",
        encoding="utf-8",
    )
    documents = load_document(path, "doc-2", "page.html")
    assert "99.9% uptime" in documents[0].page_content
    assert "alert" not in documents[0].page_content
