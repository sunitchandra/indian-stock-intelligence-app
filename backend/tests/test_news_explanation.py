import pytest
from app.services.news_explanation import ArticleText, SourceError, fetch_article, explain_article

def test_extracts_article_without_script_or_navigation():
    parser = ArticleText()
    parser.feed('<nav>Menu</nav><main>Useful <script>ignore this</script>content</main>')
    assert ' '.join(parser.parts) == 'Useful  content'

def test_rejects_untrusted_source():
    with pytest.raises(SourceError):
        fetch_article('https://www.sebi.gov.in.attacker.example/article')

def test_openai_request_and_extraction(monkeypatch):
    class Response:
        def raise_for_status(self): pass
        def json(self): return {'status': 'completed', 'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': 'Explanation'}]}]}
    def post(url, **kwargs):
        assert url == 'https://api.openai.com/v1/responses'
        assert kwargs['json']['model'] == 'gpt-5.4-mini'
        assert kwargs['json']['store'] is False
        return Response()
    monkeypatch.setattr('app.services.news_explanation.requests.post', post)
    assert explain_article('key', 'gpt-5.4-mini', 'title', 'text') == 'Explanation'

def test_official_pdf_viewer_link_is_unwrapped_and_external_rejected():
    from app.services.news_explanation import pdf_link
    page = 'https://www.sebi.gov.in/enforcement/example.html'
    assert pdf_link(page, ['https://evil.example/f.pdf', '/web/?file=https%3A%2F%2Fwww.sebi.gov.in%2Fsebi_data%2Fattachdocs%2Forder.pdf']) == 'https://www.sebi.gov.in/sebi_data/attachdocs/order.pdf'
    assert pdf_link(page, ['/web/?file=https%3A%2F%2Fevil.example%2Forder.pdf']) is None

def test_saved_explanation_is_reused_and_regeneration_persists(monkeypatch):
    from types import SimpleNamespace
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.db.base import Base
    from app.models.news import NewsItem
    from app.api.v1.news import explain_news
    import app.core.config
    import app.services.news_explanation as service
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    monkeypatch.setattr(app.core.config, 'get_settings', lambda: SimpleNamespace(openai_api_key='key', openai_model='test-model'))
    calls = []
    monkeypatch.setattr(service, 'fetch_article', lambda url: 'source text')
    monkeypatch.setattr(service, 'explain_article', lambda *args: calls.append(args) or 'saved explanation')
    with Session(engine) as db:
        item = NewsItem(source='SEBI', title='Title', url='https://www.sebi.gov.in/test')
        db.add(item); db.commit()
        first = explain_news(item.id, False, db)
        db.expire_all()
        second = explain_news(item.id, False, db)
        assert not first['cached'] and second['cached'] and len(calls) == 1
        assert db.get(NewsItem, item.id).explanation_source_hash
        explain_news(item.id, True, db)
        assert len(calls) == 2
