import base64
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


MEDIA_EXTS = {
    "image/jpeg":      ("img", ".jpg"),
    "image/png":       ("img", ".png"),
    "image/heic":      ("img", ".heic"),
    "video/mp4":       ("vid", ".mp4"),
    "application/pdf": ("doc", ".pdf"),
}


def parse_date_ms(epoch_ms: str) -> datetime:
    return datetime.fromtimestamp(int(epoch_ms) / 1000, tz=timezone.utc).astimezone()


def parse_date_s(epoch_s: str) -> datetime:
    return datetime.fromtimestamp(int(epoch_s), tz=timezone.utc).astimezone()


def extract_media(
    data_b64: str,
    ct: str,
    media_dir: Optional[Path],
    counter: list,
    media_mode: str = "extract",
) -> Optional[str]:
    if media_mode == "skip":
        return None

    if media_mode == "data_uri":
        if ct.startswith("image/"):
            return f"data:{ct};base64,{data_b64}"
        return None  # video/PDF not embeddable as data URIs

    # media_mode == "extract"
    if media_dir is None:
        return None
    media_dir.mkdir(parents=True, exist_ok=True)
    prefix, ext = MEDIA_EXTS[ct]
    counter[0] += 1
    fname = f"{prefix}_{counter[0]:04d}{ext}"
    (media_dir / fname).write_bytes(base64.b64decode(data_b64))
    return f"{media_dir.name}/{fname}"


def render_sms(elem, media_dir, counter, media_mode="extract"):
    dt = parse_date_ms(elem.get("date"))
    is_me = elem.get("type") == "2"
    contact = elem.get("contact_name", "Unknown")
    sender = "Me" if is_me else contact.split()[0]
    body = elem.get("body", "").strip()
    if not body:
        return dt, None
    time_str = dt.strftime("%-I:%M %p")
    return dt, f"**{sender}** · {time_str}\n{body}"


def render_mms(elem, media_dir, counter, media_mode="extract"):
    dt = parse_date_ms(elem.get("date"))
    is_me = elem.get("msg_box") == "2"
    contact = elem.get("contact_name", "Unknown")
    sender = "Me" if is_me else contact.split()[0]
    time_str = dt.strftime("%-I:%M %p")

    text_parts = []
    media_parts = []
    for part in elem.findall(".//part"):
        ct = part.get("ct", "")
        if ct == "text/plain":
            t = (part.get("text") or "").strip()
            if t:
                text_parts.append(t)
        elif ct in MEDIA_EXTS:
            data = part.get("data")
            if data:
                ref = extract_media(data, ct, media_dir, counter, media_mode)
                if ref is None:
                    pass
                elif ct.startswith("image/"):
                    media_parts.append(f"![image]({ref})")
                elif ct.startswith("video/"):
                    media_parts.append(f"[video]({ref})")
                else:
                    media_parts.append(f"[PDF]({ref})")

    body_lines = text_parts + media_parts
    if not body_lines:
        return dt, None

    return dt, f"**{sender}** · {time_str}\n" + "\n".join(body_lines)


def _extract_contact(xml_bytes: bytes) -> Optional[str]:
    root = ET.fromstring(xml_bytes)
    for elem in root:
        name = elem.get("contact_name")
        if name:
            return f"Messages with {name}"
    return None


def convert_sms_xml(
    xml_bytes: bytes,
    *,
    media_dir: Optional[Path] = None,
    media_mode: str = "extract",
) -> str:
    root = ET.fromstring(xml_bytes)

    contact_name = "Unknown"
    for elem in root:
        name = elem.get("contact_name")
        if name:
            contact_name = name
            break

    messages = []
    counter = [0]

    for elem in root:
        if elem.tag == "sms":
            dt, block = render_sms(elem, media_dir, counter, media_mode)
        elif elem.tag == "mms":
            dt, block = render_mms(elem, media_dir, counter, media_mode)
        else:
            continue
        if block:
            messages.append((dt, block))

    messages.sort(key=lambda x: x[0])

    lines = [f"# Messages with {contact_name}\n"]
    current_day = None

    for dt, block in messages:
        day = dt.date()
        if day != current_day:
            current_day = day
            lines.append(f"\n## {dt.strftime('%B %-d, %Y')}\n")
        lines.append(block)
        lines.append("\n---\n")

    return "\n".join(lines)
