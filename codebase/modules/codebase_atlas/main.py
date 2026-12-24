"""
Main entry point for Codebase Atlas.

Orchestrates the complete pipeline:
1. Scan files
2. Parse files (Python, JS, HTML, configs)
3. Analyze dependencies and impact
4. Generate atlas files (base.md + children/*.md)
"""

import sys
import sqlite3
import argparse
from pathlib import Path
from typing import Optional, Tuple, Dict

from .graph.backend.graph_models import GraphData

from .config import AtlasConfig, get_default_config, validate_config
from .models import AtlasData
from .scanner import FileScanner
from .parsers import (
    PythonParser, JavaScriptParser, ConfigParser, HTMLParser
)
from .analyzers import (
    DependencyAnalyzer, ImpactAnalyzer, EntryPointDetector
)
from .generators import BaseGenerator, DetailGenerator
from .graph.backend.graph_builder import GraphBuilder
from .graph.backend.graph_serializer import GraphSerializer
from .graph.backend.l0_stages import (
    L0_FILENAME, L0_STAGE1_DIR, build_module_l0, compose_project_l0,
    run_staleness_check,
)

from .rag.db import DB_FILENAME, init_schema, insert_file_symbols, update_from_graph
from .utils import clean_directory, ensure_directory

def generate_atlas(
    project_dir: str,
    output_dir: str,
    config: Optional[AtlasConfig] = None,
    rag_db_path: Optional[str] = None,
    init_db: bool = True,
) -> Tuple[AtlasData, Optional[GraphData]]:
    """
    Generate complete codebase atlas.
    
    Args:
        project_dir: Path to project directory to analyze
        output_dir: Path to output directory for atlas files
        config: Atlas configuration (uses default if None)
    
    Returns:
        AtlasData containing complete analysis
    
    Raises:
        ValueError: If configuration is invalid
        FileNotFoundError: If project directory doesn't exist
    """
    # Use default config if not provided
    if config is None:
        config = get_default_config()
    
    # Update config paths
    config.project_dir = project_dir
    config.output_dir = output_dir
    
    # Validate config
    validate_config(config)
    
    # Validate project directory
    if not Path(project_dir).exists():
        raise FileNotFoundError(f"Project directory not found: {project_dir}")
    
    print("=" * 60)
    print("🗺️  CODEBASE ATLAS GENERATOR")
    print("=" * 60)
    print(f"Project: {project_dir}")
    print(f"Output:  {output_dir}")
    print("=" * 60)
    print()
    
    # Initialize atlas data
    atlas_data = AtlasData()
    
    try:
        # Phase 1: Scan files
        print("📋 PHASE 1: File Discovery")
        print("-" * 60)
        scanner = FileScanner(config)
        files = scanner.scan()
        scanner.print_statistics()
        print()
        
        # Add files to atlas data
        for file in files:
            atlas_data.add_file(file)
        
        # Phase 2: Parse files
        print("📋 PHASE 2: Code Analysis")
        print("-" * 60)
        parsers = {
            'python': PythonParser(config),
            'javascript': JavaScriptParser(config),
            'config': ConfigParser(config),
            'html': HTMLParser(config),
        }
        
        parse_count = 0
        error_count = 0
        name_to_id: Dict[Tuple[str, str], int] = {}
        code_rag_path = (
            Path(rag_db_path) if rag_db_path
            else Path(output_dir) / DB_FILENAME
        )
        code_rag_path.parent.mkdir(parents=True, exist_ok=True)
        rag_conn = sqlite3.connect(str(code_rag_path))
        if init_db:
            init_schema(rag_conn)
        
        for file_info in files:
            # Find appropriate parser
            parser = None
            if parsers['python'].can_parse(file_info):
                parser = parsers['python']
            elif parsers['javascript'].can_parse(file_info):
                parser = parsers['javascript']
            elif parsers['config'].can_parse(file_info):
                parser = parsers['config']
            elif parsers['html'].can_parse(file_info):
                parser = parsers['html']
            
            # Parse file
            if parser:
                try:
                    parser.parse(file_info)
                    parse_count += 1
                except Exception as e:
                    file_info.error = f"Parser error: {str(e)}"
                    error_count += 1
            
            # Insert symbols into code_rag.db
            if file_info.error is None:
                insert_file_symbols(rag_conn, str(file_info.path), file_info, name_to_id)
            
            # Free source_code memory after DB insertion
            for func in file_info.functions:
                func.source_code = ""
            for cls in file_info.classes:
                cls.source_code = ""
                for method in cls.methods:
                    method.source_code = ""
        
        rag_conn.commit()
        
        print(f"✓ Parsed {parse_count} files")
        if error_count > 0:
            print(f"⚠️  {error_count} files had parse errors")
        
        # Recalculate total_loc now that parsers have populated it
        atlas_data.total_loc = sum(f.loc for f in atlas_data.files)
        print()
        
        # Phase 3: Analyze dependencies
        print("📋 PHASE 3: Dependency & Impact Analysis")
        print("-" * 60)
        
        # Dependency graph
        dep_analyzer = DependencyAnalyzer(config)
        atlas_data.dependency_graph = dep_analyzer.analyze(files)
        
        # Impact analysis
        impact_analyzer = ImpactAnalyzer(config)
        atlas_data.impact_nodes = impact_analyzer.analyze(files)
        
        # Entry points
        entry_detector = EntryPointDetector(config)
        atlas_data.entry_points = entry_detector.detect(files)
        
        print()
        
        # Phase 4: Generate output files
        print("📋 PHASE 4: Atlas Generation")
        print("-" * 60)
        
        # Clean output directory for fresh start,
        # but preserve persisted node positions
        clean_directory(
            output_dir,
            keep_files=[
                "node_pos.json",
                "node_positions.json",  # viewer-saved root positions
                "mini_atlas.md",
                DB_FILENAME,
                L0_STAGE1_DIR,
            ],
        )
        
        # Ensure output directory exists
        ensure_directory(output_dir)

        # Record project identity so persisted positions
        # are not reused across different projects
        project_id = str(
            Path(project_dir).resolve()
        )

        # Generate base.md
        base_gen = BaseGenerator(config, atlas_data)
        base_path = base_gen.generate(output_dir)
        
        # Generate children/*.md files
        detail_gen = DetailGenerator(config, atlas_data)
        child_paths = detail_gen.generate(output_dir)

        # Generate graphdata.json (for code_rag tools)
        print()
        print("📋 PHASE 5: Graph Data Generation")
        print("-" * 60)
        unified_graph = None
        try:
            output_path = Path(output_dir)
            builder = GraphBuilder(atlas_data)
            unified_graph = builder.build_unified_graph()
            unified_graph.metadata["project_id"] = project_id
            GraphSerializer.save_json(
                unified_graph,
                output_path / "graphdata.json",
            )
            print(f"✓ Graph data saved: {output_path / 'graphdata.json'}")

            edge_count = update_from_graph(rag_conn, unified_graph, name_to_id)
            print(f"✓ Code RAG database: {output_path / DB_FILENAME} ({edge_count} call edges)")
        except Exception as e:
            print(f"  ⚠️  Graph generation skipped: {e}")
        finally:
            rag_conn.close()

        print()
        print("=" * 60)
        print("✅ ATLAS GENERATION COMPLETE")
        print("=" * 60)
        print(f"📄 Base file:     {base_path}")
        print(f"📂 Detail files:  {len(child_paths)} files in {config.children_dir}/")
        print()
        print("🎯 Next Steps:")
        print(f"   1. Read {config.base_filename} for project overview")
        print(f"   2. Read relevant files in {config.children_dir}/ for details")
        print("   3. Read source code for implementation")
        print("=" * 60)
        
        return atlas_data, unified_graph
        
    except Exception as e:
        print()
        print("=" * 60)
        print("❌ ERROR")
        print("=" * 60)
        print(f"An error occurred: {str(e)}")
        import traceback
        traceback.print_exc()
        raise

def _run_app(app, args):
    print(f"  Graph explorer")
    print(f"    Interactive:  http://{args.host}:{args.port}/view/interactive")
    app.run(host=args.host, port=args.port, debug=False)

def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate codebase atlas for AI agent navigation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate atlas for current directory
  python -m codebase_atlas.main
  
  # Generate atlas for specific project
  python -m codebase_atlas.main --project-dir /path/to/project
  
  # Custom output directory
  python -m codebase_atlas.main --output-dir ./my_atlas
        """
    )
    
    parser.add_argument(
        '--project-dir',
        type=str,
        default='.',
        help='Path to project directory (default: current directory)'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='./atlas_output',
        help='Path to output directory (default: ./atlas_output)'
    )
    
    parser.add_argument(
        '--max-files-per-child',
        type=int,
        default=10,
        help='Maximum files per children file (default: 10)'
    )
    
    parser.add_argument(
        '--serve',
        action='store_true',
        help='Start local graph explorer server after analysis'
    )
    
    parser.add_argument(
        '--port',
        type=int,
        default=8080,
        help='Port for graph explorer server (default: 8080)'
    )
    
    parser.add_argument(
        '--host',
        type=str,
        default='127.0.0.1',
        help='Host for graph explorer server (default: 127.0.0.1)'
    )
    
    parser.add_argument(
        '--ignore-dirs',
        nargs='+',
        default=[],
        help='Directory names to ignore (e.g. --ignore-dirs data logs temp)'
    )
    
    parser.add_argument(
        '--load',
        action='store_true',
        help='Load previously generated atlas from output-dir and serve it (skips generation)'
    )

    parser.add_argument(
        '--module-name',
        type=str,
        default=None,
        help='Stage 1: also write atlas_l0_stage1/<module>/graphdata.json'
    )

    parser.add_argument(
        '--compose-l0',
        nargs='+',
        metavar='JSON',
        help='Stage 2: merge saved module L0 graphs (no source rescanning)'
    )

    parser.add_argument(
        '--project-id',
        type=str,
        default='composed',
        help='project_id written into a composed L0 graph (default: composed)'
    )

    parser.add_argument(
        '--keep-external',
        action='store_true',
        help='Keep unresolved external import nodes when composing L0 graphs'
    )

    parser.add_argument(
        '--l0-root',
        type=str,
        default=None,
        help='Directory of module L0 graphs (default: <output-dir>/atlas_l0_stage1)'
    )

    parser.add_argument(
        '--check-l0',
        metavar='JSON',
        help='Check a composed L0 graph against its source hashes'
    )

    args = parser.parse_args()
    l0_root = (
        Path(args.l0_root) if args.l0_root
        else Path(args.output_dir) / L0_STAGE1_DIR
    )

    try:
        if args.check_l0:
            return run_staleness_check(args.check_l0)

        if args.compose_l0:
            output_path = Path(args.output_dir)
            composed_path = output_path / L0_FILENAME
            if any(
                Path(source).resolve() == composed_path.resolve()
                for source in args.compose_l0
            ):
                print("❌ Compose output must differ from every input graph")
                return 1
            graph = compose_project_l0(
                args.compose_l0,
                project_id=args.project_id,
                keep_external=args.keep_external,
            )
            GraphSerializer.save_json(graph, composed_path)
            print(f"✓ Composed L0 graph: {composed_path} "
                  f"({graph.node_count} nodes, {graph.edge_count} edges)")
            return 0

        if args.load:
            from .graph.backend.serve import create_app

            output_path = Path(args.output_dir)
            unified_json_path = output_path / "graphdata.json"

            if not unified_json_path.exists():
                print("=" * 60)
                print("❌ GRAPHDATA JSON NOT FOUND")
                print("=" * 60)
                print(f"Expected unified graph data in: {unified_json_path}")
                print()
                print("Run with --serve first to generate graph data:")
                print(f"  python -m codebase_atlas.main --serve --project-dir <path>")
                print()
                return 1

            unified_graph = GraphSerializer.load_json(unified_json_path)

            print("=" * 60)
            print("🗺️  LOADED GRAPHDATA JSON")
            print("=" * 60)
            print(f"Loaded from: {args.output_dir}")
            print()

            project_id = unified_graph.metadata.get("project_id")

            app = create_app(
                unified_graph=unified_graph,
                output_dir=output_path,
                project_id=project_id,
                l0_root=l0_root,
            )
            _run_app(app, args)
            return 0
        
        # Create config from arguments
        config = get_default_config()
        config.max_files_per_child = args.max_files_per_child
        config.ignore_dirs.update(args.ignore_dirs or [])
        
        # Generate atlas
        atlas_data, unified_graph = generate_atlas(
            project_dir=args.project_dir,
            output_dir=args.output_dir,
            config=config
        )

        if args.module_name:
            module_graph = build_module_l0(atlas_data, args.module_name)
            module_graph.metadata["project_id"] = str(
                Path(args.project_dir).resolve()
            )
            module_path = (
                Path(args.output_dir) /
                L0_STAGE1_DIR /
                args.module_name /
                "graphdata.json"
            )
            GraphSerializer.save_json(module_graph, module_path)
            print(f"✓ Module L0 graph: {module_path} "
                  f"({module_graph.node_count} nodes, "
                  f"{module_graph.edge_count} edges)")

        # Start graph explorer if requested
        if args.serve and unified_graph is not None:
            from .graph.backend.serve import create_app

            output_dir = Path(args.output_dir)
            app = create_app(
                unified_graph=unified_graph,
                output_dir=output_dir,
                project_id=unified_graph.metadata.get("project_id"),
                l0_root=l0_root,
            )
            _run_app(app, args)
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        return 130
        
    except Exception as e:
        print(f"\n❌ Fatal error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())