"""
Script de prueba para verificar funcionalidad de exportación de datos
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from data_exporter import DataExporter
from pathlib import Path

def test_all_export_formats():
    """Test de exportación en todos los formatos"""
    print("="*80)
    print("TEST: Exportación de datos en todos los formatos")
    print("="*80)

    exporter = DataExporter(verbose=True)

    # Crear directorio de test
    test_dir = Path("test_exports")
    test_dir.mkdir(exist_ok=True)

    tests_passed = 0
    tests_failed = 0

    # Test 1: CSV export
    print("\n📝 Test 1: Exportación a CSV")
    print("-"*80)
    try:
        result = exporter.export_pages(
            output_file=str(test_dir / "test_pages.csv"),
            format="csv"
        )
        if result['success']:
            print(f"✅ CSV exportado: {result['records_exported']} registros, {result['file_size_mb']} MB")
            tests_passed += 1
        else:
            print(f"❌ CSV falló: {result}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ Error en CSV: {e}")
        tests_failed += 1

    # Test 2: JSON export
    print("\n📝 Test 2: Exportación a JSON")
    print("-"*80)
    try:
        result = exporter.export_pages(
            output_file=str(test_dir / "test_pages.json"),
            format="json"
        )
        if result['success']:
            print(f"✅ JSON exportado: {result['records_exported']} registros, {result['file_size_mb']} MB")
            tests_passed += 1
        else:
            print(f"❌ JSON falló: {result}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ Error en JSON: {e}")
        tests_failed += 1

    # Test 3: Parquet export
    print("\n📝 Test 3: Exportación a Parquet")
    print("-"*80)
    try:
        result = exporter.export_pages(
            output_file=str(test_dir / "test_pages.parquet"),
            format="parquet"
        )
        if result['success']:
            print(f"✅ Parquet exportado: {result['records_exported']} registros, {result['file_size_mb']} MB")
            tests_passed += 1
        else:
            print(f"❌ Parquet falló: {result}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ Error en Parquet: {e}")
        tests_failed += 1

    # Test 4: Filtro por dominio
    print("\n📝 Test 4: Exportación con filtro de dominio")
    print("-"*80)
    try:
        result = exporter.export_pages(
            output_file=str(test_dir / "filtered_domain.csv"),
            format="csv",
            filter_domain="ilerna"
        )
        if result['success']:
            print(f"✅ Filtro dominio: {result['records_exported']} registros filtrados")
            tests_passed += 1
        else:
            print(f"❌ Filtro falló: {result}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ Error en filtro: {e}")
        tests_failed += 1

    # Test 5: Exportar embeddings
    print("\n📝 Test 5: Exportación de embeddings")
    print("-"*80)
    try:
        result = exporter.export_embeddings(
            output_file=str(test_dir / "test_embeddings.csv"),
            format="csv",
            limit=100
        )
        if result['success']:
            print(f"✅ Embeddings exportados: {result['records_exported']} registros, {result['file_size_mb']} MB")
            tests_passed += 1
        else:
            print(f"❌ Embeddings falló: {result}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ Error en embeddings: {e}")
        tests_failed += 1

    # Test 6: Estadísticas
    print("\n📝 Test 6: Obtener estadísticas")
    print("-"*80)
    try:
        stats = exporter.get_export_stats()
        print(f"✅ Estadísticas obtenidas:")
        print(f"   - Páginas: {stats['total_pages']:,}")
        print(f"   - Embeddings: {stats['total_embeddings']:,}")
        print(f"   - Dominios: {stats['unique_domains']}")
        tests_passed += 1
    except Exception as e:
        print(f"❌ Error en estadísticas: {e}")
        tests_failed += 1

    # Resumen
    print("\n" + "="*80)
    print("RESUMEN DE TESTS")
    print("="*80)
    print(f"✅ Pasados: {tests_passed}/6")
    print(f"❌ Fallados: {tests_failed}/6")

    if tests_failed == 0:
        print("\n🎉 Todos los tests pasaron exitosamente!")
        return 0
    else:
        print(f"\n⚠️  {tests_failed} test(s) fallaron")
        return 1


if __name__ == "__main__":
    sys.exit(test_all_export_formats())
