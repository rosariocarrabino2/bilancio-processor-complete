"""
Auto-detector del formato bilancio
Riconosce automaticamente se il PDF è TIPO A o TIPO B
"""

import pdfplumber
import re

def detect_format(pdf_path):
    """
    Rileva automaticamente il formato del bilancio PDF
    
    Returns:
        'TIPO_A': formato con codici slash (es: 10/1234/5678)
        'TIPO_B': formato con codici numerici gerarchici (es: 1.10.2)
        'UNKNOWN': formato non riconosciuto
    """
    
    with pdfplumber.open(pdf_path) as pdf:
        # Analizza le prime 2 pagine
        sample_text = ""
        for page in pdf.pages[:2]:
            text = page.extract_text()
            if text:
                sample_text += text + "\n"
        
        if not sample_text:
            return 'UNKNOWN'
        
        # Pattern TIPO A: codici con slash e asterischi
        # Es: 10/1234/5678 o 10/********
        tipo_a_pattern = r'\d{2}/(?:\d{4}|\*{4,8})(?:/\d{4})?'
        tipo_a_matches = len(re.findall(tipo_a_pattern, sample_text))
        
        # Pattern TIPO B: codici numerici gerarchici
        # Es: 1.10.2, 31.36.1, 72.86.26
        tipo_b_pattern = r'\b\d{1,2}\.\d{1,2}(?:\.\d{1,3})?\b'
        tipo_b_matches = len(re.findall(tipo_b_pattern, sample_text))
        
        # Keyword specifiche
        easythema_keywords = ['easythema', 'EASYTHEMA']
        teamystem_keywords = ['TeamSystem', 'TEAMSYSTEM', 'BLU PET']
        
        has_easythema = any(kw in sample_text for kw in easythema_keywords)
        has_teamystem = any(kw in sample_text for kw in teamystem_keywords)
        
        # Decisione basata su pattern e keyword
        if has_easythema or tipo_b_matches > tipo_a_matches:
            return 'TIPO_B'
        elif has_teamystem or tipo_a_matches > tipo_b_matches:
            return 'TIPO_A'
        else:
            # Fallback: se entrambi bassi, UNKNOWN
            if tipo_a_matches < 5 and tipo_b_matches < 5:
                return 'UNKNOWN'
            # Altrimenti scegli quello con più matches
            return 'TIPO_A' if tipo_a_matches >= tipo_b_matches else 'TIPO_B'

def get_parser_module(formato):
    """
    Restituisce il modulo parser appropriato
    
    Args:
        formato: 'TIPO_A' o 'TIPO_B'
    
    Returns:
        modulo parser corrispondente
    """
    if formato == 'TIPO_A':
        from parsers import tipo_a
        return tipo_a
    elif formato == 'TIPO_B':
        from parsers import tipo_b
        return tipo_b
    else:
        return None

if __name__ == '__main__':
    # Test
    import sys
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
        formato = detect_format(pdf_path)
        print(f"Formato rilevato: {formato}")
        
        if formato != 'UNKNOWN':
            parser = get_parser_module(formato)
            if parser:
                accounts = parser.extract_accounts(pdf_path)
                validation = parser.validate_extraction(accounts)
                
                print("\nValidazione:")
                print(f"  Conti totali: {validation['totale_conti']}")
                print(f"  Quadrato: {'✓ SÌ' if validation['quadrato'] else '✗ NO'}")
                print(f"  Differenza: {validation['differenza']:,.2f} €")
