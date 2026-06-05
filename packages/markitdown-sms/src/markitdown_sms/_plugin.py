from pathlib import Path
from typing import BinaryIO, Any

from markitdown import (
    MarkItDown,
    DocumentConverter,
    DocumentConverterResult,
    StreamInfo,
)

from ._converter import convert_sms_xml, _extract_contact


__plugin_interface_version__ = 1

ACCEPTED_FILE_EXTENSIONS = [".xml"]
SMS_ROOT_TAG = b"<smses"


def register_converters(markitdown: MarkItDown, **kwargs):
    markitdown.register_converter(SmsConverter())


class SmsConverter(DocumentConverter):
    """Converts Android SMS Backup & Restore XML files to Markdown."""

    def accepts(
        self,
        file_stream: BinaryIO,
        stream_info: StreamInfo,
        **kwargs: Any,
    ) -> bool:
        ext = (stream_info.extension or "").lower()
        if ext not in ACCEPTED_FILE_EXTENSIONS:
            return False
        cur = file_stream.tell()
        head = file_stream.read(512)
        file_stream.seek(cur)
        return SMS_ROOT_TAG in head

    def convert(
        self,
        file_stream: BinaryIO,
        stream_info: StreamInfo,
        **kwargs: Any,
    ) -> DocumentConverterResult:
        media_mode = kwargs.get("media_mode", "extract")
        media_dir = None

        if media_mode == "extract":
            if stream_info.local_path:
                stem = Path(stream_info.local_path).stem
                media_dir = Path(stream_info.local_path).parent / f"{stem}-media"
                media_dir.mkdir(exist_ok=True)
            else:
                media_mode = "skip"

        xml_bytes = file_stream.read()
        markdown = convert_sms_xml(xml_bytes, media_dir=media_dir, media_mode=media_mode)
        title = _extract_contact(xml_bytes)

        return DocumentConverterResult(markdown=markdown, title=title)
