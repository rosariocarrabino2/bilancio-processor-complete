"""
Parser TIPO A - Formato con codici slash-separated e asterischi
Gestisce: BLU PET, ORA DEGLI ANIMALI, e formati simili TeamSystem
"""

import pdfplumber
import re
from decimal import Decimal

def parse_amount(amount_str):
    """Converte importo italiano in Decimal"""
    if not amount_str or amount_str.strip() == '':
        return Decimal('0')
    
    amount_str = amount_str.strip().replace('.', '').replace(',', '.')
    
    try:
        return Decimal(amount_str)
    except:
        return Decimal('0')

def is_master_account(code):
    """Verifica se il codice è un master account (es: 10/********)"""
    return '****' in code

def extract_accounts(pdf_path):
    """
    Estrae conti da PDF TIPO A
    Returns: dict con chiavi ATTIVO, PASSIVO, COSTI, RICAVI
    """
    accounts = {
        'ATTIVO': [],
        'PASSIVO': [],
        'COSTI': [],
        'RICAVI': []
    }
    
    current_section = None
    
    # Pattern per riconoscere una riga di conto
    # Formato: CODICE DESCRIZIONE IMPORTO
    # Codice: XX/XXXX/XXXX o XX/******** (master)
    account_pattern = re.compile(
        r'^(\d{2}/(?:\d{4}|\*{4,8})(?:/\d{4})?)\s+(.+?)\s+(\d{1,3}(?:\.\d{3})*,\d{2})$'
    )
    
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            
            lines = text.split('\n')
            
            for line in lines:
                line = line.strip()
                
                # Identifica sezioni
                if 'Situazione patrimoniale' in line or 'SITUAZIONE PATRIMONIALE' in line:
                    current_section = 'PATRIMONIALE'
                    continue
                elif 'Situazione economica' in line or 'SITUAZIONE ECONOMICA' in line:
                    current_section = 'ECONOMICA'
                    continue
                
                # Determina ATTIVO/PASSIVO o COSTI/RICAVI in base al segno
                if current_section == 'PATRIMONIALE':
                    # Nello stato patrimoniale: DARE = ATTIVO, AVERE = PASSIVO
                    pass
                elif current_section == 'ECONOMICA':
                    # Nel conto economico: DARE = COSTI, AVERE = RICAVI
                    pass
                
                # Estrai conto con regex
                match = account_pattern.match(line)
                if match:
                    code = match.group(1)
                    desc = match.group(2).strip()
                    amount = parse_amount(match.group(3))
                    
                    if amount == 0:
                        continue
                    
                    # Determina a quale sezione appartiene in base al codice
                    # Codici 10-39 = ATTIVO, 40-79 = PASSIVO
                    # Codici 80-89 = RICAVI, 90-99 = COSTI
                    code_prefix = int(code.split('/')[0])
                    
                    if current_section == 'PATRIMONIALE':
                        if code_prefix < 40:
                            target_section = 'ATTIVO'
                        else:
                            target_section = 'PASSIVO'
                    else:  # ECONOMICA
                        if code_prefix >= 80 and code_prefix < 90:
                            target_section = 'RICAVI'
                        else:
                            target_section = 'COSTI'
                    
                    # Gestione master accounts: somma importi se già esistono
                    existing = next((acc for acc in accounts[target_section] 
                                   if acc['code'] == code), None)
                    
                    if existing:
                        # Somma l'importo se il conto esiste già
                        existing['amount'] += amount
                    else:
                        # Aggiungi nuovo conto
                        accounts[target_section].append({
                            'code': code,
                            'desc': desc,
                            'amount': amount,
                            'is_master': is_master_account(code)
                        })
    
    return accounts

def validate_extraction(accounts):
    """
    Valida l'estrazione verificando la quadratura matematica
    Returns: dict con risultati validazione
    """
    attivo = sum(acc['amount'] for acc in accounts['ATTIVO'])
    passivo = sum(acc['amount'] for acc in accounts['PASSIVO'])
    ricavi = sum(acc['amount'] for acc in accounts['RICAVI'])
    costi = sum(acc['amount'] for acc in accounts['COSTI'])
    
    utile_sp = attivo - passivo
    utile_ce = ricavi - costi
    
    diff = abs(utile_sp - utile_ce)
    
    return {
        'attivo': attivo,
        'passivo': passivo,
        'ricavi': ricavi,
        'costi': costi,
        'utile_sp': utile_sp,
        'utile_ce': utile_ce,
        'differenza': diff,
        'quadrato': diff < Decimal('1.00'),
        'totale_conti': sum(len(accounts[s]) for s in accounts.keys())
    }

if __name__ == '__main__':
    # Test
    import sys
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
        accounts = extract_accounts(pdf_path)
        validation = validate_extraction(accounts)
        
        print("="*80)
        print("ESTRAZIONE TIPO A")
        print("="*80)
        for section in ['ATTIVO', 'PASSIVO', 'RICAVI', 'COSTI']:
            print(f"\n{section}: {len(accounts[section])} conti")
            total = sum(acc['amount'] for acc in accounts[section])
            print(f"Totale: {total:,.2f} €")
        
        print("\n" + "="*80)
        print("VALIDAZIONE")
        print("="*80)
        print(f"UTILE SP: {validation['utile_sp']:,.2f} €")
        print(f"UTILE CE: {validation['utile_ce']:,.2f} €")
        print(f"Differenza: {validation['differenza']:,.2f} €")
        print(f"Quadrato: {'✓ SÌ' if validation['quadrato'] else '✗ NO'}")
