"""
Halal-Kosher Compliance Monitor — Utility Functions

This module provides common utility functions used across the system.

Author: halal-kosher-compliance-monitor v2.0
License: MIT
"""

import json
import hashlib
import logging
from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timedelta
from pathlib import Path
import re

logger = logging.getLogger(__name__)


def generate_hash(content: Union[str, bytes]) -> str:
    """Generate SHA256 hash of content."""
    if isinstance(content, str):
        content = content.encode('utf-8')
    return hashlib.sha256(content).hexdigest()


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe filesystem usage."""
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Remove leading/trailing dots and spaces
    filename = filename.strip('. ')
    # Limit length
    return filename[:255]


def ensure_directory(directory: Path) -> Path:
    """Ensure directory exists, create if needed."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def safe_json_loads(content: str, default: Any = None) -> Any:
    """Safely parse JSON with fallback."""
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return default if default is not None else {}


def safe_json_dumps(data: Any, indent: int = 2) -> str:
    """Safely serialize to JSON."""
    try:
        return json.dumps(data, indent=indent, ensure_ascii=False, default=str)
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to serialize JSON: {e}")
        return "{}"


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """Format datetime to ISO 8601 string."""
    if dt is None:
        dt = datetime.utcnow()
    return dt.isoformat() + "Z"


def parse_timestamp(timestamp: str) -> datetime:
    """Parse ISO 8601 timestamp to datetime."""
    # Remove Z suffix if present
    timestamp = timestamp.rstrip('Z')
    # Parse with timezone
    try:
        return datetime.fromisoformat(timestamp)
    except ValueError:
        logger.warning(f"Failed to parse timestamp: {timestamp}")
        return datetime.utcnow()


def calculate_age(timestamp: datetime) -> timedelta:
    """Calculate age from timestamp to now."""
    return datetime.utcnow() - timestamp


def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    """Truncate text to maximum length with suffix."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def format_bytes(size_bytes: int) -> str:
    """Format bytes to human-readable string."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def format_duration_ms(milliseconds: int) -> str:
    """Format milliseconds to human-readable duration."""
    seconds = milliseconds / 1000

    if seconds < 1:
        return f"{milliseconds}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


def extract_urls(text: str) -> List[str]:
    """Extract URLs from text."""
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    return re.findall(url_pattern, text)


def validate_url(url: str) -> bool:
    """Validate URL format."""
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return url_pattern.match(url) is not None


def merge_dicts(*dicts: Dict[str, Any]) -> Dict[str, Any]:
    """Merge multiple dictionaries, later dicts override earlier ones."""
    result = {}
    for d in dicts:
        result.update(d)
    return result


def flatten_dict(d: Dict[str, Any], parent_key: str = '', sep: str = '.') -> Dict[str, Any]:
    """Flatten nested dictionary."""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def chunk_list(items: List[Any], chunk_size: int) -> List[List[Any]]:
    """Split list into chunks of specified size."""
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]


def deduplicate_list(items: List[Any]) -> List[Any]:
    """Remove duplicates from list while preserving order."""
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def clean_whitespace(text: str) -> str:
    """Clean up whitespace in text."""
    # Replace multiple spaces with single space
    text = re.sub(r' +', ' ', text)
    # Replace multiple newlines with double newline
    text = re.sub(r'\n\n+', '\n\n', text)
    # Trim leading/trailing whitespace
    text = text.strip()
    return text


def detect_language(text: str) -> str:
    """Detect language of text (basic implementation)."""
    # Vietnamese characters
    vietnamese_chars = set('àáảãạăâèéêìíòóôơùúưýđ')
    if vietnamese_chars.intersection(text.lower()):
        return 'vi'

    # Default to English
    return 'en'


def translate_label(label: str, target_lang: str) -> str:
    """Translate a label to target language."""
    # Translation table for common labels
    translations = {
        'vi': {
            'Analysis Report': 'Báo cáo phân tích',
            'Executive Summary': 'Tóm tắt tổng quan',
            'Inputs & Scope': 'Đầu vào & Phạm vi',
            'Evidence Collected': 'Bằng chứng thu thập',
            'Analysis / Scorecard': 'Phân tích / Bảng điểm',
            'Control / Action Plan': 'Kế hoạch hành động',
            'Academic Evidence': 'Bằng chứng học thuật',
            'Verdict / Conclusion': 'Kết luận',
            'Optimal / Recommended': 'Tối ưu / Khuyến nghị',
            'Adjust Required / Conditional': 'Cần điều chỉnh / Có điều kiện',
            'Critical Alert / Not Recommended': 'Cảnh báo nghiêm trọng / Không khuyến nghị',
            'Inconclusive': 'Chưa đủ cơ sở kết luận',
            'Key Risks': 'Rủi ro chính',
            'Evidence Chain': 'Chuỗi bằng chứng',
            'Recommended Actions': 'Hành động đề xuất',
            'Disclosure / Limitations': 'Công bố / Giới hạn phân tích'
        }
    }

    if target_lang in translations and label in translations[target_lang]:
        return translations[target_lang][label]

    return label


def create_correlation_id(prefix: str = 'hkcm') -> str:
    """Create unique correlation ID."""
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
    random_hash = generate_hash(str(timestamp) + str(hash(datetime.utcnow())))[:8]
    return f"{prefix}-{timestamp}-{random_hash}"


def mask_sensitive_data(text: str, patterns: List[str]) -> str:
    """Mask sensitive data in text."""
    masked_text = text
    for pattern in patterns:
        masked_text = re.sub(pattern, '[REDACTED]', masked_text)
    return masked_text


def validate_email(email: str) -> bool:
    """Validate email format."""
    email_pattern = re.compile(
        r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    )
    return email_pattern.match(email) is not None


def validate_phone(phone: str) -> bool:
    """Validate phone number format (basic)."""
    phone_pattern = re.compile(r'^\+?[\d\s\-\(\)]+$')
    return phone_pattern.match(phone) is not None and len(re.sub(r'[^\d]', '', phone)) >= 10


def calculate_percentage(numerator: int, denominator: int) -> float:
    """Safely calculate percentage."""
    if denominator == 0:
        return 0.0
    return (numerator / denominator) * 100.0


def round_to_precision(value: float, precision: int = 2) -> float:
    """Round value to specified precision."""
    return round(value, precision)


def is_within_last_hours(timestamp: datetime, hours: int) -> bool:
    """Check if timestamp is within specified hours."""
    age = datetime.utcnow() - timestamp
    return age.total_seconds() <= hours * 3600


def get_file_extension(filepath: str) -> str:
    """Get file extension from filepath."""
    return Path(filepath).suffix.lower()


def mime_type_from_extension(extension: str) -> str:
    """Get MIME type from file extension."""
    mime_types = {
        '.pdf': 'application/pdf',
        '.doc': 'application/msword',
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.txt': 'text/plain',
        '.md': 'text/markdown',
        '.json': 'application/json',
        '.csv': 'text/csv',
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.html': 'text/html',
        '.xml': 'application/xml'
    }
    return mime_types.get(extension.lower(), 'application/octet-stream')


def parse_user_agent(user_agent: str) -> Dict[str, str]:
    """Parse user agent string (basic implementation)."""
    result = {
        'browser': 'unknown',
        'version': 'unknown',
        'os': 'unknown'
    }

    ua_lower = user_agent.lower()

    # Browser detection
    if 'chrome' in ua_lower:
        result['browser'] = 'Chrome'
    elif 'firefox' in ua_lower:
        result['browser'] = 'Firefox'
    elif 'safari' in ua_lower:
        result['browser'] = 'Safari'
    elif 'edge' in ua_lower:
        result['browser'] = 'Edge'

    # OS detection
    if 'windows' in ua_lower:
        result['os'] = 'Windows'
    elif 'mac' in ua_lower or 'os x' in ua_lower:
        result['os'] = 'macOS'
    elif 'linux' in ua_lower:
        result['os'] = 'Linux'
    elif 'android' in ua_lower:
        result['os'] = 'Android'
    elif 'ios' in ua_lower or 'iphone' in ua_lower or 'ipad' in ua_lower:
        result['os'] = 'iOS'

    return result


def build_pagination_url(base_url: str, page: int, per_page: int) -> str:
    """Build pagination URL with query parameters."""
    from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

    parsed = urlparse(base_url)
    params = parse_qs(parsed.query)

    params['page'] = [str(page)]
    params['per_page'] = [str(per_page)]

    new_query = urlencode(params, doseq=True)
    new_url = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        new_query,
        parsed.fragment
    ))

    return new_url


def retry_on_failure(max_attempts: int = 3, backoff_factor: float = 1.5):
    """Decorator for retrying functions on failure."""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            import asyncio
            delay = 1.0

            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts - 1:
                        raise

                    logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
                    await asyncio.sleep(delay)
                    delay *= backoff_factor

        def sync_wrapper(*args, **kwargs):
            import time
            delay = 1.0

            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts - 1:
                        raise

                    logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
                    time.sleep(delay)
                    delay *= backoff_factor

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


def deep_merge_dict(base: Dict, update: Dict) -> Dict:
    """Deep merge two dictionaries."""
    result = base.copy()

    for key, value in update.items():
        if key in result:
            if isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = deep_merge_dict(result[key], value)
            else:
                result[key] = value
        else:
            result[key] = value

    return result


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers with default fallback."""
    if denominator == 0:
        return default
    return numerator / denominator


def normalize_score(score: float, min_val: float, max_val: float) -> float:
    """Normalize score to 0-1 range."""
    if max_val == min_val:
        return 0.5

    normalized = (score - min_val) / (max_val - min_val)
    return max(0.0, min(1.0, normalized))


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value between min and max."""
    return max(min_val, min(max_val, value))


def generate_random_string(length: int = 16) -> str:
    """Generate random alphanumeric string."""
    import random
    import string
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


def format_percent(value: float, decimals: int = 1) -> str:
    """Format value as percentage string."""
    return f"{value:.{decimals}f}%"


def parse_percent(percent_str: str) -> float:
    """Parse percentage string to float."""
    return float(percent_str.rstrip('%'))


def is_valid_json_path(path: str) -> bool:
    """Validate JSON path format (e.g., key.nested[0].field)."""
    pattern = r'^[\w\[\]\.]+$'
    return bool(re.match(pattern, path))


def get_nested_value(data: Dict, path: str, default: Any = None) -> Any:
    """Get value from nested dictionary using path string."""
    keys = path.split('.')

    current = data
    for key in keys:
        # Handle array indexing
        if '[' in key and key.endswith(']'):
            key_part, index_part = key.split('[')
            index = int(index_part.rstrip(']'))

            if key_part:
                if key_part in current and isinstance(current[key_part], list):
                    if 0 <= index < len(current[key_part]):
                        current = current[key_part][index]
                    else:
                        return default
                else:
                    return default
            else:
                if isinstance(current, list) and 0 <= index < len(current):
                    current = current[index]
                else:
                    return default
        else:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default

    return current


def set_nested_value(data: Dict, path: str, value: Any) -> Dict:
    """Set value in nested dictionary using path string."""
    keys = path.split('.')

    current = data
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]

    current[keys[-1]] = value
    return data


def create_backup_path(original_path: Path) -> Path:
    """Create backup file path with timestamp."""
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    stem = original_path.stem
    suffix = original_path.suffix
    parent = original_path.parent

    return parent / f"{stem}.backup_{timestamp}{suffix}"
