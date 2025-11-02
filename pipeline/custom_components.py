"""Simple Reader that reads transcript of youtube video."""

import re
from typing import Any, List, Optional

from youtube_transcript_api import YouTubeTranscriptApi

from llama_index.core.readers.base import BasePydanticReader
from llama_index.core.schema import Document
from llama_index.readers.youtube_transcript.utils import YOUTUBE_URL_PATTERNS
from llama_index.core.extractors import BaseExtractor
from llama_index.core.schema import BaseNode


class PatchedYoutubeTranscriptReader(BasePydanticReader):
    """Patched Youtube Transcript reader."""

    is_remote: bool = True

    @classmethod
    def class_name(cls) -> str:
        """Get the name identifier of the class."""
        return "PatchedYoutubeTranscriptReader"

    def load_data(
        self,
        ytlinks: List[str],
        languages: Optional[List[str]] = ["en"],
        **load_kwargs: Any,
    ) -> List[Document]:
        """
        Load data from the input directory.

        Args:
            pages (List[str]): List of youtube links \
                for which transcripts are to be read.

        """
        results = []
        for link in ytlinks:
            video_id = self._extract_video_id(link)
            if not video_id:
                raise ValueError(
                    f"Supplied url {link} is not a supported youtube URL."
                    "Supported formats include:"
                    "  youtube.com/watch?v=\\{video_id\\} "
                    "(with or without 'www.')\n"
                    "  youtube.com/embed?v=\\{video_id\\} "
                    "(with or without 'www.')\n"
                    "  youtu.be/{video_id\\} (never includes www subdomain)"
                )

            transcript_list = YouTubeTranscriptApi().list(video_id)
            transcript = transcript_list.find_transcript(languages)
            transcript_chunks = transcript.fetch()
            chunk_text = [chunk.text for chunk in transcript_chunks]
            transcript = "\n".join(chunk_text)
            results.append(
                Document(
                    text=transcript, id_=video_id, extra_info={"video_id": video_id}
                )
            )
        return results

    @staticmethod
    def _extract_video_id(yt_link) -> Optional[str]:
        for pattern in YOUTUBE_URL_PATTERNS:
            match = re.search(pattern, yt_link)
            if match:
                return match.group(1)

        # return None if no match is found
        return None

class CitationBuilder(BaseExtractor):
    """
    A custom transformation to build a human-readable citation string
    from normalized metadata.
    """
    async def aextract(self, nodes: List[BaseNode]) -> List[dict[str, Any]]:
        metadata_list = []
        for node in nodes:
            # Read the normalized keys
            source_link = node.metadata.get("source_link", "Unknown Source")
            source_page = node.metadata.get("source_page")
            # Build the new citation string
            citation = f"Source: {source_link}"
            if source_page:
                citation += f", Page: {source_page}"
            # Append the new metadata
            metadata_list.append({"citation_info": citation})
        return metadata_list
