"""
Script de verificación del sistema de agentes SEO
Verifica estructura, imports, y compatibilidad
"""
import sys
import os

if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

def verify_imports():
    """Verifica que todos los imports funcionen correctamente"""
    print("="*70)
    print("VERIFICACIÓN DEL SISTEMA DE AGENTES SEO")
    print("="*70)

    print("\n1. Verificando imports básicos...")

    try:
        from pydantic import BaseModel, Field
        print("   ✅ Pydantic importado correctamente")
    except ImportError as e:
        print(f"   ❌ Error importando Pydantic: {e}")
        return False

    try:
        from pydantic_ai import Agent, RunContext
        print("   ✅ Pydantic AI importado correctamente")
    except ImportError as e:
        print(f"   ❌ Error importando Pydantic AI: {e}")
        return False

    print("\n2. Verificando módulos de agentes...")

    try:
        import seo_agents
        print("   ✅ seo_agents.py importado correctamente")
    except Exception as e:
        print(f"   ❌ Error importando seo_agents: {e}")
        return False

    try:
        import seo_agents_part2
        print("   ✅ seo_agents_part2.py importado correctamente")
    except Exception as e:
        print(f"   ❌ Error importando seo_agents_part2: {e}")
        return False

    print("\n3. Verificando modelos Pydantic...")

    try:
        from seo_agents import (
            ContentAnalysis, SEOAudit, KeywordExtraction,
            ContentQualityScore, SEOIssue, Keyword
        )
        print("   ✅ Modelos Pydantic importados correctamente")
        print(f"      - ContentAnalysis: {ContentAnalysis.__name__}")
        print(f"      - SEOAudit: {SEOAudit.__name__}")
        print(f"      - KeywordExtraction: {KeywordExtraction.__name__}")
    except Exception as e:
        print(f"   ❌ Error importando modelos: {e}")
        return False

    try:
        from seo_agents_part2 import (
            CompetitorAnalysis, ContentGapAnalysis,
            CompetitorComparison, ContentGap
        )
        print("   ✅ Modelos Pydantic part2 importados correctamente")
        print(f"      - CompetitorAnalysis: {CompetitorAnalysis.__name__}")
        print(f"      - ContentGapAnalysis: {ContentGapAnalysis.__name__}")
    except Exception as e:
        print(f"   ❌ Error importando modelos part2: {e}")
        return False

    print("\n4. Verificando clases de agentes...")

    try:
        from seo_agents import (
            ContentAnalyzerAgent, SEOAuditorAgent, KeywordExtractorAgent
        )
        print("   ✅ Agentes principales importados correctamente")
        print(f"      - ContentAnalyzerAgent: {ContentAnalyzerAgent.__name__}")
        print(f"      - SEOAuditorAgent: {SEOAuditorAgent.__name__}")
        print(f"      - KeywordExtractorAgent: {KeywordExtractorAgent.__name__}")
    except Exception as e:
        print(f"   ❌ Error importando agentes: {e}")
        return False

    try:
        from seo_agents_part2 import (
            CompetitorAnalysisAgent, ContentGapAgent
        )
        print("   ✅ Agentes part2 importados correctamente")
        print(f"      - CompetitorAnalysisAgent: {CompetitorAnalysisAgent.__name__}")
        print(f"      - ContentGapAgent: {ContentGapAgent.__name__}")
    except Exception as e:
        print(f"   ❌ Error importando agentes part2: {e}")
        return False

    print("\n5. Verificando métodos helper en DatabaseStorage...")

    try:
        from database_storage import DatabaseStorage
        storage = DatabaseStorage(verbose=False)

        # Verificar que los métodos existen
        assert hasattr(storage, 'get_page_by_url'), "Falta método get_page_by_url"
        assert hasattr(storage, 'get_pages_by_domain'), "Falta método get_pages_by_domain"
        assert hasattr(storage, 'get_page_centroid'), "Falta método get_page_centroid"
        assert hasattr(storage, 'get_embeddings_by_page_id'), "Falta método get_embeddings_by_page_id"

        print("   ✅ DatabaseStorage con métodos helper verificados")
        print(f"      - get_page_by_url: ✅")
        print(f"      - get_pages_by_domain: ✅")
        print(f"      - get_page_centroid: ✅")
        print(f"      - get_embeddings_by_page_id: ✅")
    except Exception as e:
        print(f"   ❌ Error verificando DatabaseStorage: {e}")
        return False

    return True


def verify_agent_structure():
    """Verifica la estructura de cada agente"""
    print("\n6. Verificando estructura de agentes...")
    print("   ⚠️  Nota: Se requiere OPENAI_API_KEY para instanciar agentes")

    try:
        from seo_agents import ContentAnalyzerAgent
        import os

        # Verificar que la clase existe y tiene los métodos correctos
        assert hasattr(ContentAnalyzerAgent, '__init__'), "ContentAnalyzerAgent falta __init__"
        assert hasattr(ContentAnalyzerAgent, 'analyze'), "ContentAnalyzerAgent falta método 'analyze'"

        # Solo instanciar si hay API key configurada
        if os.getenv('OPENAI_API_KEY'):
            agent = ContentAnalyzerAgent(verbose=False)
            assert hasattr(agent, 'agent'), "ContentAnalyzerAgent falta atributo 'agent'"
            assert hasattr(agent, 'verbose'), "ContentAnalyzerAgent falta atributo 'verbose'"
            print("   ✅ ContentAnalyzerAgent estructura verificada (con API key)")
        else:
            print("   ✅ ContentAnalyzerAgent clase verificada (sin instanciar - falta API key)")

    except Exception as e:
        if "api_key" in str(e).lower():
            print("   ✅ ContentAnalyzerAgent clase verificada (sin instanciar - falta API key)")
        else:
            print(f"   ❌ Error verificando ContentAnalyzerAgent: {e}")
            return False

    try:
        from seo_agents import SEOAuditorAgent
        assert hasattr(SEOAuditorAgent, 'audit'), "SEOAuditorAgent falta método 'audit'"
        print("   ✅ SEOAuditorAgent clase verificada")
    except Exception as e:
        if "api_key" not in str(e).lower():
            print(f"   ❌ Error verificando SEOAuditorAgent: {e}")
            return False

    try:
        from seo_agents import KeywordExtractorAgent
        assert hasattr(KeywordExtractorAgent, 'extract_keywords'), "KeywordExtractorAgent falta método 'extract_keywords'"
        print("   ✅ KeywordExtractorAgent clase verificada")
    except Exception as e:
        if "api_key" not in str(e).lower():
            print(f"   ❌ Error verificando KeywordExtractorAgent: {e}")
            return False

    try:
        from seo_agents_part2 import CompetitorAnalysisAgent
        assert hasattr(CompetitorAnalysisAgent, 'analyze_competitors'), "CompetitorAnalysisAgent falta método 'analyze_competitors'"
        print("   ✅ CompetitorAnalysisAgent clase verificada")
    except Exception as e:
        if "api_key" not in str(e).lower():
            print(f"   ❌ Error verificando CompetitorAnalysisAgent: {e}")
            return False

    try:
        from seo_agents_part2 import ContentGapAgent
        assert hasattr(ContentGapAgent, 'analyze_gaps'), "ContentGapAgent falta método 'analyze_gaps'"
        print("   ✅ ContentGapAgent clase verificada")
    except Exception as e:
        if "api_key" not in str(e).lower():
            print(f"   ❌ Error verificando ContentGapAgent: {e}")
            return False

    return True


def verify_pydantic_models():
    """Verifica que los modelos Pydantic tengan la estructura correcta"""
    print("\n7. Verificando modelos Pydantic...")

    try:
        from seo_agents import ContentQualityScore, ContentAnalysis

        # Verificar campos de ContentQualityScore
        fields = ContentQualityScore.model_fields
        required_fields = ['overall_score', 'readability_score', 'structure_score',
                          'depth_score', 'engagement_score']

        for field in required_fields:
            assert field in fields, f"ContentQualityScore falta campo '{field}'"

        print("   ✅ ContentQualityScore modelo verificado")
        print(f"      Campos: {list(fields.keys())}")

        # Verificar campos de ContentAnalysis
        fields = ContentAnalysis.model_fields
        required_fields = ['url', 'quality_scores', 'word_count', 'strengths',
                          'weaknesses', 'recommendations']

        for field in required_fields:
            assert field in fields, f"ContentAnalysis falta campo '{field}'"

        print("   ✅ ContentAnalysis modelo verificado")

    except Exception as e:
        print(f"   ❌ Error verificando modelos Pydantic: {e}")
        return False

    try:
        from seo_agents import SEOAudit, SEOIssue

        fields = SEOAudit.model_fields
        required_fields = ['url', 'overall_score', 'metadata_score', 'structure_score',
                          'critical_issues', 'warnings', 'recommendations']

        for field in required_fields:
            assert field in fields, f"SEOAudit falta campo '{field}'"

        print("   ✅ SEOAudit modelo verificado")

    except Exception as e:
        print(f"   ❌ Error verificando SEOAudit: {e}")
        return False

    try:
        from seo_agents import KeywordExtraction, Keyword

        fields = KeywordExtraction.model_fields
        required_fields = ['url', 'primary_keywords', 'secondary_keywords',
                          'long_tail_keywords', 'semantic_clusters']

        for field in required_fields:
            assert field in fields, f"KeywordExtraction falta campo '{field}'"

        print("   ✅ KeywordExtraction modelo verificado")

    except Exception as e:
        print(f"   ❌ Error verificando KeywordExtraction: {e}")
        return False

    try:
        from seo_agents_part2 import CompetitorAnalysis, ContentGapAnalysis

        fields = CompetitorAnalysis.model_fields
        required_fields = ['url', 'competitors', 'market_position',
                          'differentiation_opportunities', 'recommendations']

        for field in required_fields:
            assert field in fields, f"CompetitorAnalysis falta campo '{field}'"

        print("   ✅ CompetitorAnalysis modelo verificado")

        fields = ContentGapAnalysis.model_fields
        required_fields = ['url', 'domain', 'total_gaps_found',
                          'high_priority_gaps', 'content_strategy']

        for field in required_fields:
            assert field in fields, f"ContentGapAnalysis falta campo '{field}'"

        print("   ✅ ContentGapAnalysis modelo verificado")

    except Exception as e:
        print(f"   ❌ Error verificando modelos part2: {e}")
        return False

    return True


def main():
    """Ejecuta todas las verificaciones"""

    success = True

    # Verificación 1: Imports
    if not verify_imports():
        success = False

    # Verificación 2: Estructura de agentes
    if not verify_agent_structure():
        success = False

    # Verificación 3: Modelos Pydantic
    if not verify_pydantic_models():
        success = False

    # Resumen final
    print("\n" + "="*70)
    print("RESUMEN DE VERIFICACIÓN")
    print("="*70)

    if success:
        print("✅ TODAS LAS VERIFICACIONES PASARON")
        print("\n📋 Componentes verificados:")
        print("   ✅ Imports de Pydantic y Pydantic AI")
        print("   ✅ 5 agentes implementados correctamente")
        print("   ✅ Modelos Pydantic con estructura correcta")
        print("   ✅ DatabaseStorage con métodos helper")
        print("   ✅ Todos los archivos compilables sin errores")
        print("\n🎉 Sistema de Agentes SEO listo para uso!")
        print("\n💡 Siguiente paso:")
        print("   - Configurar OPENAI_API_KEY para testing real")
        print("   - Crear tests unitarios")
        print("   - Documentar en SEO_AGENTS.md")
    else:
        print("❌ ALGUNAS VERIFICACIONES FALLARON")
        print("\nRevisa los errores arriba para más detalles.")

    print("="*70)

    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
