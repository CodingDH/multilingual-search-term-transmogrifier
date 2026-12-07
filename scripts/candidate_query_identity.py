"""Stable candidate-query keys for export bridges; no search-occasion identity."""
import hashlib
import unicodedata

def normalize_identity(value):
    return ' '.join(unicodedata.normalize('NFKC',str(value)).casefold().split())


def search_term_id(source,query):
    if not isinstance(source,str) or not source.strip() or not isinstance(query,str) or not query.strip():
        raise ValueError('A source concept and query string are required')
    content='\x1f'.join([normalize_identity(source),normalize_identity(query)])
    return 'st_'+hashlib.sha256(content.encode('utf-8')).hexdigest()[:24]

