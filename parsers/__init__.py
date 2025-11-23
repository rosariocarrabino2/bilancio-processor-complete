"""
Bilancio Processor - Parsers Package
"""

from .tipo_a import extract_accounts as extract_tipo_a
from .tipo_b import extract_accounts as extract_tipo_b
from .detector import detect_format, get_parser_module

__all__ = ['extract_tipo_a', 'extract_tipo_b', 'detect_format', 'get_parser_module']
