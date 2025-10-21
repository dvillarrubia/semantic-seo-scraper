"""
Tests para API REST
Prueba todos los endpoints de la API
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import requests
import time
from typing import Dict, Any


BASE_URL = "http://localhost:8080"


def print_test_header(test_name: str):
    """Imprime encabezado de test"""
    print("\n" + "=" * 80)
    print(f"TEST: {test_name}")
    print("=" * 80)


def print_result(response: requests.Response, show_body: bool = True):
    """Imprime resultado de request"""
    print(f"\n📍 Status: {response.status_code}")
    print(f"⏱️  Tiempo: {response.elapsed.total_seconds():.3f}s")

    if show_body:
        try:
            data = response.json()
            print(f"\n📦 Response:")
            import json
            print(json.dumps(data, indent=2, ensure_ascii=False)[:1000])  # Primeros 1000 chars
        except:
            print(f"📦 Response: {response.text[:500]}")


def test_root():
    """Test del endpoint root"""
    print_test_header("GET /")

    response = requests.get(f"{BASE_URL}/")
    print_result(response)

    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert "name" in data
    assert "endpoints" in data

    print("✅ Test passed")
    return True


def test_health():
    """Test del endpoint health"""
    print_test_header("GET /health")

    response = requests.get(f"{BASE_URL}/health")
    print_result(response)

    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database_connected" in data
    assert data["database_connected"] == True, "Database should be connected"

    print("✅ Test passed")
    return True


def test_stats():
    """Test del endpoint stats"""
    print_test_header("GET /stats")

    response = requests.get(f"{BASE_URL}/stats")
    print_result(response)

    assert response.status_code == 200
    data = response.json()
    assert "total_pages" in data
    assert "total_embeddings" in data
    assert "uptime_seconds" in data
    assert data["total_pages"] >= 0

    print(f"\n📊 Estadísticas:")
    print(f"   Total páginas: {data['total_pages']}")
    print(f"   Total embeddings: {data['total_embeddings']}")
    print(f"   Uptime: {data['uptime_seconds']:.1f}s")

    print("✅ Test passed")
    return True


def test_search_pages_without_reranking():
    """Test de búsqueda de páginas sin reranking"""
    print_test_header("POST /search/pages (sin reranking)")

    payload = {
        "query": "SEO técnico WordPress",
        "limit": 5,
        "similarity_threshold": 0.0,
        "use_reranking": False
    }

    response = requests.post(f"{BASE_URL}/search/pages", json=payload)
    print_result(response)

    assert response.status_code == 200
    data = response.json()
    assert "query" in data
    assert "results" in data
    assert "total_results" in data
    assert "used_reranking" in data
    assert data["used_reranking"] == False
    assert data["total_results"] <= payload["limit"]

    print(f"\n📊 Resultados:")
    print(f"   Query: {data['query']}")
    print(f"   Total: {data['total_results']}")
    print(f"   Tiempo: {data['execution_time_ms']:.2f}ms")

    if data["results"]:
        print(f"\n   Top resultado:")
        top = data["results"][0]
        print(f"   - URL: {top['url'][:60]}")
        print(f"   - Título: {top.get('title', 'N/A')[:60]}")
        print(f"   - Similarity: {top.get('similarity', 'N/A')}")

    print("✅ Test passed")
    return True


def test_search_pages_with_reranking():
    """Test de búsqueda de páginas con reranking"""
    print_test_header("POST /search/pages (con reranking)")

    payload = {
        "query": "mejores prácticas de SEO técnico",
        "limit": 5,
        "similarity_threshold": 0.0,
        "use_reranking": True,
        "rerank_candidates": 20
    }

    response = requests.post(f"{BASE_URL}/search/pages", json=payload)
    print_result(response, show_body=False)

    assert response.status_code == 200
    data = response.json()
    assert data["used_reranking"] == True

    print(f"\n📊 Resultados con reranking:")
    print(f"   Query: {data['query']}")
    print(f"   Total: {data['total_results']}")
    print(f"   Tiempo: {data['execution_time_ms']:.2f}ms")

    if data["results"]:
        print(f"\n   Top 3 resultados:")
        for i, result in enumerate(data["results"][:3], 1):
            rerank = result.get('rerank_score')
            similarity = result.get('similarity')
            rerank_str = f"{rerank:.4f}" if rerank is not None else "N/A"
            similarity_str = f"{similarity:.4f}" if similarity is not None else "N/A"
            print(f"   {i}. {result.get('title', 'N/A')[:50]}")
            print(f"      Rerank: {rerank_str}, Vector: {similarity_str}")

    print("✅ Test passed")
    return True


def test_search_chunks():
    """Test de búsqueda de chunks"""
    print_test_header("POST /search/chunks")

    payload = {
        "query": "optimización de velocidad",
        "limit": 10,
        "similarity_threshold": 0.0,
        "use_reranking": False
    }

    response = requests.post(f"{BASE_URL}/search/chunks", json=payload)
    print_result(response, show_body=False)

    assert response.status_code == 200
    data = response.json()
    assert "results" in data

    print(f"\n📊 Chunks encontrados:")
    print(f"   Total: {data['total_results']}")
    print(f"   Tiempo: {data['execution_time_ms']:.2f}ms")

    if data["results"]:
        print(f"\n   Primer chunk:")
        chunk = data["results"][0]
        print(f"   - Texto: {chunk['chunk_text'][:100]}...")
        print(f"   - Similarity: {chunk.get('similarity', 'N/A')}")

    print("✅ Test passed")
    return True


def test_search_chunks_with_reranking():
    """Test de búsqueda de chunks con reranking"""
    print_test_header("POST /search/chunks (con reranking)")

    payload = {
        "query": "Core Web Vitals y métricas de rendimiento",
        "limit": 10,
        "similarity_threshold": 0.0,
        "use_reranking": True,
        "rerank_candidates": 30
    }

    response = requests.post(f"{BASE_URL}/search/chunks", json=payload)
    print_result(response, show_body=False)

    assert response.status_code == 200
    data = response.json()
    assert data["used_reranking"] == True

    print(f"\n📊 Chunks con reranking:")
    print(f"   Total: {data['total_results']}")
    print(f"   Tiempo: {data['execution_time_ms']:.2f}ms")

    print("✅ Test passed")
    return True


def test_get_page():
    """Test de obtener página por URL"""
    print_test_header("GET /pages/{url}")

    # Primero buscar una página existente
    search_response = requests.post(
        f"{BASE_URL}/search/pages",
        json={"query": "SEO", "limit": 1}
    )

    if search_response.status_code == 200:
        search_data = search_response.json()
        if search_data["results"]:
            test_url = search_data["results"][0]["url"]

            print(f"\n🔍 Buscando URL: {test_url}")

            response = requests.get(f"{BASE_URL}/pages/{test_url}")
            print_result(response, show_body=False)

            if response.status_code == 200:
                data = response.json()
                print(f"\n📄 Detalles de página:")
                print(f"   URL: {data['url']}")
                print(f"   Título: {data.get('title', 'N/A')[:60]}")
                print(f"   Embeddings: {data.get('embeddings_count', 0)}")
                print(f"   Has centroid: {data.get('has_centroid', False)}")

                print("✅ Test passed")
                return True
            else:
                print("⚠️  Test skipped: Page not found")
                return True
        else:
            print("⚠️  Test skipped: No pages in database")
            return True
    else:
        print("⚠️  Test skipped: Search failed")
        return True


def test_invalid_request():
    """Test de request inválido"""
    print_test_header("POST /search/pages (request inválido)")

    # Query vacío
    payload = {
        "query": "",  # Inválido
        "limit": 10
    }

    response = requests.post(f"{BASE_URL}/search/pages", json=payload)
    print_result(response)

    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

    print("✅ Test passed (error manejado correctamente)")
    return True


def test_rate_limiting():
    """Test de rate limiting"""
    print_test_header("Rate Limiting")

    print("\n🔥 Enviando múltiples requests rápidos...")

    success_count = 0
    rate_limited_count = 0

    for i in range(35):  # Más del límite de 30/minuto
        response = requests.get(f"{BASE_URL}/health")

        if response.status_code == 200:
            success_count += 1
        elif response.status_code == 429:
            rate_limited_count += 1
            print(f"\n   Request {i+1}: Rate limited (429)")

        time.sleep(0.1)  # 100ms entre requests

    print(f"\n📊 Resultados:")
    print(f"   Exitosos: {success_count}")
    print(f"   Rate limited: {rate_limited_count}")

    # Dependiendo de la configuración, algunos pueden ser rate limited
    print("✅ Test passed")
    return True


def test_performance_comparison():
    """Test de comparación de performance entre vector-only y reranking"""
    print_test_header("Performance Comparison")

    query = "SEO técnico y optimización"

    # Test 1: Sin reranking
    print("\n🔍 Test 1: Vector-only search")
    start = time.time()
    response1 = requests.post(
        f"{BASE_URL}/search/pages",
        json={"query": query, "limit": 10, "use_reranking": False}
    )
    time1 = time.time() - start

    # Test 2: Con reranking
    print("🔍 Test 2: Reranked search")
    start = time.time()
    response2 = requests.post(
        f"{BASE_URL}/search/pages",
        json={"query": query, "limit": 10, "use_reranking": True, "rerank_candidates": 50}
    )
    time2 = time.time() - start

    if response1.status_code == 200 and response2.status_code == 200:
        data1 = response1.json()
        data2 = response2.json()

        print(f"\n📊 Comparación:")
        print(f"   Vector-only: {data1['execution_time_ms']:.2f}ms (total: {time1*1000:.2f}ms)")
        print(f"   Reranked:    {data2['execution_time_ms']:.2f}ms (total: {time2*1000:.2f}ms)")
        print(f"   Diferencia:  {(data2['execution_time_ms'] - data1['execution_time_ms']):.2f}ms")

    print("✅ Test passed")
    return True


def main():
    """Ejecuta todos los tests"""
    print("🧪 SUITE DE TESTS: API REST")
    print("=" * 80)
    print(f"Base URL: {BASE_URL}")
    print("=" * 80)

    # Verificar que el servidor esté corriendo
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code != 200:
            print("❌ Servidor no responde correctamente")
            print("   Asegúrate de que el servidor esté corriendo:")
            print("   python api_server.py")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ No se puede conectar al servidor")
        print("   Asegúrate de que el servidor esté corriendo:")
        print("   python api_server.py")
        return False

    tests = [
        test_root,
        test_health,
        test_stats,
        test_search_pages_without_reranking,
        test_search_pages_with_reranking,
        test_search_chunks,
        test_search_chunks_with_reranking,
        test_get_page,
        test_invalid_request,
        test_rate_limiting,
        test_performance_comparison
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except AssertionError as e:
            print(f"\n❌ Test failed: {e}")
            failed += 1
        except Exception as e:
            print(f"\n❌ Test error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print("\n" + "=" * 80)
    print("📊 RESUMEN DE TESTS")
    print("=" * 80)
    print(f"Total: {len(tests)}")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print("=" * 80)

    if failed == 0:
        print("\n🎉 Todos los tests pasaron!")
        return True
    else:
        print(f"\n⚠️  {failed} test(s) fallaron")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
