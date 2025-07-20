import os
import pytest
from rag.core.document.metadata import EnrichDocument, QAPairs, Summary, KeywordsTopic
from openai import AsyncOpenAI

MODEL_NAME = os.environ.get("OPENAI_MODEL")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL")


@pytest.mark.skipif(
    condition=not all([MODEL_NAME, OPENAI_API_KEY, OPENAI_BASE_URL]), reason=""
)
@pytest.mark.asyncio
async def test_enrich_document():
    obj = EnrichDocument(
        model_name=MODEL_NAME,
        client=AsyncOpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL),
    )
    text = """
    Johann Carl Friedrich Gauß (/ˈjoːhan ˈkaʁl ˈfʁiːdʁɪç ˈɡaʊs/[note 1] Écouterⓘ ; traditionnellement transcrit Gauss en français ; Carolus Fridericus Gauss en latin), né le 30 avril 1777 à Brunswick et mort le 23 février 1855 à Göttingen, est un mathématicien, astronome et physicien allemand. Il a apporté de très importantes contributions à ces trois domaines. Surnommé « le prince des mathématiciens », il est considéré comme l'un des plus grands mathématiciens de tous les temps.

La qualité extraordinaire de ses travaux scientifiques était déjà reconnue par ses contemporains. Dès 1856, le roi de Hanovre fit graver des pièces commémoratives avec l'image de Gauss et l'inscription Mathematicorum Principi (« au prince des mathématiciens » en latin). Gauss n'ayant publié qu'une partie de ses découvertes, la postérité découvrit surtout l'étendue de ses travaux lors de la publication de ses Œuvres, de son journal et d'une partie de ses archives, à la fin du XIXe siècle.

Gauss dirigea l'Observatoire de Göttingen et ne travailla pas comme professeur de mathématiques — d'ailleurs il n'aimait guère enseigner — mais il encouragea plusieurs de ses étudiants, qui devinrent d'importants mathématiciens, notamment Gotthold Eisenstein et Bernhard Riemann.
    """  # noqa 501
    schemas = [QAPairs, Summary, KeywordsTopic]
    results = await obj.process(
        texts=[text],
        metadata_schema=schemas,
    )
    for result in results:
        for schema in schemas:
            assert schema.__name__ in result["metadata"]
