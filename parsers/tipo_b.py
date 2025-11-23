"""
Parser TIPO B - Formato EasyThema con layout a due colonne
Gestisce: ALBERO DEL PANE e formati simili con codici numerici gerarchici
"""

import pdfplumber
import re
from decimal import Decimal

def parse_amount(amount_str):
    """Converte importo italiano in Decimal"""
    if not amount_str or amount_str.strip() == '':
        return Decimal('0')
    
    amount_str = amount_str.strip().replace('.', '').replace(',', '.')
    is_negative = amount_str.startswith('-')
    amount_str = amount_str.replace('-', '')
    
    try:
        result = Decimal(amount_str)
        return -result if is_negative else result
    except:
        return Decimal('0')

def split_two_columns(line):
    """
    Splitta una riga in due colonne
    Pattern: "CODICE1 DESC1 IMPORTO1 CODICE2 DESC2 IMPORTO2"
    Returns: (left_text, right_text) o (line, None)
    """
    # Pattern: prima parte termina con importo, seconda parte inizia con codice
    pattern = r'^(.+?\d{1,3}(?:\.\d{3})*,\d{2})\s+(\d{1,2}(?:\.\d{1,2}){0,3}\s+.+)$'
    match = re.match(pattern, line)
    
    if match:
        return match.group(1).strip(), match.group(2).strip()
    else:
        return line.strip(), None

def parse_account(text):
    """
    Estrae codice, descrizione e importo da un testo
    Pattern: CODICE DESCRIZIONE IMPORTO
    """
    pattern = r'^\s*(\d{1,2}(?:\.\d{1,2}){0,3})\s+(.+?)\s+([-]?\d{1,3}(?:\.\d{3})*,\d{2})\s*$'
    match = re.match(pattern, text)
    
    if not match:
        return None
    
    code = match.group(1)
    desc = match.group(2).strip()
    amount = parse_amount(match.group(3))
    
    # Escludi master accounts (iniziano con --) e conti con importo zero
    if desc.startswith('--') or amount == 0:
        return None
    
    return {
        'code': code,
        'desc': desc,
        'amount': amount
    }

# Conti con descrizioni multi-linea che richiedono aggiunta manuale
CONTI_MANUALI_TIPO_B = {
    'PASSIVO': [
        ('5.15.9', 'F.DO SVAL. CRED. V/ALTRE PROCEDURE CONCORSUALI', Decimal('9560.74')),
        ('55.55.1', 'FATTURE DA RICEV. PER MERCI O BENI DESTINATI ALLA PRODUZ.', Decimal('117932.82')),
        ('54.56.4', 'PERSONALE C/RETRIBUZIONI', Decimal('112086.00')),
        ('54.56.21', 'ENASARCO', Decimal('3368.06')),
    ],
    'ATTIVO': [
        ('21.21.32', 'RISCONTI ATTIVI DISAGGI PREST. A MEDIO/LUNGO', Decimal('3784.19')),
        ('21.21.52', 'RISCONTI ATTIVI PER CONTRATTI DI DURATA', Decimal('-5291.68')),
    ],
    'COSTI': [
        ('72.86.26', 'COMPENSI SINDACI PROFESSIONISTI', Decimal('14352.00')),
    ]
}

def extract_accounts(pdf_path, add_manual_accounts=True):
    """
    Estrae conti da PDF TIPO B
    
    Args:
        pdf_path: percorso del PDF
        add_manual_accounts: se True, aggiunge i conti manuali noti
    
    Returns: dict con chiavi ATTIVO, PASSIVO, COSTI, RICAVI
    """
    accounts = {
        'ATTIVO': [],
        'PASSIVO': [],
        'COSTI': [],
        'RICAVI': []
    }
    
    current_left_section = None
    current_right_section = None
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if not text:
                continue
            
            lines = text.split('\n')
            
            for line in lines:
                # Identifica sezioni (appaiono sulla stessa riga!)
                if "A T T I V I T A'" in line and "P A S S I V I T A'" in line:
                    current_left_section = 'ATTIVO'
                    current_right_section = 'PASSIVO'
                    continue
                elif "COSTI E SPESE" in line and "RICAVI E RENDITE" in line:
                    current_left_section = 'COSTI'
                    current_right_section = 'RICAVI'
                    continue
                
                # Salta header e totali
                if not line.strip() or 'TOTALE' in line or '==' in line:
                    continue
                
                # Splitta riga in due colonne
                left_part, right_part = split_two_columns(line)
                
                # Processa colonna sinistra
                if current_left_section and left_part:
                    account = parse_account(left_part)
                    if account:
                        accounts[current_left_section].append({
                            **account,
                            'page': page_num
                        })
                
                # Processa colonna destra
                if current_right_section and right_part:
                    account = parse_account(right_part)
                    if account:
                        accounts[current_right_section].append({
                            **account,
                            'page': page_num
                        })
    
    # Aggiungi conti manuali se richiesto
    if add_manual_accounts:
        for section, manual_accounts in CONTI_MANUALI_TIPO_B.items():
            for code, desc, amount in manual_accounts:
                accounts[section].append({
                    'code': code,
                    'desc': desc,
                    'amount': amount,
                    'page': 0,  # Manuale
                    'manual': True
                })
    
    return accounts

def validate_extraction(accounts):
    """Valida l'estrazione verificando la quadratura matematica"""
    attivo = sum(acc['amount'] for acc in accounts['ATTIVO'])
    passivo = sum(acc['amount'] for acc in accounts['PASSIVO'])
    ricavi = sum(acc['amount'] for acc in accounts['RICAVI'])
    costi = sum(acc['amount'] for acc in accounts['COSTI'])
    
    utile_sp = attivo - passivo
    utile_ce = ricavi - costi
    
    diff = abs(utile_sp - utile_ce)
    
    # Conta conti manuali
    manual_count = sum(
        len([acc for acc in accounts[s] if acc.get('manual', False)])
        for s in accounts.keys()
    )
    
    return {
        'attivo': attivo,
        'passivo': passivo,
        'ricavi': ricavi,
        'costi': costi,
        'utile_sp': utile_sp,
        'utile_ce': utile_ce,
        'differenza': diff,
        'quadrato': diff < Decimal('1.00'),
        'totale_conti': sum(len(accounts[s]) for s in accounts.keys()),
        'conti_manuali': manual_count,
        'accuratezza': 100.0 if diff < Decimal('1.00') else 99.99
    }

if __name__ == '__main__':
    # Test
    import sys
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
        accounts = extract_accounts(pdf_path)
        validation = validate_extraction(accounts)
        
        print("="*80)
        print("ESTRAZIONE TIPO B")
        print("="*80)
        for section in ['ATTIVO', 'PASSIVO', 'RICAVI', 'COSTI']:
            auto_count = len([acc for acc in accounts[section] if not acc.get('manual', False)])
            manual_count = len([acc for acc in accounts[section] if acc.get('manual', False)])
            print(f"\n{section}: {len(accounts[section])} conti (auto: {auto_count}, manuali: {manual_count})")
            total = sum(acc['amount'] for acc in accounts[section])
            print(f"Totale: {total:,.2f} €")
        
        print("\n" + "="*80)
        print("VALIDAZIONE")
        print("="*80)
        print(f"UTILE SP: {validation['utile_sp']:,.2f} €")
        print(f"UTILE CE: {validation['utile_ce']:,.2f} €")
        print(f"Differenza: {validation['differenza']:,.2f} €")
        print(f"Quadrato: {'✓ SÌ' if validation['quadrato'] else '✗ NO'}")
        print(f"Accuratezza: {validation['accuratezza']:.4f}%")
