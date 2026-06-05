# markitdown-sms

A [markitdown](https://github.com/microsoft/markitdown) plugin that converts Android SMS Backup & Restore XML files to Markdown.

## Installation

```bash
pip install markitdown-sms
```

## Usage

```python
from markitdown import MarkItDown

md = MarkItDown(enable_plugins=True)
result = md.convert("backup.xml")
print(result.markdown)
```

### Media handling

By default, embedded images/video/PDF are extracted to a sibling `{filename}-media/` directory. Control this with the `media_mode` kwarg:

```python
# Extract to disk (default)
result = md.convert("backup.xml", media_mode="extract")

# Inline images as data URIs (no external files)
result = md.convert("backup.xml", media_mode="data_uri")

# Text only, skip all media
result = md.convert("backup.xml", media_mode="skip")
```
