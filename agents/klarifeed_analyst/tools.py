import logging
import requests
import trafilatura

logger = logging.getLogger(__name__)

EXCERPT_LIMIT = 4000

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}


def read_article(url: str) -> dict:
    """Lê e extrai o conteúdo textual de um artigo a partir de sua URL.

    Use esta ferramenta quando precisar consultar o conteúdo completo de uma
    notícia referenciada para aprofundar sua análise ou responder ao usuário
    com maior precisão. Os links disponíveis estão nas referências do artigo
    em contexto.

    Args:
        url: URL do artigo a ser lido.

    Returns:
        Dicionário com 'url', 'content' (trecho de até 4.000 caracteres) e
        opcionalmente 'error' caso o artigo não possa ser acessado.
    """
    try:
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            response = requests.get(url, headers=_HEADERS, timeout=12)
            response.raise_for_status()
            downloaded = response.content

        content = trafilatura.extract(
            downloaded,
            include_comments=False,
            include_tables=False,
        )

        if not content:
            return {"url": url, "error": "Não foi possível extrair conteúdo desta página."}

        return {"url": url, "content": content[:EXCERPT_LIMIT]}

    except Exception as e:
        logger.warning(f"read_article failed for {url}: {e}")
        return {"url": url, "error": f"Falha ao acessar o artigo: {str(e)}"}
