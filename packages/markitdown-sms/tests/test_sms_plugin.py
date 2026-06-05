import io
import os
import pytest
from markitdown import MarkItDown, StreamInfo
from markitdown_sms import SmsConverter

TEST_FILES_DIR = os.path.join(os.path.dirname(__file__), "test_files")
TEST_XML = os.path.join(TEST_FILES_DIR, "test.xml")

NON_SMS_XML = b'<?xml version="1.0"?><root><item>hello</item></root>'


def _open_test_xml():
    return open(TEST_XML, "rb")


def test_converter_direct():
    """SmsConverter.convert() produces expected markdown from test XML."""
    with _open_test_xml() as f:
        converter = SmsConverter()
        result = converter.convert(
            file_stream=f,
            stream_info=StreamInfo(
                extension=".xml",
                local_path=TEST_XML,
            ),
            media_mode="skip",
        )
    assert "Messages with Alice Smith" in result.markdown
    assert "Alice" in result.markdown
    assert "Hey, how are you?" in result.markdown
    assert "Doing great, thanks!" in result.markdown


def test_converter_mms_skip():
    """media_mode='skip' omits image links."""
    with _open_test_xml() as f:
        converter = SmsConverter()
        result = converter.convert(
            file_stream=f,
            stream_info=StreamInfo(extension=".xml", local_path=TEST_XML),
            media_mode="skip",
        )
    assert "![image]" not in result.markdown
    assert "Check out this image!" in result.markdown


def test_converter_mms_data_uri():
    """media_mode='data_uri' embeds image as data URI."""
    with _open_test_xml() as f:
        converter = SmsConverter()
        result = converter.convert(
            file_stream=f,
            stream_info=StreamInfo(extension=".xml", local_path=TEST_XML),
            media_mode="data_uri",
        )
    assert "![image](data:image/png;base64," in result.markdown


def test_accepts_sms_xml():
    """accepts() returns True for a valid SMS XML file."""
    converter = SmsConverter()
    with _open_test_xml() as f:
        assert converter.accepts(f, StreamInfo(extension=".xml"))


def test_accepts_resets_stream():
    """accepts() resets stream position after peeking."""
    converter = SmsConverter()
    with _open_test_xml() as f:
        converter.accepts(f, StreamInfo(extension=".xml"))
        assert f.tell() == 0


def test_rejects_non_sms_xml():
    """accepts() returns False for non-SMS XML content."""
    converter = SmsConverter()
    stream = io.BytesIO(NON_SMS_XML)
    assert not converter.accepts(stream, StreamInfo(extension=".xml"))


def test_rejects_wrong_extension():
    """accepts() returns False for non-.xml extensions."""
    converter = SmsConverter()
    with _open_test_xml() as f:
        assert not converter.accepts(f, StreamInfo(extension=".txt"))


def test_markitdown_plugin_integration():
    """MarkItDown with plugins enabled converts SMS XML end-to-end."""
    md = MarkItDown(enable_plugins=True)
    result = md.convert(TEST_XML, media_mode="skip")
    assert "Messages with Alice Smith" in result.markdown
    assert "Hey, how are you?" in result.markdown


def test_title_extracted():
    """convert() sets title to contact name."""
    with _open_test_xml() as f:
        converter = SmsConverter()
        result = converter.convert(
            file_stream=f,
            stream_info=StreamInfo(extension=".xml", local_path=TEST_XML),
            media_mode="skip",
        )
    assert result.title == "Messages with Alice Smith"
