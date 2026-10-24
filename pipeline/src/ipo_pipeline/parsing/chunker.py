"""Page-aware text and table chunker that preserves page citations."""

from ipo_pipeline.parsing.models import Chunk, PageText, Section, Table


class DocumentChunker:
    """Partitions document sections into citation-preserving chunks."""

    def __init__(
        self,
        max_chunk_chars: int = 4000,  # PROVISIONAL: Default target character size per chunk
        overlap_chars: int = 200,  # PROVISIONAL: Default boundary overlap
    ) -> None:
        self.max_chunk_chars = max_chunk_chars
        self.overlap_chars = overlap_chars

    def chunk_document(
        self,
        document_id: str,
        pages: list[PageText],
        sections: list[Section],
        tables: list[Table],
    ) -> list[Chunk]:
        """Generate structured chunks for all detected sections, associating tables by page."""
        chunks: list[Chunk] = []
        page_map = {p.page_number: p for p in pages}

        # Index tables by page number
        tables_by_page: dict[int, list[Table]] = {}
        for tbl in tables:
            tables_by_page.setdefault(tbl.page_number, []).append(tbl)

        for sec in sections:
            sec_pages = [
                page_map[p_num]
                for p_num in range(sec.start_page, sec.end_page + 1)
                if p_num in page_map
            ]
            if not sec_pages:
                continue

            sec_chunks = self._chunk_section(
                document_id=document_id,
                section=sec,
                pages=sec_pages,
                tables_by_page=tables_by_page,
            )
            chunks.extend(sec_chunks)

        return chunks

    def _chunk_section(
        self,
        document_id: str,
        section: Section,
        pages: list[PageText],
        tables_by_page: dict[int, list[Table]],
    ) -> list[Chunk]:
        section_chunks: list[Chunk] = []
        chunk_idx = 0

        current_text_parts: list[str] = []
        current_tables: list[Table] = []
        current_start_page = pages[0].page_number
        current_end_page = current_start_page
        current_len = 0

        for page in pages:
            page_text = page.text.strip()
            page_tables = tables_by_page.get(page.page_number, [])

            # Format page entry
            formatted_page_entry = f"--- [Page {page.page_number}] ---\n{page_text}\n"
            entry_len = len(formatted_page_entry)

            # If adding this page exceeds chunk size and we already have content, finalize current chunk
            if current_len > 0 and (current_len + entry_len) > self.max_chunk_chars:
                combined_text = "\n".join(current_text_parts)
                chunk_id = f"{document_id[:8]}_{section.name}_{chunk_idx:03d}"
                section_chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        document_id=document_id,
                        section_name=section.name,
                        chunk_index=chunk_idx,
                        page_start=current_start_page,
                        page_end=current_end_page,
                        text=combined_text,
                        tables=current_tables,
                        char_count=len(combined_text),
                    )
                )
                chunk_idx += 1

                # Reset state
                current_text_parts = [formatted_page_entry]
                current_tables = list(page_tables)
                current_start_page = page.page_number
                current_end_page = page.page_number
                current_len = entry_len
            else:
                current_text_parts.append(formatted_page_entry)
                current_tables.extend(page_tables)
                current_end_page = page.page_number
                current_len += entry_len

        # Finalize remaining text in section
        if current_text_parts:
            combined_text = "\n".join(current_text_parts)
            chunk_id = f"{document_id[:8]}_{section.name}_{chunk_idx:03d}"
            section_chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    section_name=section.name,
                    chunk_index=chunk_idx,
                    page_start=current_start_page,
                    page_end=current_end_page,
                    text=combined_text,
                    tables=current_tables,
                    char_count=len(combined_text),
                )
            )

        return section_chunks
