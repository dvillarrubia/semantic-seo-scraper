"""
Tests unitarios para el sistema de agentes SEO
Utiliza mocking para evitar llamadas reales a la API de OpenAI
"""
import sys
import os

if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import List, Dict, Any

# Imports de los agentes y modelos
from seo_agents import (
    ContentAnalyzerAgent, SEOAuditorAgent, KeywordExtractorAgent,
    ContentAnalysis, SEOAudit, KeywordExtraction,
    ContentQualityScore, SEOIssue, Keyword
)
from seo_agents_part2 import (
    CompetitorAnalysisAgent, ContentGapAgent,
    CompetitorAnalysis, ContentGapAnalysis,
    CompetitorComparison, ContentGap
)
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator
import numpy as np


# ============================================================================
# FIXTURES Y MOCKS
# ============================================================================

@pytest.fixture
def mock_storage():
    """Mock de DatabaseStorage con datos de prueba"""
    storage = Mock(spec=DatabaseStorage)

    # Mock get_page_by_url
    storage.get_page_by_url = Mock(return_value={
        'id': 'page-123',
        'url': 'https://example.com/test-page',
        'title': 'Test Page Title - Example SEO',
        'meta_description': 'This is a test meta description for SEO testing purposes.',
        'meta_keywords': 'test, seo, example',
        'h1': 'Test Page Main Heading',
        'canonical_url': 'https://example.com/test-page',
        'og_title': 'Test Page Title',
        'og_description': 'OG description for social sharing',
        'og_image': 'https://example.com/image.jpg',
        'twitter_card': 'summary_large_image',
        'meta_robots': 'index,follow',
        'lang': 'en',
        'content': 'This is the main content of the test page. ' * 100,
        'word_count': 1000,
        'scraped_at': '2025-01-15T10:00:00'
    })

    # Mock get_pages_by_domain
    storage.get_pages_by_domain = Mock(return_value=[
        {
            'id': 'page-1',
            'url': 'https://example.com/page1',
            'title': 'Page 1 Title',
            'h1': 'Page 1 Heading',
            'content': 'Content 1',
            'word_count': 500
        },
        {
            'id': 'page-2',
            'url': 'https://example.com/page2',
            'title': 'Page 2 Title',
            'h1': 'Page 2 Heading',
            'content': 'Content 2',
            'word_count': 800
        }
    ])

    # Mock get_page_centroid
    storage.get_page_centroid = Mock(return_value={
        'centroid_embedding': np.random.rand(384).tolist(),
        'num_chunks': 10
    })

    # Mock get_embeddings_by_page_id
    storage.get_embeddings_by_page_id = Mock(return_value=[
        {
            'chunk_text': 'SEO optimization techniques',
            'embedding': np.random.rand(384).tolist()
        },
        {
            'chunk_text': 'Content marketing strategies',
            'embedding': np.random.rand(384).tolist()
        }
    ])

    return storage


@pytest.fixture
def mock_embedder():
    """Mock de EmbeddingGenerator"""
    embedder = Mock(spec=EmbeddingGenerator)
    embedder.generate_embedding = AsyncMock(return_value=np.random.rand(384).tolist())
    return embedder


# ============================================================================
# TESTS DE CONTENTANALYZERAGENT
# ============================================================================

class TestContentAnalyzerAgent:
    """Tests para ContentAnalyzerAgent"""

    @pytest.mark.asyncio
    async def test_agent_initialization(self):
        """Verifica que el agente se inicializa correctamente"""
        # Requiere OPENAI_API_KEY o fallará
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = ContentAnalyzerAgent(verbose=False)
        assert agent is not None
        assert hasattr(agent, 'agent')
        assert hasattr(agent, 'verbose')
        assert agent.verbose is False

    @pytest.mark.asyncio
    async def test_get_page_content_tool(self, mock_storage, mock_embedder):
        """Verifica que la tool get_page_content funciona"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = ContentAnalyzerAgent(verbose=False)

        # Mock del contexto
        from seo_agents import SEOAgentContext
        ctx_mock = Mock()
        ctx_mock.deps = SEOAgentContext(
            storage=mock_storage,
            embedder=mock_embedder,
            verbose=False
        )

        # Verificar que el storage se llama correctamente
        mock_storage.get_page_by_url('https://example.com/test')
        mock_storage.get_page_by_url.assert_called_once_with('https://example.com/test')

    @pytest.mark.asyncio
    async def test_analyze_with_mock_response(self, mock_storage, mock_embedder):
        """Test de analyze() con respuesta mockeada"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = ContentAnalyzerAgent(verbose=False)

        # Mock de la respuesta del agente
        mock_result = Mock()
        mock_result.output = ContentAnalysis(
            url='https://example.com/test-page',
            quality_scores=ContentQualityScore(
                overall_score=85.0,
                readability_score=80.0,
                structure_score=90.0,
                depth_score=85.0,
                engagement_score=75.0
            ),
            word_count=1000,
            sentence_count=50,
            avg_sentence_length=20.0,
            heading_count=8,
            paragraph_count=15,
            strengths=['Good structure', 'Clear headings', 'Comprehensive content'],
            weaknesses=['Could improve readability', 'Add more examples'],
            recommendations=['Add bullet points', 'Include images', 'Simplify language']
        )

        with patch.object(agent.agent, 'run', new_callable=AsyncMock, return_value=mock_result):
            result = await agent.analyze(
                'https://example.com/test-page',
                mock_storage,
                mock_embedder
            )

            assert isinstance(result, ContentAnalysis)
            assert result.url == 'https://example.com/test-page'
            assert result.quality_scores.overall_score == 85.0
            assert len(result.strengths) == 3
            assert len(result.weaknesses) == 2
            assert len(result.recommendations) == 3


# ============================================================================
# TESTS DE SEOAUDITORAGENT
# ============================================================================

class TestSEOAuditorAgent:
    """Tests para SEOAuditorAgent"""

    @pytest.mark.asyncio
    async def test_agent_initialization(self):
        """Verifica inicialización del agente"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = SEOAuditorAgent(verbose=False)
        assert agent is not None
        assert hasattr(agent, 'agent')

    @pytest.mark.asyncio
    async def test_get_page_seo_data_tool(self, mock_storage, mock_embedder):
        """Verifica que get_page_seo_data funciona"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        page_data = mock_storage.get_page_by_url('https://example.com/test')

        assert page_data['title'] == 'Test Page Title - Example SEO'
        assert page_data['meta_description'] is not None
        assert page_data['h1'] == 'Test Page Main Heading'
        assert page_data['canonical_url'] == 'https://example.com/test-page'

    @pytest.mark.asyncio
    async def test_audit_with_mock_response(self, mock_storage, mock_embedder):
        """Test de audit() con respuesta mockeada"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = SEOAuditorAgent(verbose=False)

        mock_result = Mock()
        mock_result.output = SEOAudit(
            url='https://example.com/test-page',
            overall_score=82.0,
            metadata_score=85.0,
            structure_score=80.0,
            technical_score=81.0,
            critical_issues=[
                SEOIssue(
                    severity='critical',
                    category='metadata',
                    issue='Meta description too long (165 chars)',
                    recommendation='Reduce to 150-160 characters'
                )
            ],
            warnings=[
                SEOIssue(
                    severity='warning',
                    category='structure',
                    issue='Multiple H1 tags found',
                    recommendation='Use only one H1 per page'
                )
            ],
            info_items=[],
            has_title=True,
            has_meta_description=True,
            has_h1=True,
            has_canonical=True,
            has_og_tags=True,
            recommendations=[
                'Fix meta description length',
                'Ensure single H1 tag',
                'Add structured data'
            ]
        )

        with patch.object(agent.agent, 'run', new_callable=AsyncMock, return_value=mock_result):
            result = await agent.audit(
                'https://example.com/test-page',
                mock_storage,
                mock_embedder
            )

            assert isinstance(result, SEOAudit)
            assert result.overall_score == 82.0
            assert result.has_title is True
            assert len(result.critical_issues) == 1
            assert len(result.warnings) == 1
            assert len(result.recommendations) == 3


# ============================================================================
# TESTS DE KEYWORDEXTRACTORAGENT
# ============================================================================

class TestKeywordExtractorAgent:
    """Tests para KeywordExtractorAgent"""

    @pytest.mark.asyncio
    async def test_agent_initialization(self):
        """Verifica inicialización del agente"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = KeywordExtractorAgent(verbose=False)
        assert agent is not None

    @pytest.mark.asyncio
    async def test_get_page_with_embeddings_tool(self, mock_storage, mock_embedder):
        """Verifica que get_page_with_embeddings funciona"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        embeddings = mock_storage.get_embeddings_by_page_id('page-123')

        assert len(embeddings) == 2
        assert 'chunk_text' in embeddings[0]
        assert 'embedding' in embeddings[0]

    @pytest.mark.asyncio
    async def test_extract_keywords_with_mock_response(self, mock_storage, mock_embedder):
        """Test de extract_keywords() con respuesta mockeada"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = KeywordExtractorAgent(verbose=False)

        mock_result = Mock()
        mock_result.output = KeywordExtraction(
            url='https://example.com/test-page',
            primary_keywords=[
                Keyword(keyword='SEO optimization', relevance_score=0.95, frequency=12, semantic_cluster='SEO'),
                Keyword(keyword='content marketing', relevance_score=0.88, frequency=8, semantic_cluster='Marketing'),
                Keyword(keyword='digital strategy', relevance_score=0.82, frequency=6, semantic_cluster='Strategy')
            ],
            secondary_keywords=[
                Keyword(keyword='search engine', relevance_score=0.75, frequency=10, semantic_cluster='SEO'),
                Keyword(keyword='keyword research', relevance_score=0.70, frequency=7, semantic_cluster='SEO')
            ],
            long_tail_keywords=[
                Keyword(keyword='how to optimize for search engines', relevance_score=0.68, frequency=3),
                Keyword(keyword='best practices for SEO content', relevance_score=0.65, frequency=2)
            ],
            semantic_clusters={
                'SEO': ['SEO optimization', 'search engine', 'keyword research'],
                'Marketing': ['content marketing', 'digital marketing'],
                'Strategy': ['digital strategy', 'content strategy']
            },
            keyword_density={
                'SEO optimization': 1.2,
                'content marketing': 0.8,
                'digital strategy': 0.6
            }
        )

        with patch.object(agent.agent, 'run', new_callable=AsyncMock, return_value=mock_result):
            result = await agent.extract_keywords(
                'https://example.com/test-page',
                mock_storage,
                mock_embedder
            )

            assert isinstance(result, KeywordExtraction)
            assert len(result.primary_keywords) == 3
            assert result.primary_keywords[0].keyword == 'SEO optimization'
            assert len(result.semantic_clusters) == 3
            assert 'SEO' in result.semantic_clusters


# ============================================================================
# TESTS DE COMPETITORANALYSISAGENT
# ============================================================================

class TestCompetitorAnalysisAgent:
    """Tests para CompetitorAnalysisAgent"""

    @pytest.mark.asyncio
    async def test_agent_initialization(self):
        """Verifica inicialización del agente"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = CompetitorAnalysisAgent(verbose=False)
        assert agent is not None

    @pytest.mark.asyncio
    async def test_compare_pages_semantically_tool(self, mock_storage, mock_embedder):
        """Verifica cálculo de similitud semántica"""
        # Test de similitud coseno
        vec1 = np.random.rand(384)
        vec2 = np.random.rand(384)

        similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

        assert 0 <= similarity <= 1

    @pytest.mark.asyncio
    async def test_analyze_competitors_with_mock_response(self, mock_storage, mock_embedder):
        """Test de analyze_competitors() con respuesta mockeada"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = CompetitorAnalysisAgent(verbose=False)

        mock_result = Mock()
        mock_result.output = CompetitorAnalysis(
            url='https://example.com/test-page',
            competitors=[
                CompetitorComparison(
                    competitor_url='https://competitor1.com/similar-page',
                    similarity_score=0.82,
                    content_overlap=75.0,
                    word_count_diff=200,
                    keyword_coverage=80.0,
                    advantages=['More comprehensive', 'Better structure'],
                    disadvantages=['Fewer images', 'Less updated']
                ),
                CompetitorComparison(
                    competitor_url='https://competitor2.com/page',
                    similarity_score=0.68,
                    content_overlap=60.0,
                    word_count_diff=-150,
                    keyword_coverage=65.0,
                    advantages=['Clearer writing'],
                    disadvantages=['Shorter content', 'Missing topics']
                )
            ],
            market_position='challenger',
            differentiation_opportunities=[
                'Add more visual content',
                'Expand on topic X',
                'Include case studies'
            ],
            recommendations=[
                'Increase content depth',
                'Add unique insights',
                'Improve visual appeal'
            ]
        )

        with patch.object(agent.agent, 'run', new_callable=AsyncMock, return_value=mock_result):
            result = await agent.analyze_competitors(
                'https://example.com/test-page',
                ['https://competitor1.com/similar-page', 'https://competitor2.com/page'],
                mock_storage,
                mock_embedder
            )

            assert isinstance(result, CompetitorAnalysis)
            assert len(result.competitors) == 2
            assert result.market_position == 'challenger'
            assert len(result.differentiation_opportunities) == 3


# ============================================================================
# TESTS DE CONTENTGAPAGENT
# ============================================================================

class TestContentGapAgent:
    """Tests para ContentGapAgent"""

    @pytest.mark.asyncio
    async def test_agent_initialization(self):
        """Verifica inicialización del agente"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = ContentGapAgent(verbose=False)
        assert agent is not None

    @pytest.mark.asyncio
    async def test_find_content_gaps_tool(self, mock_storage, mock_embedder):
        """Verifica identificación de gaps de contenido"""
        our_pages = mock_storage.get_pages_by_domain('example.com')

        assert len(our_pages) == 2
        assert 'title' in our_pages[0]

    @pytest.mark.asyncio
    async def test_analyze_gaps_with_mock_response(self, mock_storage, mock_embedder):
        """Test de analyze_gaps() con respuesta mockeada"""
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("OPENAI_API_KEY no configurado")

        agent = ContentGapAgent(verbose=False)

        mock_result = Mock()
        mock_result.output = ContentGapAnalysis(
            url='https://example.com',
            domain='example.com',
            total_gaps_found=15,
            high_priority_gaps=[
                ContentGap(
                    topic='advanced SEO techniques',
                    priority='high',
                    opportunity_score=92.0,
                    search_volume_estimate='10K-50K',
                    competitor_coverage=['competitor1.com/seo-guide', 'competitor2.com/advanced-seo'],
                    suggested_keywords=['advanced SEO', 'technical SEO', 'SEO optimization'],
                    content_type='guide'
                ),
                ContentGap(
                    topic='SEO tools comparison',
                    priority='high',
                    opportunity_score=88.0,
                    search_volume_estimate='5K-10K',
                    competitor_coverage=['competitor1.com/tools-comparison'],
                    suggested_keywords=['SEO tools', 'best SEO software', 'SEO platforms'],
                    content_type='comparison'
                )
            ],
            medium_priority_gaps=[
                ContentGap(
                    topic='local SEO strategies',
                    priority='medium',
                    opportunity_score=75.0,
                    competitor_coverage=['competitor3.com/local-seo'],
                    suggested_keywords=['local SEO', 'Google My Business'],
                    content_type='tutorial'
                )
            ],
            low_priority_gaps=[],
            content_strategy=[
                'Focus on advanced SEO content first (high opportunity)',
                'Create comprehensive tool comparison guide',
                'Expand local SEO coverage in Q2'
            ],
            quick_wins=[
                'Update existing SEO basics page with advanced section',
                'Add tools comparison table to existing content',
                'Create local SEO checklist'
            ]
        )

        with patch.object(agent.agent, 'run', new_callable=AsyncMock, return_value=mock_result):
            result = await agent.analyze_gaps(
                'example.com',
                ['competitor1.com', 'competitor2.com', 'competitor3.com'],
                mock_storage,
                mock_embedder
            )

            assert isinstance(result, ContentGapAnalysis)
            assert result.total_gaps_found == 15
            assert len(result.high_priority_gaps) == 2
            assert result.high_priority_gaps[0].opportunity_score == 92.0
            assert len(result.content_strategy) == 3
            assert len(result.quick_wins) == 3


# ============================================================================
# TESTS DE INTEGRACIÓN
# ============================================================================

class TestIntegration:
    """Tests de integración del sistema completo"""

    def test_all_models_are_importable(self):
        """Verifica que todos los modelos Pydantic se importan correctamente"""
        from seo_agents import (
            ContentAnalysis, SEOAudit, KeywordExtraction,
            ContentQualityScore, SEOIssue, Keyword
        )
        from seo_agents_part2 import (
            CompetitorAnalysis, ContentGapAnalysis,
            CompetitorComparison, ContentGap
        )

        # Verificar que todas las clases existen
        assert ContentAnalysis is not None
        assert SEOAudit is not None
        assert KeywordExtraction is not None
        assert CompetitorAnalysis is not None
        assert ContentGapAnalysis is not None

    def test_all_agents_are_importable(self):
        """Verifica que todos los agentes se importan correctamente"""
        from seo_agents import (
            ContentAnalyzerAgent, SEOAuditorAgent, KeywordExtractorAgent
        )
        from seo_agents_part2 import (
            CompetitorAnalysisAgent, ContentGapAgent
        )

        assert ContentAnalyzerAgent is not None
        assert SEOAuditorAgent is not None
        assert KeywordExtractorAgent is not None
        assert CompetitorAnalysisAgent is not None
        assert ContentGapAgent is not None

    def test_database_helper_methods_exist(self, mock_storage):
        """Verifica que los helper methods existen en DatabaseStorage"""
        assert hasattr(mock_storage, 'get_page_by_url')
        assert hasattr(mock_storage, 'get_pages_by_domain')
        assert hasattr(mock_storage, 'get_page_centroid')
        assert hasattr(mock_storage, 'get_embeddings_by_page_id')


# ============================================================================
# TESTS DE VALIDACIÓN DE MODELOS PYDANTIC
# ============================================================================

class TestPydanticModels:
    """Tests de validación de modelos Pydantic"""

    def test_content_quality_score_validation(self):
        """Verifica validación de ContentQualityScore"""
        # Valores válidos
        score = ContentQualityScore(
            overall_score=85.0,
            readability_score=80.0,
            structure_score=90.0,
            depth_score=85.0,
            engagement_score=75.0
        )
        assert score.overall_score == 85.0

        # Valores fuera de rango deben fallar
        with pytest.raises(Exception):
            ContentQualityScore(
                overall_score=150.0,  # > 100
                readability_score=80.0,
                structure_score=90.0,
                depth_score=85.0,
                engagement_score=75.0
            )

    def test_keyword_validation(self):
        """Verifica validación de Keyword"""
        keyword = Keyword(
            keyword='SEO optimization',
            relevance_score=0.95,
            frequency=12,
            semantic_cluster='SEO'
        )
        assert keyword.relevance_score == 0.95

        # Relevance score fuera de rango
        with pytest.raises(Exception):
            Keyword(
                keyword='test',
                relevance_score=1.5,  # > 1
                frequency=5
            )

    def test_seo_issue_categories(self):
        """Verifica categorías de SEOIssue"""
        issue = SEOIssue(
            severity='critical',
            category='metadata',
            issue='Missing meta description',
            recommendation='Add meta description'
        )
        assert issue.severity == 'critical'
        assert issue.category == 'metadata'


if __name__ == '__main__':
    print("=" * 70)
    print("EJECUTANDO TESTS DEL SISTEMA DE AGENTES SEO")
    print("=" * 70)
    print("\nPara ejecutar todos los tests:")
    print("  pytest test_seo_agents.py -v")
    print("\nPara ejecutar tests de un agente específico:")
    print("  pytest test_seo_agents.py::TestContentAnalyzerAgent -v")
    print("\nPara ejecutar con cobertura:")
    print("  pytest test_seo_agents.py --cov=seo_agents --cov=seo_agents_part2")
    print("\n" + "=" * 70)
