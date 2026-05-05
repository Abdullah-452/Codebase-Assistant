import argparse
from app.ingestion.pipeline import IngestionPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest a repository into Supabase pgvector")
    parser.add_argument("repo_path", help="Path to a local repository")
    parser.add_argument("--repo-id", required=True, help="Stable repository identifier")
    parser.add_argument("--clean", action="store_true", help="Delete existing chunks for repo before ingesting")
    args = parser.parse_args()

    result = IngestionPipeline().ingest_repo(args.repo_id, args.repo_path, clean=args.clean)
    print(result)


if __name__ == "__main__":
    main()
