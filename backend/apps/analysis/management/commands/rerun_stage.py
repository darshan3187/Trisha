"""Management command to re-run a specific pipeline stage for a document."""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from ipo_pipeline.run import run_pipeline

from apps.documents.models import Document
from apps.documents.storage import get_document_storage


class Command(BaseCommand):
    help = "Re-run an isolated pipeline stage for a single prospectus document."

    def add_arguments(self, parser):
        parser.add_argument(
            "document_id", type=str, help="UUID or SHA-256 hash of the target Document"
        )
        parser.add_argument(
            "stage",
            choices=[
                "parse",
                "extract",
                "validate",
                "metrics",
                "flags",
                "llm_review",
                "scorecard",
                "assemble",
            ],
            help="Pipeline stage to re-execute.",
        )
        parser.add_argument(
            "--scoring-mode",
            choices=["facts_only", "full"],
            default="facts_only",
            help="Scoring mode override for scorecard and assemble stages.",
        )

    def handle(self, *args, **options):
        doc_arg = options["document_id"]
        stage = options["stage"]
        scoring_mode = options["scoring_mode"]

        # Lookup by UUID or SHA-256
        doc = Document.objects.filter(id=doc_arg).first() if len(doc_arg) == 36 else None
        if not doc:
            doc = Document.objects.filter(sha256__startswith=doc_arg).first()

        if not doc:
            raise CommandError(f"Document '{doc_arg}' not found.")

        storage = get_document_storage()
        pdf_path = storage.get_absolute_path(doc.file_path)

        if not pdf_path.exists():
            raise CommandError(f"Source PDF file not found at: {pdf_path}")

        extracted_root = getattr(settings, "EXTRACTED_DATA_DIR", Path("data/extracted"))

        self.stdout.write(
            self.style.NOTICE(
                f"Re-running stage '{stage}' for Document {doc.id} ({doc.original_filename})..."
            )
        )

        try:
            result = run_pipeline(
                pdf_path=pdf_path,
                data_dir=extracted_root,
                stage=stage,
                force=True,
                scoring_mode=scoring_mode,
            )
            self.stdout.write(
                self.style.SUCCESS(f"Stage '{stage}' completed successfully: {result}")
            )
        except Exception as e:
            raise CommandError(f"Stage execution failed: {e}") from e
